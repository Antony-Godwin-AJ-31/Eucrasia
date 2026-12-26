import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Integer, Boolean, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class DeviceType(str, enum.Enum):
    SMARTWATCH = "SMARTWATCH"
    SMART_BAND = "SMART_BAND"
    BP_MONITOR = "BP_MONITOR"
    PULSE_OXIMETER = "PULSE_OXIMETER"
    GLUCOSE_MONITOR = "GLUCOSE_MONITOR"
    ECG_DEVICE = "ECG_DEVICE"
    THERMOMETER = "THERMOMETER"
    OTHER = "OTHER"

class DeviceCategory(str, enum.Enum):
    WEARABLE = "WEARABLE"
    MEDICAL = "MEDICAL"
    OTHER_SENSOR = "OTHER_SENSOR"

class IntegrationType(str, enum.Enum):
    BLUETOOTH_BLE = "BLUETOOTH_BLE"
    HEALTH_PLATFORM = "HEALTH_PLATFORM"
    MANUFACTURER_API = "MANUFACTURER_API"
    MANUAL = "MANUAL"

class ConnectionState(str, enum.Enum):
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"
    SYNCING = "SYNCING"
    SYNC_FAILED = "SYNC_FAILED"
    PERMISSION_REQUIRED = "PERMISSION_REQUIRED"
    BATTERY_LOW = "BATTERY_LOW"
    UNAVAILABLE = "UNAVAILABLE"
    REMOVED = "REMOVED"

class RHMDevice(Base):
    __tablename__ = "rhm_devices"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_session_id: Mapped[str] = mapped_column(String, index=True)
    device_name: Mapped[str] = mapped_column(String(200))
    device_type: Mapped[DeviceType] = mapped_column(SQLEnum(DeviceType))
    device_category: Mapped[DeviceCategory] = mapped_column(SQLEnum(DeviceCategory))
    manufacturer: Mapped[str | None] = mapped_column(String(200))
    model: Mapped[str | None] = mapped_column(String(200))
    integration_type: Mapped[IntegrationType] = mapped_column(SQLEnum(IntegrationType))
    connection_state: Mapped[ConnectionState] = mapped_column(SQLEnum(ConnectionState), default=ConnectionState.DISCONNECTED)
    last_connected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    battery_level: Mapped[int | None] = mapped_column(Integer)
    battery_charging: Mapped[bool | None] = mapped_column(Boolean)
    permission_status: Mapped[dict | None] = mapped_column(JSON)
    firmware_version: Mapped[str | None] = mapped_column(String(100))
    serial_number_hash: Mapped[str | None] = mapped_column(String(128))
    ingest_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    gatt_services_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    device_metadata: Mapped[dict | None] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
