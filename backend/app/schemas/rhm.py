from uuid import UUID
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

# Assuming these exist in the application as specified
from app.models.rhm_device import DeviceType, DeviceCategory, IntegrationType, ConnectionState
from app.models.rhm_vital_reading import VitalType, MeasurementQuality
from app.models.rhm_consent import ConsentCategory
from app.models.rhm_sharing import ShareType
from app.models.rhm_monitoring_state import MonitoringStatus, SafetyStatus
from app.models.rhm_audit_log import RHMActorType

# -----------------
# Device Schemas
# -----------------

class DeviceCreate(BaseModel):
    device_name: str = Field(min_length=1, max_length=200)
    device_type: DeviceType
    device_category: DeviceCategory
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    integration_type: IntegrationType
    firmware_version: Optional[str] = None
    serial_number: Optional[str] = None

class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    patient_id: str = Field(validation_alias="user_session_id")
    device_name: str
    device_type: DeviceType
    device_category: DeviceCategory
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    integration_type: IntegrationType
    connection_state: ConnectionState
    battery_level: Optional[int] = None
    battery_charging: Optional[bool] = None
    last_sync_at: Optional[datetime] = None
    firmware_version: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

class DeviceListResponse(BaseModel):
    devices: List[DeviceResponse]
    count: int

class DeviceStatusUpdate(BaseModel):
    connection_state: ConnectionState
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    battery_charging: Optional[bool] = None
    last_sync_at: Optional[datetime] = None


# -----------------
# Vital Reading Schemas
# -----------------

class VitalReadingCreate(BaseModel):
    device_id: Optional[UUID] = None
    source: str
    vital_type: VitalType
    value: float
    unit: str = Field(min_length=1, max_length=20)
    measurement_quality: MeasurementQuality = MeasurementQuality.UNKNOWN
    source_metadata: Optional[Dict[str, Any]] = None
    measured_at: datetime

class VitalReadingBatchCreate(BaseModel):
    readings: List[VitalReadingCreate] = Field(max_length=100)

class VitalReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    patient_id: str = Field(validation_alias="user_session_id")
    device_id: Optional[UUID] = None
    source: str
    vital_type: VitalType
    value: float
    unit: str
    measurement_quality: MeasurementQuality
    source_metadata: Optional[Dict[str, Any]] = None
    measured_at: datetime
    created_at: datetime

class VitalReadingListResponse(BaseModel):
    readings: List[VitalReadingResponse]
    count: int

class LatestVitalResponse(BaseModel):
    readings: List[VitalReadingResponse]
    count: int


# -----------------
# Consent Schemas
# -----------------

class ConsentCreate(BaseModel):
    data_category: ConsentCategory
    purpose: str = Field(min_length=1, max_length=500)

class ConsentResponse(BaseModel):
    id: UUID
    patient_id: UUID
    data_category: ConsentCategory
    purpose: str
    is_granted: bool
    granted_at: datetime
    revoked_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class ConsentListResponse(BaseModel):
    consents: List[ConsentResponse]


# -----------------
# Sharing Schemas
# -----------------

class SharingCreate(BaseModel):
    share_type: ShareType
    recipient_name: str = Field(min_length=1, max_length=200)
    recipient_contact: Optional[str] = None
    recipient_practitioner_id: Optional[UUID] = None
    data_categories: List[str]

class SharingUpdate(BaseModel):
    recipient_name: Optional[str] = None
    recipient_contact: Optional[str] = None
    data_categories: Optional[List[str]] = None
    is_active: Optional[bool] = None

class SharingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    patient_id: str = Field(validation_alias="user_session_id")
    share_type: ShareType
    recipient_name: str
    recipient_contact: Optional[str] = None
    recipient_practitioner_id: Optional[UUID] = None
    data_categories: List[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

class SharingListResponse(BaseModel):
    sharings: List[SharingResponse]


# -----------------
# Monitoring Schemas
# -----------------

class MonitoringStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    patient_id: str = Field(validation_alias="user_session_id")
    monitoring_status: MonitoringStatus
    safety_status: SafetyStatus
    pause_reason: Optional[str] = None
    last_seen_at: Optional[datetime] = None
    last_seen_device: Optional[str] = None
    last_seen_event_type: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class MonitoringPauseRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


# -----------------
# Dashboard Schemas
# -----------------

class DashboardVitalSummary(BaseModel):
    vital_type: str
    label: str
    value: Optional[float] = None
    unit: str
    measured_at: Optional[datetime] = None
    source: Optional[str] = None
    device_id: Optional[UUID] = None
    quality: str
    trend: Optional[str] = None
    has_data: bool

class DashboardDeviceSummary(BaseModel):
    id: UUID
    device_name: str
    device_type: str
    connection_state: str
    battery_level: Optional[int] = None
    last_sync_at: Optional[datetime] = None

class RHMDashboardResponse(BaseModel):
    safety_status: str
    safety_label: str
    monitoring_status: str
    monitoring_pause_reason: Optional[str] = None
    last_seen_at: Optional[datetime] = None
    last_seen_device: Optional[str] = None
    last_seen_event_type: Optional[str] = None
    vitals: List[DashboardVitalSummary]
    devices: List[DashboardDeviceSummary]


# -----------------
# Audit Schemas
# -----------------

class AuditLogResponse(BaseModel):
    id: UUID
    actor_id: str
    actor_type: str
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    result: str
    created_at: datetime
    model_config = {"from_attributes": True}

class AuditLogListResponse(BaseModel):
    logs: List[AuditLogResponse]
    count: int
    page: int
    page_size: int


# -----------------
# Privacy Schemas
# -----------------

class RetentionPolicyResponse(BaseModel):
    data_type: str
    retention_days: int
    description: Optional[str] = None
    model_config = {"from_attributes": True}

class PrivacyCenterResponse(BaseModel):
    consents: List[ConsentResponse]
    sharings: List[SharingResponse]
    retention_policies: List[RetentionPolicyResponse]
    access_history: List[AuditLogResponse]

class DataExportResponse(BaseModel):
    export_url: str
    generated_at: datetime
    expires_at: datetime

class DataDeletionRequest(BaseModel):
    reason: Optional[str] = None

class DataDeletionResponse(BaseModel):
    request_id: UUID
    status: str
    requested_at: datetime
