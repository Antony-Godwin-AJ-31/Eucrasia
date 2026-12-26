export type DeviceType = 
  | 'SMARTWATCH'
  | 'SMART_BAND'
  | 'BP_MONITOR'
  | 'PULSE_OXIMETER'
  | 'GLUCOSE_MONITOR'
  | 'ECG_DEVICE'
  | 'THERMOMETER'
  | 'OTHER';

export type DeviceCategory = 
  | 'WEARABLE'
  | 'MEDICAL'
  | 'OTHER_SENSOR';

export type IntegrationType = 
  | 'BLUETOOTH_BLE'
  | 'HEALTH_PLATFORM'
  | 'MANUFACTURER_API'
  | 'MANUAL';

export type ConnectionState = 
  | 'CONNECTED'
  | 'DISCONNECTED'
  | 'SYNCING'
  | 'SYNC_FAILED'
  | 'PERMISSION_REQUIRED'
  | 'BATTERY_LOW'
  | 'UNAVAILABLE'
  | 'REMOVED';

export type VitalType = 
  | 'HEART_RATE'
  | 'BP_SYSTOLIC'
  | 'BP_DIASTOLIC'
  | 'SPO2'
  | 'TEMPERATURE'
  | 'RESPIRATORY_RATE'
  | 'BLOOD_GLUCOSE'
  | 'ECG_EVENT'
  | 'ACTIVITY'
  | 'SLEEP'
  | 'FALL_EVENT'
  | 'DEVICE_STATUS'
  | 'STEPS'
  | 'DISTANCE'
  | 'ACTIVE_ZONE_MINUTES'
  | 'STRESS_SCORE'
  | 'READINESS_SCORE'
  | 'SLEEP_DURATION'
  | 'RESTLESSNESS'
  | 'HRV'
  | 'EDA';

export type MeasurementQuality = 
  | 'VALID'
  | 'INVALID'
  | 'POOR_SIGNAL'
  | 'INCOMPLETE'
  | 'UNKNOWN'
  | 'DEVICE_UNAVAILABLE';

export type ConsentCategory = 
  | 'VITALS_SYNC'
  | 'LOCATION_TRACKING'
  | 'RESEARCH'
  | 'ANALYTICS'
  | 'THIRD_PARTY_SHARING';

export type ShareType = 
  | 'FAMILY'
  | 'CAREGIVER'
  | 'PRACTITIONER'
  | 'EMERGENCY_CONTACT';

export type MonitoringStatus = 
  | 'ACTIVE'
  | 'PAUSED'
  | 'INACTIVE'
  | 'MAINTENANCE';

export type SafetyStatus = 
  | 'NORMAL'
  | 'ATTENTION'
  | 'WARNING'
  | 'CRITICAL'
  | 'UNKNOWN';

export type RHMActorType = 
  | 'PATIENT'
  | 'PRACTITIONER'
  | 'SYSTEM'
  | 'ADMIN';

