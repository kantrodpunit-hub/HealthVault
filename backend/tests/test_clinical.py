import datetime as dt
from conftest import make_user, drug_id
from app import models as m, security, config
from app.db import SessionLocal

def next_weekday(wd=0):
    d = config.clinic_today() + dt.timedelta(days=7); return d + dt.timedelta(days=(wd - d.weekday()) % 7)
def doctor(client, email="d@x.co"):
    d, h = make_user(client, email, "doctor"); client.put("/doctors/me/profile", json={"specialty": "general medicine"}, headers=h); return d, h
def lab_staff(client, tests=("cbc", "hba1c"), home=True):
    with SessionLocal() as db:
        lab = m.Lab(name="Test Lab", city="Pune", home_collection=home, test_ids=list(tests), is_synthetic=True); db.add(lab); db.flush()
        u = m.User(email="lab@x.co", password_hash=security.hash_password("longpassword1"), role="lab", full_name="Lab Tech"); db.add(u); db.flush()
        db.add(m.LabStaff(user_id=u.id, lab_id=lab.id)); db.commit(); lid = lab.id
    t = client.post("/auth/login", json={"email": "lab@x.co", "password": "longpassword1"}).json()
    return lid, {"Authorization": f"Bearer {t['access_token']}"}

# ----- catalog & generic alternatives -----
def test_catalog_brand_search_and_alternatives_do_not_invent_prices(client):
    _, h = make_user(client, "p@x.co")
    r = client.get("/catalog/medicines?q=dolo", headers=h).json()["results"]
    assert r[0]["generic"] == "paracetamol" and r[0]["matched_brand"] == "Dolo" and r[0]["uses"]
    a = client.get("/catalog/medicines/Dolo/alternatives", headers=h).json()
    assert a["generic_name"] == "paracetamol" and a["price_info"] is None and "no live price data" in a["price_note"]
    assert "ibuprofen" not in a["other_medicines_in_same_group"] and "not equivalents" in a["group_note"]
    assert client.get("/catalog/medicines/notadrug/alternatives", headers=h).status_code == 404
    assert any("Hypertension" in d["name"] for d in client.get("/catalog/diagnoses?q=blood pressure", headers=h).json()["results"])
    assert client.get("/catalog/medicines").status_code == 401

def test_brand_names_are_recognised_by_safety_engine(client):
    a, h = make_user(client, "p@x.co"); client.post(f"/patients/{a}/allergies", json={"substance": "ibuprofen"}, headers=h)
    w = client.post(f"/patients/{a}/medication-safety", json={"medication": "Voveran"}, headers=h).json()["warnings"]   # diclofenac brand, same NSAID class
    assert any(x["type"] == "allergy_class" for x in w)

# ----- doctor writes prescription -----
def test_prescribe_requires_consent_and_appears_for_patient(client):
    p, hp = make_user(client, "p@x.co"); d, hd = doctor(client)
    body = {"drug_id": drug_id(client, hd, "Amlong"), "dosage": "5 mg", "frequency": "once daily", "duration_days": 30, "reason": "hypertension"}
    assert client.post(f"/doctors/me/patients/{p}/prescriptions", json=body, headers=hd).status_code == 403
    client.post(f"/patients/{p}/consents/{d}", headers=hp)
    r = client.post(f"/doctors/me/patients/{p}/prescriptions", json=body, headers=hd); assert r.status_code == 201
    mine = client.get(f"/patients/{p}/prescriptions", headers=hp).json()[0]
    assert mine["provenance"] == "clinician_confirmed" and mine["verified"] and mine["prescriber_name"] == "T" and mine["frequency"] == "once daily"
    assert mine["end_date"] == (config.clinic_today() + dt.timedelta(days=30)).isoformat()
    assert client.delete(f"/patients/{p}/prescriptions/{mine['id']}", headers=hp).status_code == 403   # patient can't erase it
    assert client.post(f"/doctors/me/patients/{p}/prescriptions", json=body, headers=hp).status_code == 403   # patients can't prescribe

