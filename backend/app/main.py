import io, os, hashlib, hmac, secrets
from datetime import date, datetime, timedelta, timezone
import jwt
import qrcode
from fastapi import FastAPI, Depends, HTTPException, Response, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .db import Base, engine, get_db
from . import models as m
from .engine import applicable_limit, compare

SECRET = os.getenv("JWT_SECRET", "dev-only-change-me")
def validate_config(env, secret):
    if env == "production" and (secret == "dev-only-change-me" or len(secret) < 32):
        raise RuntimeError("JWT_SECRET must be a strong random value (32+ chars) when FISHGUARD_ENV=production")
validate_config(os.getenv("FISHGUARD_ENV", "development"), SECRET)
PUBLIC_BASE = os.getenv("PUBLIC_BASE_URL", "http://localhost:5173")
SUBSTANCES = ["Hg", "Pb", "Cd", "As"]
JURISDICTION = os.getenv("DEFAULT_JURISDICTION", "IN-FSSAI")
app = FastAPI(title="FishGuard AI API")
from fastapi.middleware.cors import CORSMiddleware  # Phase 2: required so the browser frontend can call the API
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","), allow_methods=["*"], allow_headers=["*"])
from .migrate import upgrade
upgrade(engine)   # creates new tables AND adds missing columns to existing ones (create_all alone does not)
bearer = HTTPBearer(auto_error=False)

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_bytes(16)
    return salt.hex() + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200_000).hex()
def check_pw(pw, stored):
    salt, _ = stored.split("$"); return hmac.compare_digest(hash_pw(pw, bytes.fromhex(salt)), stored)
def audit(db, actor, action, detail=""): db.add(m.AuditLog(actor_id=actor, action=action, detail=detail))

def current_user(c: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    if not c: raise HTTPException(401, "Authentication required")
    try: uid = int(jwt.decode(c.credentials, SECRET, algorithms=["HS256"])["sub"])
    except Exception: raise HTTPException(401, "Invalid or expired token")
    u = db.get(m.User, uid)
    if not u: raise HTTPException(401, "Unknown user")
    return u
def require(*roles):
    def dep(u: m.User = Depends(current_user)):
        if u.role not in roles: raise HTTPException(403, "Insufficient permissions")
        return u
    return dep

class RegisterIn(BaseModel):
    email: EmailStr; password: str = Field(min_length=10); role: str = Field(pattern="^(customer|supplier)$")
    business_name: str | None = None
class LoginIn(BaseModel): email: EmailStr; password: str
@app.post("/api/auth/register", status_code=201)
def register(b: RegisterIn, db: Session = Depends(get_db)):
    if b.role == "supplier" and not b.business_name: raise HTTPException(422, "business_name required for suppliers")
    if db.scalar(select(m.User).where(m.User.email == b.email.lower())): raise HTTPException(409, "Email already registered")
    u = m.User(email=b.email.lower(), password_hash=hash_pw(b.password), role=b.role, business_name=b.business_name)
    db.add(u); db.flush(); audit(db, u.id, "register", b.role); db.commit()
    return {"id": u.id, "role": u.role}
@app.post("/api/auth/login")
def login(b: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(m.User).where(m.User.email == b.email.lower()))
    if not u or not check_pw(b.password, u.password_hash): raise HTTPException(401, "Invalid credentials")
    exp = datetime.now(timezone.utc) + timedelta(hours=8)
    return {"access_token": jwt.encode({"sub": str(u.id), "role": u.role, "exp": exp}, SECRET, algorithm="HS256"), "role": u.role}

class BatchIn(BaseModel): species_id: int; source_location: str = Field(min_length=2, max_length=200)
@app.post("/api/batches", status_code=201)
def create_batch(b: BatchIn, u=Depends(require("supplier")), db: Session = Depends(get_db)):
    if not db.get(m.FishSpecies, b.species_id): raise HTTPException(404, "Species not found")
    n = db.scalar(select(func.count()).select_from(m.FishBatch)) + 1   # production: use a DB sequence
    batch = m.FishBatch(batch_code=f"FG-{date.today().year}-{n:04d}", supplier_id=u.id, species_id=b.species_id, source_location=b.source_location)
    db.add(batch); db.flush(); audit(db, u.id, "batch_create", batch.batch_code); db.commit()
    return {"id": batch.id, "batch_code": batch.batch_code}
@app.get("/api/batches")
def list_batches(u=Depends(require("supplier", "admin")), db: Session = Depends(get_db)):
    q = select(m.FishBatch) if u.role == "admin" else select(m.FishBatch).where(m.FishBatch.supplier_id == u.id)
    return [{"id": x.id, "batch_code": x.batch_code, "species": x.species.common_name} for x in db.scalars(q)]
def own_batch(db, u, batch_id):
    b = db.get(m.FishBatch, batch_id)
    if not b or (u.role != "admin" and b.supplier_id != u.id): raise HTTPException(404, "Batch not found")
    return b

@app.get("/api/species")
def list_species(limit: int = Query(200, ge=1, le=500), offset: int = Query(0, ge=0), u=Depends(current_user), db: Session = Depends(get_db)):
    q = select(m.FishSpecies).order_by(m.FishSpecies.common_name).limit(limit).offset(offset)
    return [{"id": x.id, "common_name": x.common_name, "scientific_name": x.scientific_name, "food_category": x.food_category} for x in db.scalars(q)]

@app.get("/api/laboratories")
def list_laboratories(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), u=Depends(current_user), db: Session = Depends(get_db)):
    labs = db.scalars(select(m.Laboratory).order_by(m.Laboratory.name).limit(limit).offset(offset))
    from .admin import eff_status
    return [{"id": l.id, "name": l.name, "accreditation": l.accreditation, "accreditation_status": eff_status(l), "is_demo": bool(l.is_demo)} for l in labs]

