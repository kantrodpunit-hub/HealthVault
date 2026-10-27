"""Pure-Python tests of the rule engine (no web framework needed)."""
from app import safety

def types(r): return {w["type"] for w in r["warnings"]}

def test_unrecognised_active_medicine_is_flagged_not_silently_skipped():
    r = safety.check("paracetamol", [], ["Mystery Brand 10mg"])
    w = [x for x in r["warnings"] if x["type"] == "unchecked_active_medication"]
    assert w and w[0]["severity"] == "unknown" and "NOT checked" in w[0]["reason"] and "not a sign of safety" in w[0]["reason"]

def test_strength_and_form_words_are_normalised_and_marked_as_such():
    r = safety.check("Paracetamol 500 mg tablet", [], [])
    assert r["candidate"]["ingredients"] == ["paracetamol"] and r["candidate"]["match"] == "normalised"
    assert safety.normalize("Dolo 650")["ingredients"] == ["paracetamol"]

def test_combination_product_duplicate_and_interaction_detection():
    assert safety.normalize("Combiflam")["ingredients"] == ["ibuprofen", "paracetamol"]
    assert "duplicate_ingredient" in types(safety.check("Combiflam", [], ["Paracetamol"]))
    assert "duplicate_ingredient" in types(safety.check("paracetamol", [], ["Combiflam"]))
    r = safety.check("Combiflam", [], ["warfarin"]); assert any(w["type"] == "interaction" and w["severity"] == "major" for w in r["warnings"])

def test_plus_separated_combination_is_split_and_partial_matches_are_uncertain():
    assert safety.normalize("paracetamol + ibuprofen")["ingredients"] == ["paracetamol", "ibuprofen"]
    r = safety.check("paracetamol + zzzmycin", [], [])
    assert r["candidate"]["match"] == "partial" and "zzzmycin" in r["warnings"][0]["reason"] and r["warnings"][0]["type"] == "unrecognized_medication"

def test_class_level_allergy_names_are_understood():
    assert "allergy_class" in types(safety.check("diclofenac", ["NSAIDs"], []))
    assert "allergy_class" in types(safety.check("Augmentin", ["Penicillins"], []))
    assert "allergy" in types(safety.check("amoxicillin", ["Augmentin"], []))      # shared ingredient, exact

def test_unknown_allergy_name_is_reported_as_unchecked():
    assert "unchecked_allergy" in types(safety.check("paracetamol", ["sulfa"], []))

def test_no_warning_never_equals_safe_wording():
    r = safety.check("paracetamol", ["peanuts"], [])
    assert "does not mean a medicine is safe" in r["disclaimer"] and r["reference"]["comprehensive"] is False

def test_original_behaviour_preserved():
    assert {"interaction", "duplicate_ingredient"} <= types(safety.check("ibuprofen", [], ["warfarin", "Advil"]))
    assert safety.check("zzzmycin", [], [])["warnings"][0]["type"] == "unrecognized_medication"
    assert safety.check("Amoxicillin", ["Penicillin"], [])["warnings"][0]["type"] == "allergy_class"