def test_prescribe_allergy_requires_acknowledgement_and_reason(client):
    p, hp = make_user(client, "p@x.co"); d, hd = doctor(client); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    client.post(f"/patients/{p}/allergies", json={"substance": "penicillin"}, headers=hp)
    body = {"drug_id": drug_id(client, hd, "Mox 500"), "dosage": "500 mg", "frequency": "three times daily", "duration_days": 5}
    r = client.post(f"/doctors/me/patients/{p}/prescriptions", json=body, headers=hd); assert r.status_code == 409
    assert any(w["type"] == "allergy_class" for w in r.json()["detail"]["warnings"])
    assert client.post(f"/doctors/me/patients/{p}/prescriptions", json={**body, "acknowledge_warnings": True}, headers=hd).status_code == 422
    ok = client.post(f"/doctors/me/patients/{p}/prescriptions", json={**body, "acknowledge_warnings": True, "override_reason": "Tolerated before, allergy label doubtful"}, headers=hd)
    assert ok.status_code == 201 and client.get(f"/patients/{p}/prescriptions", headers=hp).json()[0]["override_reason"]

def test_prescribed_medicine_counts_as_active_in_later_safety_checks(client):
    p, hp = make_user(client, "p@x.co"); d, hd = doctor(client); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    client.post(f"/doctors/me/patients/{p}/prescriptions", json={"drug_id": drug_id(client, hd, "Warf"), "dosage": "3 mg", "frequency": "once daily", "duration_days": 60}, headers=hd)
    w = client.post(f"/patients/{p}/medication-safety", json={"medication": "ibuprofen"}, headers=hp).json()["warnings"]
    assert any(x["type"] == "interaction" for x in w)

# ----- appointments -----
def test_appointment_slots_booking_conflicts_and_cancel(client):
    p, hp = make_user(client, "p@x.co"); q, hq = make_user(client, "q@x.co"); d, hd = doctor(client); day = next_weekday(0)
    s = client.get(f"/doctors/{d}/slots?date={day}", headers=hp).json()["slots"]; assert s[0] == "09:00" and len(s) == 16
    assert client.get(f"/doctors/{d}/slots?date={next_weekday(5)}", headers=hp).json()["slots"] == []   # weekend
    start = f"{day}T09:00"; r = client.post("/appointments", json={"doctor_id": d, "start": start, "reason": "checkup"}, headers=hp); assert r.status_code == 201 and r.json()["record_shared"] is False
    assert "09:00" not in client.get(f"/doctors/{d}/slots?date={day}", headers=hq).json()["slots"]
    assert client.post("/appointments", json={"doctor_id": d, "start": start}, headers=hq).status_code == 409
    assert client.post("/appointments", json={"doctor_id": d, "start": f"{day}T09:10"}, headers=hq).status_code == 422
    assert client.post("/appointments", json={"doctor_id": d, "start": f"{config.clinic_today() - dt.timedelta(days=2)}T09:00"}, headers=hq).status_code == 422
    assert client.post("/appointments", json={"doctor_id": d, "start": start}, headers=hd).status_code == 403
    aid = client.get("/appointments", headers=hp).json()[0]["id"]
    assert client.patch(f"/appointments/{aid}", json={"status": "cancelled"}, headers=hq).status_code == 404   # not their appointment
    assert client.patch(f"/appointments/{aid}", json={"status": "cancelled"}, headers=hp).status_code == 200
    assert "09:00" in client.get(f"/doctors/{d}/slots?date={day}", headers=hq).json()["slots"]
    assert client.get("/appointments", headers=hd).json()[0]["patient_name"] == "T"

def test_booking_shares_record_only_when_asked(client):
    p, hp = make_user(client, "p@x.co"); d, hd = doctor(client); day = next_weekday(1)
    client.post("/appointments", json={"doctor_id": d, "start": f"{day}T10:00", "share_record": False}, headers=hp)
    assert client.get("/doctors/me/patients", headers=hd).json() == []
    assert client.post("/appointments", json={"doctor_id": d, "start": f"{day}T10:30", "share_record": True}, headers=hp).json()["record_shared"] is True
    assert len(client.get("/doctors/me/patients", headers=hd).json()) == 1

# ----- labs -----
def test_lab_booking_validation(client):
    p, hp = make_user(client, "p@x.co"); lid, _ = lab_staff(client, home=False); day = (config.clinic_today() + dt.timedelta(days=2)).isoformat()
    base = {"lab_id": lid, "test_ids": ["cbc"], "date": day, "slot": "07:00-09:00"}
    assert client.post("/lab-bookings", json=base, headers=hp).status_code == 201
    assert client.post("/lab-bookings", json={**base, "test_ids": ["lipid"]}, headers=hp).status_code == 422       # not offered
    assert client.post("/lab-bookings", json={**base, "slot": "03:00-04:00"}, headers=hp).status_code == 422
    assert client.post("/lab-bookings", json={**base, "collection_type": "home", "address": "x"}, headers=hp).status_code == 422  # no home collection
    assert client.post("/lab-bookings", json={**base, "date": "2020-01-01"}, headers=hp).status_code == 422

