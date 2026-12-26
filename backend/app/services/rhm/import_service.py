"""Real health application export importer (Apple Health XML/ZIP, Google Health Connect/Fit JSON/CSV, Samsung Health CSV)."""
import csv
import io
import json
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rhm_vital_reading import MeasurementQuality, VitalType
from app.schemas.rhm import VitalReadingBatchCreate, VitalReadingCreate
from app.services.rhm.data_ingestion_service import RHMDataIngestionService

APPLE_HK_MAP: Dict[str, Tuple[VitalType, str]] = {
    "HKQuantityTypeIdentifierHeartRate": (VitalType.HEART_RATE, "bpm"),
    "HKQuantityTypeIdentifierOxygenSaturation": (VitalType.SPO2, "%"),
    "HKQuantityTypeIdentifierBloodPressureSystolic": (VitalType.BP_SYSTOLIC, "mmhg"),
    "HKQuantityTypeIdentifierBloodPressureDiastolic": (VitalType.BP_DIASTOLIC, "mmhg"),
    "HKQuantityTypeIdentifierBodyTemperature": (VitalType.TEMPERATURE, "celsius"),
    "HKQuantityTypeIdentifierBloodGlucose": (VitalType.BLOOD_GLUCOSE, "mg/dl"),
    "HKQuantityTypeIdentifierRespiratoryRate": (VitalType.RESPIRATORY_RATE, "rpm"),
    "HKQuantityTypeIdentifierStepCount": (VitalType.STEPS, "steps"),
    "HKQuantityTypeIdentifierHeartRateVariabilitySDNN": (VitalType.HRV, "ms"),
}

GENERIC_COLUMN_MAP: Dict[str, Tuple[VitalType, str]] = {
    "heart_rate": (VitalType.HEART_RATE, "bpm"),
    "heartrate": (VitalType.HEART_RATE, "bpm"),
    "hr": (VitalType.HEART_RATE, "bpm"),
    "pulse": (VitalType.HEART_RATE, "bpm"),
    "spo2": (VitalType.SPO2, "%"),
    "oxygen": (VitalType.SPO2, "%"),
    "blood_oxygen": (VitalType.SPO2, "%"),
    "bp_systolic": (VitalType.BP_SYSTOLIC, "mmhg"),
    "systolic": (VitalType.BP_SYSTOLIC, "mmhg"),
    "bp_diastolic": (VitalType.BP_DIASTOLIC, "mmhg"),
    "diastolic": (VitalType.BP_DIASTOLIC, "mmhg"),
    "temperature": (VitalType.TEMPERATURE, "celsius"),
    "temp": (VitalType.TEMPERATURE, "celsius"),
    "blood_glucose": (VitalType.BLOOD_GLUCOSE, "mg/dl"),
    "glucose": (VitalType.BLOOD_GLUCOSE, "mg/dl"),
    "steps": (VitalType.STEPS, "steps"),
    "step_count": (VitalType.STEPS, "steps"),
    "respiratory_rate": (VitalType.RESPIRATORY_RATE, "rpm"),
    "hrv": (VitalType.HRV, "ms"),
}


def _parse_iso_dt(raw: Optional[str]) -> datetime:
    if not raw:
        return datetime.now(timezone.utc)
    clean = raw.strip().replace(" +", "+").replace(" ", "T", 1)
    try:
        dt = datetime.fromisoformat(clean)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def _extract_apple_xml(xml_bytes: bytes, device_id: Optional[UUID], max_records: int = 500) -> List[VitalReadingCreate]:
    readings: List[VitalReadingCreate] = []
    stream = io.BytesIO(xml_bytes)
    for _, elem in ET.iterparse(stream, events=("end",)):
        if elem.tag != "Record":
            elem.clear()
            continue
        hk_type = elem.attrib.get("type", "")
        mapping = APPLE_HK_MAP.get(hk_type)
        if mapping:
            try:
                val = float(elem.attrib.get("value", ""))
                vital_type, default_unit = mapping
                if hk_type == "HKQuantityTypeIdentifierOxygenSaturation" and val <= 1.0:
                    val = round(val * 100.0, 2)
                source_name = elem.attrib.get("sourceName") or "Apple Health Export"
                measured_at = _parse_iso_dt(elem.attrib.get("startDate") or elem.attrib.get("creationDate"))
                unit = (elem.attrib.get("unit") or default_unit).replace("count/min", "bpm")
                readings.append(
                    VitalReadingCreate(
                        device_id=device_id,
                        source=source_name[:120],
                        vital_type=vital_type,
                        value=val,
                        unit=unit[:20] or default_unit,
                        measurement_quality=MeasurementQuality.VALID,
                        source_metadata={"import_format": "apple_health_xml", "context": "RESTING"},
                        measured_at=measured_at,
                    )
                )
            except (ValueError, TypeError):
                pass
        elem.clear()
        if len(readings) >= max_records:
            break
    return readings


