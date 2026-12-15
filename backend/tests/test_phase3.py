import os, tempfile
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/p3.db")
os.environ["FG_UPLOAD_DIR"] = tempfile.mkdtemp()
from datetime import date, timedelta
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, func
from app.main import app, hash_pw, validate_config
from app.db import SessionLocal
from app import models as m
c = TestClient(app); PW = "longpassword1"; PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\n"; PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20

def hdr(email): return {"Authorization": "Bearer " + c.post("/api/auth/login", json={"email": email, "password": PW}).json()["access_token"]}
def reg(role):
    e = f"{role}-{uuid4().hex[:8]}@t3.com"; body = {"email": e, "password": PW, "role": role}
    if role == "supplier": body["business_name"] = "T3 Biz"
    c.post("/api/auth/register", json=body); return hdr(e)
def mk_admin():
    e = f"admin-{uuid4().hex[:8]}@t3.com"
    with SessionLocal() as db: db.add(m.User(email=e, password_hash=hash_pw(PW), role="admin")); db.commit()
    return hdr(e)
def new_report(S, bid, lab, ref=None, meas=None):
    r = c.post("/api/laboratory/reports", headers=S, json={"batch_id": bid, "laboratory_id": lab, "report_reference": ref or uuid4().hex[:8], "sample_id": "S-" + uuid4().hex[:4], "testing_date": "2026-01-10", "method": "ICP-MS",
        "measurements": meas or [{"substance": "Hg", "value": 0.1, "unit": "mg/kg"}, {"substance": "As", "value": 2, "unit": "mg/kg", "arsenic_form": "total"}]})
    assert r.status_code == 201, r.text; return r.json()["id"]
def audit_actions(A, **p): return [x["action"] for x in c.get("/api/admin/audit-logs", params={"page_size": 100, **p}, headers=A).json()["items"]]

@pytest.fixture(scope="module")
def W():
    A, S, S2, C = mk_admin(), reg("supplier"), reg("supplier"), reg("customer")
    with SessionLocal() as db:
        sp = m.FishSpecies(common_name="T3 Fish " + uuid4().hex[:6]); db.add(sp); db.commit(); spid = sp.id
    lab = c.post("/api/admin/laboratories", json={"name": "T3 Lab " + uuid4().hex[:6]}, headers=A).json()
    bid = c.post("/api/batches", json={"species_id": spid, "source_location": "Kochi"}, headers=S).json()["id"]
    return dict(A=A, S=S, S2=S2, C=C, spid=spid, lab=lab["id"], bid=bid)

def test_unauthorized_matrix(W):
    eps = [("get", "/api/admin/dashboard"), ("get", "/api/admin/reports"), ("get", "/api/admin/reports/pending"), ("get", "/api/admin/reports/1"), ("post", "/api/admin/reports/1/verify"),
           ("post", "/api/admin/reports/1/reject"), ("post", "/api/admin/reports/1/correct"), ("get", "/api/admin/laboratories"), ("post", "/api/admin/laboratories"), ("put", "/api/admin/laboratories/1"),
           ("get", "/api/admin/laboratories/1"), ("get", "/api/admin/reports/1/documents"), ("get", "/api/admin/audit-logs"), ("get", "/api/admin/limits")]
    for meth, path in eps:
        assert getattr(c, meth)(path).status_code == 401, path
        for who in ("S", "C"): assert getattr(c, meth)(path, headers=W[who]).status_code == 403, (who, path)

def test_dashboard_reflects_database(W):
    def totals(): return c.get("/api/admin/dashboard", headers=W["A"]).json()
    before = totals()
    with SessionLocal() as db:
        n = lambda t, *w: db.scalar(select(func.count()).select_from(t).where(*w))
        assert before["totals"]["reports"] == n(m.LabReport) and before["totals"]["laboratories"] == n(m.Laboratory)
        assert before["totals"]["suppliers"] == n(m.User, m.User.role == "supplier") and before["totals"]["users"] == n(m.User)
    new_report(W["S"], W["bid"], W["lab"])
    after = totals()
    assert after["totals"]["reports"] == before["totals"]["reports"] + 1 and after["totals"]["pending"] == before["totals"]["pending"] + 1
    cur = date.today().strftime("%Y-%m"); mo = {x["month"]: x for x in after["monthly"]}
    assert len(after["monthly"]) == 12 and mo[cur]["reports"] >= 1 and mo[cur]["batches"] >= 1 and after["recent_activity"]

