"""Phase 3 admin/laboratory/document/audit routes. Included by main.py."""
import os, uuid
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Response
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from .db import get_db
from . import models as m
from .main import require, audit, decide
from .storage import get_storage

router = APIRouter(prefix="/api")
ADMIN = Depends(require("admin"))
iso = lambda d: d.isoformat() if d else None
STATUS_RE = "^(pending|verified|rejected|superseded|expired)$"
REPORT_ACTIONS = ("report_upload", "report_verified", "report_rejected", "report_correction", "document_upload")

def eff_status(l):
    s = l.accreditation_status or "pending"
    return "expired" if s == "verified" and l.accreditation_valid_until and l.accreditation_valid_until < date.today() else s
def page_params(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)): return page, page_size
def paged(db, stmt, pg, fn, order):
    page, size = pg
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(*order).limit(size).offset((page - 1) * size)).all()
    return {"items": [fn(x) for x in rows], "total": total, "page": page, "page_size": size}

# ---------- dashboard ----------
def last_months(n=12):
    y, mo, out = date.today().year, date.today().month, []
    for _ in range(n):
        out.append(f"{y}-{mo:02d}"); mo -= 1
        if mo == 0: y, mo = y - 1, 12
    return out[::-1]
@router.get("/admin/dashboard")
def dashboard(u=ADMIN, db: Session = Depends(get_db)):
    cnt = lambda col: dict(db.execute(select(col, func.count()).group_by(col)).all())
    roles, rs = cnt(m.User.role), cnt(m.LabReport.status)
    bm = Counter(d.strftime("%Y-%m") for d in db.scalars(select(m.FishBatch.registered_on)) if d)
    rm = Counter(d.strftime("%Y-%m") for d in db.scalars(select(m.LabReport.submitted_at)) if d)
    recent = db.scalars(select(m.AuditLog).order_by(m.AuditLog.id.desc()).limit(10))
    return {"totals": {"users": sum(roles.values()), "suppliers": roles.get("supplier", 0), "customers": roles.get("customer", 0),
                       "batches": db.scalar(select(func.count()).select_from(m.FishBatch)), "reports": sum(rs.values()),
                       "pending": rs.get("pending", 0), "verified": rs.get("verified", 0), "rejected": rs.get("rejected", 0),
                       "laboratories": db.scalar(select(func.count()).select_from(m.Laboratory))},
            "report_status": {k: rs.get(k, 0) for k in ("pending", "verified", "rejected", "superseded", "expired")},
            "monthly": [{"month": k, "batches": bm.get(k, 0), "reports": rm.get(k, 0)} for k in last_months()],
            "recent_activity": [log_out(x, {}) for x in recent]}

# ---------- reports ----------
def lab_brief(l):
    ok = eff_status(l) == "verified"
    return {"id": l.id, "name": l.name, "is_demo": bool(l.is_demo), "accreditation_status": eff_status(l),
            "accreditation": {"authority": l.accreditation_authority, "number": l.accreditation_number, "valid_until": iso(l.accreditation_valid_until)} if ok else None}
def report_row(r):
    b = r.batch
    return {"id": r.id, "report_reference": r.report_reference, "sample_id": r.sample_id, "batch_id": b.id, "batch_code": b.batch_code, "species": b.species.common_name,
            "supplier": {"id": b.supplier_id, "business_name": b.supplier.business_name, "email": b.supplier.email}, "laboratory": lab_brief(r.laboratory),
            "testing_date": iso(r.testing_date), "method": r.method, "submitted_at": iso(r.submitted_at), "status": r.status}
def report_stmt(status, laboratory_id, species_id, date_from, date_to, q):
    s = select(m.LabReport).join(m.FishBatch, m.LabReport.batch_id == m.FishBatch.id)
    if status: s = s.where(m.LabReport.status == status)
    if laboratory_id: s = s.where(m.LabReport.laboratory_id == laboratory_id)
    if species_id: s = s.where(m.FishBatch.species_id == species_id)
    if date_from: s = s.where(m.LabReport.testing_date >= date_from)
    if date_to: s = s.where(m.LabReport.testing_date <= date_to)
    if q:
        like = f"%{q}%"; s = s.where(or_(m.LabReport.report_reference.ilike(like), m.LabReport.sample_id.ilike(like), m.FishBatch.batch_code.ilike(like)))
    return s
ORDER = (m.LabReport.id.desc(),)
@router.get("/admin/reports")
def list_reports(status: str | None = Query(None, pattern=STATUS_RE), laboratory_id: int | None = None, species_id: int | None = None, date_from: date | None = None,
                 date_to: date | None = None, q: str | None = Query(None, max_length=100), pg=Depends(page_params), u=ADMIN, db: Session = Depends(get_db)):
    return paged(db, report_stmt(status, laboratory_id, species_id, date_from, date_to, q), pg, report_row, ORDER)
