"""Super Admin-specific models: MFA configuration."""
import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class MFAMethod(str, enum.Enum):
    TOTP = "totp"
    EMAIL = "email"


class MFAConfig(Base):
    """
    Multi-factor authentication configuration.
    Required for Super Admin accounts; optional for others.
    """
    __tablename__ = "mfa_configs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("practitioners.id", ondelete="CASCADE"),
        nullable=False, unique=True, index=True
    )
    method: Mapped[MFAMethod] = mapped_column(String(20), nullable=False)
    secret_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    backup_codes_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