def test_listing_filters_pagination(W):
    ids = [new_report(W["S"], W["bid"], W["lab"], ref=f"FILT-{i}") for i in range(3)]
    L = lambda path="/api/admin/reports", **p: c.get(path, params=p, headers=W["A"]).json()
    assert L(q="FILT-1")["total"] == 1
    d = L(laboratory_id=W["lab"], species_id=W["spid"], page_size=2)
    assert len(d["items"]) == 2 and d["total"] >= 3 and d["page"] == 1
    row = L(q="FILT-0")["items"][0]
    assert {"id", "report_reference", "sample_id", "batch_id", "species", "supplier", "laboratory", "testing_date", "method", "submitted_at", "status"} <= set(row)
    assert row["laboratory"]["accreditation"] is None   # unverified lab: no accreditation details shown
    assert all(x["status"] == "pending" for x in L("/api/admin/reports/pending", laboratory_id=W["lab"])["items"])
    assert L(date_from="2030-01-01")["total"] == 0 and L(status="verified", q="FILT-")["total"] == 0
    assert c.get("/api/admin/reports?status=bogus", headers=W["A"]).status_code == 422 and c.get("/api/admin/reports?page_size=0", headers=W["A"]).status_code == 422

def test_approve_reject_duplicate_and_correction(W):
    A = W["A"]; r1, r2 = new_report(W["S"], W["bid"], W["lab"]), new_report(W["S"], W["bid"], W["lab"])
    assert c.post(f"/api/admin/reports/{r1}/verify", json={"decision": "verified"}, headers=W["S"]).status_code == 403   # supplier can't self-verify
    assert c.post(f"/api/admin/reports/{r1}/verify", json={"decision": "verified"}, headers=A).status_code == 200
    d = c.get(f"/api/admin/reports/{r1}", headers=A).json()
    assert d["status"] == "verified" and d["verified_at"] and d["decided_by"] and d["rejected_at"] is None and len(d["measurements"]) == 2
    assert c.post(f"/api/admin/reports/{r1}/verify", json={"decision": "verified"}, headers=A).status_code == 409   # duplicate
    assert c.post(f"/api/admin/reports/{r1}/reject", json={"reason": "late rejection"}, headers=A).status_code == 409
    for bad in ({}, {"reason": ""}, {"reason": "   "}, {"reason": "no"}): assert c.post(f"/api/admin/reports/{r2}/reject", json=bad, headers=A).status_code == 422
    assert c.post(f"/api/admin/reports/{r2}/reject", json={"reason": "Sample ID does not match report"}, headers=A).status_code == 200
    d2 = c.get(f"/api/admin/reports/{r2}", headers=A).json()
    assert d2["status"] == "rejected" and d2["rejected_at"] and d2["rejection_reason"] == "Sample ID does not match report"
    assert c.get(f"/api/batches/{W['bid']}/contamination", headers=W["C"]).json()["report"]["reference"]   # verified report used, rejected not
    assert c.post(f"/api/admin/reports/{r2}/correct", json={"new_status": "verified", "reason": "short"}, headers=A).status_code == 422
    assert c.post(f"/api/admin/reports/{r2}/correct", json={"new_status": "verified", "reason": "Lab re-issued corrected report"}, headers=A).status_code == 200
    assert c.post(f"/api/admin/reports/{r2}/correct", json={"new_status": "verified", "reason": "Lab re-issued corrected report"}, headers=A).status_code == 409
    pend = new_report(W["S"], W["bid"], W["lab"])
    assert c.post(f"/api/admin/reports/{pend}/correct", json={"new_status": "verified", "reason": "should not be allowed"}, headers=A).status_code == 409
    hist = [h["action"] for h in c.get(f"/api/admin/reports/{r2}", headers=A).json()["history"]]
    assert hist == ["report_upload", "report_rejected", "report_correction"]
    assert c.get("/api/admin/reports/999999", headers=A).status_code == 404

