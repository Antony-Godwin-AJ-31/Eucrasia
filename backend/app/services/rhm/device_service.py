import hashlib
import structlog
from typing import List
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.rhm_device import RHMDevice, ConnectionState
from app.models.rhm_audit_log import RHMActorType
from app.schemas.rhm import DeviceCreate, DeviceResponse, DeviceListResponse, DeviceStatusUpdate
from app.core.exceptions import NotFoundError, AuthorizationError
from app.services.rhm.rhm_audit_service import RHMAuditService

logger = structlog.get_logger()

class RHMDeviceService:
    @staticmethod
    async def add_device(db: AsyncSession, user_session_id: str, data: DeviceCreate) -> DeviceResponse:
        hashed_serial = hashlib.sha256(data.serial_number.encode('utf-8')).hexdigest() if data.serial_number else None
        
        device = RHMDevice(
            user_session_id=user_session_id,
            device_name=data.device_name,
            device_type=data.device_type,
            device_category=data.device_category,
            integration_type=data.integration_type,
            serial_number_hash=hashed_serial,
            manufacturer=data.manufacturer,
            model=data.model,
            firmware_version=data.firmware_version,
            connection_state=ConnectionState.CONNECTED,
            last_connected_at=datetime.now(timezone.utc),
            last_sync_at=datetime.now(timezone.utc),
            is_active=True
        )
        db.add(device)
        await db.flush()
        await db.commit()
        await db.refresh(device)
        
        await RHMAuditService.log_event(
            db=db,
            actor_id=user_session_id,
            actor_type=RHMActorType.USER,
            action="ADD_DEVICE",
            resource_type="RHMDevice",
            resource_id=str(device.id)
        )
        
        return DeviceResponse.model_validate(device)

    @staticmethod
    async def list_devices(db: AsyncSession, user_session_id: str) -> List[DeviceResponse]:
        stmt = select(RHMDevice).where(
            and_(RHMDevice.user_session_id == user_session_id, RHMDevice.is_active == True)
        )
        result = await db.execute(stmt)
        devices = result.scalars().all()
        return [DeviceResponse.model_validate(d) for d in devices]

    @staticmethod
    async def get_device(db: AsyncSession, user_session_id: str, device_id: str) -> DeviceResponse:
        stmt = select(RHMDevice).where(
            and_(RHMDevice.id == device_id, RHMDevice.is_active == True, RHMDevice.user_session_id == user_session_id)
        )
        result = await db.execute(stmt)
        device = result.scalar_one_or_none()
        if not device:
            raise NotFoundError(detail="Device not found")
        return DeviceResponse.model_validate(device)

    @staticmethod
    async def update_device_status(db: AsyncSession, user_session_id: str, device_id: str, status: DeviceStatusUpdate) -> DeviceResponse:
        stmt = select(RHMDevice).where(
            and_(RHMDevice.id == device_id, RHMDevice.is_active == True, RHMDevice.user_session_id == user_session_id)
        )
        result = await db.execute(stmt)
        device = result.scalar_one_or_none()
        
        if not device:
            raise NotFoundError(detail="Device not found")
        old_state = device.connection_state
        if status.connection_state:
            device.connection_state = status.connection_state
        if status.battery_level is not None:
            device.battery_level = status.battery_level
        if status.last_sync_at:
            device.last_sync_at = status.last_sync_at
        if status.battery_charging is not None:
            device.battery_charging = status.battery_charging
            
        await db.commit()
        await db.refresh(device)
        
        if status.connection_state and old_state != status.connection_state:
            await RHMAuditService.log_event(
                db=db,
                actor_id=user_session_id,
                actor_type=RHMActorType.USER,
                action="UPDATE_DEVICE_STATUS",
                resource_type="RHMDevice",
                resource_id=str(device.id),
                metadata={"old_state": str(old_state), "new_state": str(status.connection_state)}
            )
            
        return DeviceResponse.model_validate(device)

    @staticmethod
    async def remove_device(db: AsyncSession, user_session_id: str, device_id: str) -> None:
        stmt = select(RHMDevice).where(RHMDevice.id == device_id, RHMDevice.user_session_id == user_session_id)
        result = await db.execute(stmt)
        device = result.scalar_one_or_none()
        
        if not device:
            raise NotFoundError(detail="Device not found")
        device.is_active = False
        device.connection_state = ConnectionState.REMOVED
        await db.commit()
        
        await RHMAuditService.log_event(
            db=db,
            actor_id=user_session_id,
            actor_type=RHMActorType.USER,
            action="REMOVE_DEVICE",
            resource_type="RHMDevice",
            resource_id=str(device.id)
        )
