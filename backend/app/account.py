"""Account lifecycle and privacy: change password, sessions, access log, revoke-all-sharing, data export, account deletion.

RETENTION (see docs/RETENTION.md; the legal basis is an OPEN QUESTION for counsel, see docs/COMPLIANCE.md):
  erased on deletion  : patient-entered records, consents/shares, lab reports the patient uploaded, sessions, future bookings (cancelled)
  retained, anonymised: records confirmed by a clinician, lab-issued reports, completed/cancelled appointments and bookings, audit log
  The account itself is anonymised (email, name and password are destroyed), so retained rows no longer identify a person by name or email.
"""
import datetime as dt, secrets
from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from . import models as m, security
from .db import get_db
from .main import current_user, audit, authorize_patient, _out, _FAILS, MAX_FAILS, WINDOW, REFRESH_DAYS
import time

router = APIRouter(tags=["account"])
_NOW = lambda: dt.datetime.now(dt.timezone.utc)


def _check_password(user: m.User, password: str) -> None:
    """Re-authentication for sensitive actions, with its own lockout so it cannot be used to brute-force a password."""
    key = f"pw|{user.id}"; now = time.time(); recent = [t for t in _FAILS.get(key, []) if now - t < WINDOW]
    if len(recent) >= MAX_FAILS: raise HTTPException(429, "Too many failed attempts. Try again in a few minutes.")
    try: ok = security.verify_password(password, user.password_hash)
    except Exception: ok = False
    if not ok:
        _FAILS[key] = recent + [now]; raise HTTPException(403, "Password is incorrect")
    _FAILS.pop(key, None)


def _revoke_all(db: Session, user_id: str) -> int:
    n = 0
    for s in db.scalars(select(m.RefreshSession).where(m.RefreshSession.user_id == user_id, m.RefreshSession.revoked_at.is_(None))):
        s.revoked_at = _NOW(); n += 1
    db.commit(); return n


class ChangePw(BaseModel):
    current_password: str; new_password: str = Field(min_length=10, max_length=200)