def test_laboratories_and_accreditation(W):
    A = W["A"]; name = "Acc Lab " + uuid4().hex[:6]
    lab = c.post("/api/admin/laboratories", json={"name": name}, headers=A); assert lab.status_code == 201 and lab.json()["accreditation_status"] == "pending"
    lid = lab.json()["id"]; U = lambda **b: c.put(f"/api/admin/laboratories/{lid}", json=b, headers=A)
    assert c.post("/api/admin/laboratories", json={"name": name.upper()}, headers=A).status_code == 409
    assert c.post("/api/admin/laboratories", json={"name": "x"}, headers=A).status_code == 422
    assert U(accreditation="NABL-123 (self reported)").json()["accreditation_status_effective"] == "pending"   # typing a number never accredits
    full = dict(accreditation_authority="Test Authority", accreditation_number="T-1", accreditation_valid_from="2025-01-01", accreditation_valid_until=str(date.today() + timedelta(days=200)))
    assert U(accreditation_status="verified").status_code == 422                         # missing fields
    assert U(accreditation_status="verified", **full).status_code == 422                 # no evidence review
    ok = U(accreditation_status="verified", evidence_reviewed=True, **full); assert ok.status_code == 200 and ok.json()["accreditation_status_effective"] == "verified"
    assert U(accreditation_status="verified", evidence_reviewed=True, **{**full, "accreditation_valid_until": "2020-01-01"}).status_code == 422
    assert U(accreditation_number="T-2").json()["accreditation_status"] == "pending"      # edited details need re-review
    expired = U(accreditation_status="verified", evidence_reviewed=True, **{**full, "accreditation_valid_until": str(date.today())})
    assert expired.status_code == 200
    with SessionLocal() as db:
        l = db.get(m.Laboratory, lid); l.accreditation_valid_until = date.today() - timedelta(days=1); db.commit()
    assert c.get(f"/api/admin/laboratories/{lid}", headers=A).json()["accreditation_status_effective"] == "expired"
    demo = c.post("/api/admin/laboratories", json={"name": "[DEMO] T3 " + uuid4().hex[:4]}, headers=A).json(); assert demo["is_demo"]
    assert c.put(f"/api/admin/laboratories/{demo['id']}", json={"accreditation_status": "verified", "evidence_reviewed": True, **full}, headers=A).status_code == 422
    assert c.get("/api/admin/laboratories?q=Acc Lab", headers=A).json()["total"] >= 1 and c.get("/api/admin/laboratories/99999", headers=A).status_code == 404
    pub = [x for x in c.get("/api/laboratories", headers=W["S"]).json() if x["id"] == lid][0]; assert pub["accreditation_status"] == "expired"
    acts = audit_actions(A); assert {"lab_create", "lab_update", "lab_accreditation_verified"} <= set(acts)

def test_document_upload_validation_and_access(W, monkeypatch):
    rid = new_report(W["S"], W["bid"], W["lab"]); U = lambda f, who="S": c.post(f"/api/laboratory/reports/{rid}/documents", files={"file": f}, headers=W[who])
    assert c.post(f"/api/laboratory/reports/{rid}/documents", files={"file": ("a.pdf", PDF)}).status_code == 401
    assert U(("a.pdf", PDF), "C").status_code == 403 and U(("a.pdf", PDF), "S2").status_code == 404
    assert U(("evil.pdf", b"MZ\x90\x00 not a pdf")).status_code == 415
    assert U(("fake.pdf", PNG)).status_code == 422 and U(("x.txt", PDF)).status_code == 422 and U(("e.pdf", b"")).status_code == 422
    monkeypatch.setenv("FG_MAX_UPLOAD_BYTES", "100"); assert U(("big.pdf", PDF + b"0" * 200)).status_code == 413; monkeypatch.undo()
    ok = U(("../../etc/passwd.pdf", PDF)); assert ok.status_code == 201
    d = ok.json(); assert d["original_filename"] == "passwd.pdf" and d["content_type"] == "application/pdf"
    with SessionLocal() as db: stored = db.get(m.LaboratoryDocument, d["id"]).stored_filename
    assert len(stored) == 36 and stored in os.listdir(os.environ["FG_UPLOAD_DIR"]) and ".." not in stored
    assert U(("scan.png", PNG)).status_code == 201
    assert c.get(f"/api/admin/reports/{rid}", headers=W["A"]).json()["status"] == "pending"   # upload does NOT verify
    assert len(c.get(f"/api/admin/reports/{rid}/documents", headers=W["A"]).json()) == 2
    f = f"/api/documents/{d['id']}/file"
    assert c.get(f).status_code == 401 and c.get(f, headers=W["C"]).status_code == 403 and c.get(f, headers=W["S2"]).status_code == 404
    for who in ("S", "A"):
        r = c.get(f, headers=W[who]); assert r.status_code == 200 and r.content == PDF and r.headers["x-content-type-options"] == "nosniff"
    c.post(f"/api/admin/reports/{rid}/verify", json={"decision": "verified"}, headers=W["A"])
    assert U(("late.pdf", PDF)).status_code == 409 and U(("late.pdf", PDF), "A").status_code == 201   # suppliers locked out after decision
    from app.storage import LocalStorage
    with pytest.raises(ValueError): LocalStorage(os.environ["FG_UPLOAD_DIR"]).read("../../etc/passwd")