def _extract_json(raw_bytes: bytes, device_id: Optional[UUID], max_records: int = 500) -> List[VitalReadingCreate]:
    data = json.loads(raw_bytes.decode("utf-8", errors="replace"))
    records: List[Any] = data if isinstance(data, list) else data.get("readings") or data.get("records") or data.get("Data Points") or []
    readings: List[VitalReadingCreate] = []
    for item in records[:max_records]:
        if not isinstance(item, dict):
            continue
        raw_type = str(item.get("vital_type") or item.get("type") or item.get("dataTypeName") or "").lower()
        mapping = GENERIC_COLUMN_MAP.get(raw_type)
        if not mapping:
            for k, v in GENERIC_COLUMN_MAP.items():
                if k in raw_type:
                    mapping = v
                    break
        if not mapping:
            continue
        try:
            val = float(item.get("value") if item.get("value") is not None else item.get("fpVal", ""))
        except (ValueError, TypeError):
            continue
        vital_type, default_unit = mapping
        readings.append(
            VitalReadingCreate(
                device_id=device_id,
                source=str(item.get("source") or "Health Connect JSON")[:120],
                vital_type=vital_type,
                value=val,
                unit=str(item.get("unit") or default_unit)[:20],
                measurement_quality=MeasurementQuality.VALID,
                source_metadata={"import_format": "health_json", "context": "RESTING"},
                measured_at=_parse_iso_dt(item.get("measured_at") or item.get("timestamp") or item.get("startTime")),
            )
        )
    return readings


def _extract_csv(raw_bytes: bytes, device_id: Optional[UUID], max_records: int = 500) -> List[VitalReadingCreate]:
    text = raw_bytes.decode("utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("com.samsung.")]
    if not lines:
        return []
    reader = csv.DictReader(lines)
    readings: List[VitalReadingCreate] = []
    for row in reader:
        norm_row = {str(k).strip().lower(): (v.strip() if isinstance(v, str) else "") for k, v in row.items() if k}
        dt = _parse_iso_dt(
            norm_row.get("measured_at") or norm_row.get("timestamp") or norm_row.get("start_time") or norm_row.get("date")
        )
        source = norm_row.get("source") or "Health CSV Export"

        # Case 1: Long format CSV (vital_type, value, unit, measured_at)
        vt_raw = (norm_row.get("vital_type") or norm_row.get("type") or "").lower()
        if vt_raw and (norm_row.get("value") or ""):
            mapping = GENERIC_COLUMN_MAP.get(vt_raw)
            if mapping:
                try:
                    val = float(norm_row["value"])
                    readings.append(
                        VitalReadingCreate(
                            device_id=device_id,
                            source=source[:120],
                            vital_type=mapping[0],
                            value=val,
                            unit=(norm_row.get("unit") or mapping[1])[:20],
                            measurement_quality=MeasurementQuality.VALID,
                            source_metadata={"import_format": "csv", "context": "RESTING"},
                            measured_at=dt,
                        )
                    )
                except ValueError:
                    pass
        else:
            # Case 2: Wide format CSV (timestamp, heart_rate, spo2, steps, ...)
            for col_key, mapping in GENERIC_COLUMN_MAP.items():
                raw_val = norm_row.get(col_key)
                if raw_val:
                    try:
                        val = float(raw_val)
                        readings.append(
                            VitalReadingCreate(
                                device_id=device_id,
                                source=source[:120],
                                vital_type=mapping[0],
                                value=val,
                                unit=mapping[1],
                                measurement_quality=MeasurementQuality.VALID,
                                source_metadata={"import_format": "csv", "context": "RESTING"},
                                measured_at=dt,
                            )
                        )
                    except ValueError:
                        pass

        if len(readings) >= max_records:
            break
    return readings


class RHMImportService:
    @staticmethod
    async def parse_and_ingest(
        db: AsyncSession,
        user_session_id: str,
        filename: str,
        content: bytes,
        device_id: Optional[UUID] = None,
    ) -> dict:
        fn = (filename or "").lower()
        parsed: List[VitalReadingCreate] = []

        if fn.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                xml_names = [n for n in zf.namelist() if n.lower().endswith("export.xml") or n.lower().endswith(".xml")]
                csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
                json_names = [n for n in zf.namelist() if n.lower().endswith(".json")]
                if xml_names:
                    parsed = _extract_apple_xml(zf.read(xml_names[0]), device_id)
                elif csv_names:
                    parsed = _extract_csv(zf.read(csv_names[0]), device_id)
                elif json_names:
                    parsed = _extract_json(zf.read(json_names[0]), device_id)
        elif fn.endswith(".xml"):
            parsed = _extract_apple_xml(content, device_id)
        elif fn.endswith(".json"):
            parsed = _extract_json(content, device_id)
        else:
            parsed = _extract_csv(content, device_id)

        if not parsed:
            return {
                "imported_count": 0,
                "parsed_count": 0,
                "vital_types": {},
                "message": "No recognizable health vitals found in uploaded file.",
            }

        imported_total = 0
        type_counts: Dict[str, int] = {}
        for i in range(0, len(parsed), 100):
            chunk = parsed[i : i + 100]
            saved = await RHMDataIngestionService.ingest_batch(
                db, user_session_id, VitalReadingBatchCreate(readings=chunk)
            )
            imported_total += len(saved)
            for item in saved:
                k = item.vital_type.value
                type_counts[k] = type_counts.get(k, 0) + 1

        return {
            "imported_count": imported_total,
            "parsed_count": len(parsed),
            "vital_types": type_counts,
            "message": f"Successfully imported {imported_total} readings into your health monitor.",
        }
