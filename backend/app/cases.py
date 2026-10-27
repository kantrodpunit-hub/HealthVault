from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import models as m
from .db import get_db
from .main import current_user

router = APIRouter(tags=["cases"])
LIMITS = ["Informational only; similar cases do not show the same treatment will work for you.",
          "Cases are not matched on severity or full clinical context.", "Outcomes may be self-reported or incomplete."]

@router.get("/similar-cases")
def similar(symptom: str | None = None, diagnosis: str | None = None, age_band: str | None = None,
            limit: int = Query(10, le=25), user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    s = select(m.CaseSummary)
    if symptom: s = s.where(m.CaseSummary.symptoms.ilike(f"%{symptom}%"))
    if diagnosis: s = s.where(m.CaseSummary.diagnosis.ilike(f"%{diagnosis}%"))
    results = []
    for i, c in enumerate(db.scalars(s.limit(limit * 3)), 1):
        sim, diff = [], []
        if symptom and symptom.lower() in c.symptoms.lower(): sim.append("symptom")
        if diagnosis and c.diagnosis and diagnosis.lower() in c.diagnosis.lower(): sim.append("diagnosis")
        if age_band:
            (sim if age_band == c.age_band else diff).append(f"age band ({c.age_band})")
        results.append({"case_ref": f"case-{i}",   # opaque per-response label; real record IDs are never exposed
            "summary": f"{c.age_band}-year-old presenting with {c.symptoms}" + (f"; diagnosis: {c.diagnosis}" if c.diagnosis else ""),
            "history": c.history, "treatment_used": c.treatment, "recorded_outcome": c.outcome,
            "followup_months": c.followup_months, "similarities": sim, "differences": diff,
            "provenance": c.provenance, "limitations": LIMITS})
        if len(results) >= limit: break
    return {"count": len(results), "disclaimer": LIMITS[0], "results": results}
