import math
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import models as m
from .db import get_db
from .main import current_user

router = APIRouter(tags=["doctors"])
MIN_KNOWN_CASES = 30          # below this, outcome data is suppressed from ranking
MIN_OBSERVATION_MONTHS = 6
WEIGHTS = {"specialty_match": 40, "verified_credentials": 25, "accepting_patients": 10, "outcome_lower_bound": 25}

def wilson(k: int, n: int, z: float = 1.96):
    if n == 0: return None
    p = k / n; d = 1 + z * z / n
    c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)

def outcome_view(s: m.OutcomeStat):
    known = s.n_recovered + s.n_improved + s.n_ongoing
    ci = wilson(s.n_recovered + s.n_improved, known)
    ok = known >= MIN_KNOWN_CASES and s.observation_months >= MIN_OBSERVATION_MONTHS
    return {"condition": s.condition, "definition": "Share of cases with a known outcome that ended recovered or improved. Not adjusted for case severity.",
        "sample_known_outcomes": known, "unknown_outcomes": s.n_unknown, "observation_months": s.observation_months,
        "breakdown": {"recovered": s.n_recovered, "improved": s.n_improved, "ongoing": s.n_ongoing, "unknown": s.n_unknown},
        "rate": round((s.n_recovered + s.n_improved) / known, 3) if ok else None,
        "ci95": [round(x, 3) for x in ci] if (ok and ci) else None,
        "sufficient_data": ok, "suppressed_reason": None if ok else f"Needs >= {MIN_KNOWN_CASES} known outcomes and >= {MIN_OBSERVATION_MONTHS} months observation",
        "synthetic_demo_data": s.is_synthetic}

def profile_view(u: m.User, p: m.DoctorProfile):
    return {"doctor_id": u.id, "name": u.full_name, "specialty": p.specialty, "qualifications": p.qualifications,
            "years_experience": p.years_experience, "location": p.location, "affiliation": p.affiliation,
            "accepting_patients": p.accepting_patients, "work_start": p.work_start, "work_end": p.work_end, "workdays": p.workdays, "slot_minutes": p.slot_minutes, "credentials_verified": p.credentials_verified,
            "synthetic_demo_profile": p.is_synthetic}

class ProfileIn(BaseModel):
    specialty: str = Field(min_length=1, max_length=100); qualifications: str | None = None
    years_experience: int | None = Field(None, ge=0, le=70); location: str | None = None
    affiliation: str | None = None; accepting_patients: bool = True
    work_start: str = Field("09:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$"); work_end: str = Field("17:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    workdays: str = Field("0,1,2,3,4", pattern=r"^[0-6](,[0-6])*$"); slot_minutes: int = Field(30, ge=10, le=120)
    @model_validator(mode="after")
    def check_hours(self):
        if self.work_end <= self.work_start: raise ValueError("work_end must be after work_start")
        return self

@router.put("/doctors/me/profile")
def upsert_profile(b: ProfileIn, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "doctor": raise HTTPException(403, "Doctors only")
    p = db.get(m.DoctorProfile, user.id)
    if p:
        for k, v in b.model_dump().items(): setattr(p, k, v)   # credentials_verified deliberately not settable here
    else:
        p = m.DoctorProfile(user_id=user.id, **b.model_dump()); db.add(p)
    db.commit(); return profile_view(user, p)

@router.patch("/admin/doctors/{doctor_id}/verify")
def verify(doctor_id: str, verified: bool = True, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "admin": raise HTTPException(403, "Admins only")
    p = db.get(m.DoctorProfile, doctor_id)
    if not p: raise HTTPException(404, "Not found")
    p.credentials_verified = verified; db.commit()
    db.add(m.AuditLog(actor_id=user.id, action=f"doctor:verify={verified}", patient_id=None)); db.commit()
    return {"doctor_id": doctor_id, "credentials_verified": verified}

@router.get("/doctors")
def search(specialty: str | None = None, location: str | None = None, accepting: bool | None = None,
           min_experience: int | None = Query(None, ge=0), limit: int = Query(20, le=100), offset: int = 0,
           user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    s = select(m.User, m.DoctorProfile).join(m.DoctorProfile, m.DoctorProfile.user_id == m.User.id)
    if specialty: s = s.where(m.DoctorProfile.specialty.ilike(f"%{specialty}%"))
    if location: s = s.where(m.DoctorProfile.location.ilike(f"%{location}%"))
    if accepting is not None: s = s.where(m.DoctorProfile.accepting_patients == accepting)
    if min_experience is not None: s = s.where(m.DoctorProfile.years_experience >= min_experience)
    return [profile_view(u, p) for u, p in db.execute(s.limit(limit).offset(offset))]

@router.get("/doctors/{doctor_id}")
def detail(doctor_id: str, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    u, p = db.get(m.User, doctor_id), db.get(m.DoctorProfile, doctor_id)
    if not u or not p: raise HTTPException(404, "Not found")
    stats = db.scalars(select(m.OutcomeStat).where(m.OutcomeStat.doctor_id == doctor_id))
    return {**profile_view(u, p), "outcomes": [outcome_view(s) for s in stats]}

@router.get("/doctors-ranking")
def ranking(specialty: str, condition: str | None = None, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    """Transparent, component-wise score. Outcome data counts ONLY when sample/observation thresholds are met and a condition is given."""
    rows = db.execute(select(m.User, m.DoctorProfile).join(m.DoctorProfile, m.DoctorProfile.user_id == m.User.id)
                      .where(m.DoctorProfile.specialty.ilike(specialty))).all()
    out = []
    for u, p in rows:
        comp = {"specialty_match": WEIGHTS["specialty_match"], "verified_credentials": WEIGHTS["verified_credentials"] if p.credentials_verified else 0,
                "accepting_patients": WEIGHTS["accepting_patients"] if p.accepting_patients else 0, "outcome_lower_bound": 0}
        ov = None
        if condition:
            st = db.scalar(select(m.OutcomeStat).where(m.OutcomeStat.doctor_id == u.id, m.OutcomeStat.condition.ilike(condition)))
            if st:
                ov = outcome_view(st)
                if ov["sufficient_data"]: comp["outcome_lower_bound"] = round(WEIGHTS["outcome_lower_bound"] * ov["ci95"][0], 2)
        out.append({**profile_view(u, p), "score": round(sum(comp.values()), 2), "score_components": comp,
                    "outcome": ov, "outcome_used_in_score": bool(ov and ov["sufficient_data"])})
    out.sort(key=lambda r: r["score"], reverse=True)
    synthetic = any(r["synthetic_demo_profile"] for r in out)
    return {"weights": WEIGHTS, "method": "Weighted sum; outcome term uses the lower 95% Wilson bound so small samples cannot outrank large ones. Not severity-adjusted.",
            "synthetic_demo_data": synthetic, "results": out}
