import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/t.db"
from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS
import pytest
from fastapi.testclient import TestClient
from app.main import app, hash_pw
from app.db import SessionLocal
from app import models as m
from app.engine import to_mg_per_kg, compare, applicable_limit
c = TestClient(app)

def test_units():
    assert to_mg_per_kg(500, "ug/kg") == Decimal("0.5") and to_mg_per_kg(1, "g/kg") == 1000
    with pytest.raises(ValueError): to_mg_per_kg(1, "bogus")
def test_compare_rules():
    lim = NS(limit_mg_per_kg=0.5, arsenic_form=None)
    assert compare(None, "verified", lim)[0] == "not_tested"
    assert compare(NS(value=0.1, unit="mg/kg", arsenic_form=None), "pending", lim)[0] == "inconclusive"
    assert compare(NS(value=0.1, unit="mg/kg", arsenic_form=None), "verified", None)[0] == "insufficient_information"
    assert compare(NS(value=400, unit="ug/kg", arsenic_form=None), "verified", lim)[0] == "within_limit"
    assert compare(NS(value=0.6, unit="mg/kg", arsenic_form=None), "verified", lim)[0] == "above_limit"
    ia = NS(limit_mg_per_kg=0.1, arsenic_form="inorganic")
    assert compare(NS(value=0.5, unit="mg/kg", arsenic_form="total"), "verified", ia)[0] == "inconclusive"
def test_limit_effective_date():
    l = NS(substance="Hg", food_category="fish", jurisdiction="X", effective_date=date(2020,1,1), superseded_on=None, arsenic_form=None)
    assert applicable_limit([l], "Hg", "fish", "X", date(2019,1,1)) is None
    assert applicable_limit([l], "Hg", "fish", "X", date(2021,1,1)) is l

def hdr(email, pw="longpassword1"):
    return {"Authorization": "Bearer " + c.post("/api/auth/login", json={"email": email, "password": pw}).json()["access_token"]}

def test_full_flow():
    assert c.post("/api/auth/register", json={"email": "a@x.com", "password": "longpassword1", "role": "admin"}).status_code == 422  # no self-admin
    c.post("/api/auth/register", json={"email": "s@x.com", "password": "longpassword1", "role": "supplier", "business_name": "Test Fish Co"})
    c.post("/api/auth/register", json={"email": "cu@x.com", "password": "longpassword1", "role": "customer"})
    with SessionLocal() as db:
        db.add_all([m.User(email="admin@x.com", password_hash=hash_pw("longpassword1"), role="admin"),
                    m.FishSpecies(common_name="Rohu"), m.Laboratory(name="Demo Lab"),
                    m.RegulatoryLimit(substance="Hg", food_category="fish", jurisdiction="IN-FSSAI", limit_mg_per_kg=0.5,
                                      source="TEST FIXTURE - not a real regulation", effective_date=date(2020,1,1))]); db.commit()
    S, A, C = hdr("s@x.com"), hdr("admin@x.com"), hdr("cu@x.com")
    assert c.post("/api/batches", json={"species_id": 1, "source_location": "Kolkata"}).status_code == 401
    assert c.post("/api/batches", json={"species_id": 1, "source_location": "Kolkata"}, headers=C).status_code == 403
    bid = c.post("/api/batches", json={"species_id": 1, "source_location": "Kolkata"}, headers=S).json()
    assert bid["batch_code"].startswith("FG-") and bid["batch_code"].endswith("-0001")
    rep = {"batch_id": bid["id"], "laboratory_id": 1, "report_reference": "R1", "sample_id": "S1", "testing_date": "2026-01-10", "method": "ICP-MS",
           "measurements": [{"substance": "Hg", "value": 300, "unit": "ug/kg"}]}
    r = c.post("/api/laboratory/reports", json=rep, headers=S).json(); assert r["status"] == "pending"
    tok = c.post(f"/api/batches/{bid['id']}/qr", headers=S).json()["token"]
    t = c.get(f"/api/public/trace/{tok}").json()
    assert t["contamination"]["message"] == "No verified batch-specific laboratory report available."
    assert c.post(f"/api/admin/reports/{r['id']}/verify", json={"decision": "verified"}, headers=S).status_code == 403  # supplier can't self-verify
    assert c.post(f"/api/admin/reports/{r['id']}/verify", json={"decision": "verified"}, headers=A).status_code == 200
    res = {x["substance"]: x for x in c.get(f"/api/public/trace/{tok}").json()["contamination"]["results"]}
    assert res["Hg"]["category"] == "within_limit" and res["Pb"]["category"] == "not_tested" and "measured" not in res["Pb"]
    assert "email" not in c.get(f"/api/public/trace/{tok}").text
    assert c.get("/api/public/trace/bad-token").status_code == 404
    assert c.get(f"/api/public/trace/{tok}/qr.png").headers["content-type"] == "image/png"
