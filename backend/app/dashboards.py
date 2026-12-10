import datetime as dt
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from . import models as m, config, catalog
from .db import get_db
from .main import current_user
router = APIRouter(tags=["dashboards"])
def _utc(d): return d.replace(tzinfo=None) if d.tzinfo is None else d.astimezone(dt.timezone.utc).replace(tzinfo=None)
@router.get("/lab/dashboard")
def lab_dashboard(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    staff = db.get(m.LabStaff, user.id) if user.role == "lab" else None
    if not staff: raise HTTPException(403, "Lab staff only")
    rows = list(db.scalars(select(m.LabBooking).where(m.LabBooking.lab_id == staff.lab_id)))
    hours = []
    q = select(m.LabReport.created_at, m.LabCollection.collected_at).join(m.LabCollection, m.LabCollection.booking_id == m.LabReport.booking_id).where(m.LabReport.lab_id == staff.lab_id)
    for reported, collected in db.execute(q): hours.append((_utc(reported) - _utc(collected)).total_seconds() / 3600)
    return {"awaiting_sample": sum(r.status == "booked" for r in rows), "awaiting_report": sum(r.status == "sample_collected" for r in rows),
            "completed": sum(r.status == "completed" for r in rows), "timed_reports": len(hours),
            "avg_turnaround_hours": round(sum(hours) / len(hours), 1) if hours else None, "slowest_hours": round(max(hours), 1) if hours else None}
@router.get("/admin/overview")
def admin_overview(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "admin": raise HTTPException(403, "Admins only")
    def count(model, *w): return db.scalar(select(func.count()).select_from(model).where(*w))
    return {"Patients": count(m.User, m.User.role == "patient"), "Doctors": count(m.DoctorProfile),
            "Doctors awaiting verification": count(m.DoctorProfile, m.DoctorProfile.credentials_verified.is_(False)),
            "Labs": count(m.Lab), "Appointments": count(m.Appointment), "Lab bookings": count(m.LabBooking), "Lab reports": count(m.LabReport)}
@router.get("/labs-compare")
def compare(tests: list[str] = Query(...), user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    want = list(dict.fromkeys(tests))
    if any(t not in catalog.LAB_TEST_BY_ID for t in want): raise HTTPException(422, "Unknown test")
    price = {(p.lab_id, p.test_id): p.price for p in db.scalars(select(m.LabPrice))}
    out = []
    for l in db.scalars(select(m.Lab)):
        have = [t for t in want if t in l.test_ids]
        if not have: continue
        missing = [catalog.LAB_TEST_BY_ID[t]["name"] for t in want if t not in have]
        priced = all((l.id, t) in price for t in have)
        out.append({"id": l.id, "name": l.name, "city": l.city, "home_collection": l.home_collection, "missing": missing,
                    "total": sum(price[l.id, t] for t in have) if priced else None})
    return sorted(out, key=lambda x: (len(x["missing"]), x["total"] is None, x["total"] or 0))
