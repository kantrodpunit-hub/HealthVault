import datetime as dt
from conftest import make_user
from app import models as m, config, main
from app.db import SessionLocal
from fastapi.testclient import TestClient

def login(c, email, pw="longpassword1"):
    return c.post("/auth/login", json={"email": email, "password": pw})

def test_health_ready_and_security_headers(client):
    assert client.get("/health").json() == {"status": "ok"} and client.get("/ready").status_code == 200
    h = client.get("/health").headers
    assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY" and h["cache-control"] == "no-store"

def test_global_rate_limit(client, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_PER_MIN", 5); main._HITS.clear()
    codes = [client.get("/nope").status_code for _ in range(8)]
    assert 429 in codes and client.get("/health").status_code == 200   # health stays reachable
    monkeypatch.setattr(config, "RATE_LIMIT_PER_MIN", 0)

def test_unknown_email_and_wrong_password_look_identical(client):
    make_user(client, "a@x.co")
    a = login(client, "a@x.co", "wrong-password-1"); b = login(client, "nobody@x.co", "wrong-password-1")
    assert a.status_code == b.status_code == 401 and a.json() == b.json()

def test_account_lockout_after_repeated_failures(client):
    make_user(client, "a@x.co")
    for _ in range(15): login(client, "a@x.co", "bad-password-123")
    assert login(client, "a@x.co").status_code == 429

def test_change_password_ends_all_sessions(client):
    make_user(client, "a@x.co"); r1 = login(client, "a@x.co").json(); r2 = login(client, "a@x.co").json(); h = {"Authorization": f"Bearer {r1['access_token']}"}
    assert client.post("/auth/change-password", json={"current_password": "WRONGWRONG1", "new_password": "brand-new-pass-1"}, headers=h).status_code == 403
    assert client.post("/auth/change-password", json={"current_password": "longpassword1", "new_password": "longpassword1"}, headers=h).status_code == 422
    assert client.post("/auth/change-password", json={"current_password": "longpassword1", "new_password": "brand-new-pass-1"}, headers=h).status_code == 200
    assert login(client, "a@x.co").status_code == 401 and login(client, "a@x.co", "brand-new-pass-1").status_code == 200
    assert client.post("/auth/refresh", json={"refresh_token": r2["refresh_token"]}).status_code == 401

def test_session_list_and_logout_everywhere(client):
    make_user(client, "a@x.co"); r = login(client, "a@x.co").json(); login(client, "a@x.co"); h = {"Authorization": f"Bearer {r['access_token']}"}
    assert len(client.get("/auth/sessions", headers=h).json()["active_sessions"]) >= 2
    assert client.post("/auth/logout-all", headers=h).json()["sessions_ended"] >= 2
    assert client.get("/auth/sessions", headers=h).json()["active_sessions"] == []
    assert client.post("/auth/refresh", json={"refresh_token": r["refresh_token"]}).status_code == 401

def test_access_log_shows_doctor_reads_and_is_owner_only(client):
    p, hp = make_user(client, "p@x.co"); d, hd = make_user(client, "d@x.co", "doctor")
    client.post(f"/patients/{p}/allergies", json={"substance": "x"}, headers=hp); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    assert client.get(f"/patients/{p}/allergies", headers=hd).status_code == 200
    log = client.get(f"/patients/{p}/access-log", headers=hp).json()["entries"]
    assert any(e["role"] == "doctor" and e["what"] == "Viewed your allergies" for e in log)
    assert all(e["role"] != "patient" for e in log)           # own activity is not listed
    assert client.get(f"/patients/{p}/access-log", headers=hd).status_code == 404

def test_granting_consent_twice_creates_one_grant(client):
    p, hp = make_user(client, "p@x.co"); d, _ = make_user(client, "d@x.co", "doctor")
    client.post(f"/patients/{p}/consents/{d}", headers=hp); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    assert len(client.get(f"/patients/{p}/consents", headers=hp).json()) == 1

def test_revoke_all_sharing(client):
    p, hp = make_user(client, "p@x.co"); d, hd = make_user(client, "d@x.co", "doctor"); d2, hd2 = make_user(client, "d2@x.co", "doctor")
    for x in (d, d2): client.post(f"/patients/{p}/consents/{x}", headers=hp)
    assert client.post(f"/patients/{p}/revoke-all-sharing", headers=hp).json()["record_shares_revoked"] == 2
    assert client.get(f"/patients/{p}/allergies", headers=hd).status_code == 404 and client.get(f"/patients/{p}/allergies", headers=hd2).status_code == 404
    assert client.post(f"/patients/{p}/revoke-all-sharing", headers=hd).status_code == 404

def test_export_contains_own_data_only(client):
    p, hp = make_user(client, "p@x.co"); q, hq = make_user(client, "q@x.co")
    client.post(f"/patients/{p}/allergies", json={"substance": "penicillin"}, headers=hp); client.post(f"/patients/{q}/allergies", json={"substance": "SECRET-OTHER"}, headers=hq)
    r = client.get("/me/export", headers=hp)
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert r.json()["account"]["email"] == "p@x.co" and [a["substance"] for a in r.json()["allergies"]] == ["penicillin"] and "SECRET-OTHER" not in r.text
    assert "password_hash" not in r.text

def test_account_deletion_erases_and_retains_as_documented(client):
    p, hp = make_user(client, "p@x.co"); d, hd = make_user(client, "d@x.co", "doctor")
    client.post(f"/patients/{p}/allergies", json={"substance": "mine"}, headers=hp); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    with SessionLocal() as db:
        db.add(m.Prescription(patient_id=p, provenance="clinician_confirmed", verified=True, medication="amlodipine", prescribed_by_clinician=True, prescriber_id=d)); db.commit()
    assert client.request("DELETE", "/me", json={"password": "WRONGWRONG1", "confirm": "DELETE"}, headers=hp).status_code == 403
    assert client.request("DELETE", "/me", json={"password": "longpassword1", "confirm": "yes"}, headers=hp).status_code == 422
    res = client.request("DELETE", "/me", json={"password": "longpassword1", "confirm": "DELETE"}, headers=hp)
    assert res.status_code == 200 and res.json()["erased"]["allergies"] == 1 and res.json()["retained_anonymised"]["prescriptions"] == 1
    with SessionLocal() as db:
        assert db.query(m.Allergy).filter_by(patient_id=p).count() == 0 and db.query(m.Consent).filter_by(patient_id=p).count() == 0
        assert db.query(m.Prescription).filter_by(patient_id=p).count() == 1
        u = db.get(m.User, p); assert u.email.endswith("@deleted.invalid") and u.full_name == "Deleted user"
    assert login(client, "p@x.co").status_code == 401
    assert client.get(f"/patients/{p}/allergies", headers=hp).status_code == 401      # old access token no longer works
    assert client.post("/auth/register", json={"email": "p@x.co", "password": "longpassword1", "full_name": "New", "role": "patient"}).status_code == 201

def test_only_patients_can_self_delete(client):
    d, hd = make_user(client, "d@x.co", "doctor")
    assert client.request("DELETE", "/me", json={"password": "longpassword1", "confirm": "DELETE"}, headers=hd).status_code == 403

def test_profile_and_prescription_input_validation(client):
    d, hd = make_user(client, "d@x.co", "doctor")
    assert client.put("/doctors/me/profile", json={"specialty": "x", "work_start": "17:00", "work_end": "09:00"}, headers=hd).status_code == 422
    p, hp = make_user(client, "p@x.co")
    assert client.post(f"/patients/{p}/prescriptions", json={"medication": "x", "start_date": "2026-05-10", "end_date": "2026-05-01"}, headers=hp).status_code == 422

def test_clinic_clock_is_ist_by_default():
    now_utc = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    assert abs((config.clinic_now() - now_utc) - dt.timedelta(hours=5, minutes=30)) < dt.timedelta(seconds=5)

def _doctor_with_slot(client, email="d@x.co"):
    d, h = make_user(client, email, "doctor"); client.put("/doctors/me/profile", json={"specialty": "general medicine", "workdays": "0,1,2,3,4,5,6"}, headers=h)
    day = (config.clinic_today() + dt.timedelta(days=3)).isoformat(); return d, f"{day}T10:00"

def test_slot_cannot_be_double_booked(client):
    d, start = _doctor_with_slot(client); _, h1 = make_user(client, "p1@x.co"); _, h2 = make_user(client, "p2@x.co")
    assert client.post("/appointments", json={"doctor_id": d, "start": start}, headers=h1).status_code == 201
    assert client.post("/appointments", json={"doctor_id": d, "start": start}, headers=h2).status_code == 409

def test_database_itself_rejects_a_double_booking(client):
    from sqlalchemy.exc import IntegrityError
    import pytest
    d, start = _doctor_with_slot(client); p1, _ = make_user(client, "p1@x.co"); p2, _ = make_user(client, "p2@x.co")
    with SessionLocal() as db:
        db.add(m.Appointment(patient_id=p1, doctor_id=d, start_at=start)); db.commit()
        db.add(m.Appointment(patient_id=p2, doctor_id=d, start_at=start))
        with pytest.raises(IntegrityError): db.commit()
        db.rollback()
        db.add(m.Appointment(patient_id=p2, doctor_id=d, start_at=start, status="cancelled")); db.commit()   # cancelled rows do not block

def test_lab_slot_capacity(client, monkeypatch):
    from app import catalog
    monkeypatch.setattr(config, "LAB_SLOT_CAPACITY", 1)
    with SessionLocal() as db:
        lab = m.Lab(name="L", test_ids=["cbc"], is_synthetic=True); db.add(lab); db.commit(); lid = lab.id
    day = (config.clinic_today() + dt.timedelta(days=2)).isoformat(); body = {"lab_id": lid, "test_ids": ["cbc"], "date": day, "slot": catalog.LAB_SLOTS[0]}
    _, h1 = make_user(client, "p1@x.co"); _, h2 = make_user(client, "p2@x.co")
    assert client.post("/lab-bookings", json=body, headers=h1).status_code == 201
    assert client.post("/lab-bookings", json=body, headers=h2).status_code == 409
    assert client.post("/lab-bookings", json={**body, "slot": catalog.LAB_SLOTS[1]}, headers=h2).status_code == 201
