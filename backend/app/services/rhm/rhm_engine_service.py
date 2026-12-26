from datetime import datetime, timezone, timedelta
from typing import Optional
from uuid import UUID
import structlog
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.rhm_event import RHMEvent, EventType, EventSeverity, EventStatus, EventContext
from app.models.rhm_vital_reading import RHMVitalReading, VitalType
from app.services.rhm.rhm_escalation_service import RHMEscalationService

logger = structlog.get_logger(__name__)

class RHMEngineService:
    @staticmethod
    def process_reading(db: Session, user_session_id: str, reading: RHMVitalReading, context: EventContext = EventContext.UNKNOWN) -> Optional[RHMEvent]:
        # Check thresholds
        is_abnormal = False
        description = ""
        
        if reading.vital_type == VitalType.HEART_RATE:
            if reading.value > 120:
                is_abnormal = True
                description = f"High Heart Rate: {reading.value} bpm"
            elif reading.value < 40:
                is_abnormal = True
                description = f"Low Heart Rate: {reading.value} bpm"
        elif reading.vital_type == VitalType.SPO2:
            if reading.value < 90:
                is_abnormal = True
                description = f"Low SpO2: {reading.value} %"
                
        if not is_abnormal:
            return None
            
        severity = EventSeverity.HIGH
        # Context aware logic
        if reading.vital_type == VitalType.HEART_RATE and reading.value > 120:
            if context == EventContext.EXERCISE and reading.value <= 140:
                severity = EventSeverity.INFO
            elif context == EventContext.EXERCISE and reading.value > 140:
                severity = EventSeverity.HIGH
                
        # Smart Suppression
        one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
        stmt = select(RHMEvent).where(
            RHMEvent.user_session_id == user_session_id,
            RHMEvent.event_type == EventType.VITAL_ABNORMAL,
            RHMEvent.status.in_([EventStatus.ACTIVE, EventStatus.ESCALATING]),
            RHMEvent.created_at >= one_hour_ago
        ).order_by(RHMEvent.created_at.desc()).limit(1)
        
        recent_event = db.scalars(stmt).first()
        
        if recent_event:
            signals = recent_event.contributing_signals or []
            signals.append(str(reading.id))
            recent_event.contributing_signals = signals
            db.add(recent_event)
            db.commit()
            db.refresh(recent_event)
            return recent_event
            
        # Create new event
        new_event = RHMEvent(
            user_session_id=user_session_id,
            event_type=EventType.VITAL_ABNORMAL,
            severity=severity,
            status=EventStatus.ACTIVE,
            context=context,
            contributing_signals=[str(reading.id)],
            description=description
        )
        db.add(new_event)
        db.commit()
        db.refresh(new_event)
        
        if severity == EventSeverity.CRITICAL:
            RHMEscalationService.trigger_escalation(db, user_session_id, new_event)
            
        return new_event

    @staticmethod
    def process_fall(db: Session, user_session_id: str, device_id: UUID | None) -> RHMEvent:
        event = RHMEvent(
            user_session_id=user_session_id,
            event_type=EventType.FALL,
            severity=EventSeverity.HIGH,
            status=EventStatus.ACTIVE,
            context=EventContext.UNKNOWN,
            description="Fall detected by device"
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    @staticmethod
    def handle_user_confirmation(db: Session, user_session_id: str, event_id: UUID, status: str) -> Optional[RHMEvent]:
        event = db.get(RHMEvent, event_id)
        if not event or event.user_session_id != user_session_id:
            return None
            
        if status == 'HELP':
            event.severity = EventSeverity.CRITICAL
            db.add(event)
            db.commit()
            db.refresh(event)
            RHMEscalationService.trigger_escalation(db, user_session_id, event)
        elif status == 'OK':
            event.status = EventStatus.RESOLVED
            event.resolved_at = datetime.now(timezone.utc)
            db.add(event)
            db.commit()
            db.refresh(event)
            
        return event
