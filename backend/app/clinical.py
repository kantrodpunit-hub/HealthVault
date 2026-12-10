"""Catalogs, appointments, in-app prescribing, lab booking and lab reports."""
import datetime as dt
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from . import models as m, catalog, safety, config
from .db import get_db
from .main import current_user, audit, authorize_patient, _active, med_spec, resolve_medicine

router = APIRouter(tags=["clinical"])
def need_role(u, role):
    if u.role != role: raise HTTPException(403, f"{role.capitalize()} access only")
def names(db, ids): return {u.id: u.full_name for u in db.scalars(select(m.User).where(m.User.id.in_(set(ids))))} if ids else {}

# ---------- catalogs ----------
@router.get("/catalog/medicines")
def medicines(q: str | None = None, limit: int = Query(40, le=100), user: m.User = Depends(current_user)):
    return {"version": catalog.CATALOG_VERSION, "note": "General reference information, not medical advice or dosing guidance. Brand names are examples and vary by country.", "results": catalog.search_medicines(q, limit)}
@router.get("/catalog/medicines/{name}/alternatives")
def alternatives(name: str, user: m.User = Depends(current_user)):
    md = catalog.get_medicine(name)
    if not md: raise HTTPException(404, "Medicine not in the catalog")
    others = [x["generic"] for x in catalog.MEDICINES if x["category"] == md["category"] and x["generic"] != md["generic"]]
    return {"generic_name": md["generic"], "brand_examples": md["brands"],
        "same_active_ingredient": f"Any product containing {md['generic']} has the same active ingredient. Brand and generic versions of the same strength are generally interchangeable, and generics are usually cheaper. Ask your pharmacist or doctor to confirm before switching.",
        "how_to_ask": f"Ask the pharmacist for “{md['generic']}” by its generic (salt) name, or write it on your prescription.",
        "price_info": None, "price_note": "This app has no live price data and does not estimate prices. Compare at your pharmacy.",
        "programmes": ["India: Jan Aushadhi Kendras sell generic medicines at lower prices; availability varies."],
        "other_medicines_in_same_group": others, "group_note": "These are different medicines in the same group, not equivalents. Only a doctor can decide whether one is suitable for you."}
@router.get("/catalog/diagnoses")
def diagnoses(q: str | None = None, user: m.User = Depends(current_user)):
    return {"version": catalog.CATALOG_VERSION, "note": "A curated list of commonly seen conditions with plain-language descriptions. It is not a ranking of prevalence and not a diagnostic tool.", "results": catalog.search_diagnoses(q)}
@router.get("/catalog/lab-tests")
def lab_tests(q: str | None = None, user: m.User = Depends(current_user)):
    k = (q or "").lower(); return {"results": [t for t in catalog.LAB_TESTS if not k or k in t["name"].lower() or k in t["category"].lower() or k in t["measures"].lower()], "slots": catalog.LAB_SLOTS}

# ---------- in-app prescribing ----------
def has_access(db, doctor_id, pid): return db.scalar(select(m.Consent).where(m.Consent.patient_id == pid, m.Consent.doctor_id == doctor_id, m.Consent.revoked_at.is_(None))) is not None
def run_safety(db, pid, med):   # med: a name, or {"name", "ingredients"} for a medicine picked from the list
    act = list(db.scalars(_active(m.Prescription, pid))); today = config.clinic_today()
    al = [a.substance for a in db.scalars(_active(m.Allergy, pid))]
    return safety.check(med, al, [med_spec(p) for p in act if p.end_date is None or p.end_date >= today], [med_spec(p) for p in act if p.side_effects]), len(al)
class RxIn(BaseModel):
    drug_id: str = Field(min_length=1, max_length=60)   # doctors must pick from the medicine list; the name is taken from the list, never from the client
    dosage: str = Field(min_length=1, max_length=100)
    frequency: str = Field(min_length=1, max_length=100); duration_days: int = Field(ge=1, le=365)
    instructions: str | None = Field(None, max_length=1000); reason: str | None = Field(None, max_length=200)
    acknowledge_warnings: bool = False; override_reason: str | None = Field(None, max_length=500)
