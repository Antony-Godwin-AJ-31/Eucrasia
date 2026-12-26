from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime, timezone
from app.models.rhm_vital_reading import VitalType
from app.schemas.rhm import VitalReadingCreate

class HealthDataAdapter(ABC):
    @abstractmethod
    def normalize(self, raw_data: Dict[str, Any]) -> List[VitalReadingCreate]:
        pass

class BluetoothAdapter(HealthDataAdapter):
    def normalize(self, raw_data: Dict[str, Any]) -> List[VitalReadingCreate]:
        readings = []
        device_id = raw_data.get("device_id")
        measured_at = raw_data.get("timestamp") or datetime.now(timezone.utc)
        
        if "heart_rate_measurement" in raw_data:
            readings.append(VitalReadingCreate(
                device_id=device_id,
                vital_type=VitalType.HEART_RATE,
                value=float(raw_data["heart_rate_measurement"]),
                unit="bpm",
                measured_at=measured_at,
                source="bluetooth_gatt",
                source_metadata={"gatt_characteristic": "heart_rate_measurement"}
            ))
            
        if "blood_pressure_systolic" in raw_data and "blood_pressure_diastolic" in raw_data:
            readings.append(VitalReadingCreate(
                device_id=device_id,
                vital_type=VitalType.BP_SYSTOLIC,
                value=float(raw_data["blood_pressure_systolic"]),
                unit="mmHg",
                measured_at=measured_at,
                source="bluetooth_gatt",
                source_metadata={"gatt_characteristic": "blood_pressure_measurement"}
            ))
            readings.append(VitalReadingCreate(
                device_id=device_id,
                vital_type=VitalType.BP_DIASTOLIC,
                value=float(raw_data["blood_pressure_diastolic"]),
                unit="mmHg",
                measured_at=measured_at,
                source="bluetooth_gatt",
                source_metadata={"gatt_characteristic": "blood_pressure_measurement"}
            ))
            
        if "temperature_measurement" in raw_data:
            readings.append(VitalReadingCreate(
                device_id=device_id,
                vital_type=VitalType.TEMPERATURE,
                value=float(raw_data["temperature_measurement"]),
                unit="celsius",
                measured_at=measured_at,
                source="bluetooth_gatt",
                source_metadata={"gatt_characteristic": "temperature_measurement"}
            ))
            
        if "spo2_measurement" in raw_data:
            readings.append(VitalReadingCreate(
                device_id=device_id,
                vital_type=VitalType.SPO2,
                value=float(raw_data["spo2_measurement"]),
                unit="%",
                measured_at=measured_at,
                source="bluetooth_gatt",
                source_metadata={"gatt_characteristic": "plx_continuous_measurement"}
            ))
            
        return readings

class HealthPlatformAdapter(HealthDataAdapter):
    def normalize(self, raw_data: Dict[str, Any]) -> List[VitalReadingCreate]:
        readings = []
        platform = raw_data.get("platform", "health_platform")
        device_id = raw_data.get("device_id")
        
        for item in raw_data.get("data", []):
            vital_str = item.get("type")
            vital_type = None
            if vital_str == "HeartRate":
                vital_type = VitalType.HEART_RATE
            elif vital_str == "BloodPressureSystolic":
                vital_type = VitalType.BP_SYSTOLIC
            elif vital_str == "BloodPressureDiastolic":
                vital_type = VitalType.BP_DIASTOLIC
            elif vital_str == "OxygenSaturation":
                vital_type = VitalType.SPO2
            elif vital_str == "BodyTemperature":
                vital_type = VitalType.TEMPERATURE
            elif vital_str == "RespiratoryRate":
                vital_type = VitalType.RESPIRATORY_RATE
            elif vital_str == "Steps":
                vital_type = VitalType.STEPS
                
            if vital_type:
                measured_at = item.get("startDate") or datetime.now(timezone.utc)
                readings.append(VitalReadingCreate(
                    device_id=device_id,
                    vital_type=vital_type,
                    value=float(item.get("value", 0)),
                    unit=item.get("unit", ""),
                    measured_at=measured_at,
                    source=platform,
                    source_metadata={"original_type": vital_str}
                ))
                
        return readings

class ManualEntryAdapter(HealthDataAdapter):
    def normalize(self, raw_data: Dict[str, Any]) -> List[VitalReadingCreate]:
        device_id = raw_data.get("device_id")
        vital_type = VitalType(raw_data["vital_type"])
        measured_at = raw_data.get("measured_at") or datetime.now(timezone.utc)
        
        reading = VitalReadingCreate(
            device_id=device_id,
            vital_type=vital_type,
            value=float(raw_data["value"]),
            unit=raw_data.get("unit", ""),
            measured_at=measured_at,
            source="manual_entry",
            source_metadata={"user_entered": True}
        )
        return [reading]