class MeasurementIn(BaseModel):
    substance: str = Field(pattern="^(Hg|Pb|Cd|As)$"); value: float = Field(ge=0); unit: str
    arsenic_form: str | None = Field(default=None, pattern="^(total|inorganic)$")
class ReportIn(BaseModel):
    batch_id: int; laboratory_id: int; report_reference: str; sample_id: str; testing_date: date; method: str
    measurements: list[MeasurementIn] = Field(min_length=1)
@app.post("/api/laboratory/reports", status_code=201)
def upload_report(b: ReportIn, u=Depends(require("supplier")), db: Session = Depends(get_db)):
    own_batch(db, u, b.batch_id)
    if not db.get(m.Laboratory, b.laboratory_id): raise HTTPException(404, "Laboratory not found")
    from .engine import TO_MG_PER_KG
    for x in b.measurements:
        if x.unit not in TO_MG_PER_KG: raise HTTPException(422, f"Unsupported unit {x.unit}")
    r = m.LabReport(batch_id=b.batch_id, laboratory_id=b.laboratory_id, report_reference=b.report_reference, sample_id=b.sample_id,
                    testing_date=b.testing_date, method=b.method, status="pending",   # suppliers can NEVER set status
                    measurements=[m.Measurement(**x.model_dump()) for x in b.measurements])
    db.add(r); db.flush(); audit(db, u.id, "report_upload", str(r.id)); db.commit()
    return {"id": r.id, "status": r.status}
class VerifyIn(BaseModel): decision: str = Field(pattern="^(verified|rejected)$"); reason: str | None = None
def decide(db, admin, r, decision, reason=None):
    """Single path for approve/reject. Only pending reports; anything else needs the audited correction workflow."""
    if r.status != "pending": raise HTTPException(409, f"Report is already {r.status}. Use the audited correction workflow to change it.")
    if decision == "rejected" and not (reason and reason.strip()): raise HTTPException(422, "Reason required to reject")
    r.status, r.verified_by = decision, admin.id
    r.rejection_reason = reason.strip() if decision == "rejected" else None
    setattr(r, "verified_at" if decision == "verified" else "rejected_at", datetime.now(timezone.utc))
    audit(db, admin.id, f"report_{decision}", f"report:{r.id}|" + (f"reason={reason.strip()}" if reason else "")); db.commit()
@app.post("/api/admin/reports/{report_id}/verify")
def verify(report_id: int, b: VerifyIn, u=Depends(require("admin")), db: Session = Depends(get_db)):
    r = db.get(m.LabReport, report_id)
    if not r: raise HTTPException(404, "Report not found")
    decide(db, u, r, b.decision, b.reason); return {"id": r.id, "status": r.status}
