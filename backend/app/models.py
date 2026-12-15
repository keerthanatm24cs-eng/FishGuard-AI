from datetime import datetime, date, timezone
from sqlalchemy import event, false, String, ForeignKey, Numeric, Date, DateTime, Boolean, Text, CheckConstraint, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base
now = lambda: datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16))
    business_name: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (CheckConstraint("role in ('customer','supplier','admin')", name="ck_role"),)

class FishSpecies(Base):
    __tablename__ = "fish_species"
    id: Mapped[int] = mapped_column(primary_key=True)
    common_name: Mapped[str] = mapped_column(String(120), unique=True)
    scientific_name: Mapped[str | None] = mapped_column(String(160))
    food_category: Mapped[str] = mapped_column(String(80), default="fish")

class Laboratory(Base):
    __tablename__ = "laboratories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    accreditation: Mapped[str | None] = mapped_column(String(120))   # legacy free-text CLAIM, never proof of accreditation
    accreditation_authority: Mapped[str | None] = mapped_column(String(200))
    accreditation_number: Mapped[str | None] = mapped_column(String(120))
    accreditation_valid_from: Mapped[date | None] = mapped_column(Date)
    accreditation_valid_until: Mapped[date | None] = mapped_column(Date)
    accreditation_status: Mapped[str] = mapped_column(String(16), default="pending", server_default="pending")  # pending|verified|expired|rejected (validated in API)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=now)

class FishBatch(Base):
    __tablename__ = "fish_batches"
    id: Mapped[int] = mapped_column(primary_key=True)
    batch_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)  # FG-2026-0001
    supplier_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    species_id: Mapped[int] = mapped_column(ForeignKey("fish_species.id"))
    source_location: Mapped[str] = mapped_column(String(200))
    registered_on: Mapped[date] = mapped_column(Date, default=date.today)
    supplier: Mapped[User] = relationship()
    species: Mapped[FishSpecies] = relationship()
    reports: Mapped[list["LabReport"]] = relationship(back_populates="batch")

class LabReport(Base):
    __tablename__ = "laboratory_reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("fish_batches.id"), index=True)
    laboratory_id: Mapped[int] = mapped_column(ForeignKey("laboratories.id"))
    report_reference: Mapped[str] = mapped_column(String(120))
    sample_id: Mapped[str] = mapped_column(String(80))
    testing_date: Mapped[date] = mapped_column(Date)
    method: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    verified_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=now)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    batch: Mapped[FishBatch] = relationship(back_populates="reports")
    laboratory: Mapped[Laboratory] = relationship()
    measurements: Mapped[list["Measurement"]] = relationship(back_populates="report", cascade="all, delete-orphan")
    __table_args__ = (CheckConstraint("status in ('pending','verified','rejected','superseded','expired')", name="ck_status"),
                      UniqueConstraint("laboratory_id", "report_reference", name="uq_lab_ref"))

class Measurement(Base):
    __tablename__ = "contaminant_measurements"
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("laboratory_reports.id"), index=True)
    substance: Mapped[str] = mapped_column(String(8))          # Hg Pb Cd As
    arsenic_form: Mapped[str | None] = mapped_column(String(12))  # total | inorganic
    value: Mapped[float] = mapped_column(Numeric(18, 6))
    unit: Mapped[str] = mapped_column(String(10))
    report: Mapped[LabReport] = relationship(back_populates="measurements")
    __table_args__ = (CheckConstraint("substance in ('Hg','Pb','Cd','As')", name="ck_substance"),
                      CheckConstraint("value >= 0", name="ck_nonneg"))

class RegulatoryLimit(Base):
    __tablename__ = "regulatory_limits"
    id: Mapped[int] = mapped_column(primary_key=True)
    substance: Mapped[str] = mapped_column(String(8))
    arsenic_form: Mapped[str | None] = mapped_column(String(12))
    food_category: Mapped[str] = mapped_column(String(80))
    jurisdiction: Mapped[str] = mapped_column(String(40))   # IN-FSSAI, Codex, ...
    limit_mg_per_kg: Mapped[float] = mapped_column(Numeric(18, 6))
    source: Mapped[str] = mapped_column(String(300))        # citation, mandatory
    effective_date: Mapped[date] = mapped_column(Date)
    superseded_on: Mapped[date | None] = mapped_column(Date)
    __table_args__ = (Index("ix_limit_lookup", "substance", "food_category", "jurisdiction"),)

class QRCodeRecord(Base):
    __tablename__ = "qr_code_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("fish_batches.id"), unique=True)
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(80))
    detail: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class LaboratoryDocument(Base):
    __tablename__ = "laboratory_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("laboratory_reports.id"), index=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(64), unique=True)
    content_type: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column()
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    report: Mapped[LabReport] = relationship()
    __table_args__ = (CheckConstraint("file_size > 0", name="ck_doc_size"),)

@event.listens_for(AuditLog, "before_update")
@event.listens_for(AuditLog, "before_delete")
def _audit_is_immutable(*_): raise RuntimeError("Audit log records are immutable")