BLOCKING = {"critical", "high", "major"}
@router.post("/doctors/me/patients/{pid}/prescriptions", status_code=201)
def prescribe(pid: str, b: RxIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    need_role(user, "doctor")
    if not has_access(db, user.id, pid): raise HTTPException(403, "This patient has not shared their record with you. Ask them to share it first.")
    med = resolve_medicine(db, b.drug_id, None)
    res, n_allergies = run_safety(db, pid, {"name": med["medication"], "ingredients": med["ingredients"]}); w = res["warnings"]
    if not n_allergies: w.append({"type": "no_allergy_data", "severity": "unknown", "match": "uncertain", "reason": "No allergies recorded for this patient. Confirm allergy status before prescribing.", "source": "patient record"})
    blocking = [x for x in w if x["severity"] in BLOCKING]
    if blocking and not b.acknowledge_warnings:
        raise HTTPException(409, {"message": "Safety warnings must be reviewed before prescribing.", "warnings": w})
    if blocking and len((b.override_reason or "").strip()) < 5:
        raise HTTPException(422, "Give a reason (at least 5 characters) for prescribing despite the warning.")
    today = config.clinic_today()
    r = m.Prescription(patient_id=pid, provenance="clinician_confirmed", verified=True, medication=med["medication"], reason=b.reason, dosage=b.dosage, frequency=b.frequency,
        duration_days=b.duration_days, instructions=b.instructions, drug_id=med["drug_id"], ingredients=med["ingredients"], prescribed_by_clinician=True, prescriber_id=user.id, start_date=today, end_date=today + dt.timedelta(days=b.duration_days),
        override_reason=(b.override_reason if blocking else None))
    db.add(r); db.commit(); audit(db, user, "prescribe", pid)
    return {"id": r.id, "medication": r.medication, "start_date": r.start_date, "end_date": r.end_date, "warnings": w, "reference": res["reference"]}
@router.post("/doctors/me/patients/{pid}/prescription-check")
def rx_check(pid: str, b: dict, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    need_role(user, "doctor")
    if not has_access(db, user.id, pid): raise HTTPException(403, "This patient has not shared their record with you.")
    if not b.get("drug_id"): raise HTTPException(422, "Pick a medicine from the list.")
    med = resolve_medicine(db, str(b["drug_id"]), None)
    res, n = run_safety(db, pid, {"name": med["medication"], "ingredients": med["ingredients"]}); audit(db, user, "prescription-check", pid); return res

# ---------- appointments ----------
def _t(s): return dt.datetime.strptime(s, "%H:%M").time()
def day_slots(p: m.DoctorProfile, day: dt.date):
    if str(day.weekday()) not in p.workdays.split(","): return []
    cur, end, out = dt.datetime.combine(day, _t(p.work_start)), dt.datetime.combine(day, _t(p.work_end)), []
    while cur + dt.timedelta(minutes=p.slot_minutes) <= end: out.append(cur.strftime("%H:%M")); cur += dt.timedelta(minutes=p.slot_minutes)
    return out
def free_slots(db, doc_id, p, day):
    taken = {a.start_at for a in db.scalars(select(m.Appointment).where(m.Appointment.doctor_id == doc_id, m.Appointment.status != "cancelled", m.Appointment.start_at.like(f"{day.isoformat()}T%")))}
    now = config.clinic_now(); return [s for s in day_slots(p, day) if f"{day.isoformat()}T{s}" not in taken and dt.datetime.combine(day, _t(s)) > now]
@router.get("/doctors/{doctor_id}/slots")
def slots(doctor_id: str, date: dt.date, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.get(m.DoctorProfile, doctor_id)
    if not p: raise HTTPException(404, "Not found")
    return {"date": date.isoformat(), "slots": free_slots(db, doctor_id, p, date), "note": "Times are in the clinic's local time."}
class ApptIn(BaseModel):
    doctor_id: str; start: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$"); reason: str | None = Field(None, max_length=300); share_record: bool = False
@router.post("/appointments", status_code=201)
def book(b: ApptIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    need_role(user, "patient")
    p = db.get(m.DoctorProfile, b.doctor_id)
    if not p: raise HTTPException(404, "Doctor not found")
    if not p.accepting_patients: raise HTTPException(422, "This doctor is not accepting new appointments")
    try: day = dt.date.fromisoformat(b.start[:10])
    except ValueError: raise HTTPException(422, "Invalid date")
    if b.start[11:] not in day_slots(p, day): raise HTTPException(422, "That time is outside the doctor's available slots")
    if dt.datetime.fromisoformat(b.start) <= config.clinic_now(): raise HTTPException(422, "That time has already passed")
    if db.scalar(select(m.Appointment).where(m.Appointment.doctor_id == b.doctor_id, m.Appointment.start_at == b.start, m.Appointment.status != "cancelled")): raise HTTPException(409, "That slot was just taken. Pick another time.")
    a = m.Appointment(patient_id=user.id, doctor_id=b.doctor_id, start_at=b.start, reason=b.reason); db.add(a)
    if b.share_record and not has_access(db, b.doctor_id, user.id): db.add(m.Consent(patient_id=user.id, doctor_id=b.doctor_id)); audit(db, user, "consent:grant(booking)", user.id)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, "That slot was just taken. Pick another time.")
    audit(db, user, "appointment:book", user.id)
    return {"id": a.id, "start_at": a.start_at, "status": a.status, "record_shared": has_access(db, b.doctor_id, user.id)}
@router.get("/appointments")
def my_appointments(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role not in ("patient", "doctor"): raise HTTPException(403, "Not available")
    col = m.Appointment.patient_id if user.role == "patient" else m.Appointment.doctor_id
    rows = list(db.scalars(select(m.Appointment).where(col == user.id).order_by(m.Appointment.start_at)))
    nm = names(db, [a.doctor_id for a in rows] + [a.patient_id for a in rows])
    return [{"id": a.id, "start_at": a.start_at, "reason": a.reason, "status": a.status, "doctor_id": a.doctor_id, "doctor_name": nm.get(a.doctor_id), "patient_id": a.patient_id if user.role == "doctor" else None,
             "patient_name": nm.get(a.patient_id) if user.role == "doctor" else None, "record_shared": has_access(db, a.doctor_id, a.patient_id)} for a in rows]
class StatusIn(BaseModel):
    status: str = Field(pattern="^(cancelled|completed)$")
@router.patch("/appointments/{aid}")
def set_status(aid: str, b: StatusIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    a = db.get(m.Appointment, aid)
    if not a or user.id not in (a.patient_id, a.doctor_id): raise HTTPException(404, "Not found")
    if b.status == "completed" and user.id != a.doctor_id: raise HTTPException(403, "Only the doctor can mark an appointment completed")
    if a.status != "booked": raise HTTPException(409, f"Appointment is already {a.status}")
    a.status = b.status; db.commit(); return {"id": a.id, "status": a.status}

# ---------- labs ----------
def lab_view(l): return {"id": l.id, "name": l.name, "city": l.city, "address": l.address, "home_collection": l.home_collection, "synthetic_demo_lab": l.is_synthetic,
    "tests": [{"id": t, "name": catalog.LAB_TEST_BY_ID[t]["name"]} for t in l.test_ids if t in catalog.LAB_TEST_BY_ID], "price_info": None}
@router.get("/labs")
def labs(city: str | None = None, test: str | None = None, home_collection: bool | None = None, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    s = select(m.Lab)
    if city: s = s.where(m.Lab.city.ilike(f"%{city}%"))
    if home_collection is not None: s = s.where(m.Lab.home_collection == home_collection)
    out = [lab_view(l) for l in db.scalars(s)]
    if test: out = [l for l in out if any(test.lower() in t["name"].lower() or test == t["id"] for t in l["tests"])]
    return out
class LabBookIn(BaseModel):
    lab_id: str; test_ids: list[str] = Field(min_length=1, max_length=20); date: dt.date; slot: str; collection_type: str = Field("visit", pattern="^(visit|home)$"); address: str | None = Field(None, max_length=300)
@router.post("/lab-bookings", status_code=201)
def lab_book(b: LabBookIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    need_role(user, "patient"); l = db.get(m.Lab, b.lab_id)
    if not l: raise HTTPException(404, "Lab not found")
    bad = [t for t in b.test_ids if t not in l.test_ids]
    if bad: raise HTTPException(422, f"This lab does not offer: {', '.join(bad)}")
    if b.slot not in catalog.LAB_SLOTS: raise HTTPException(422, "Choose one of the available time windows")
    if b.date < config.clinic_today(): raise HTTPException(422, "That date has passed")
    if b.collection_type == "home" and not l.home_collection: raise HTTPException(422, "This lab does not offer home collection")
    if b.collection_type == "home" and not (b.address or "").strip(): raise HTTPException(422, "Enter the address for home collection")
    taken = len(db.scalars(select(m.LabBooking.id).where(m.LabBooking.lab_id == l.id, m.LabBooking.date == b.date.isoformat(), m.LabBooking.slot == b.slot, m.LabBooking.status != "cancelled")).all())
    if taken >= config.LAB_SLOT_CAPACITY: raise HTTPException(409, "That time window is full at this lab. Choose another window or date.")
    bk = m.LabBooking(patient_id=user.id, lab_id=l.id, test_ids=sorted(set(b.test_ids)), date=b.date.isoformat(), slot=b.slot, collection_type=b.collection_type, address=b.address if b.collection_type == "home" else None)
    db.add(bk); db.commit(); audit(db, user, "lab:book", user.id); return {"id": bk.id, "status": bk.status}
def staff_lab(db, user):
    st = db.get(m.LabStaff, user.id) if user.role == "lab" else None
    if not st: raise HTTPException(403, "Lab staff only")
    return st.lab_id
def booking_view(bk, nm, lab_names, as_lab):
    return {"id": bk.id, "lab_id": bk.lab_id, "lab_name": lab_names.get(bk.lab_id), "tests": [catalog.LAB_TEST_BY_ID[t]["name"] for t in bk.test_ids if t in catalog.LAB_TEST_BY_ID], "date": bk.date, "slot": bk.slot,
            "collection_type": bk.collection_type, "address": bk.address, "status": bk.status, "patient_name": nm.get(bk.patient_id) if as_lab else None}
@router.get("/lab-bookings")
def lab_bookings(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role == "lab": s = select(m.LabBooking).where(m.LabBooking.lab_id == staff_lab(db, user))
    elif user.role == "patient": s = select(m.LabBooking).where(m.LabBooking.patient_id == user.id)
    else: raise HTTPException(403, "Not available")
    rows = list(db.scalars(s.order_by(m.LabBooking.date.desc())))
    lab_names = {l.id: l.name for l in db.scalars(select(m.Lab))}; nm = names(db, [r.patient_id for r in rows]); return [booking_view(r, nm, lab_names, user.role == "lab") for r in rows]
class LabStatusIn(BaseModel):
    status: str = Field(pattern="^(cancelled|sample_collected)$")
@router.patch("/lab-bookings/{bid}")
def lab_status(bid: str, b: LabStatusIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    bk = db.get(m.LabBooking, bid)
    if not bk: raise HTTPException(404, "Not found")
    is_lab = user.role == "lab" and db.get(m.LabStaff, user.id) and db.get(m.LabStaff, user.id).lab_id == bk.lab_id
    if not (user.id == bk.patient_id or is_lab): raise HTTPException(404, "Not found")
    if b.status == "sample_collected" and not is_lab: raise HTTPException(403, "Only the lab can record sample collection")
    if bk.status in ("completed", "cancelled"): raise HTTPException(409, f"Booking is already {bk.status}")
    if b.status == "sample_collected" and not db.get(m.LabCollection, bk.id): db.add(m.LabCollection(booking_id=bk.id))
    bk.status = b.status; db.commit(); return {"id": bk.id, "status": bk.status}

class LabItem(BaseModel):
    test: str = Field(min_length=1, max_length=120); value: float | None = None; text_value: str | None = Field(None, max_length=120)
    unit: str | None = Field(None, max_length=30); ref_low: float | None = None; ref_high: float | None = None
    @model_validator(mode="after")
    def _need_result(self):
        if self.value is None and not (self.text_value or "").strip(): raise ValueError("Each result needs a number or a text result")
        return self
def flagged(i: LabItem):
    d = i.model_dump()
    d["flag"] = "unknown" if i.value is None or (i.ref_low is None and i.ref_high is None) else "low" if i.ref_low is not None and i.value < i.ref_low else "high" if i.ref_high is not None and i.value > i.ref_high else "normal"
    return d
class ReportIn(BaseModel):
    title: str = Field(min_length=1, max_length=200); items: list[LabItem] = Field(min_length=1, max_length=100); notes: str | None = Field(None, max_length=2000)
    reported_on: dt.date | None = None; lab_name: str | None = Field(None, max_length=200)
@router.post("/lab-bookings/{bid}/report", status_code=201)
def lab_issue(bid: str, b: ReportIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    lab_id = staff_lab(db, user); bk = db.get(m.LabBooking, bid)
    if not bk or bk.lab_id != lab_id: raise HTTPException(404, "Not found")
    if bk.status == "cancelled": raise HTTPException(409, "Booking was cancelled")
    lab = db.get(m.Lab, lab_id)
    r = m.LabReport(patient_id=bk.patient_id, booking_id=bk.id, lab_id=lab_id, lab_name=lab.name, title=b.title, reported_on=b.reported_on or config.clinic_today(), items=[flagged(i) for i in b.items],
                    notes=b.notes, provenance="lab_issued", verified=True)
    bk.status = "completed"; db.add(r); db.commit(); audit(db, user, "lab:issue-report", bk.patient_id); return {"id": r.id}
@router.post("/patients/{pid}/lab-reports", status_code=201)
def upload_report(pid: str, b: ReportIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(pid, user, db, write=True)
    r = m.LabReport(patient_id=pid, lab_name=b.lab_name, title=b.title, reported_on=b.reported_on, items=[flagged(i) for i in b.items], notes=b.notes, provenance="patient_uploaded", verified=False)
    db.add(r); db.commit(); audit(db, user, "lab-report:add", pid); return {"id": r.id}
def report_out(r, shares, nm):
    return {"id": r.id, "title": r.title, "lab_name": r.lab_name, "reported_on": r.reported_on, "items": r.items, "notes": r.notes, "provenance": r.provenance, "verified": r.verified, "created_at": r.created_at,
            "abnormal_count": sum(1 for i in r.items if i.get("flag") in ("low", "high")), "shared_with": [{"doctor_id": s.doctor_id, "doctor_name": nm.get(s.doctor_id)} for s in shares if s.report_id == r.id]}
@router.get("/patients/{pid}/lab-reports")
def list_reports(pid: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(pid, user, db, write=True)  # owner only; doctors see reports only via explicit per-report shares
    rs = list(db.scalars(select(m.LabReport).where(m.LabReport.patient_id == pid, m.LabReport.superseded_at.is_(None)).order_by(m.LabReport.created_at.desc())))
    sh = list(db.scalars(select(m.LabShare).where(m.LabShare.patient_id == pid, m.LabShare.revoked_at.is_(None)))); nm = names(db, [s.doctor_id for s in sh]); audit(db, user, "read:lab-reports", pid)
    return [report_out(r, sh, nm) for r in rs]
@router.delete("/patients/{pid}/lab-reports/{rid}", status_code=204)
def retire_report(pid: str, rid: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(pid, user, db, write=True); r = db.get(m.LabReport, rid)
    if not r or r.patient_id != pid: raise HTTPException(404, "Not found")
    if r.provenance == "lab_issued": raise HTTPException(403, "Lab-issued reports can't be removed here.")
    r.superseded_at = dt.datetime.now(dt.timezone.utc); db.commit()
def _own_report(db, pid, rid):
    r = db.get(m.LabReport, rid)
    if not r or r.patient_id != pid: raise HTTPException(404, "Not found")
    return r
@router.post("/patients/{pid}/lab-reports/{rid}/shares/{doctor_id}", status_code=201)
def share_report(pid: str, rid: str, doctor_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(pid, user, db, write=True); _own_report(db, pid, rid); d = db.get(m.User, doctor_id)
    if not d or d.role != "doctor": raise HTTPException(404, "Doctor not found")
    if not db.scalar(select(m.LabShare).where(m.LabShare.report_id == rid, m.LabShare.doctor_id == doctor_id, m.LabShare.revoked_at.is_(None))): db.add(m.LabShare(report_id=rid, patient_id=pid, doctor_id=doctor_id)); db.commit()
    audit(db, user, "lab-report:share", pid); return {"shared": True}
@router.delete("/patients/{pid}/lab-reports/{rid}/shares/{doctor_id}", status_code=204)
def unshare_report(pid: str, rid: str, doctor_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(pid, user, db, write=True); _own_report(db, pid, rid)
    for s in db.scalars(select(m.LabShare).where(m.LabShare.report_id == rid, m.LabShare.doctor_id == doctor_id, m.LabShare.revoked_at.is_(None))): s.revoked_at = dt.datetime.now(dt.timezone.utc)
    db.commit(); audit(db, user, "lab-report:unshare", pid)
@router.get("/doctors/me/shared-lab-reports")
def shared_reports(patient_id: str | None = None, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    need_role(user, "doctor")
    s = select(m.LabShare).where(m.LabShare.doctor_id == user.id, m.LabShare.revoked_at.is_(None))
    if patient_id: s = s.where(m.LabShare.patient_id == patient_id)
    out = []
    for sh in db.scalars(s):
        r = db.get(m.LabReport, sh.report_id)
        if r and not r.superseded_at: out.append({**report_out(r, [], {}), "shared_with": None, "patient_id": r.patient_id}); audit(db, user, "read:shared-lab-report", r.patient_id)
    return out