@router.post("/auth/change-password")
def change_password(b: ChangePw, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    _check_password(user, b.current_password)
    if b.new_password == b.current_password: raise HTTPException(422, "Choose a new password that is different from the current one")
    user.password_hash = security.hash_password(b.new_password); db.commit()
    ended = _revoke_all(db, user.id); audit(db, user, "account:change-password")
    return {"ok": True, "sessions_ended": ended, "note": "All sessions were signed out. Log in again with the new password."}


@router.get("/auth/sessions")
def sessions(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    now = _NOW(); out = []
    for s in db.scalars(select(m.RefreshSession).where(m.RefreshSession.user_id == user.id, m.RefreshSession.revoked_at.is_(None)).order_by(m.RefreshSession.expires_at.desc())):
        exp = s.expires_at if s.expires_at.tzinfo else s.expires_at.replace(tzinfo=dt.timezone.utc)
        if exp > now: out.append({"id": s.id, "last_active_approx": exp - dt.timedelta(days=REFRESH_DAYS), "expires_at": exp})
    return {"active_sessions": out, "note": "Each refresh renews a session, so 'last active' is approximate."}


@router.post("/auth/logout-all")
def logout_all(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    n = _revoke_all(db, user.id); audit(db, user, "account:logout-all")
    return {"sessions_ended": n, "note": "Signed-in devices stop working once their short-lived access token expires (about 15 minutes at most)."}


_WHAT = {"read:allergies": "Viewed your allergies", "read:diagnoses": "Viewed your medical history", "read:prescriptions": "Viewed your medication history",
         "medication-safety": "Ran a medication safety check on your record", "read:lab-reports": "Viewed your lab reports", "read:shared-lab-report": "Opened a lab report you shared",
         "prescribe": "Wrote a prescription for you", "prescription-check": "Ran a prescription safety check on your record", "lab:issue-report": "Issued a lab report to you"}


@router.get("/patients/{patient_id}/access-log")
def access_log(patient_id: str, limit: int = 100, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    """Who (other than you) touched your record, from the audit log. Owner only."""
    authorize_patient(patient_id, user, db, write=True)
    rows = db.execute(select(m.AuditLog, m.User).outerjoin(m.User, m.User.id == m.AuditLog.actor_id)
                      .where(m.AuditLog.patient_id == patient_id, m.AuditLog.actor_id != patient_id).order_by(m.AuditLog.at.desc()).limit(min(max(limit, 1), 500))).all()
    return {"entries": [{"at": a.at, "who": (u.full_name if u else "Unknown"), "role": (u.role if u else None), "what": _WHAT.get(a.action, a.action), "action": a.action} for a, u in rows],
            "note": "Shows access by other people (doctors, labs, admins). Your own activity is not listed. Only actions the system recorded are shown."}


@router.post("/patients/{patient_id}/revoke-all-sharing")
def revoke_all(patient_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(patient_id, user, db, write=True); now = _NOW(); c = s = 0
    for x in db.scalars(select(m.Consent).where(m.Consent.patient_id == patient_id, m.Consent.revoked_at.is_(None))): x.revoked_at = now; c += 1
    for x in db.scalars(select(m.LabShare).where(m.LabShare.patient_id == patient_id, m.LabShare.revoked_at.is_(None))): x.revoked_at = now; s += 1
    db.commit(); audit(db, user, "consent:revoke-all", patient_id)
    return {"record_shares_revoked": c, "lab_report_shares_revoked": s}


@router.get("/me/export")
def export_me(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    """Everything the system holds about the signed-in user, as JSON (a PDF export is not built yet)."""
    def rows(model, col): return [_out(r) for r in db.scalars(select(model).where(col == user.id))]
    data = {"exported_at": _NOW(), "format": "healthvault-export-v1",
            "account": {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role, "created_at": user.created_at},
            "allergies": rows(m.Allergy, m.Allergy.patient_id), "diagnoses": rows(m.Diagnosis, m.Diagnosis.patient_id),
            "prescriptions": rows(m.Prescription, m.Prescription.patient_id), "consents_given": rows(m.Consent, m.Consent.patient_id),
            "appointments": [_out(a) for a in db.scalars(select(m.Appointment).where((m.Appointment.patient_id == user.id) | (m.Appointment.doctor_id == user.id)))],
            "lab_bookings": rows(m.LabBooking, m.LabBooking.patient_id), "lab_reports": rows(m.LabReport, m.LabReport.patient_id),
            "access_log_entries_about_you": [{"at": a.at, "actor_id": a.actor_id, "action": a.action} for a in db.scalars(select(m.AuditLog).where(m.AuditLog.patient_id == user.id).order_by(m.AuditLog.at.desc()).limit(1000))]}
    audit(db, user, "account:export")
    return JSONResponse(jsonable_encoder(data), headers={"Content-Disposition": 'attachment; filename="healthvault-export.json"'})


class DeleteIn(BaseModel):
    password: str; confirm: str


@router.delete("/me")
def delete_me(b: DeleteIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "patient": raise HTTPException(403, "Doctor, lab and admin accounts are closed by an administrator, because clinical and verification records must be kept. Contact support.")
    if b.confirm != "DELETE": raise HTTPException(422, 'Type DELETE to confirm')
    _check_password(user, b.password); uid = user.id; res = {"erased": {}, "retained_anonymised": {}}
    def purge(model, label, extra=None):
        cond = [model.patient_id == uid] + ([extra] if extra is not None else [])
        n = db.execute(delete(model).where(*cond)).rowcount; res["erased"][label] = n
    keep = lambda model: len(db.scalars(select(model.id).where(model.patient_id == uid)).all())
    # shares and consents
    db.execute(delete(m.LabShare).where(m.LabShare.patient_id == uid)); purge(m.Consent, "consents")
    # records: patient-entered erased, clinician-confirmed retained
    for model, label in ((m.Allergy, "allergies"), (m.Diagnosis, "diagnoses"), (m.Prescription, "prescriptions")):
        purge(model, label, model.provenance != "clinician_confirmed"); res["retained_anonymised"][label] = keep(model)
    # lab reports: patient-uploaded erased, lab-issued retained
    purge(m.LabReport, "lab_reports", m.LabReport.provenance != "lab_issued"); res["retained_anonymised"]["lab_reports"] = keep(m.LabReport)
    # bookings: open ones are cancelled, finished/cancelled ones retained
    for model, label in ((m.Appointment, "appointments"), (m.LabBooking, "lab_bookings")):
        c = 0
        for x in db.scalars(select(model).where(model.patient_id == uid, model.status == "booked")): x.status = "cancelled"; c += 1
        res["erased"][label + "_cancelled"] = c; res["retained_anonymised"][label] = keep(model)
    db.execute(delete(m.RefreshSession).where(m.RefreshSession.user_id == uid))
    user.email = f"deleted-{uid}@deleted.invalid"; user.full_name = "Deleted user"; user.password_hash = security.hash_password(secrets.token_urlsafe(32))
    db.add(m.AuditLog(actor_id=uid, action="account:delete", patient_id=uid)); db.commit()
    res["note"] = "Account anonymised and signed out. Audit log entries are kept. See the retention policy."
    return res
