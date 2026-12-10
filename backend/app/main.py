import datetime as dt, jwt
import time, hashlib, secrets
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.exc import IntegrityError
from fastapi.responses import JSONResponse
from collections import defaultdict, deque
from sqlalchemy import select, or_, cast, String
from sqlalchemy.orm import Session
from . import models as m, security, safety, triage, config, guidance
from .db import Base, engine, get_db

app = FastAPI(title="HealthVault API", description="Rule-based decision-support prototype. No AI/LLM is used. Not clinically validated.")
import os
from fastapi.middleware.cors import CORSMiddleware

# ---------- security headers, global rate limit, health ----------
_HITS: dict[str, deque] = defaultdict(deque)
@app.middleware("http")
async def hv_middleware(request: Request, call_next):
    if config.RATE_LIMIT_PER_MIN > 0 and request.url.path not in ("/health", "/ready"):
        ip = request.client.host if request.client else "?"; now = time.time(); q = _HITS[ip]
        while q and now - q[0] > 60: q.popleft()
        if len(q) >= config.RATE_LIMIT_PER_MIN:
            return JSONResponse({"detail": "Too many requests. Slow down and try again shortly."}, status_code=429, headers={"Retry-After": "60"})
        q.append(now)
        if len(_HITS) > 20000: _HITS.clear()
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff"); resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "no-referrer"); resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path not in ("/docs", "/redoc", "/openapi.json"):
        resp.headers.setdefault("Cache-Control", "no-store"); resp.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    if config.IS_PRODUCTION_LIKE: resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return resp
@app.get("/health", tags=["ops"])
def health(): return {"status": "ok"}
@app.get("/ready", tags=["ops"])
def ready(db: Session = Depends(get_db)):
    try: db.execute(select(1))
    except Exception: return JSONResponse({"status": "database unavailable"}, status_code=503)
    return {"status": "ready"}

app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])
Base.metadata.create_all(engine)  # use Alembic migrations for Postgres deployments

# ---------- auth ----------
class Register(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=10)
    full_name: str = Field(min_length=1, max_length=200)
    role: str = Field(pattern="^(patient|doctor)$")  # admins are never self-registered
class Login(BaseModel):
    email: str; password: str

def current_user(authorization: str = Header(None), db: Session = Depends(get_db)) -> m.User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Not authenticated")
    try: claims = security.decode_token(authorization[7:])
    except jwt.PyJWTError: raise HTTPException(401, "Invalid or expired token")
    u = db.get(m.User, claims["sub"])
    if not u or u.email.endswith("@deleted.invalid"): raise HTTPException(401, "Unknown user")
    return u

def audit(db, actor, action, patient_id=None):
    db.add(m.AuditLog(actor_id=actor.id, action=action, patient_id=patient_id)); db.commit()

def authorize_patient(patient_id: str, user: m.User, db: Session, write=False) -> None:
    """Backend authorization: owner always; doctor only with active consent (read-only); admins get NO clinical access."""
    if user.id == patient_id: return
    if user.role == "doctor" and not write:
        c = db.scalar(select(m.Consent).where(m.Consent.patient_id == patient_id, m.Consent.doctor_id == user.id, m.Consent.revoked_at.is_(None)))
        if c: return
    raise HTTPException(404, "Not found")  # 404 avoids confirming that other IDs exist

@app.post("/auth/register", status_code=201)
def register(b: Register, db: Session = Depends(get_db)):
    if db.scalar(select(m.User).where(m.User.email == b.email.lower())): raise HTTPException(409, "Email already registered")
    u = m.User(email=b.email.lower(), password_hash=security.hash_password(b.password), role=b.role, full_name=b.full_name)
    db.add(u)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, "Email already registered")
    return {"id": u.id, "role": u.role}
REFRESH_DAYS = 7
def _h(t: str) -> str: return hashlib.sha256(t.encode()).hexdigest()
def _new_refresh(db: Session, user_id: str) -> str:
    t = secrets.token_urlsafe(32)
    db.add(m.RefreshSession(user_id=user_id, token_hash=_h(t), expires_at=dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=REFRESH_DAYS))); db.commit()
    return t
class RefreshIn(BaseModel):
    refresh_token: str
