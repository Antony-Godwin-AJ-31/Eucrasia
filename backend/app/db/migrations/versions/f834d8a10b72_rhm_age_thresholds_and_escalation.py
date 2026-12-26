"""Add age-aware RHM thresholds and contact escalation state."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f834d8a10b72"
down_revision: Union[str, None] = "c19481ad3490"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for value in ("DISTANCE", "ACTIVE_ZONE_MINUTES", "STRESS_SCORE", "READINESS_SCORE", "SLEEP_DURATION", "RESTLESSNESS", "HRV", "EDA"):
            op.execute(sa.text(f"ALTER TYPE vitaltype ADD VALUE IF NOT EXISTS '{value}'"))
    with op.batch_alter_table("rhm_configs") as batch_op:
        batch_op.add_column(sa.Column("patient_age", sa.Integer(), nullable=True))
    with op.batch_alter_table("rhm_events") as batch_op:
        batch_op.add_column(sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("escalation_due_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("escalation_state", sa.String(length=40), nullable=False, server_default="CONTACTS_PENDING"))
        batch_op.add_column(sa.Column("acknowledgment_token_hash", sa.String(length=64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("rhm_events") as batch_op:
        batch_op.drop_column("acknowledgment_token_hash")
        batch_op.drop_column("escalation_state")
        batch_op.drop_column("escalation_due_at")
        batch_op.drop_column("acknowledged_at")
    with op.batch_alter_table("rhm_configs") as batch_op:
        batch_op.drop_column("patient_age")
