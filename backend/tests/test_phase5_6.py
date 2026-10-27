import datetime as dt
from conftest import make_user
from app import models as m
from app.db import SessionLocal
from app.doctors import wilson

def add_doc(client, email, spec="cardiology", **stat):
    d, h = make_user(client, email, "doctor")
    client.put("/doctors/me/profile", json={"specialty": spec, "years_experience": 10, "location": "Nagpur"}, headers=h)
    if stat:
        with SessionLocal() as db: db.add(m.OutcomeStat(doctor_id=d, condition="hypertension", **stat)); db.commit()
    return d, h
def admin(client):
    a, _ = make_user(client, "adm@x.co")
    with SessionLocal() as db: db.get(m.User, a).role = "admin"; db.commit()
    return make_user(client, "adm@x.co")[1] if False else {"Authorization": "Bearer " + client.post("/auth/login", json={"email": "adm@x.co", "password": "longpassword1"}).json()["access_token"]}

def test_wilson_small_sample_wider():
    lo_s, _ = wilson(4, 5); lo_l, _ = wilson(80, 100)
    assert lo_s < lo_l and wilson(0, 0) is None

def test_doctor_cannot_self_verify_and_patient_cannot_make_profile(client):
    d, h = add_doc(client, "d@x.co")
    assert client.get(f"/doctors/{d}", headers=h).json()["credentials_verified"] is False
    assert client.patch(f"/admin/doctors/{d}/verify", headers=h).status_code == 403
    _, hp = make_user(client, "p@x.co")
    assert client.put("/doctors/me/profile", json={"specialty": "x"}, headers=hp).status_code == 403

def test_admin_verifies(client):
    d, h = add_doc(client, "d@x.co"); ha = admin(client)
    assert client.patch(f"/admin/doctors/{d}/verify", headers=ha).status_code == 200
    assert client.get(f"/doctors/{d}", headers=h).json()["credentials_verified"] is True

def test_search_filters(client):
    add_doc(client, "a@x.co"); add_doc(client, "b@x.co", spec="neurology"); _, hp = make_user(client, "p@x.co")
    assert len(client.get("/doctors?specialty=neuro", headers=hp).json()) == 1
    assert len(client.get("/doctors?location=nagpur", headers=hp).json()) == 2

def test_ranking_suppresses_insufficient_data(client):
    d, h = add_doc(client, "a@x.co", n_recovered=3, n_improved=1, n_ongoing=0, n_unknown=0, observation_months=12)  # 100% but n=4
    r = client.get("/doctors-ranking?specialty=cardiology&condition=hypertension", headers=h).json()["results"][0]
    assert r["outcome"]["rate"] is None and r["outcome"]["suppressed_reason"] and r["score_components"]["outcome_lower_bound"] == 0
    assert r["outcome_used_in_score"] is False

def test_small_perfect_sample_does_not_beat_large_good_sample(client):
    add_doc(client, "small@x.co", n_recovered=30, n_improved=0, n_ongoing=0, n_unknown=0, observation_months=12)   # 100% of 30
    add_doc(client, "big@x.co", n_recovered=150, n_improved=40, n_ongoing=10, n_unknown=0, observation_months=12)  # 95% of 200
    _, hp = make_user(client, "p@x.co")
    res = client.get("/doctors-ranking?specialty=cardiology&condition=hypertension", headers=hp).json()["results"]
    lows = [r["outcome"]["ci95"][0] for r in res]
    assert res[0]["outcome"]["sample_known_outcomes"] == 200 and lows[0] >= lows[1]

def test_ranking_does_not_use_raw_counts(client):
    # Unverified doctor with huge counts but no condition requested => outcomes ignored
    add_doc(client, "a@x.co", n_recovered=999, n_improved=0, n_ongoing=0, n_unknown=0, observation_months=24); _, hp = make_user(client, "p@x.co")
    r = client.get("/doctors-ranking?specialty=cardiology", headers=hp).json()["results"][0]
    assert r["score_components"]["outcome_lower_bound"] == 0

def test_cases_anonymized_and_cautious(client):
    with SessionLocal() as db:
        db.add(m.CaseSummary(symptoms="headaches", diagnosis="tension headache", age_band="30-39", treatment="rest", outcome="improved", followup_months=3)); db.commit()
    _, hp = make_user(client, "p@x.co")
    r = client.get("/similar-cases?symptom=headache&age_band=40-49", headers=hp).json()
    c = r["results"][0]
    assert not ({"id", "name", "email", "created_at", "date"} & set(c)) and c["case_ref"] == "case-1"
    assert c["provenance"] == "synthetic" and c["limitations"] and "age band (30-39)" in c["differences"]
    assert "do not show" in r["disclaimer"] or "does not" in r["disclaimer"] or "do not" in r["disclaimer"]
    assert client.get("/similar-cases").status_code == 401