@app.post("/auth/refresh")
def refresh(b: RefreshIn, db: Session = Depends(get_db)):
    s = db.scalar(select(m.RefreshSession).where(m.RefreshSession.token_hash == _h(b.refresh_token)))
    now = dt.datetime.now(dt.timezone.utc)
    if not s: raise HTTPException(401, "Invalid session")
    if s.revoked_at is not None:  # reuse of a rotated token: assume theft, end every session for this user
        for x in db.scalars(select(m.RefreshSession).where(m.RefreshSession.user_id == s.user_id, m.RefreshSession.revoked_at.is_(None))): x.revoked_at = now
        db.commit(); raise HTTPException(401, "Session revoked")
    exp = s.expires_at if s.expires_at.tzinfo else s.expires_at.replace(tzinfo=dt.timezone.utc)
    if exp < now: raise HTTPException(401, "Session expired")
    s.revoked_at = now; db.commit()
    u = db.get(m.User, s.user_id)
    return {"access_token": security.make_token(u.id, u.role), "refresh_token": _new_refresh(db, u.id), "token_type": "bearer"}
@app.post("/auth/logout", status_code=204)
def logout(b: RefreshIn, db: Session = Depends(get_db)):
    s = db.scalar(select(m.RefreshSession).where(m.RefreshSession.token_hash == _h(b.refresh_token)))
    if s and s.revoked_at is None: s.revoked_at = dt.datetime.now(dt.timezone.utc); db.commit()

_FAILS: dict[str, list[float]] = {}  # in-memory; use Redis or similar behind multiple workers
MAX_FAILS, WINDOW = 5, 300
_DUMMY_HASH = security.hash_password("not-a-real-password")
@app.post("/auth/login")
def login(b: Login, request: Request, db: Session = Depends(get_db)):
    em = b.email.lower(); key = f"{request.client.host if request.client else '?'}|{em}"; ekey = f"email|{em}"; now = time.time()
    recent = [t for t in _FAILS.get(key, []) if now - t < WINDOW]; erecent = [t for t in _FAILS.get(ekey, []) if now - t < WINDOW]
    if len(recent) >= MAX_FAILS or len(erecent) >= MAX_FAILS * 3: raise HTTPException(429, "Too many failed attempts. Try again in a few minutes.")
    u = db.scalar(select(m.User).where(m.User.email == em))
    try: ok = security.verify_password(b.password, u.password_hash if u else _DUMMY_HASH)   # always do the hashing work: no timing hint that an email exists
    except Exception: ok = False
    if not u or not ok or u.email.endswith("@deleted.invalid"):
        _FAILS[key] = recent + [now]; _FAILS[ekey] = erecent + [now]; raise HTTPException(401, "Invalid credentials")
    _FAILS.pop(key, None); _FAILS.pop(ekey, None)
    refresh = _new_refresh(db, u.id)
    return {"access_token": security.make_token(u.id, u.role), "token_type": "bearer", "refresh_token": refresh, "user_id": u.id, "role": u.role, "full_name": u.full_name}

# ---------- records ----------
class AllergyIn(BaseModel):
    substance: str = Field(min_length=1, max_length=200); severity: str = Field("unknown", pattern="^(mild|moderate|severe|unknown)$"); reaction: str | None = None
class DiagnosisIn(BaseModel):
    name: str = Field(min_length=1, max_length=200); notes: str | None = None
class PrescriptionIn(BaseModel):
    # Either pick a medicine from the list (drug_id; the server then fills in the canonical name and ingredients and ignores any client-typed name)
    # or, for a PATIENT's own history only, give a free-text name (never checked by ingredient, shown as unchecked in safety checks).
    drug_id: str | None = Field(None, max_length=60); medication: str | None = Field(None, max_length=200); reason: str | None = None; dosage: str | None = None
    start_date: dt.date | None = None; end_date: dt.date | None = None; prescribed_by_clinician: bool = False
    reported_effect: str | None = None; side_effects: str | None = None
    @model_validator(mode="after")
    def check_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date: raise ValueError("end_date cannot be before start_date")
        if not self.drug_id and not (self.medication or "").strip(): raise ValueError("Pick a medicine from the list, or type its name")
        return self

def resolve_medicine(db, drug_id: str | None, typed: str | None) -> dict:
    """-> {"drug_id", "medication", "ingredients"}. A list pick is authoritative: name and ingredients come from the medicine list, not from the client."""
    from . import drugs as _drugs
    if drug_id:
        d = _drugs.get_drug(db, drug_id); return {"drug_id": d.id, "medication": d.name, "ingredients": d.ingredients or []}
    return {"drug_id": None, "medication": (typed or "").strip(), "ingredients": None}
def med_spec(p) -> dict: return {"name": p.medication, "ingredients": p.ingredients}   # input shape for safety.check()
def _out(r): return {c.name: getattr(r, c.name) for c in r.__table__.columns}
def _active(model, patient_id): return select(model).where(model.patient_id == patient_id, model.superseded_at.is_(None))

