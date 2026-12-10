"""Medicine list: import, search, strict picking for doctors, safety on ingredients."""
import csv, io, zipfile
import pytest
from conftest import make_user, drug_id
from app import drugs, models as m
from app.db import SessionLocal
from sqlalchemy import select, func

def doctor(c, email="d@x.co"): return make_user(c, email, "doctor")
def search(c, h, q, **kw): return c.get("/drugs/search", params={"q": q, **kw}, headers=h).json()["results"]

# ---------------- search ----------------
def test_search_requires_login(client):
    assert client.get("/drugs/search", params={"q": "dolo"}).status_code == 401

def test_search_is_case_insensitive_and_prefix_first(client):
    _, h = make_user(client, "p@x.co")
    r = search(client, h, "DOLO")
    assert r and r[0]["name"] == "Dolo 650 Tablet" and r[0]["composition"] == "Paracetamol (650mg)"
    assert r[0]["ingredients"] == [{"name": "Paracetamol", "strength": "650mg"}]

def test_search_by_ingredient_finds_every_brand_containing_it(client):
    _, h = make_user(client, "p@x.co")
    names = {x["name"] for x in search(client, h, "paracetamol", limit=25)}
    assert {"Dolo 650 Tablet", "Crocin 500 Tablet", "Combiflam Tablet"} <= names   # Combiflam lists it as its second ingredient

def test_search_all_words_must_match_in_any_order(client):
    _, h = make_user(client, "p@x.co")
    assert [x["name"] for x in search(client, h, "625 augmentin")] == ["Augmentin 625 Duo Tablet"]
    assert search(client, h, "augmentin warfarin") == []

def test_hyphen_and_space_are_interchangeable(client):
    _, h = make_user(client, "p@x.co")
    assert any(x["name"].startswith("Zerodol-SP") for x in search(client, h, "zerodol sp"))

def test_wildcards_in_the_query_are_literal(client):
    _, h = make_user(client, "p@x.co")
    assert search(client, h, "%%") == [] and search(client, h, "zz%") == [] and search(client, h, "__") == []   # '%' and '_' are never SQL wildcards
    assert drugs._like_escape("50%_x\\") == "50\\%\\_x\\\\"                                                      # and the escaping helper itself is correct

def test_short_or_empty_query_returns_nothing_and_limit_is_capped(client):
    _, h = make_user(client, "p@x.co")
    assert search(client, h, "") == [] and search(client, h, "d") == []
    assert client.get("/drugs/search", params={"q": "ta", "limit": 500}, headers=h).status_code == 422

def test_discontinued_hidden_unless_asked_for(client):
    _, h = make_user(client, "p@x.co")
    assert not any("Retired" in x["name"] for x in search(client, h, "sample retired"))
    got = search(client, h, "sample retired", include_discontinued="true")
    assert got and got[0]["discontinued"] is True

def test_meta_reports_provenance_and_marks_sample(client):
    _, h = make_user(client, "p@x.co"); meta = client.get("/drugs/meta", headers=h).json()
    assert meta["loaded"] and meta["is_sample"] and meta["count"] == 40 and len(meta["sha256"]) == 64 and "Not clinically reviewed" in meta["note"]

# ---------------- doctors must pick from the list ----------------
RX = {"dosage": "5 mg", "frequency": "once daily", "duration_days": 10}
def test_doctor_cannot_prescribe_free_text_or_unknown_id(client):
    p, hp = make_user(client, "p@x.co"); d, hd = doctor(client); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    url = f"/doctors/me/patients/{p}/prescriptions"
    assert client.post(url, json={**RX, "medication": "amlodipine"}, headers=hd).status_code == 422          # typed name only
    r = client.post(url, json={**RX, "drug_id": "az-does-not-exist"}, headers=hd)
    assert r.status_code == 422 and "medicine list" in r.json()["detail"]

def test_server_uses_list_name_and_ingredients_not_what_the_client_sent(client):
    p, hp = make_user(client, "p@x.co"); d, hd = doctor(client); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    r = client.post(f"/doctors/me/patients/{p}/prescriptions", json={**RX, "drug_id": drug_id(client, hd, "Amlong"), "medication": "TOTALLY DIFFERENT"}, headers=hd)
    assert r.status_code == 201 and r.json()["medication"] == "Amlong 5 Tablet"
    rec = client.get(f"/patients/{p}/prescriptions", headers=hp).json()[0]
    assert rec["medication"] == "Amlong 5 Tablet" and rec["drug_id"].startswith("sample-") and rec["ingredients"][0]["name"] == "Amlodipine"