class LimitIn(BaseModel):
    substance: str = Field(pattern="^(Hg|Pb|Cd|As)$"); arsenic_form: str | None = None; food_category: str; jurisdiction: str
    limit_mg_per_kg: float = Field(gt=0); source: str = Field(min_length=5); effective_date: date
@app.post("/api/admin/limits", status_code=201)
def add_limit(b: LimitIn, u=Depends(require("admin")), db: Session = Depends(get_db)):
    l = m.RegulatoryLimit(**b.model_dump()); db.add(l); db.flush(); audit(db, u.id, "limit_add", str(l.id)); db.commit(); return {"id": l.id}

def contamination(db, batch):
    limits = list(db.scalars(select(m.RegulatoryLimit)))
    verified = sorted([r for r in batch.reports if r.status == "verified"], key=lambda r: r.testing_date, reverse=True)
    if not verified:
        return {"status": "no_verified_report", "message": "No verified batch-specific laboratory report available.",
                "report_states": [r.status for r in batch.reports], "results": []}
    r = verified[0]; res = []
    for s in SUBSTANCES:
        ms = [x for x in r.measurements if x.substance == s]
        if not ms: res.append({"substance": s, "category": "not_tested", "note": "Not tested in this report."}); continue
        for x in ms:
            lim = applicable_limit(limits, s, batch.species.food_category, JURISDICTION, r.testing_date, x.arsenic_form)
            cat, note = compare(x, r.status, lim)
            res.append({"substance": s, "arsenic_form": x.arsenic_form, "measured": float(x.value), "unit": x.unit, "category": cat, "note": note,
                        "limit": None if not lim else {"mg_per_kg": float(lim.limit_mg_per_kg), "jurisdiction": lim.jurisdiction, "source": lim.source, "effective_date": lim.effective_date.isoformat()}})
    return {"status": "verified", "report": {"reference": r.report_reference, "laboratory": r.laboratory.name, "testing_date": r.testing_date.isoformat(),
            "method": r.method, "sample_id": r.sample_id, "scope": f"Applies to sample {r.sample_id} of batch {batch.batch_code} only."}, "results": res}
@app.get("/api/batches/{batch_id}/contamination")
def batch_contamination(batch_id: int, u=Depends(current_user), db: Session = Depends(get_db)):
    b = db.get(m.FishBatch, batch_id)
    if not b: raise HTTPException(404, "Batch not found")
    return contamination(db, b)

@app.post("/api/batches/{batch_id}/qr", status_code=201)
def make_qr(batch_id: int, u=Depends(require("supplier", "admin")), db: Session = Depends(get_db)):
    b = own_batch(db, u, batch_id)
    q = db.scalar(select(m.QRCodeRecord).where(m.QRCodeRecord.batch_id == b.id))
    if not q: q = m.QRCodeRecord(batch_id=b.id, token=secrets.token_urlsafe(24)); db.add(q); audit(db, u.id, "qr_create", b.batch_code); db.commit()
    return {"token": q.token, "url": f"{PUBLIC_BASE}/trace/{q.token}", "png": f"/api/public/trace/{q.token}/qr.png"}
def by_token(db, token):
    q = db.scalar(select(m.QRCodeRecord).where(m.QRCodeRecord.token == token, m.QRCodeRecord.active == True))
    if not q: raise HTTPException(404, "Invalid QR code")
    return db.get(m.FishBatch, q.batch_id)
@app.get("/api/public/trace/{token}")
def trace(token: str, db: Session = Depends(get_db)):
    b = by_token(db, token)   # read-only; exposes business name only, never emails/ids
    return {"batch_code": b.batch_code, "species": b.species.common_name, "supplier": b.supplier.business_name, "source_location": b.source_location,
            "registered_on": b.registered_on.isoformat(), "contamination": contamination(db, b),
            "disclaimer": "Educational information, not personal medical advice. Within-limit does not mean zero risk."}
@app.get("/api/public/trace/{token}/qr.png")
def qr_png(token: str, db: Session = Depends(get_db)):
    by_token(db, token); buf = io.BytesIO(); qrcode.make(f"{PUBLIC_BASE}/trace/{token}").save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")

from .admin import router as admin_router  # noqa: E402  (circular by design: must stay below the helpers it imports)
app.include_router(admin_router)
