import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/l.db"
from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app import models as m
from app.seed import seed_laboratories, DEMO_LABS
c = TestClient(app)
def token():
    c.post("/api/auth/register", json={"email": "ls@x.com", "password": "longpassword1", "role": "supplier", "business_name": "L Co"})
    return {"Authorization": "Bearer " + c.post("/api/auth/login", json={"email": "ls@x.com", "password": "longpassword1"}).json()["access_token"]}
def test_labs_api_and_seed():
    assert c.get("/api/laboratories").status_code == 401
    h = token()
    base = len(c.get("/api/laboratories", headers=h).json())   # DB is shared with other test modules
    with SessionLocal() as db:
        assert seed_laboratories(db) == len(DEMO_LABS)
        assert seed_laboratories(db) == 0                      # idempotent: no duplicates
        db.add(m.Laboratory(name="Real Lab", accreditation=None)); db.commit()
        assert seed_laboratories(db) == 0
    labs = c.get("/api/laboratories", headers=h).json()
    assert len(labs) == base + len(DEMO_LABS) + 1 and {"id", "name", "accreditation"} <= set(labs[0])   # Phase 3 adds status fields (additive)
    demo = [l for l in labs if l["name"].startswith("[DEMO]")]
    assert demo and all("not accredited" in l["accreditation"] for l in demo)
    assert [l for l in labs if l["name"] == "Real Lab"][0]["accreditation"] is None   # preserved existing record
    assert c.get("/api/laboratories?limit=0", headers=h).status_code == 422
    assert len(c.get("/api/laboratories?limit=1", headers=h).json()) == 1
