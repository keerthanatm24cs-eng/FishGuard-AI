import os, tempfile
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/s.db")
from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app import models as m
from app.seed import seed_species, SPECIES
c = TestClient(app)
def hdr():
    c.post("/api/auth/register", json={"email": "sp@x.com", "password": "longpassword1", "role": "supplier", "business_name": "Sp Co"})
    return {"Authorization": "Bearer " + c.post("/api/auth/login", json={"email": "sp@x.com", "password": "longpassword1"}).json()["access_token"]}
def test_species_api_seed_and_batch():
    assert c.get("/api/species").status_code == 401
    h = hdr()
    with SessionLocal() as db:
        db.add(m.FishSpecies(common_name="CATLA", scientific_name=None, food_category="fish")); db.commit()   # pre-existing, different case
        base_names = {x.common_name for x in db.query(m.FishSpecies)}
        added = seed_species(db)
        assert seed_species(db) == 0                                    # idempotent
        assert added == len([n for n, _ in SPECIES if n.lower() not in {b.lower() for b in base_names}])
        assert db.query(m.FishSpecies).filter(m.FishSpecies.common_name.ilike("catla")).count() == 1   # no case-variant duplicate
        assert db.query(m.FishSpecies).filter_by(common_name="CATLA").one().scientific_name is None      # existing record untouched
    sp = c.get("/api/species", headers=h).json()
    assert set(sp[0]) == {"id", "common_name", "scientific_name", "food_category"} and sp == sorted(sp, key=lambda x: x["common_name"])
    assert c.get("/api/species?limit=0", headers=h).status_code == 422
    pick = next(x for x in sp if x["common_name"] == "CATLA")
    r = c.post("/api/batches", json={"species_id": pick["id"], "source_location": "Kolkata"}, headers=h)
    assert r.status_code == 201
    assert c.post("/api/batches", json={"species_id": 99999, "source_location": "Kolkata"}, headers=h).status_code == 404
    assert c.get("/api/laboratories", headers=h).status_code == 200   # lab endpoint still works