for path, Model, Schema in [("allergies", m.Allergy, AllergyIn), ("diagnoses", m.Diagnosis, DiagnosisIn), ("prescriptions", m.Prescription, PrescriptionIn)]:
    def make(path=path, Model=Model, Schema=Schema):
        @app.get(f"/patients/{{patient_id}}/{path}", name=f"list_{path}")
        def list_(patient_id: str, q: str | None = None, include_history: bool = False, limit: int = 50, offset: int = 0,
                  user: m.User = Depends(current_user), db: Session = Depends(get_db)):
            authorize_patient(patient_id, user, db); audit(db, user, f"read:{path}", patient_id)
            stmt = select(Model).where(Model.patient_id == patient_id) if include_history else _active(Model, patient_id)
            if q and hasattr(Model, "medication"): stmt = stmt.where(or_(Model.medication.icontains(q, autoescape=True), cast(Model.ingredients, String).icontains(q, autoescape=True)))   # name OR any listed ingredient
            rows = [_out(r) for r in db.scalars(stmt.limit(min(limit, 200)).offset(offset))]
            if path == "prescriptions":
                names = {u.id: u.full_name for u in db.scalars(select(m.User).where(m.User.id.in_({r["prescriber_id"] for r in rows if r.get("prescriber_id")})))} if rows else {}
                for r in rows: r["prescriber_name"] = names.get(r.get("prescriber_id"))
            return rows
        @app.post(f"/patients/{{patient_id}}/{path}", status_code=201, name=f"create_{path}")
        def create_(patient_id: str, body: Schema, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
            authorize_patient(patient_id, user, db, write=True)
            data = body.model_dump()
            if path == "prescriptions": data.update(resolve_medicine(db, data.get("drug_id"), data.get("medication")))
            r = Model(patient_id=patient_id, provenance="patient_reported", verified=False, **data)
            db.add(r); db.commit(); audit(db, user, f"create:{path}", patient_id); return _out(r)
        @app.delete(f"/patients/{{patient_id}}/{path}/{{rec_id}}", status_code=204, name=f"delete_{path}")
        def delete_(patient_id: str, rec_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
            authorize_patient(patient_id, user, db, write=True)
            r = db.get(Model, rec_id)
            if not r or r.patient_id != patient_id: raise HTTPException(404, "Not found")
            if r.provenance == "clinician_confirmed": raise HTTPException(403, "Clinician-confirmed entries can't be removed here. Ask the clinician to update them.")
            r.superseded_at = dt.datetime.now(dt.timezone.utc); db.commit(); audit(db, user, f"retire:{path}", patient_id)  # soft: history kept
    make()

# ---------- consent ----------
@app.post("/patients/{patient_id}/consents/{doctor_id}", status_code=201)
def grant(patient_id: str, doctor_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(patient_id, user, db, write=True)
    d = db.get(m.User, doctor_id)
    if not d or d.role != "doctor": raise HTTPException(404, "Doctor not found")
    c = db.scalar(select(m.Consent).where(m.Consent.patient_id == patient_id, m.Consent.doctor_id == doctor_id, m.Consent.revoked_at.is_(None)))
    if c: return {"id": c.id}   # already shared: do not create a duplicate grant
    c = m.Consent(patient_id=patient_id, doctor_id=doctor_id); db.add(c); db.commit(); audit(db, user, "consent:grant", patient_id)
    return {"id": c.id}
@app.delete("/patients/{patient_id}/consents/{doctor_id}", status_code=204)
def revoke(patient_id: str, doctor_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(patient_id, user, db, write=True)
    for c in db.scalars(select(m.Consent).where(m.Consent.patient_id == patient_id, m.Consent.doctor_id == doctor_id, m.Consent.revoked_at.is_(None))):
        c.revoked_at = dt.datetime.now(dt.timezone.utc)
    db.commit(); audit(db, user, "consent:revoke", patient_id)

@app.get("/patients/{patient_id}/consents")
def list_consents(patient_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(patient_id, user, db, write=True)  # owner only
    rows = db.execute(select(m.Consent, m.User).join(m.User, m.User.id == m.Consent.doctor_id)
                      .where(m.Consent.patient_id == patient_id, m.Consent.revoked_at.is_(None))).all()
    return [{"doctor_id": u.id, "doctor_name": u.full_name, "granted_at": c.granted_at} for c, u in rows]

@app.get("/doctors/me/patients")
def my_patients(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "doctor": raise HTTPException(403, "Doctors only")
    rows = db.execute(select(m.Consent, m.User).join(m.User, m.User.id == m.Consent.patient_id)
                      .where(m.Consent.doctor_id == user.id, m.Consent.revoked_at.is_(None))).all()
    return [{"patient_id": u.id, "name": u.full_name, "shared_since": c.granted_at} for c, u in rows]

# ---------- medication safety ----------
class SafetyIn(BaseModel):
    medication: str | None = Field(None, max_length=200); drug_id: str | None = Field(None, max_length=60)
    @model_validator(mode="after")
    def need_one(self):
        if not self.drug_id and not (self.medication or "").strip(): raise ValueError("Pick a medicine from the list, or type its name")
        return self
@app.post("/patients/{patient_id}/medication-safety")
def med_safety(patient_id: str, b: SafetyIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(patient_id, user, db)
    allergies = [a.substance for a in db.scalars(_active(m.Allergy, patient_id))]
    active = [med_spec(p) for p in db.scalars(_active(m.Prescription, patient_id)) if p.end_date is None or p.end_date >= config.clinic_today()]
    adverse = [med_spec(p) for p in db.scalars(_active(m.Prescription, patient_id)) if p.side_effects]
    audit(db, user, "medication-safety", patient_id)
    cand = resolve_medicine(db, b.drug_id, b.medication)
    res = safety.check({"name": cand["medication"], "ingredients": cand["ingredients"]}, allergies, active, adverse)
    res["inputs_considered"] = {"allergies_on_file": len(allergies), "active_medications": len(active)}
    if not allergies: res["warnings"].append({"type": "no_allergy_data", "severity": "unknown", "match": "uncertain", "reason": "No allergies recorded. This may mean none OR that none were entered.", "source": "patient record"})
    return res

# ---------- symptom assessment ----------
class SymptomIn(BaseModel):
    main_symptom: str = Field(min_length=1, max_length=1000); duration: str | None = None
    severity: int | None = Field(None, ge=1, le=10); associated: list[str] = []
NOT_DX = "This is not a diagnosis. It is general information to help you decide on next steps."
@app.post("/patients/{patient_id}/symptom-assessment")
def symptoms(patient_id: str, b: SymptomIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    authorize_patient(patient_id, user, db, write=True)
    flags = triage.check_emergency(" ".join([b.main_symptom, *b.associated]))
    audit(db, user, "symptom-assessment", patient_id)
    if flags:  # deterministic rule; short-circuits everything else
        return {"emergency": True, "red_flags": flags, "guidance": "Your symptoms may be an emergency. Call your local emergency number or go to the nearest emergency department now. Do not wait for further analysis.", "disclaimer": NOT_DX}
    missing = [x for x in ("duration", "severity") if getattr(b, x) is None]
    # No diagnosis, no probabilities. Everything below is generic and traceable to a named rule.
    # CONTENT STATUS: the wording of these rules has NOT been clinically reviewed (see docs/CLINICAL_SAFETY.md once written).
    history = [d.name for d in db.scalars(select(m.Diagnosis).where(m.Diagnosis.patient_id == patient_id, m.Diagnosis.superseded_at.is_(None)))]
    g = guidance.assess(db, b.main_symptom, b.associated, b.duration, b.severity, history)
    return {**g, "emergency": False, "summary": f"Reported: {b.main_symptom}" + (f" for {b.duration}" if b.duration else ""),
            "missing_information": missing,
            "warning_signs": ["Seek urgent care for chest pain, trouble breathing, confusion, severe bleeding or rapid worsening."] + [f"{a['area']}: {a['urgent_if']}." for a in g["areas"]],
            "rules_applied": [{"id": "SG-WEIGHTED-ROUTING", "description": "Weighted symptom terms choose up to three body areas; severity, duration and history set urgency.", "triggered": True},
                              {"id": "SG-EMERGENCY-REDFLAGS", "description": "Emergency keyword rules; none matched.", "triggered": False}],
            "content_status": {"reviewed": False, "reviewer": None, "last_reviewed": None, "source": None,
                               "note": "This guidance text was written by the developers and has not been clinically reviewed. Suggestions are keyword-based routing."},
            "disclaimer": NOT_DX}

from . import doctors, clinical  # noqa: E402  (routers import current_user from this module)
app.include_router(doctors.router); app.include_router(clinical.router)
from . import account, drugs  # noqa: E402
from . import dashboards  # noqa: E402
app.include_router(dashboards.router); app.include_router(account.router); app.include_router(drugs.router)
