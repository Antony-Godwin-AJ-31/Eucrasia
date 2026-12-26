from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, JSON, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class AuditEvent(Base):
    __tablename__ = 'audit_events'

    # ── Immutability: no update/delete operations permitted via ORM ──

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    event_type: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Actor
    actor_id: Mapped[UUID | None] = mapped_column(nullable=True, index=True)
    actor_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # "super_admin" | "admin" | "practitioner" | "patient" | "system"

    # Target (what was acted upon)
    target_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # "patient" | "practitioner" | "delivery_partner" | "consultation" | "prescription" | "order" | "config" | ...
    target_id: Mapped[UUID | None] = mapped_column(nullable=True, index=True)

    # Resource and Action
    resource: Mapped[str | None] = mapped_column(String(255), nullable=True)
    action: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # "create" | "read" | "update" | "delete" | "suspend" | "reactivate" | "configure" | ...

    # Change tracking (for config/state changes)
    previous_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    new_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Context
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Clinical attribution preservation
    original_author_id: Mapped[UUID | None] = mapped_column(nullable=True)
    original_author_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    __table_args__ = (
        Index('ix_audit_events_actor_created', 'actor_id', 'created_at'),
        Index('ix_audit_events_target_created', 'target_type', 'target_id', 'created_at'),
        Index('ix_audit_events_type_created', 'event_type', 'created_at'),
    )