@router.get("/admin/reports/pending")   # declared before /{report_id}
def list_pending(laboratory_id: int | None = None, species_id: int | None = None, date_from: date | None = None, date_to: date | None = None,
                 q: str | None = Query(None, max_length=100), pg=Depends(page_params), u=ADMIN, db: Session = Depends(get_db)):
    return paged(db, report_stmt("pending", laboratory_id, species_id, date_from, date_to, q), pg, report_row, ORDER)
def doc_out(d): return {"id": d.id, "report_id": d.report_id, "original_filename": d.original_filename, "content_type": d.content_type, "file_size": d.file_size, "uploaded_by": d.uploaded_by, "uploaded_at": iso(d.uploaded_at)}
def log_out(x, emails): return {"id": x.id, "actor_id": x.actor_id, "actor_email": emails.get(x.actor_id), "action": x.action, "description": x.detail, "at": iso(x.at)}
def get_report(db, rid):
    r = db.get(m.LabReport, rid)
    if not r: raise HTTPException(404, "Report not found")
    return r
@router.get("/admin/reports/{report_id}")
def report_detail(report_id: int, u=ADMIN, db: Session = Depends(get_db)):
    r = get_report(db, report_id)
    hist = db.scalars(select(m.AuditLog).where(m.AuditLog.action.in_(REPORT_ACTIONS), or_(m.AuditLog.detail == str(r.id), m.AuditLog.detail.like(f"report:{r.id}|%"))).order_by(m.AuditLog.id)).all()
    docs = db.scalars(select(m.LaboratoryDocument).where(m.LaboratoryDocument.report_id == r.id).order_by(m.LaboratoryDocument.id))
    emails = {x.id: x.email for x in db.scalars(select(m.User).where(m.User.id.in_({h.actor_id for h in hist if h.actor_id})))}
    return {**report_row(r), "rejection_reason": r.rejection_reason, "decided_by": r.verified_by, "verified_at": iso(r.verified_at), "rejected_at": iso(r.rejected_at),
            "scope_note": f"Results apply to sample {r.sample_id} only and do not certify the whole batch.",
            "measurements": [{"substance": x.substance, "arsenic_form": x.arsenic_form, "value": float(x.value), "unit": x.unit} for x in r.measurements],
            "documents": [doc_out(d) for d in docs], "history": [log_out(h, emails) for h in hist]}
class RejectIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reason: str = Field(min_length=5, max_length=1000)
@router.post("/admin/reports/{report_id}/reject")
def reject(report_id: int, b: RejectIn, u=ADMIN, db: Session = Depends(get_db)):
    r = get_report(db, report_id); decide(db, u, r, "rejected", b.reason); return {"id": r.id, "status": r.status}
class CorrectIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    new_status: str = Field(pattern="^(verified|rejected|superseded)$"); reason: str = Field(min_length=10, max_length=1000)
@router.post("/admin/reports/{report_id}/correct")
def correct(report_id: int, b: CorrectIn, u=ADMIN, db: Session = Depends(get_db)):
    r = get_report(db, report_id)
    if r.status == "pending": raise HTTPException(409, "Pending reports use the normal verify/reject actions")
    if r.status == b.new_status: raise HTTPException(409, f"Report is already {r.status}")
    old, now = r.status, datetime.now(timezone.utc)
    r.status, r.verified_by = b.new_status, u.id
    if b.new_status == "verified": r.verified_at, r.rejected_at, r.rejection_reason = now, None, None
    elif b.new_status == "rejected": r.rejected_at, r.verified_at, r.rejection_reason = now, None, b.reason
    audit(db, u.id, "report_correction", f"report:{r.id}|{old}->{b.new_status}|reason={b.reason}"); db.commit()
    return {"id": r.id, "status": r.status}

# ---------- laboratories ----------
ACC = ("accreditation_authority", "accreditation_number", "accreditation_valid_from", "accreditation_valid_until")
class LabUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str | None = Field(None, min_length=2, max_length=200); accreditation: str | None = Field(None, max_length=120)
    accreditation_authority: str | None = Field(None, max_length=200); accreditation_number: str | None = Field(None, max_length=120)
    accreditation_valid_from: date | None = None; accreditation_valid_until: date | None = None
    accreditation_status: str | None = Field(None, pattern="^(pending|verified|expired|rejected)$")
    is_demo: bool | None = None; evidence_reviewed: bool = False
