import uuid, datetime as dt
from sqlalchemy import String, Text, DateTime, ForeignKey, Boolean, Date, JSON, Index, text
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
def _id(): return str(uuid.uuid4())
def _now(): return dt.datetime.now(dt.timezone.utc)
class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String)  # patient | doctor | admin
    full_name: Mapped[str] = mapped_column(String)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
class _Rec:
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    # provenance: patient_reported | clinician_confirmed | imported
    provenance: Mapped[str] = mapped_column(String, default="patient_reported")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
    superseded_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # history preserved
class Allergy(_Rec, Base):
    __tablename__ = "allergies"
    substance: Mapped[str] = mapped_column(String)
    severity: Mapped[str] = mapped_column(String, default="unknown")
    reaction: Mapped[str | None] = mapped_column(String, nullable=True)
class Diagnosis(_Rec, Base):
    __tablename__ = "diagnoses"
    name: Mapped[str] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
class Prescription(_Rec, Base):
    __tablename__ = "prescriptions"
    medication: Mapped[str] = mapped_column(String, index=True)
    reason: Mapped[str | None] = mapped_column(String, nullable=True)
    dosage: Mapped[str | None] = mapped_column(String, nullable=True)
    start_date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    prescribed_by_clinician: Mapped[bool] = mapped_column(Boolean, default=False)
    reported_effect: Mapped[str | None] = mapped_column(String, nullable=True)
    side_effects: Mapped[str | None] = mapped_column(String, nullable=True)
    prescriber_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)   # set when written by a clinician in-app
    frequency: Mapped[str | None] = mapped_column(String, nullable=True)
    duration_days: Mapped[int | None] = mapped_column(nullable=True)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)  # why the prescriber proceeded despite a safety warning
    # Picked from the medicine list: drug_id points at drugs.id; `ingredients` is a SNAPSHOT [{name, strength}] taken at the time, so the record
    # stays checkable even if the drug list is re-imported. Both are NULL for a patient's free-text entry (those are never safety-checked by ingredient).
    drug_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    ingredients: Mapped[list | None] = mapped_column(JSON, nullable=True)
class Consent(Base):
    __tablename__ = "consents"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    doctor_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    granted_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
    revoked_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    actor_id: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String)
    patient_id: Mapped[str | None] = mapped_column(String, nullable=True)
    at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    specialty: Mapped[str] = mapped_column(String, index=True)
    qualifications: Mapped[str | None] = mapped_column(String, nullable=True)
    years_experience: Mapped[int | None] = mapped_column(nullable=True)
    location: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    affiliation: Mapped[str | None] = mapped_column(String, nullable=True)
    accepting_patients: Mapped[bool] = mapped_column(Boolean, default=True)
    credentials_verified: Mapped[bool] = mapped_column(Boolean, default=False)  # admin-set only
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    work_start: Mapped[str] = mapped_column(String, default="09:00")
    work_end: Mapped[str] = mapped_column(String, default="17:00")
    workdays: Mapped[str] = mapped_column(String, default="0,1,2,3,4")  # Mon=0
    slot_minutes: Mapped[int] = mapped_column(default=30)
class OutcomeStat(Base):
    """Aggregate per doctor+condition. Defined outcome: 'improved_or_recovered' among cases with a KNOWN outcome."""
    __tablename__ = "outcome_stats"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    doctor_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    condition: Mapped[str] = mapped_column(String, index=True)
    n_recovered: Mapped[int] = mapped_column(default=0)
    n_improved: Mapped[int] = mapped_column(default=0)
    n_ongoing: Mapped[int] = mapped_column(default=0)
    n_unknown: Mapped[int] = mapped_column(default=0)
    observation_months: Mapped[int] = mapped_column(default=0)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
class CaseSummary(Base):
    """Anonymised case. Only synthetic data is permitted unless authorised de-identified data is imported."""
    __tablename__ = "case_summaries"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    symptoms: Mapped[str] = mapped_column(String)
    diagnosis: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    age_band: Mapped[str] = mapped_column(String)      # e.g. "40-49"
    history: Mapped[str | None] = mapped_column(String, nullable=True)
    treatment: Mapped[str] = mapped_column(String)
    outcome: Mapped[str] = mapped_column(String)        # recovered|improved|ongoing|unknown
    followup_months: Mapped[int | None] = mapped_column(nullable=True)
    provenance: Mapped[str] = mapped_column(String, default="synthetic")
