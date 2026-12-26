from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from typing import Dict, List, Any, Optional
import json
from datetime import datetime, timezone
import structlog

from app.core.security import verify_token, verify_session_token, hash_session_token
from app.db.session import AsyncSessionLocal
from app.models.patient_session import PatientSession
from app.models.rhm_sharing import RHMSharing, ShareType
from app.models.medicine_order import MedicineOrder
from sqlalchemy import select, and_

logger = structlog.get_logger()
router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, channel_key: str):
        await websocket.accept()
        if channel_key not in self.active_connections:
            self.active_connections[channel_key] = []
        self.active_connections[channel_key].append(websocket)
        logger.info("websocket_connected", channel=channel_key, count=len(self.active_connections[channel_key]))

    def disconnect(self, websocket: WebSocket, channel_key: str):
        if channel_key in self.active_connections:
            if websocket in self.active_connections[channel_key]:
                self.active_connections[channel_key].remove(websocket)
            if not self.active_connections[channel_key]:
                del self.active_connections[channel_key]
        logger.info("websocket_disconnected", channel=channel_key)

    async def broadcast_to_channel(self, message: Any, channel_key: str):
        if channel_key in self.active_connections:
            msg_str = json.dumps(message) if not isinstance(message, str) else message
            clients = list(self.active_connections[channel_key])
            for connection in clients:
                try:
                    await connection.send_text(msg_str)
                except Exception:
                    self.disconnect(connection, channel_key)

    async def broadcast_to_room(self, message: str, room_id: str):
        await self.broadcast_to_channel(message, f"consultation:{room_id}")

    async def broadcast_rhm_update(self, session_id: str, data: Dict[str, Any]):
        payload = {
            "type": "rhm_reading",
            "session_id": session_id,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await self.broadcast_to_channel(payload, f"rhm:{session_id}")

    async def broadcast_caregiver_event(self, caregiver_key: str, event_data: Dict[str, Any]):
        norm_key = caregiver_key.strip().lower()
        payload = {
            "type": "caregiver_alert",
            "caregiver_id": norm_key,
            "data": event_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await self.broadcast_to_channel(payload, f"caregiver:{norm_key}")

    async def broadcast_delivery_location(self, order_id: str, location_data: Dict[str, Any]):
        payload = {
            "type": "delivery_update",
            "order_id": order_id,
            "data": location_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await self.broadcast_to_channel(payload, f"delivery:{order_id}")

    def get_active_count(self) -> int:
        return sum(len(conns) for conns in self.active_connections.values())


ws_manager = ConnectionManager()
manager = ws_manager


def _extract_jwt_payload(websocket: WebSocket, preferred_cookie: Optional[str] = None) -> Optional[dict]:
    token = websocket.query_params.get("token")
    if not token and preferred_cookie:
        token = websocket.cookies.get(preferred_cookie)
    if not token:
        token = (
            websocket.cookies.get("caregiver_token")
            or websocket.cookies.get("practitioner_token")
            or websocket.cookies.get("partner_token")
            or websocket.cookies.get("access_token")
        )
    if not token:
        return None
    try:
        return verify_token(token)
    except Exception:
        return None


async def _get_ws_patient_session_id(websocket: WebSocket) -> Optional[str]:
    raw_cookie = websocket.cookies.get("eucrasia_session")
    if not raw_cookie or not verify_session_token(raw_cookie):
        return None
    token_hash = hash_session_token(raw_cookie)
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(PatientSession.id).where(
                PatientSession.session_token_hash == token_hash,
                PatientSession.is_active == True,
            )
        )
        sid = res.scalar_one_or_none()
        return str(sid) if sid else None


@router.websocket("/consultation/{room_id}")
async def consultation_ws(websocket: WebSocket, room_id: str):
    # Require either valid patient session or practitioner/caregiver JWT
    jwt_payload = _extract_jwt_payload(websocket, "practitioner_token")
    patient_sid = await _get_ws_patient_session_id(websocket)
    if not jwt_payload and not patient_sid:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    channel = f"consultation:{room_id}"
    await ws_manager.connect(websocket, channel)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
                continue
            try:
                msg_data = json.loads(data)
                msg_data["timestamp"] = datetime.now(timezone.utc).isoformat()
                await ws_manager.broadcast_to_channel(msg_data, channel)
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel)


@router.websocket("/rhm/{session_id}")
async def rhm_stream_ws(websocket: WebSocket, session_id: str):
    # Allow patient owning session_id, OR authorized caregiver/practitioner linked via RHMSharing
    authorized = False
    patient_sid = await _get_ws_patient_session_id(websocket)
    if patient_sid and patient_sid == session_id:
        authorized = True
    else:
        jwt_payload = _extract_jwt_payload(websocket, "caregiver_token")
        if jwt_payload:
            role = jwt_payload.get("role", "")
            ident = (jwt_payload.get("email") or jwt_payload.get("sub") or "").strip().lower()
            if role in ("practitioner", "super_admin"):
                authorized = True
            elif role == "caregiver" and ident:
                async with AsyncSessionLocal() as db:
                    res = await db.execute(
                        select(RHMSharing.id).where(
                            and_(
                                RHMSharing.user_session_id == session_id,
                                RHMSharing.recipient_contact == ident,
                                RHMSharing.is_active == True,
                            )
                        )
                    )
                    if res.scalar_one_or_none():
                        authorized = True

    if not authorized:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    channel = f"rhm:{session_id}"
    await ws_manager.connect(websocket, channel)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel)


@router.websocket("/caregiver/{caregiver_key}")
async def caregiver_stream_ws(websocket: WebSocket, caregiver_key: str):
    jwt_payload = _extract_jwt_payload(websocket, "caregiver_token")
    norm_key = caregiver_key.strip().lower()
    if not jwt_payload:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    ident = (jwt_payload.get("email") or jwt_payload.get("sub") or "").strip().lower()
    if jwt_payload.get("role") != "caregiver" or (ident != norm_key and jwt_payload.get("sub") != caregiver_key):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    channel = f"caregiver:{norm_key}"
    await ws_manager.connect(websocket, channel)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel)


@router.websocket("/delivery/{order_id}")
async def delivery_stream_ws(websocket: WebSocket, order_id: str):
    # Authorize patient owning order OR assigned delivery partner
    authorized = False
    patient_sid = await _get_ws_patient_session_id(websocket)
    jwt_payload = _extract_jwt_payload(websocket, "partner_token")

    async with AsyncSessionLocal() as db:
        try:
            from uuid import UUID
            order = await db.get(MedicineOrder, UUID(order_id))
        except Exception:
            order = None
        if order:
            if patient_sid and str(order.patient_session_id) == patient_sid:
                authorized = True
            elif jwt_payload and jwt_payload.get("role") == "delivery_partner" and str(order.delivery_partner_id) == str(jwt_payload.get("sub")):
                authorized = True
            elif jwt_payload and jwt_payload.get("role") in ("practitioner", "super_admin"):
                authorized = True

    if not authorized:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    channel = f"delivery:{order_id}"
    await ws_manager.connect(websocket, channel)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
                continue
            try:
                pos = json.loads(data)
                await ws_manager.broadcast_delivery_location(order_id, pos)
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel)