class LabIn(LabUpdate): name: str = Field(min_length=2, max_length=200)
def lab_out(l, db=None):
    out = {"id": l.id, "name": l.name, "is_demo": bool(l.is_demo), "accreditation_claim": l.accreditation, "accreditation_authority": l.accreditation_authority,
           "accreditation_number": l.accreditation_number, "accreditation_valid_from": iso(l.accreditation_valid_from), "accreditation_valid_until": iso(l.accreditation_valid_until),
           "accreditation_status": l.accreditation_status or "pending", "accreditation_status_effective": eff_status(l), "created_at": iso(l.created_at), "updated_at": iso(l.updated_at)}
    if db is not None: out["reports_total"] = db.scalar(select(func.count()).select_from(m.LabReport).where(m.LabReport.laboratory_id == l.id))
    return out
def save_lab(db, admin, lab, body: LabUpdate, creating):
    data = body.model_dump(exclude_unset=True); evidence = data.pop("evidence_reviewed", False)
    data = {k: v for k, v in data.items() if not (v is None and k in ("name", "accreditation_status", "is_demo"))}
    if "name" in data:
        if db.scalar(select(m.Laboratory).where(func.lower(m.Laboratory.name) == data["name"].lower(), m.Laboratory.id != (lab.id or 0))):
            raise HTTPException(409, "A laboratory with this name already exists")
    old = lab.accreditation_status or "pending"
    changed = [k for k, v in data.items() if getattr(lab, k, None) != v]
    for k, v in data.items(): setattr(lab, k, v)
    if (lab.name or "").startswith("[DEMO]"): lab.is_demo = True
    if "accreditation_status" not in data and any(k in changed for k in ACC): lab.accreditation_status = "pending"   # edited details must be re-reviewed
    lab.accreditation_status = lab.accreditation_status or "pending"
    newly_verified = False
    if lab.accreditation_status == "verified":
        if lab.is_demo: raise HTTPException(422, "Demo laboratories cannot be marked accredited")
        missing = [k for k in ACC if getattr(lab, k) in (None, "")]
        if missing: raise HTTPException(422, "Accreditation verification requires: " + ", ".join(missing))
        if lab.accreditation_valid_until < lab.accreditation_valid_from: raise HTTPException(422, "Validity end date is before start date")
        if lab.accreditation_valid_until < date.today(): raise HTTPException(422, "Accreditation validity has ended; mark it expired")
        newly_verified = old != "verified" or any(k in changed for k in ACC)
        if newly_verified and not evidence: raise HTTPException(422, "Accreditation can only be verified after an administrator reviews supporting evidence (evidence_reviewed must be true)")
    lab.updated_at = datetime.now(timezone.utc)
    if creating: lab.created_at = lab.updated_at; db.add(lab)
    db.flush()
    audit(db, admin.id, "lab_create" if creating else "lab_update", f"lab:{lab.id}|name={lab.name}|fields={','.join(changed) or '-'}")
    if newly_verified: audit(db, admin.id, "lab_accreditation_verified", f"lab:{lab.id}|authority={lab.accreditation_authority}|number={lab.accreditation_number}|valid_until={lab.accreditation_valid_until}")
    db.commit(); return lab_out(lab)
@router.get("/admin/laboratories")
def list_labs(q: str | None = Query(None, max_length=100), status: str | None = Query(None, pattern="^(pending|verified|expired|rejected)$"), pg=Depends(page_params), u=ADMIN, db: Session = Depends(get_db)):
    s = select(m.Laboratory)
    if q: s = s.where(m.Laboratory.name.ilike(f"%{q}%"))
    if status: s = s.where(m.Laboratory.accreditation_status == status)
    return paged(db, s, pg, lambda l: lab_out(l, db), (m.Laboratory.name,))
@router.post("/admin/laboratories", status_code=201)
def create_lab(b: LabIn, u=ADMIN, db: Session = Depends(get_db)): return save_lab(db, u, m.Laboratory(name=b.name), b, True)
def get_lab(db, lid):
    l = db.get(m.Laboratory, lid)
    if not l: raise HTTPException(404, "Laboratory not found")
    return l
@router.put("/admin/laboratories/{laboratory_id}")
def update_lab(laboratory_id: int, b: LabUpdate, u=ADMIN, db: Session = Depends(get_db)): return save_lab(db, u, get_lab(db, laboratory_id), b, False)
@router.get("/admin/laboratories/{laboratory_id}")
def lab_detail(laboratory_id: int, u=ADMIN, db: Session = Depends(get_db)): return lab_out(get_lab(db, laboratory_id), db)