export interface RHMDevice {
  id: string;
  patient_id: string;
  device_name: string;
  device_type: DeviceType;
  device_category: DeviceCategory;
  manufacturer?: string | null;
  model?: string | null;
  integration_type: IntegrationType;
  connection_state: ConnectionState;
  battery_level?: number | null;
  battery_charging?: boolean | null;
  last_sync_at?: string | null;
  firmware_version?: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface VitalReading {
  id: string;
  patient_id: string;
  device_id?: string | null;
  source: string;
  vital_type: VitalType;
  value: number;
  unit: string;
  measurement_quality: MeasurementQuality;
  source_metadata?: Record<string, any> | null;
  measured_at: string;
  created_at: string;
}

export interface LatestVital {
  vital_type: VitalType;
  value: number;
  unit: string;
  measured_at: string;
  source: string;
  device_id?: string | null;
  measurement_quality: MeasurementQuality;
  trend?: 'rising' | 'falling' | 'stable' | 'unknown' | null;
}

export interface RHMConsent {
  id: string;
  patient_id: string;
  data_category: ConsentCategory;
  purpose: string;
  is_granted: boolean;
  granted_at: string;
  revoked_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface RHMSharing {
  id: string;
  patient_id: string;
  share_type: ShareType;
  recipient_name: string;
  recipient_contact?: string | null;
  recipient_practitioner_id?: string | null;
  data_categories: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MonitoringState {
  patient_id: string;
  monitoring_status: MonitoringStatus;
  safety_status: SafetyStatus;
  safety_score_reasons?: string[];
  pause_reason?: string | null;
  last_seen_at?: string | null;
  last_seen_device?: string | null;
  last_seen_event_type?: string | null;
  created_at: string;
  updated_at: string;
}

export interface DashboardVitalSummary {
  vital_type: string;
  label: string;
  value?: number | null;
  unit: string;
  measured_at?: string | null;
  source?: string | null;
  device_id?: string | null;
  quality: string;
  trend?: string | null;
  has_data: boolean;
}

export interface DashboardDeviceSummary {
  id: string;
  device_name: string;
  device_type: string;
  connection_state: string;
  battery_level?: number | null;
  last_sync_at?: string | null;
}

export interface RHMDashboard {
  safety_status: string;
  safety_label: string;
  monitoring_status: string;
  monitoring_pause_reason?: string | null;
  last_seen_at?: string | null;
  last_seen_device?: string | null;
  last_seen_event_type?: string | null;
  vitals: DashboardVitalSummary[];
  devices: DashboardDeviceSummary[];
}

export interface RetentionPolicy {
  data_type: string;
  retention_days: number;
  description?: string | null;
}

export interface RHMAuditEntry {
  id: string;
  actor_id: string;
  actor_type: string;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  result: string;
  created_at: string;
}

export interface PrivacyCenter {
  consents: RHMConsent[];
  sharings: RHMSharing[];
  retention_policies: RetentionPolicy[];
  access_history: RHMAuditEntry[];
}

export interface DataExportResult {
  export_url: string;
  generated_at: string;
  expires_at: string;
}

export interface DataDeletionResult {
  request_id: string;
  status: string;
  requested_at: string;
}

export type EventType = 'VITAL_ABNORMAL' | 'FALL' | 'INACTIVITY' | 'MISSED_CHECKIN' | 'DEVICE_FAILURE';
export type EventSeverity = 'INFO' | 'WARNING' | 'HIGH' | 'CRITICAL';
export type EventStatus = 'ACTIVE' | 'SUPPRESSED' | 'ESCALATING' | 'RESOLVED';
export type EventContext = 'RESTING' | 'EXERCISE' | 'SLEEPING' | 'UNKNOWN';
export type GeolocationMode = 'OFF' | 'EMERGENCY_ONLY' | 'ALWAYS_ON';

export interface RHMEvent {
  id: string;
  event_type: EventType;
  severity: EventSeverity;
  status: EventStatus;
  context: EventContext;
  contributing_signals: string[];
  description: string;
  created_at: string;
  resolved_at?: string | null;
}

export interface RHMEmergencyContact {
  id: string;
  name: string;
  relationship: string;
  phone: string;
  email?: string | null;
  priority: number;
  is_verified: boolean;
  is_enabled: boolean;
}

export interface RHMConfig {
  check_in_interval_hours: number;
  next_check_in_at?: string | null;
  inactivity_threshold_minutes: number;
  patient_age?: number | null;
  geolocation_mode: GeolocationMode;
  fall_detection_enabled: boolean;
}

export interface RHMBaseline {
  vital_type: string;
  baseline_value: number;
  variance: number;
  data_points_used: number;
}

export interface RHMLocation {
  latitude: number;
  longitude: number;
  accuracy: number;
  recorded_at: string;
}

export interface RHMTrend {
  vital_type: string;
  avg: number;
  min: number;
  max: number;
  data_availability: string;
}

export interface RHMAuditLog {
  id: string;
  actor_id: string;
  actor_type: string;
  action: string;
  resource_type: string;
  result: string;
  created_at: string;
}
