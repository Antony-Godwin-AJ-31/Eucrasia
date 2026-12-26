from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine
import app.models  # noqa: F401 - register all ORM models on Base.metadata
from app.db.base import Base


ALTER_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "consultations": [
        ("share_with_practitioner", "BOOLEAN NOT NULL DEFAULT 0"),
        ("practitioner_decision_at", "DATETIME"),
    ],
    "rhm_configs": [
        ("caregiver_emergency_enabled", "BOOLEAN NOT NULL DEFAULT 0"),
        ("patient_age", "INTEGER"),
    ],
    "rhm_devices": [
        ("ingest_token_hash", "VARCHAR(64)"),
        ("gatt_services_json", "JSON"),
        ("device_metadata", "JSON"),
    ],
    "medicines": [
        ("therapeutic_category", "VARCHAR(120) NOT NULL DEFAULT 'General Care'"),
        ("subcategory", "VARCHAR(120)"),
        ("composition", "TEXT"),
        ("pack_size", "VARCHAR(120)"),
        ("mrp_inr", "FLOAT"),
        ("indications", "TEXT"),
        ("is_heavy_medication", "BOOLEAN NOT NULL DEFAULT 0"),
    ],
    "prescription_items": [
        ("medicine_id", "VARCHAR(36)"),
    ],
    "rhm_events": [
        ("acknowledged_at", "DATETIME"),
        ("escalation_due_at", "DATETIME"),
        ("escalation_state", "VARCHAR(40) DEFAULT 'CONTACTS_PENDING'"),
        ("acknowledgment_token_hash", "VARCHAR(64)"),
    ],
}

INDEX_STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS idx_emergency_facilities_lat_lng ON emergency_facilities(lat, lng)",
    "CREATE INDEX IF NOT EXISTS idx_medicines_cat_rx ON medicines(therapeutic_category, requires_prescription, is_heavy_medication)",
    "CREATE INDEX IF NOT EXISTS idx_medicines_schedule ON medicines(schedule_category, status)",
    "CREATE INDEX IF NOT EXISTS idx_rhm_pairing_code ON rhm_pairing_codes(code)",
    "CREATE INDEX IF NOT EXISTS idx_rhm_devices_ingest_token ON rhm_devices(ingest_token_hash)",
    "CREATE INDEX IF NOT EXISTS idx_consultations_share ON consultations(share_with_practitioner, case_status)",
]


async def ensure_schema(engine: AsyncEngine) -> None:
    """Create missing tables/columns/indexes and FTS5 search index non-destructively."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        for table_name, columns in ALTER_COLUMNS.items():
            res = await conn.execute(text(f"PRAGMA table_info('{table_name}')"))
            existing_cols = {row[1] for row in res.fetchall()}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    await conn.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}")
                    )

        # Standalone FTS5 virtual table for fast Indian medicine catalog search
        await conn.execute(
            text(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS medicines_fts USING fts5(
                    medicine_id UNINDEXED,
                    brand_name,
                    generic_name,
                    composition,
                    manufacturer,
                    therapeutic_category,
                    indications,
                    tokenize='unicode61 remove_diacritics 1'
                )
                """
            )
        )

        for stmt in INDEX_STATEMENTS:
            await conn.execute(text(stmt))