# ---------- documents (evidence only: never verifies a report or proves accreditation) ----------
SIGNATURES = [(b"%PDF-", "pdf", "application/pdf", {"pdf"}), (b"\x89PNG\r\n\x1a\n", "png", "image/png", {"png"}), (b"\xff\xd8\xff", "jpg", "image/jpeg", {"jpg", "jpeg"})]
@router.post("/laboratory/reports/{report_id}/documents", status_code=201)
async def upload_document(report_id: int, file: UploadFile = File(...), u=Depends(require("supplier", "admin")), db: Session = Depends(get_db)):
    r = db.get(m.LabReport, report_id)
    if not r or (u.role != "admin" and r.batch.supplier_id != u.id): raise HTTPException(404, "Report not found")
    if u.role != "admin" and r.status != "pending": raise HTTPException(409, "Documents can only be added to pending reports")
    limit = int(os.getenv("FG_MAX_UPLOAD_BYTES", 10 * 1024 * 1024))
    data = await file.read(limit + 1)
    if len(data) > limit: raise HTTPException(413, f"File exceeds the {limit // 1024} KB limit")
    if not data: raise HTTPException(422, "Empty file")
    original = os.path.basename((file.filename or "").replace("\\", "/"))[:255] or "document"
    ext = os.path.splitext(original)[1].lower().lstrip(".")
    kind = next((s for s in SIGNATURES if data.startswith(s[0])), None)
    if not kind: raise HTTPException(415, "Unsupported file type. Allowed: PDF, PNG, JPEG")
    if ext not in kind[3]: raise HTTPException(422, "File extension does not match the file content")
    stored = f"{uuid.uuid4().hex}.{kind[1]}"; st = get_storage(); st.save(stored, data)
    try:
        d = m.LaboratoryDocument(report_id=r.id, original_filename=original, stored_filename=stored, content_type=kind[2], file_size=len(data), uploaded_by=u.id)
        db.add(d); db.flush(); audit(db, u.id, "document_upload", f"report:{r.id}|doc={d.id}"); db.commit()
    except Exception: st.delete(stored); raise
    return doc_out(d)
@router.get("/admin/reports/{report_id}/documents")
def list_documents(report_id: int, u=ADMIN, db: Session = Depends(get_db)):
    get_report(db, report_id)
    return [doc_out(d) for d in db.scalars(select(m.LaboratoryDocument).where(m.LaboratoryDocument.report_id == report_id).order_by(m.LaboratoryDocument.id))]
@router.get("/documents/{doc_id}/file")
def document_file(doc_id: int, u=Depends(require("supplier", "admin")), db: Session = Depends(get_db)):
    d = db.get(m.LaboratoryDocument, doc_id)
    if not d or (u.role != "admin" and d.report.batch.supplier_id != u.id): raise HTTPException(404, "Document not found")
    return Response(get_storage().read(d.stored_filename), media_type=d.content_type, headers={"X-Content-Type-Options": "nosniff", "Content-Disposition": "inline; filename=document", "Cache-Control": "private, no-store"})

# ---------- audit logs (read-only) and limits list ----------
@router.get("/admin/audit-logs")
def audit_logs(action: str | None = Query(None, max_length=80), actor_id: int | None = None, date_from: date | None = None, date_to: date | None = None,
               pg=Depends(page_params), u=ADMIN, db: Session = Depends(get_db)):
    s = select(m.AuditLog)
    if action: s = s.where(m.AuditLog.action == action)
    if actor_id: s = s.where(m.AuditLog.actor_id == actor_id)
    if date_from: s = s.where(m.AuditLog.at >= datetime.combine(date_from, time.min))
    if date_to: s = s.where(m.AuditLog.at < datetime.combine(date_to + timedelta(days=1), time.min))
    page, size = pg
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    rows = db.scalars(s.order_by(m.AuditLog.id.desc()).limit(size).offset((page - 1) * size)).all()
    emails = {x.id: x.email for x in db.scalars(select(m.User).where(m.User.id.in_({r.actor_id for r in rows if r.actor_id})))}
    return {"items": [log_out(r, emails) for r in rows], "total": total, "page": page, "page_size": size}
@router.get("/admin/limits")
def list_limits(u=ADMIN, db: Session = Depends(get_db)):
    return [{"id": l.id, "substance": l.substance, "arsenic_form": l.arsenic_form, "food_category": l.food_category, "jurisdiction": l.jurisdiction, "limit_mg_per_kg": float(l.limit_mg_per_kg),
             "source": l.source, "effective_date": iso(l.effective_date), "superseded_on": iso(l.superseded_on)} for l in db.scalars(select(m.RegulatoryLimit).order_by(m.RegulatoryLimit.id.desc()))]
