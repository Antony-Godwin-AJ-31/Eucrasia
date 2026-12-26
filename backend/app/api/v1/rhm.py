from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, Header, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timezone
import asyncio
import hashlib
import secrets

from app.db.session import get_db
from app.schemas.rhm import *

from app.services.rhm.device_service import RHMDeviceService
from app.services.rhm.data_ingestion_service import RHMDataIngestionService
from app.services.rhm.dashboard_service import RHMDashboardService
from app.services.rhm.monitoring_service import RHMMonitoringService
from app.services.rhm.privacy_service import RHMPrivacyService
from app.services.rhm.consent_service import RHMConsentService
from app.services.rhm.sharing_service import RHMSharingService
from app.services.rhm.rhm_audit_service import RHMAuditService
from app.api.v1.ws import ws_manager
from app.api.v1.patient_session import get_current_patient_session_id


router = APIRouter(tags=["rhm"])

get_current_patient_session = get_current_patient_session_id

# --- Device Management ---

@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def add_device(
    data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMDeviceService.add_device(db, user_session_id, data)

@router.get("/devices", response_model=List[DeviceResponse])
async def list_devices(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMDeviceService.list_devices(db, user_session_id)

@router.get("/devices/{device_id}", response_model=DeviceResponse)
async def get_device(
    device_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMDeviceService.get_device(db, user_session_id, device_id)

@router.patch("/devices/{device_id}/status", response_model=DeviceResponse)
async def update_device_status(
    device_id: UUID,
    data: DeviceStatusUpdate,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMDeviceService.update_device_status(db, user_session_id, device_id, data)

@router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_device(
    device_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    await RHMDeviceService.remove_device(db, user_session_id, device_id)
    return None

# --- Data Ingestion ---

@router.post("/readings", response_model=VitalReadingResponse, status_code=status.HTTP_201_CREATED)
@router.post("/ingest", response_model=VitalReadingResponse, status_code=status.HTTP_201_CREATED)
async def ingest_reading(
    data: VitalReadingCreate,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    reading = await RHMDataIngestionService.ingest_reading(db, user_session_id, data)
    # Event-driven real-time broadcast to patient and linked caregivers
    vital_payload = {
        "vital_type": str(data.vital_type.value if hasattr(data.vital_type, "value") else data.vital_type),
        "value": data.value,
        "unit": data.unit,
        "source": data.source,
    }
    asyncio.create_task(ws_manager.broadcast_rhm_update(user_session_id, vital_payload))
    from app.services.rhm.threshold_monitor import broadcast_event_to_caregivers
    await broadcast_event_to_caregivers(db, user_session_id, {"reading": vital_payload})
    return reading

@router.post("/readings/batch", status_code=status.HTTP_201_CREATED)
@router.post("/ingest/batch", status_code=status.HTTP_201_CREATED)
async def ingest_batch(
    data: VitalReadingBatchCreate,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    result = await RHMDataIngestionService.ingest_batch(db, user_session_id, data)
    asyncio.create_task(ws_manager.broadcast_rhm_update(user_session_id, {
        "batch_count": len(data.readings),
        "status": "batch_ingested"
    }))
    return result

# --- Location Sync ---

class LocationPayload(BaseModel):
    latitude: float
    longitude: float
    accuracy: Optional[float] = None

@router.post("/location")
async def update_location(
    data: LocationPayload,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    from app.models.rhm_location import RHMLocation
    loc = RHMLocation(
        user_session_id=user_session_id,
        latitude=data.latitude,
        longitude=data.longitude,
        accuracy=data.accuracy,
    )
    db.add(loc)
    await db.commit()
    # Event-driven push to connected patient & caregivers
    loc_payload = {
        "vital_type": "LOCATION",
        "latitude": data.latitude,
        "longitude": data.longitude,
        "accuracy": data.accuracy,
    }
    asyncio.create_task(ws_manager.broadcast_rhm_update(user_session_id, loc_payload))
    from app.services.rhm.threshold_monitor import broadcast_event_to_caregivers
    await broadcast_event_to_caregivers(db, user_session_id, {"location": loc_payload})
    return {"status": "ok", "latitude": data.latitude, "longitude": data.longitude}


# --- Universal Device Bridge & Health Export Importer ---

class BridgeIngestPayload(BaseModel):
    readings: List[VitalReadingCreate] = []
    location: Optional[LocationPayload] = None


@router.post("/devices/{device_id}/ingest-token")
async def generate_device_ingest_token(
    device_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session),
):
    """Generate a revocable token for external mobile apps (iOS Shortcuts, Health Connect companion, Tasker)."""
    from app.models.rhm_device import RHMDevice

    device = await db.get(RHMDevice, device_id)
    if not device or device.user_session_id != user_session_id:
        raise HTTPException(status_code=404, detail="Device not found")

    raw_token = f"euc_dev_{secrets.token_urlsafe(32)}"
    device.ingest_token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    await db.commit()

    base_url = str(request.base_url).rstrip("/")
    return {
        "device_id": str(device.id),
        "device_name": device.device_name,
        "ingest_token": raw_token,
        "webhook_url": f"{base_url}/api/v1/rhm/ingest/bridge",
        "header_name": "X-Device-Token",
        "sample_payload": {
            "readings": [
                {
                    "source": device.device_name,
                    "vital_type": "HEART_RATE",
                    "value": 72,
                    "unit": "bpm",
                    "measurement_quality": "VALID",
                    "measured_at": datetime.now(timezone.utc).isoformat(),
                }
            ]
        },
    }


async def _resolve_bridge_device(
    db: AsyncSession,
    x_device_token: Optional[str],
    authorization: Optional[str],
):
    from app.models.rhm_device import RHMDevice

    raw = x_device_token
    if not raw and authorization and authorization.startswith("Bearer "):
        raw = authorization.split(" ", 1)[1]
    if not raw:
        raise HTTPException(status_code=401, detail="Missing X-Device-Token header")

    token_hash = hashlib.sha256(raw.strip().encode()).hexdigest()
    res = await db.execute(select(RHMDevice).where(RHMDevice.ingest_token_hash == token_hash, RHMDevice.is_active == True))
    device = res.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=401, detail="Invalid or revoked device bridge token")
    return device


@router.post("/ingest/bridge", status_code=status.HTTP_201_CREATED)
async def ingest_from_phone_bridge(
    payload: BridgeIngestPayload,
    x_device_token: Optional[str] = Header(default=None, alias="X-Device-Token"),
    authorization: Optional[str] = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Ingest real readings & location pushed from iOS Shortcuts, Android Health Connect, or companion phone apps."""
    from app.models.rhm_device import ConnectionState
    from app.models.rhm_location import RHMLocation
    from app.services.rhm.threshold_monitor import broadcast_event_to_caregivers

    device = await _resolve_bridge_device(db, x_device_token, authorization)
    user_session_id = device.user_session_id

    saved_count = 0
    if payload.readings:
        normalized_readings = []
        for r in payload.readings[:100]:
            r.device_id = device.id
            if not r.source:
                r.source = device.device_name
            normalized_readings.append(r)
        saved = await RHMDataIngestionService.ingest_batch(
            db, user_session_id, VitalReadingBatchCreate(readings=normalized_readings)
        )
        saved_count = len(saved)

    if payload.location:
        db.add(
            RHMLocation(
                user_session_id=user_session_id,
                latitude=payload.location.latitude,
                longitude=payload.location.longitude,
                accuracy=payload.location.accuracy,
            )
        )

    device.connection_state = ConnectionState.CONNECTED
    device.last_sync_at = datetime.now(timezone.utc)
    await db.commit()

    push_data = {"bridge_ingested": saved_count, "device": device.device_name}
    asyncio.create_task(ws_manager.broadcast_rhm_update(user_session_id, push_data))
    await broadcast_event_to_caregivers(db, user_session_id, push_data)

    return {"status": "ok", "ingested_count": saved_count, "device_id": str(device.id)}


@router.post("/import")
async def import_health_export(
    file: UploadFile = File(...),
    device_id: Optional[UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session),
):
    """Import real health data exported from Apple Health (XML/ZIP), Google Health Connect/Fit (JSON/CSV), or Samsung Health (CSV)."""
    from app.services.rhm.import_service import RHMImportService

    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Export file exceeds 25 MB limit")

    result = await RHMImportService.parse_and_ingest(
        db=db,
        user_session_id=user_session_id,
        filename=file.filename or "export.csv",
        content=content,
        device_id=device_id,
    )
    asyncio.create_task(ws_manager.broadcast_rhm_update(user_session_id, {"imported": result["imported_count"]}))
    return result

# --- Dashboard ---

@router.get("/dashboard", response_model=RHMDashboardResponse)
async def get_dashboard(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMDashboardService.get_dashboard(db, user_session_id)

@router.get("/vitals/latest", response_model=VitalReadingListResponse)
async def get_latest_vitals(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMDashboardService.get_latest_vitals(db, user_session_id)

@router.get("/vitals/history", response_model=VitalReadingListResponse)
async def get_vital_history(
    type: str = Query(..., description="The type of vital to get history for"),
    days: int = Query(7, description="Number of days to fetch history for"),
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMDashboardService.get_vital_history(db, user_session_id, type, days)

# --- Monitoring ---

@router.get("/monitoring", response_model=MonitoringStateResponse)
async def get_monitoring_state(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMMonitoringService.get_monitoring_state(db, user_session_id)

@router.post("/monitoring/pause")
async def pause_monitoring(
    data: MonitoringPauseRequest,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMMonitoringService.pause_monitoring(db, user_session_id, data.reason)

@router.post("/monitoring/resume")
async def resume_monitoring(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMMonitoringService.resume_monitoring(db, user_session_id)

@router.post("/monitoring/enable")
async def enable_monitoring(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMMonitoringService.enable_monitoring(db, user_session_id)

@router.post("/monitoring/disable")
async def disable_monitoring(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMMonitoringService.disable_monitoring(db, user_session_id)

# --- Privacy & Consent ---

@router.get("/privacy", response_model=PrivacyCenterResponse)
async def get_privacy_center(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMPrivacyService.get_privacy_center(db, user_session_id)

@router.get("/consents", response_model=List[ConsentResponse])
async def get_consents(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMConsentService.get_consents(db, user_session_id)

@router.post("/consents", response_model=ConsentResponse, status_code=status.HTTP_201_CREATED)
async def grant_consent(
    data: ConsentCreate,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMConsentService.grant_consent(db, user_session_id, data)

@router.delete("/consents/{consent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_consent(
    consent_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    await RHMConsentService.revoke_consent(db, user_session_id, consent_id)
    return None

@router.get("/sharing", response_model=List[SharingResponse])
async def list_sharings(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMSharingService.list_sharings(db, user_session_id)

@router.post("/sharing", response_model=SharingResponse, status_code=status.HTTP_201_CREATED)
async def add_sharing(
    data: SharingCreate,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMSharingService.add_sharing(db, user_session_id, data)

@router.patch("/sharing/{sharing_id}", response_model=SharingResponse)
async def update_sharing(
    sharing_id: UUID,
    data: SharingUpdate,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMSharingService.update_sharing(db, user_session_id, sharing_id, data)

@router.delete("/sharing/{sharing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_sharing(
    sharing_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    await RHMSharingService.remove_sharing(db, user_session_id, sharing_id)
    return None

@router.post("/privacy/export", status_code=status.HTTP_202_ACCEPTED)
async def export_health_data(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMPrivacyService.export_health_data(db, user_session_id)

@router.post("/privacy/deletion", status_code=status.HTTP_202_ACCEPTED)
async def request_data_deletion(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMPrivacyService.request_data_deletion(db, user_session_id)

@router.get("/privacy/access-history", response_model=List[AuditLogListResponse])
async def get_access_history(
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMPrivacyService.get_access_history(db, user_session_id)

# --- Audit ---

@router.get("/audit", response_model=AuditLogResponse)
async def get_audit_log(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_current_patient_session)
):
    return await RHMAuditService.get_audit_log(db, user_session_id, page, page_size)
