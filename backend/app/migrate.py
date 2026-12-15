"""Backward-compatible schema upgrade. Idempotent; never drops or rewrites existing data.
SQLAlchemy create_all only creates MISSING TABLES, so new columns on existing tables are added here."""
from sqlalchemy import inspect, text
from .db import Base
from . import models  # noqa: F401  (register tables)
NEW_COLUMNS = {
    "laboratories": [("accreditation_authority", "VARCHAR(200)"), ("accreditation_number", "VARCHAR(120)"), ("accreditation_valid_from", "DATE"),
                     ("accreditation_valid_until", "DATE"), ("accreditation_status", "VARCHAR(16) DEFAULT 'pending'"),
                     ("is_demo", "BOOLEAN DEFAULT false"), ("created_at", "TIMESTAMP"), ("updated_at", "TIMESTAMP")],
    "laboratory_reports": [("submitted_at", "TIMESTAMP"), ("verified_at", "TIMESTAMP"), ("rejected_at", "TIMESTAMP")],
}
def upgrade(engine):
    Base.metadata.create_all(engine)
    insp = inspect(engine)
    with engine.begin() as cn:
        for table, cols in NEW_COLUMNS.items():
            have = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols:
                if name not in have: cn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
        cn.execute(text("UPDATE laboratories SET accreditation_status='pending' WHERE accreditation_status IS NULL"))
        cn.execute(text("UPDATE laboratories SET is_demo=false WHERE is_demo IS NULL"))
        cn.execute(text("UPDATE laboratories SET is_demo=true WHERE name LIKE '[DEMO]%' AND is_demo=false"))
        # Historical rows keep NULL submitted_at/verified_at/rejected_at: we do not invent timestamps.