# ---------------- patients: pick, or explicit free text ----------------
def test_patient_pick_is_canonicalised_and_free_text_is_kept_as_unchecked(client):
    p, hp = make_user(client, "p@x.co")
    a = client.post(f"/patients/{p}/prescriptions", json={"drug_id": drug_id(client, hp, "Dolo"), "medication": "typo"}, headers=hp)
    assert a.status_code == 201 and a.json()["medication"] == "Dolo 650 Tablet" and a.json()["ingredients"]
    b = client.post(f"/patients/{p}/prescriptions", json={"medication": "some herbal thing"}, headers=hp)
    assert b.status_code == 201 and b.json()["drug_id"] is None and b.json()["ingredients"] is None
    assert client.post(f"/patients/{p}/prescriptions", json={}, headers=hp).status_code == 422
    assert client.post(f"/patients/{p}/prescriptions", json={"drug_id": "nope"}, headers=hp).status_code == 422

# ---------------- safety works on the picked product's ingredients ----------------
def pick_med(c, h, pid, q, **extra):
    return c.post(f"/patients/{pid}/prescriptions", json={"drug_id": drug_id(c, h, q), **extra}, headers=h)
def types(r): return {w["type"] for w in r["warnings"]}

def test_brand_with_two_ingredients_is_checked_per_ingredient(client):
    p, hp = make_user(client, "p@x.co"); pick_med(client, hp, p, "Warf")
    r = client.post(f"/patients/{p}/medication-safety", json={"drug_id": drug_id(client, hp, "Combiflam")}, headers=hp).json()
    assert "interaction" in types(r) and set(r["candidate"]["ingredients"]) == {"ibuprofen", "paracetamol"}

def test_allergy_matches_through_dataset_spelling(client):
    p, hp = make_user(client, "p@x.co"); client.post(f"/patients/{p}/allergies", json={"substance": "amoxicillin"}, headers=hp)
    r = client.post(f"/patients/{p}/medication-safety", json={"drug_id": drug_id(client, hp, "Augmentin")}, headers=hp).json()   # dataset spells it "Amoxycillin"
    assert "allergy" in types(r) and r["candidate"]["match"] == "exact"

def test_salt_forms_and_alternative_names_resolve(client):
    p, hp = make_user(client, "p@x.co")
    for q, expect in [("Voveran", "diclofenac"), ("Losar", "losartan"), ("Metolar", "metoprolol"), ("Ecosprin", "aspirin")]:
        r = client.post(f"/patients/{p}/medication-safety", json={"drug_id": drug_id(client, hp, q)}, headers=hp).json()
        assert expect in r["candidate"]["ingredients"], (q, r["candidate"])

def test_ingredient_the_engine_has_no_rules_for_is_reported_not_checked(client):
    p, hp = make_user(client, "p@x.co")
    r = client.post(f"/patients/{p}/medication-safety", json={"drug_id": drug_id(client, hp, "Zerodol")}, headers=hp).json()   # aceclofenac is not in the reference
    w = [x for x in r["warnings"] if x["type"] == "unrecognized_medication"]
    assert r["candidate"]["match"] == "partial" and w and "Aceclofenac" in w[0]["reason"] and "not a sign of safety" in w[0]["reason"]

def test_active_medicine_picked_from_list_takes_part_in_interaction_checks(client):
    p, hp = make_user(client, "p@x.co"); d, hd = doctor(client); client.post(f"/patients/{p}/consents/{d}", headers=hp)
    pick_med(client, hp, p, "Warf")
    r = client.post(f"/patients/{p}/medication-safety", json={"drug_id": drug_id(client, hp, "Brufen")}, headers=hp).json()
    assert "interaction" in types(r) and not [w for w in r["warnings"] if w["type"] == "unchecked_active_medication"]

def test_free_text_current_medicine_is_flagged_unchecked(client):
    p, hp = make_user(client, "p@x.co")
    client.post(f"/patients/{p}/prescriptions", json={"medication": "mystery tonic"}, headers=hp)
    r = client.post(f"/patients/{p}/medication-safety", json={"drug_id": drug_id(client, hp, "Brufen")}, headers=hp).json()
    assert "unchecked_active_medication" in types(r)