def test_audit_log_recording_filters_and_immutability(W):
    A = W["A"]; rid = new_report(W["S"], W["bid"], W["lab"]); c.post(f"/api/admin/reports/{rid}/reject", json={"reason": "Illegible scan attached"}, headers=A)
    items = c.get("/api/admin/audit-logs", params={"action": "report_rejected", "page_size": 100}, headers=A).json()["items"]
    me = [x for x in items if x["description"] == f"report:{rid}|reason=Illegible scan attached"][0]; assert me["actor_id"] and me["actor_email"].startswith("admin-") and me["at"]
    assert c.get("/api/admin/audit-logs", params={"actor_id": me["actor_id"], "date_from": str(date.today()), "date_to": str(date.today())}, headers=A).json()["total"] >= 1
    assert c.get("/api/admin/audit-logs", params={"date_to": "2000-01-01"}, headers=A).json()["total"] == 0
    for meth in ("put", "delete", "patch", "post"): assert getattr(c, meth)("/api/admin/audit-logs", headers=A).status_code == 405
    with SessionLocal() as db:
        row = db.get(m.AuditLog, me["id"]); row.detail = "tampered"
        with pytest.raises(RuntimeError): db.commit()
        db.rollback(); db.delete(db.get(m.AuditLog, me["id"]))
        with pytest.raises(RuntimeError): db.commit()
    c.post("/api/admin/limits", json={"substance": "Hg", "food_category": "fish", "jurisdiction": "T3-TEST", "limit_mg_per_kg": 1, "source": "TEST FIXTURE only", "effective_date": "2020-01-01"}, headers=A)
    assert "limit_add" in audit_actions(A) and c.get("/api/admin/limits", headers=A).json()[0]["jurisdiction"] == "T3-TEST"

def test_migration_from_phase2_schema(tmp_path):
    from sqlalchemy import create_engine, text, inspect
    from app.migrate import upgrade
    e = create_engine(f"sqlite:///{tmp_path}/old.db")
    with e.begin() as cn:
        cn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255) UNIQUE, password_hash VARCHAR(255), role VARCHAR(16), business_name VARCHAR(255), created_at TIMESTAMP)"))
        cn.execute(text("CREATE TABLE laboratories (id INTEGER PRIMARY KEY, name VARCHAR(200) UNIQUE, accreditation VARCHAR(120))"))
        cn.execute(text("CREATE TABLE laboratory_reports (id INTEGER PRIMARY KEY, batch_id INTEGER, laboratory_id INTEGER, report_reference VARCHAR(120), sample_id VARCHAR(80), testing_date DATE, method VARCHAR(200), status VARCHAR(16), verified_by INTEGER, rejection_reason TEXT)"))
        cn.execute(text("INSERT INTO laboratories VALUES (1,'Old Real Lab','self-reported claim'),(2,'[DEMO] Old Demo','DEMO DATA')"))
        cn.execute(text("INSERT INTO laboratory_reports VALUES (1,1,1,'R-old','S1','2025-01-01','ICP-MS','verified',NULL,NULL)"))
    upgrade(e); upgrade(e)   # second run must be a no-op
    insp = inspect(e); assert {"accreditation_authority", "accreditation_number", "accreditation_valid_from", "accreditation_valid_until", "accreditation_status", "is_demo", "created_at", "updated_at"} <= {x["name"] for x in insp.get_columns("laboratories")}
    assert {"submitted_at", "verified_at", "rejected_at"} <= {x["name"] for x in insp.get_columns("laboratory_reports")} and "laboratory_documents" in insp.get_table_names()
    with e.connect() as cn:
        labs = cn.execute(text("SELECT name, accreditation, accreditation_status, is_demo FROM laboratories ORDER BY id")).all()
        rep = cn.execute(text("SELECT status, verified_at, submitted_at FROM laboratory_reports")).one()
    assert labs[0][1:3] == ("self-reported claim", "pending") and not labs[0][3] and labs[1][3]   # claim kept, not promoted to verified
    assert rep == ("verified", None, None)   # old data intact, no invented timestamps

def test_production_secret_validation():
    validate_config("development", "dev-only-change-me")
    for bad in ("dev-only-change-me", "short"):
        with pytest.raises(RuntimeError): validate_config("production", bad)
    validate_config("production", "x" * 40)
