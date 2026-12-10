"""Seed clearly labelled SYNTHETIC demo data. Refuses to run outside APP_ENV=development.
Usage: python seed.py [--reset]"""
import sys
from app import config, models as m, security
from app.db import Base, engine, SessionLocal
if config.ENV != "development": sys.exit(f"Refusing to seed demo data with APP_ENV={config.ENV}")
KEEP = {"drugs", "drug_sources"}   # the imported medicine list is large and is not demo data: --reset must not wipe it
if "--reset" in sys.argv: Base.metadata.drop_all(engine, tables=[t for t in Base.metadata.sorted_tables if t.name not in KEEP])
Base.metadata.create_all(engine)
db = SessionLocal()
from sqlalchemy import select, func
from pathlib import Path
from app import drugs as _drugs
if not db.scalar(select(func.count()).select_from(m.Drug)):   # no list imported yet -> load the small bundled SAMPLE so the demo works
    _drugs.import_csv(db, Path(__file__).parent / "data" / "sample_drugs.csv", key="sample", label="Bundled SAMPLE list (not the Kaggle data)", is_sample=True)
def _drug(name):
    d = db.scalars(select(m.Drug).where(m.Drug.name_norm.like(name.lower() + "%"))).first()
    return {"drug_id": d.id, "medication": d.name, "ingredients": d.ingredients} if d else {}
def user(email, name, role, pw="demo-password-123"):
    u = m.User(email=email, full_name=name, role=role, password_hash=security.hash_password(pw)); db.add(u); db.flush(); return u
pat = user("demo.patient@example.test", "Demo Patient (synthetic)", "patient")
admin = user("demo.admin@example.test", "Demo Admin (synthetic)", "admin")
db.add_all([m.Allergy(patient_id=pat.id, substance="penicillin", severity="severe", reaction="rash (synthetic)"),
            m.Diagnosis(patient_id=pat.id, name="Hypertension (synthetic)"),
            m.Prescription(patient_id=pat.id, **({"medication": "paracetamol"} | _drug("Crocin 500")), reason="headache", reported_effect="helped", prescribed_by_clinician=False)])
docs = [("Dr. Demo Alder (fictional)", "cardiology", 15, "Demo City", True, 120, 60, 20, 10, 24),
        ("Dr. Demo Birch (fictional)", "cardiology", 6, "Demo City", True, 8, 4, 3, 2, 12),
        ("Dr. Demo Cedar (fictional)", "cardiology", 22, "Demo Town", False, 60, 30, 10, 5, 36)]
for name, spec, yrs, loc, ver, rec, imp, ong, unk, mo in docs:
    d = user(f"{name.split()[2].lower()}@example.test", name, "doctor")
    db.add(m.DoctorProfile(user_id=d.id, specialty=spec, years_experience=yrs, location=loc, credentials_verified=ver,
                           qualifications="Fictional demo profile", is_synthetic=True))
    db.add(m.OutcomeStat(doctor_id=d.id, condition="hypertension", n_recovered=rec, n_improved=imp, n_ongoing=ong, n_unknown=unk, observation_months=mo, is_synthetic=True))
db.add_all([m.CaseSummary(symptoms="recurrent headaches and dizziness", diagnosis="hypertension", age_band="50-59", history="none", treatment="lifestyle changes + ACE inhibitor (synthetic)", outcome="improved", followup_months=12),
            m.CaseSummary(symptoms="sore throat and fever", diagnosis="viral pharyngitis", age_band="20-29", treatment="rest and fluids (synthetic)", outcome="recovered", followup_months=1),
            m.CaseSummary(symptoms="headaches", diagnosis="tension headache", age_band="30-39", treatment="paracetamol and sleep hygiene (synthetic)", outcome="improved", followup_months=3)])
# --- labs, lab staff, an in-app prescription and a shared lab report (all synthetic) ---
import datetime as dt
from app import catalog
ids = [t["id"] for t in catalog.LAB_TESTS]
lab_defs = [("Demo Pathology Lab (fictional)", "Demo City", "12 Sample Road", True, ids), ("Demo Diagnostics Centre (fictional)", "Demo Town", "4 Test Lane", False, ["cbc", "fbs", "hba1c", "lipid", "tsh", "urine"]),
            ("Demo Wellness Labs (fictional)", "Demo City", "7 Placeholder Street", True, ["cbc", "vitd", "b12", "thyroid", "lft", "kft", "ferritin"])]
labs = []
for i, (n, city, addr, home, tests) in enumerate(lab_defs, 1):
    l = m.Lab(name=n, city=city, address=addr, home_collection=home, test_ids=tests, is_synthetic=True); db.add(l); db.flush(); labs.append(l)
    lu = user(f"lab{i}@example.test", f"Lab Technician {i} (synthetic)", "lab"); db.add(m.LabStaff(user_id=lu.id, lab_id=l.id))
alder = db.query(m.User).filter_by(email="alder@example.test").one()
db.add(m.Consent(patient_id=pat.id, doctor_id=alder.id))
db.add(m.Prescription(patient_id=pat.id, provenance="clinician_confirmed", verified=True, **({"medication": "amlodipine"} | _drug("Amlong 5")), dosage="5 mg", frequency="once daily", duration_days=90, reason="hypertension",
                      instructions="Take in the morning. Report ankle swelling.", prescribed_by_clinician=True, prescriber_id=alder.id, start_date=dt.date.today(), end_date=dt.date.today() + dt.timedelta(days=90)))
rep = m.LabReport(patient_id=pat.id, lab_id=labs[0].id, lab_name=labs[0].name, title="Complete blood count (synthetic)", reported_on=dt.date.today() - dt.timedelta(days=3), provenance="lab_issued", verified=True,
    items=[{"test": "Hemoglobin", "value": 11.2, "text_value": None, "unit": "g/dL", "ref_low": 12.0, "ref_high": 15.5, "flag": "low"}, {"test": "WBC", "value": 6.8, "text_value": None, "unit": "10^3/uL", "ref_low": 4.0, "ref_high": 11.0, "flag": "normal"},
           {"test": "Platelets", "value": 250, "text_value": None, "unit": "10^3/uL", "ref_low": 150, "ref_high": 400, "flag": "normal"}])
db.add(rep); db.flush(); db.add(m.LabShare(report_id=rep.id, patient_id=pat.id, doctor_id=alder.id))
db.commit(); print("Seeded synthetic data. Logins (password demo-password-123): demo.patient@, alder@, demo.admin@, lab1@ (all @example.test)")