class RefreshSession(Base):
    __tablename__ = "refresh_sessions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String, unique=True, index=True)  # only a hash is stored
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (Index("uq_active_slot", "doctor_id", "start_at", unique=True, sqlite_where=text("status != 'cancelled'"), postgresql_where=text("status != 'cancelled'")),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    doctor_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    start_at: Mapped[str] = mapped_column(String, index=True)  # clinic-local "YYYY-MM-DDTHH:MM"
    reason: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="booked")  # booked | cancelled | completed
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
class Lab(Base):
    __tablename__ = "labs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    name: Mapped[str] = mapped_column(String)
    city: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    address: Mapped[str | None] = mapped_column(String, nullable=True)
    home_collection: Mapped[bool] = mapped_column(Boolean, default=False)
    test_ids: Mapped[list] = mapped_column(JSON, default=list)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
class LabStaff(Base):
    __tablename__ = "lab_staff"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id"))
class LabBooking(Base):
    __tablename__ = "lab_bookings"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id"), index=True)
    test_ids: Mapped[list] = mapped_column(JSON)
    date: Mapped[str] = mapped_column(String)
    slot: Mapped[str] = mapped_column(String)
    collection_type: Mapped[str] = mapped_column(String, default="visit")  # visit | home
    address: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="booked")  # booked | sample_collected | completed | cancelled
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
class LabReport(Base):
    __tablename__ = "lab_reports"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    booking_id: Mapped[str | None] = mapped_column(ForeignKey("lab_bookings.id"), nullable=True)
    lab_id: Mapped[str | None] = mapped_column(ForeignKey("labs.id"), nullable=True)
    lab_name: Mapped[str | None] = mapped_column(String, nullable=True)
    title: Mapped[str] = mapped_column(String)
    reported_on: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    items: Mapped[list] = mapped_column(JSON, default=list)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    provenance: Mapped[str] = mapped_column(String, default="patient_uploaded")  # lab_issued | patient_uploaded
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
    superseded_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
class LabShare(Base):
    __tablename__ = "lab_shares"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    report_id: Mapped[str] = mapped_column(ForeignKey("lab_reports.id"), index=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    doctor_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    granted_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
    revoked_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class Drug(Base):
    """One row per medicine product from the imported medicine list (see docs/DATA_SOURCES.md). NOT clinically reviewed. No prices are stored."""
    __tablename__ = "drugs"
    id: Mapped[str] = mapped_column(String, primary_key=True)             # source id, prefixed with the source key (e.g. "az-123")
    name: Mapped[str] = mapped_column(String)                             # brand / product name as listed, e.g. "Augmentin 625 Duo Tablet"
    name_norm: Mapped[str] = mapped_column(String, index=True)            # lowercase, single-spaced; prefix searches use this index
    search_text: Mapped[str] = mapped_column(Text)                        # name_norm + ingredient names, for "all words match" searches
    manufacturer: Mapped[str | None] = mapped_column(String, nullable=True)
    form: Mapped[str | None] = mapped_column(String, nullable=True)       # dataset "type" column (e.g. allopathy)
    pack: Mapped[str | None] = mapped_column(String, nullable=True)       # e.g. "strip of 10 tablets"
    ingredients: Mapped[list] = mapped_column(JSON, default=list)         # [{"name": "Amoxycillin", "strength": "500mg"}, ...] as listed by the source
    discontinued: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
class DrugSource(Base):
    """Provenance of the imported medicine list (one row per import)."""
    __tablename__ = "drug_sources"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=_id)
    key: Mapped[str] = mapped_column(String)                              # "az" or "sample"
    label: Mapped[str] = mapped_column(String)
    file_name: Mapped[str] = mapped_column(String)
    sha256: Mapped[str] = mapped_column(String)
    rows_read: Mapped[int] = mapped_column()
    rows_imported: Mapped[int] = mapped_column()
    rows_skipped: Mapped[int] = mapped_column()
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    imported_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=_now)
