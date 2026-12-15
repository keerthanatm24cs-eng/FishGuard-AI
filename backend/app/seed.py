"""Idempotent catalogue seeding (species and demo laboratories). Run: python -m app.seed
Demo labs are NOT real institutions and carry no accreditation. Replace with real labs via your own data."""
from sqlalchemy import select
from .db import SessionLocal, Base, engine
from . import models as m
DEMO_NOTE = "DEMO DATA: fictional laboratory, not accredited"
DEMO_LABS = [("[DEMO] Example Coastal Testing Lab", DEMO_NOTE), ("[DEMO] Sample Marine Analytics", DEMO_NOTE), ("[DEMO] Placeholder Food Safety Lab", DEMO_NOTE)]
def seed_laboratories(db) -> int:
    existing = set(db.scalars(select(m.Laboratory.name)))
    new = [m.Laboratory(name=n, accreditation=a, is_demo=True) for n, a in DEMO_LABS if n not in existing]
    db.add_all(new); db.commit(); return len(new)
# Real taxonomy (not demo data). Names are matched case-insensitively; existing rows are never modified.
SPECIES = [("Rohu", "Labeo rohita"), ("Catla", "Gibelion catla"), ("Indian mackerel", "Rastrelliger kanagurta"), ("Indian oil sardine", "Sardinella longiceps"),
           ("Yellowfin tuna", "Thunnus albacares"), ("Silver pomfret", "Pampus argenteus"), ("Nile tilapia", "Oreochromis niloticus"), ("Seer fish (narrow-barred Spanish mackerel)", "Scomberomorus commerson")]
def seed_species(db) -> int:
    existing = {n.lower() for n in db.scalars(select(m.FishSpecies.common_name))}
    new = [m.FishSpecies(common_name=n, scientific_name=sn, food_category="fish") for n, sn in SPECIES if n.lower() not in existing]
    db.add_all(new); db.commit(); return len(new)
if __name__ == "__main__":
    from .migrate import upgrade; upgrade(engine)
    with SessionLocal() as db:
        print(f"Added {seed_species(db)} species"); print(f"Added {seed_laboratories(db)} demo laboratories")
