"""Idempotent laboratory catalogue seeding. Run: python -m app.seed
Demo labs are NOT real institutions and carry no accreditation. Replace with real labs via your own data."""
from sqlalchemy import select
from .db import SessionLocal, Base, engine
from . import models as m
DEMO_NOTE = "DEMO DATA: fictional laboratory, not accredited"
DEMO_LABS = [("[DEMO] Example Coastal Testing Lab", DEMO_NOTE), ("[DEMO] Sample Marine Analytics", DEMO_NOTE), ("[DEMO] Placeholder Food Safety Lab", DEMO_NOTE)]
def seed_laboratories(db) -> int:
    existing = set(db.scalars(select(m.Laboratory.name)))
    new = [m.Laboratory(name=n, accreditation=a) for n, a in DEMO_LABS if n not in existing]
    db.add_all(new); db.commit(); return len(new)
if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as db: print(f"Added {seed_laboratories(db)} demo laboratories")
