from conftest import make_user
from app import safety, triage

def test_requires_auth(client): assert client.get("/patients/x/allergies").status_code == 401
def test_admin_cannot_self_register(client):
    r = client.post("/auth/register", json={"email": "a@b.co", "password": "longpassword1", "full_name": "x", "role": "admin"})
    assert r.status_code == 422
def test_bad_login(client):
    make_user(client, "a@b.co"); assert client.post("/auth/login", json={"email": "a@b.co", "password": "wrongwrong1"}).status_code == 401

def test_patient_cannot_read_or_write_other_patient(client):
    a, ha = make_user(client, "a@x.co"); b, hb = make_user(client, "b@x.co")
    client.post(f"/patients/{a}/allergies", json={"substance": "penicillin"}, headers=ha)
    assert client.get(f"/patients/{a}/allergies", headers=hb).status_code == 404
    assert client.post(f"/patients/{a}/allergies", json={"substance": "x"}, headers=hb).status_code == 404
    assert client.post(f"/patients/{a}/medication-safety", json={"medication": "ibuprofen"}, headers=hb).status_code == 404

def test_crud_and_history_preserved(client):
    a, ha = make_user(client, "a@x.co")
    rec = client.post(f"/patients/{a}/allergies", json={"substance": "latex"}, headers=ha).json()
    assert rec["provenance"] == "patient_reported" and rec["verified"] is False
    assert client.delete(f"/patients/{a}/allergies/{rec['id']}", headers=ha).status_code == 204
    assert client.get(f"/patients/{a}/allergies", headers=ha).json() == []
    assert len(client.get(f"/patients/{a}/allergies?include_history=true", headers=ha).json()) == 1

def test_consent_grant_read_only_and_revoke(client):
    p, hp = make_user(client, "p@x.co"); d, hd = make_user(client, "d@x.co", "doctor")
    client.post(f"/patients/{p}/allergies", json={"substance": "latex"}, headers=hp)
    assert client.get(f"/patients/{p}/allergies", headers=hd).status_code == 404
    client.post(f"/patients/{p}/consents/{d}", headers=hp)
    assert client.get(f"/patients/{p}/allergies", headers=hd).status_code == 200
    assert client.post(f"/patients/{p}/allergies", json={"substance": "y"}, headers=hd).status_code == 404  # doctors can't write here
    client.delete(f"/patients/{p}/consents/{d}", headers=hp)
    assert client.get(f"/patients/{p}/allergies", headers=hd).status_code == 404

def test_allergy_triggers_warning_via_api(client):
    a, ha = make_user(client, "a@x.co")
    client.post(f"/patients/{a}/allergies", json={"substance": "Penicillin"}, headers=ha)
    w = client.post(f"/patients/{a}/medication-safety", json={"medication": "Amoxicillin"}, headers=ha).json()["warnings"]
    assert any(x["type"] == "allergy_class" for x in w)

def test_interaction_and_duplicate():
    r = safety.check("ibuprofen", [], ["warfarin", "Advil"])
    types = {w["type"] for w in r["warnings"]}
    assert {"interaction", "duplicate_ingredient"} <= types

def test_unknown_medication_is_never_reported_safe():
    r = safety.check("zzzmycin", [], [])
    assert r["warnings"][0]["type"] == "unrecognized_medication" and "not a sign of safety" in r["warnings"][0]["reason"]
    assert r["reference"]["comprehensive"] is False

def test_no_allergy_data_flagged(client):
    a, ha = make_user(client, "a@x.co")
    w = client.post(f"/patients/{a}/medication-safety", json={"medication": "paracetamol"}, headers=ha).json()["warnings"]
    assert any(x["type"] == "no_allergy_data" for x in w)

def test_emergency_rules():
    assert triage.check_emergency("I have crushing chest pain") and not triage.check_emergency("mild runny nose")
def test_emergency_assessment_short_circuits(client):
    a, ha = make_user(client, "a@x.co")
    r = client.post(f"/patients/{a}/symptom-assessment", json={"main_symptom": "chest pain and sweating"}, headers=ha).json()
    assert r["emergency"] is True and "emergency" in r["guidance"].lower()
def test_non_emergency_assessment_invents_nothing(client):
    a, ha = make_user(client, "a@x.co")
    r = client.post(f"/patients/{a}/symptom-assessment", json={"main_symptom": "sore throat"}, headers=ha).json()
    assert r["emergency"] is False and "possible_explanations" not in r and r["content_status"]["reviewed"] is False
    assert r["rules_applied"] and all("id" in x for x in r["rules_applied"]) and "not a diagnosis" in r["disclaimer"].lower()
    assert "duration" in r["missing_information"]
def test_validation(client):
    a, ha = make_user(client, "a@x.co")
    assert client.post(f"/patients/{a}/symptom-assessment", json={"main_symptom": "x", "severity": 99}, headers=ha).status_code == 422
    assert client.post("/auth/register", json={"email": "bad", "password": "short", "full_name": "x", "role": "patient"}).status_code == 422

def test_consent_listings(client):
    p, hp = make_user(client, "p@x.co"); d, hd = make_user(client, "d@x.co", "doctor"); _, ho = make_user(client, "o@x.co")
    client.post(f"/patients/{p}/consents/{d}", headers=hp)
    assert [c["doctor_id"] for c in client.get(f"/patients/{p}/consents", headers=hp).json()] == [d]
    assert client.get(f"/patients/{p}/consents", headers=ho).status_code == 404
    assert client.get(f"/patients/{p}/consents", headers=hd).status_code == 404   # doctors can't see who else has access
    assert [x["patient_id"] for x in client.get("/doctors/me/patients", headers=hd).json()] == [p]
    assert client.get("/doctors/me/patients", headers=hp).status_code == 403

def test_login_rate_limited(client):
    make_user(client, "a@b.co")
    codes = [client.post("/auth/login", json={"email": "a@b.co", "password": "wrongwrong1"}).status_code for _ in range(6)]
    assert codes[:5] == [401] * 5 and codes[5] == 429
    assert client.post("/auth/login", json={"email": "a@b.co", "password": "longpassword1"}).status_code == 429  # locked even for correct password

def _login(client, email="r@x.co"):
    make_user(client, email); return client.post("/auth/login", json={"email": email, "password": "longpassword1"}).json()

def test_refresh_rotates_and_reuse_revokes_everything(client):
    r1 = _login(client)["refresh_token"]
    r2 = client.post("/auth/refresh", json={"refresh_token": r1}).json()
    assert r2["access_token"] and r2["refresh_token"] != r1
    uid = client.get("/doctors", headers={"Authorization": "Bearer " + r2["access_token"]}).status_code; assert uid == 200
    assert client.post("/auth/refresh", json={"refresh_token": r1}).status_code == 401           # old token reused
    assert client.post("/auth/refresh", json={"refresh_token": r2["refresh_token"]}).status_code == 401  # ...kills the new one too

def test_logout_revokes_refresh_and_garbage_rejected(client):
    r = _login(client)["refresh_token"]
    assert client.post("/auth/logout", json={"refresh_token": r}).status_code == 204
    assert client.post("/auth/refresh", json={"refresh_token": r}).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": "nope"}).status_code == 401
def test_symptom_routing(client):
    a, ha = make_user(client, "a@x.co")
    def ask(t): return client.post(f"/patients/{a}/symptom-assessment", json={"main_symptom": t, "duration": "4 days"}, headers=ha).json()
    assert ask("burning while urinating")["suggested_specialty"] == "urology"
    assert ask("itchy rash, no fever")["urgency"] == "routine"
    assert ask("fever and chills")["urgency"] == "urgent"