def test_record_keeps_working_if_the_list_is_reimported(client):
    p, hp = make_user(client, "p@x.co"); pick_med(client, hp, p, "Warf")
    db = SessionLocal(); db.execute(m.Drug.__table__.delete()); db.commit(); db.close()          # list replaced/emptied
    r = client.post(f"/patients/{p}/medication-safety", json={"medication": "ibuprofen"}, headers=hp).json()
    assert "interaction" in types(r)                                                              # the record's ingredient SNAPSHOT is still used

# ---------------- importer ----------------
HEAD = ["id", "name", "price(₹)", "Is_discontinued", "manufacturer_name", "type", "pack_size_label", "short_composition1", "short_composition2"]
def write_csv(path, rows, head=HEAD):
    with open(path, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(head); w.writerows(rows)
def run_import(path, **kw):
    db = SessionLocal()
    try: return drugs.import_csv(db, path, **kw)
    finally: db.close()
def count():
    db = SessionLocal()
    try: return db.scalar(select(func.count()).select_from(m.Drug))
    finally: db.close()

def test_import_parses_composition_skips_junk_and_duplicates_and_drops_price(client, tmp_path):
    f = tmp_path / "x.csv"
    write_csv(f, [["1", "Alpha 10 Tablet", "99.5", "FALSE", "Maker", "allopathy", "strip of 10", "Foo (10mg)", "Bar Hcl (5mg)"],
                  ["2", "Alpha 10 Tablet", "99.5", "FALSE", "Maker", "allopathy", "strip of 10", "Foo (10mg)", "Bar Hcl (5mg)"],      # exact duplicate
                  ["3", "", "5", "FALSE", "Maker", "allopathy", "", "Foo (1mg)", ""],                                                   # no name
                  ["4", "Beta Syrup", "", "TRUE", "", "allopathy", "bottle", "Vitamin B12 (Methylcobalamin) (1500mcg)", ""],
                  ["", "", "", "", "", "", "", "", ""]])                                                                                 # blank line
    r = run_import(f)
    assert r["imported"] == 2 and r["skipped"] == {"no_name": 1, "duplicate": 1} and count() == 2
    db = SessionLocal(); a = db.get(m.Drug, "az-1"); b = db.get(m.Drug, "az-4"); db.close()
    assert a.ingredients == [{"name": "Foo", "strength": "10mg"}, {"name": "Bar Hcl", "strength": "5mg"}]
    assert b.ingredients == [{"name": "Vitamin B12 (Methylcobalamin)", "strength": "1500mcg"}] and b.discontinued is True
    assert not any("price" in c.name for c in m.Drug.__table__.columns)

def test_import_accepts_the_kaggle_zip_and_replaces_the_old_list(client, tmp_path):
    f = tmp_path / "d.csv"; write_csv(f, [["7", "Gamma Tablet", "", "FALSE", "M", "allopathy", "", "Foo (1mg)", ""]])
    z = tmp_path / "archive.zip"
    with zipfile.ZipFile(z, "w") as zf: zf.write(f, "A_Z_medicines_dataset_of_India.csv")
    r = run_import(z); assert r["imported"] == 1 and count() == 1 and r["file"].endswith(".csv")   # the 40 sample rows are gone

def test_import_rejects_wrong_file_and_keeps_existing_list(client, tmp_path):
    f = tmp_path / "wrong.csv"; write_csv(f, [["a", "b"]], head=["foo", "bar"])
    with pytest.raises(drugs.ImportError_, match="does not look like"): run_import(f)
    e = tmp_path / "empty.csv"; e.write_text("")
    with pytest.raises(drugs.ImportError_, match="empty"): run_import(e)
    o = tmp_path / "onlyheader.csv"; write_csv(o, [])
    with pytest.raises(drugs.ImportError_, match="No usable rows"): run_import(o)
    with pytest.raises(drugs.ImportError_, match="not found"): run_import(tmp_path / "nope.csv")
    assert count() == 40                                                                              # failed imports never wipe the current list

def test_import_tolerates_header_variants_and_missing_optional_columns(client, tmp_path):
    f = tmp_path / "v.csv"; write_csv(f, [["Delta Tablet", "Foo (2mg)"]], head=["Name", "Short_Composition1"])
    assert run_import(f)["imported"] == 1
