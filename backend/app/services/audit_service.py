from uuid import UUID
from typing import Any, Dict, Optional
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_event import AuditEvent


async def log_audit_event(
    db: AsyncSession,
    event_type: str,
    *,
    actor_id: Optional[UUID] = None,
    actor_type: str = "practitioner",
    target_type: Optional[str] = None,
    target_id: Optional[UUID] = None,
    resource: Optional[str] = None,
    action: Optional[str] = None,
    previous_value: Optional[Dict[str, Any]] = None,
    new_value: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    original_author_id: Optional[UUID] = None,
    original_author_type: Optional[str] = None,
) -> AuditEvent:
    """
    Records an immutable audit event.

    IMMUTABILITY CONTRACT:
    - Audit events are INSERT-only.
    - No UPDATE or DELETE operations are permitted.
    - Enforcement: DB triggers (production) + application-layer guards.
    """
    event = AuditEvent(
        event_type=event_type,
        actor_id=actor_id,
        actor_type=actor_type,
        target_type=target_type,
        target_id=target_id,
        resource=resource,
        action=action,
        previous_value=previous_value,
        new_value=new_value,
        ip_address=ip_address,
        user_agent=user_agent,
        details=details,
        original_author_id=original_author_id,
        original_author_type=original_author_type,
    )
    db.add(event)
    await db.flush()
    return event


def extract_request_context(request: Request) -> Dict[str, Optional[str]]:
    """Extract IP and User-Agent from a FastAPI Request for audit logging."""
    return {
        "ip_address": request.client.host if request.client else None,
        "user_agent": request.headers.get("User-Agent"),
    }