def test_lab_report_flow_flags_sharing_and_privacy(client):
    p, hp = make_user(client, "p@x.co"); o, ho = make_user(client, "o@x.co"); d, hd = doctor(client); d2, hd2 = doctor(client, "d2@x.co"); lid, hl = lab_staff(client)
    day = (config.clinic_today() + dt.timedelta(days=1)).isoformat()
    bid = client.post("/lab-bookings", json={"lab_id": lid, "test_ids": ["cbc"], "date": day, "slot": "09:00-11:00"}, headers=hp).json()["id"]
    assert client.get("/lab-bookings", headers=hl).json()[0]["patient_name"] == "T"
    assert client.post(f"/lab-bookings/{bid}/report", json={"title": "CBC", "items": [{"test": "Hemoglobin", "value": 10.1, "unit": "g/dL", "ref_low": 12, "ref_high": 15}, {"test": "WBC", "value": 7, "ref_low": 4, "ref_high": 11}, {"test": "Note", "text_value": "see comment"}]}, headers=hp).status_code == 403  # patients can't issue
    r = client.post(f"/lab-bookings/{bid}/report", json={"title": "CBC", "items": [{"test": "Hemoglobin", "value": 10.1, "unit": "g/dL", "ref_low": 12, "ref_high": 15}, {"test": "WBC", "value": 7, "ref_low": 4, "ref_high": 11}, {"test": "Note", "text_value": "see comment"}]}, headers=hl)
    assert r.status_code == 201 and client.get("/lab-bookings", headers=hp).json()[0]["status"] == "completed"
    rep = client.get(f"/patients/{p}/lab-reports", headers=hp).json()[0]
    assert [i["flag"] for i in rep["items"]] == ["low", "normal", "unknown"] and rep["abnormal_count"] == 1 and rep["provenance"] == "lab_issued" and rep["verified"]
    assert client.get(f"/patients/{p}/lab-reports", headers=ho).status_code == 404                                  # other patient
    assert client.get(f"/patients/{p}/lab-reports", headers=hd).status_code == 404                                  # doctor without share
    assert client.get("/doctors/me/shared-lab-reports", headers=hd).json() == []
    assert client.post(f"/patients/{p}/lab-reports/{rep['id']}/shares/{d}", headers=hp).status_code == 201
    got = client.get("/doctors/me/shared-lab-reports", headers=hd).json(); assert len(got) == 1 and got[0]["items"][0]["flag"] == "low"
    assert client.get("/doctors/me/shared-lab-reports", headers=hd2).json() == []                                   # a different doctor still sees nothing
    assert client.delete(f"/patients/{p}/lab-reports/{rep['id']}", headers=hp).status_code == 403                  # lab-issued can't be deleted by patient
    client.delete(f"/patients/{p}/lab-reports/{rep['id']}/shares/{d}", headers=hp)
    assert client.get("/doctors/me/shared-lab-reports", headers=hd).json() == []                                    # revoked

def test_patient_can_upload_own_report_and_validation(client):
    p, hp = make_user(client, "p@x.co")
    ok = client.post(f"/patients/{p}/lab-reports", json={"title": "Old report", "lab_name": "City Lab", "items": [{"test": "TSH", "value": 6.2, "unit": "mIU/L", "ref_low": 0.4, "ref_high": 4.0}]}, headers=hp)
    assert ok.status_code == 201
    r = client.get(f"/patients/{p}/lab-reports", headers=hp).json()[0]; assert r["provenance"] == "patient_uploaded" and not r["verified"] and r["items"][0]["flag"] == "high"
    assert client.post(f"/patients/{p}/lab-reports", json={"title": "x", "items": [{"test": "T"}]}, headers=hp).status_code == 422   # no result value
    assert client.delete(f"/patients/{p}/lab-reports/{r['id']}", headers=hp).status_code == 204
    assert client.get(f"/patients/{p}/lab-reports", headers=hp).json() == []
