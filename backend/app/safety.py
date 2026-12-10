"""Deterministic medication safety engine.
REFERENCE DATA BELOW IS A SMALL TEST FIXTURE, NOT A CLINICAL REFERENCE.
Production use requires RxNorm normalisation + authoritative drug-label data."""
REFERENCE = {"name": "HealthVault test fixture", "version": "0.1-fixture",
             "comprehensive": False, "source": "Illustrative only; not clinically validated"}
INGREDIENTS = {
 "amoxicillin": ("amoxicillin", "penicillin"),
 "penicillin": ("penicillin", "penicillin"), "ibuprofen": ("ibuprofen", "nsaid"),
 "advil": ("ibuprofen", "nsaid"), "aspirin": ("aspirin", "nsaid"),
 "warfarin": ("warfarin", None), "paracetamol": ("paracetamol", None),
 "acetaminophen": ("paracetamol", None), "tylenol": ("paracetamol", None),
}
INTERACTIONS = {frozenset({"warfarin", "ibuprofen"}): ("major", "Increased bleeding risk"),
                frozenset({"warfarin", "aspirin"}): ("major", "Increased bleeding risk")}
# --- extend the fixture from the curated catalog (generic names, synonyms, example brands) ---
from . import catalog as _c
_NSAID = {"ibuprofen", "diclofenac", "naproxen", "aspirin"}
for _md in _c.MEDICINES:
    _g = _md["generic"]; _cls = "penicillin" if _g == "amoxicillin" else ("nsaid" if _g in _NSAID else None)
    for _k in [_g, *_md["synonyms"], *[b.lower() for b in _md["brands"]]]:
        INGREDIENTS.setdefault(_k, (_g, _cls))
INGREDIENTS["penicillin"] = ("penicillin", "penicillin")
for _k in ("penicillins", "nsaid", "nsaids"): INGREDIENTS[_k] = ("penicillin", "penicillin") if _k.startswith("peni") else ("nsaid", "nsaid")  # class-level allergy names
def _pair(a, b, sev, why): INTERACTIONS[frozenset({a, b})] = (sev, why)
for _n in _NSAID: _pair("warfarin", _n, "major", "Increased bleeding risk")
_pair("warfarin", "metronidazole", "major", "Can raise warfarin effect (higher INR and bleeding risk)")
_pair("warfarin", "ciprofloxacin", "moderate", "May increase warfarin effect; INR monitoring advised")
_pair("clopidogrel", "aspirin", "moderate", "Increased bleeding risk; sometimes intentional under specialist supervision")
_pair("clopidogrel", "omeprazole", "moderate", "Omeprazole may reduce clopidogrel's effect")
for _a in ("telmisartan", "losartan"): _pair("ramipril", _a, "major", "ACE inhibitor plus ARB can cause high potassium, kidney injury and low blood pressure; usually avoided")
for _a in ("levothyroxine", "ciprofloxacin", "doxycycline"): _pair(_a, "ferrous sulfate", "moderate", "Iron reduces absorption; doses usually need to be separated by several hours")
# Combination products: brand/name -> list of ingredients. DEVELOPER-ENTERED, NOT CLINICALLY REVIEWED. Extend only from a reviewed source.
COMBOS = {"combiflam": ["ibuprofen", "paracetamol"], "augmentin": ["amoxicillin", "clavulanic acid"]}
INGREDIENTS.setdefault("clavulanic acid", ("clavulanic acid", None))   # name registration only; no class or interaction rules attached
# Spelling variants used by Indian product listings -> the name used above. Developer-entered; extend only from a reviewed source.
ALIASES = {"amoxycillin": "amoxicillin", "acetylsalicylic acid": "aspirin", "ferrous sulphate": "ferrous sulfate", "paracetamol/acetaminophen": "paracetamol"}
# Salt/hydrate words removed when an ingredient is not found as printed (e.g. "Diclofenac Potassium" -> "diclofenac"). Applied only as a fallback.
CLASS_OF = {v[0]: v[1] for v in INGREDIENTS.values() if v[1]}
import re as _re
_SALT = _re.compile(r"\b(hydrochloride|hcl|sodium|potassium|calcium|magnesium|besylate|besilate|maleate|succinate|tartrate|mesylate|phosphate|sulfate|sulphate|"
                    r"dihydrate|trihydrate|monohydrate|anhydrous|hydrobromide|acetate|fumarate|citrate|bromide|disodium|trihydrate)\b")
_STRENGTH = _re.compile(r"\b\d+(\.\d+)?\s*(mg|mcg|g|ml|iu|%)?\b")
_FORMS = _re.compile(r"\b(tablets?|tabs?|capsules?|caps?|syrup|suspension|drops|injection|inj|cream|gel|ointment|sr|er|xr|dt|forte|plus)\b")
_SPLIT = _re.compile(r"\s*(?:\+|/|,|&|;|\band\b|\bwith\b)\s*")
def _clean(t: str) -> str:
    t = _STRENGTH.sub(" ", t.lower()); t = _FORMS.sub(" ", t)
    return _re.sub(r"[^a-z0-9 \-]", " ", t).strip() and _re.sub(r"\s+", " ", _re.sub(r"[^a-z0-9 \-]", " ", t)).strip()
def _lookup(k: str):
    """-> list of ingredients or None."""
    if k in COMBOS: return list(COMBOS[k])
    if k in INGREDIENTS: return [INGREDIENTS[k][0]]
    return None
def resolve_ingredient(text: str):
    """One ingredient string from a product listing -> list of canonical ingredient names, or None if it is not recognised.
    Order: as printed, spelling alias, strength/form words removed, salt words removed, then 'A / B' alternatives (each part must be recognised)."""
    raw = " ".join((text or "").lower().split())
    if not raw: return None
    def one(k):
        k = ALIASES.get(k, k); got = _lookup(k)
        if got: return got
        c = _clean(k)
        if c: c = ALIASES.get(c, c); got = _lookup(c) or _lookup(" ".join(_SALT.sub(" ", c).split()))
        return got
    got = one(raw)
    if got: return got
    parts = [x for x in _SPLIT.split(raw) if x.strip()]
    if len(parts) > 1:
        res = [one(" ".join(p.split())) for p in parts]
        if all(res): return [i for r in res for i in r]
    return None
def normalize(name: str, ingredients: list[str] | None = None):
    """If `ingredients` is given (the ingredient names a chosen product listing carries) they are resolved one by one instead of parsing the product name."""
    if ingredients is not None: return _normalize_ingredients(name, ingredients)
    """match: exact | normalised (strength/form words removed, or all parts of a combination found) | partial (some parts unknown) | unrecognized."""
    raw = " ".join((name or "").lower().split()); res = {"input": name, "ingredient": None, "ingredients": [], "class": None, "classes": [], "match": "unrecognized", "unrecognised_parts": []}
    ings = _lookup(raw); match = "exact" if ings else None
    if not ings:
        c = _clean(raw); ings = _lookup(c) if c else None; match = "normalised" if ings else None
    if not ings:
        found, missing = [], []
        for part in [x for x in _SPLIT.split(raw) if x.strip()]:
            got = _lookup(" ".join(part.split())) or (_lookup(_clean(part)) if _clean(part) else None)
            (found.extend(got) if got else missing.append(part.strip()))
        if found: ings = found; match = "partial" if missing else "normalised"; res["unrecognised_parts"] = missing
    if not ings: return res
    ings = list(dict.fromkeys(ings)); classes = list(dict.fromkeys(CLASS_OF[i] for i in ings if i in CLASS_OF))
    res.update(ingredient=ings[0], ingredients=ings, **{"class": classes[0] if classes else None}, classes=classes, match=match)
    return res
def _normalize_ingredients(name: str, names: list[str]):
    res = {"input": name, "ingredient": None, "ingredients": [], "class": None, "classes": [], "match": "unrecognized", "unrecognised_parts": []}
    found, missing = [], []
    for t in names:
        got = resolve_ingredient(t); (found.extend(got) if got else missing.append(t))
    if not found: res["unrecognised_parts"] = missing; return res
    ings = list(dict.fromkeys(found)); classes = list(dict.fromkeys(CLASS_OF[i] for i in ings if i in CLASS_OF))
    res.update(ingredient=ings[0], ingredients=ings, **{"class": classes[0] if classes else None}, classes=classes, match="partial" if missing else "exact", unrecognised_parts=missing)
    return res
def _label(x): return x["name"] if isinstance(x, dict) else x
def _norm_any(x):
    """A medicine is either a plain name or {"name": ..., "ingredients": [{"name": ..., "strength": ...}] | None} (a record picked from the medicine list)."""
    if isinstance(x, dict):
        ings = x.get("ingredients"); return normalize(x["name"], [i["name"] for i in ings] if ings else None) if ings is not None else normalize(x["name"])
    return normalize(x)
def _ok(n): return n["match"] in ("exact", "normalised")
def check(candidate, allergies: list[str], active_meds: list, adverse: list = ()):
    cl = _label(candidate); c = _norm_any(candidate); warnings = []; src = REFERENCE["version"]; cing = set(c["ingredients"])
    if c["match"] == "unrecognized":
        warnings.append({"type": "unrecognized_medication", "severity": "unknown", "match": "uncertain",
            "reason": f"'{cl}' is not in the reference dataset; NO safety check was possible. This is not a sign of safety.", "source": src})
    elif c["match"] == "partial":
        warnings.append({"type": "unrecognized_medication", "severity": "unknown", "match": "uncertain",
            "reason": f"Only part of '{cl}' was recognised. Not checked: {', '.join(c['unrecognised_parts'])}. This is not a sign of safety.", "source": src})
    for a in allergies:
        n = normalize(a); ning = set(n["ingredients"])
        if cing & ning:
            warnings.append({"type": "allergy", "severity": "critical", "match": "exact", "reason": f"Recorded allergy to {a} (shared ingredient: {', '.join(sorted(cing & ning))})", "source": "patient record"})
        elif cing and (set(c["classes"]) & (set(n["classes"]) | ning)):
            warnings.append({"type": "allergy_class", "severity": "high", "match": "class", "reason": f"Recorded allergy to {a} (same drug class: {', '.join(sorted(set(c['classes']) & (set(n['classes']) | ning)))})", "source": src})
        elif cing and not _ok(n):
            warnings.append({"type": "unchecked_allergy", "severity": "unknown", "match": "uncertain", "reason": f"Allergy '{a}' could not be fully normalised; cross-reactivity not checked", "source": src})
    for ad in adverse:
        shared = cing & set(_norm_any(ad)["ingredients"])
        if shared: warnings.append({"type": "prior_adverse_reaction", "severity": "high", "match": "exact", "reason": f"Prior adverse reaction recorded for {_label(ad)}", "source": "patient record"})
    for med in active_meds:
        m = _label(med); n = _norm_any(med); ning = set(n["ingredients"])
        if cing and not _ok(n):   # SAFETY: an unrecognised current medicine must never silently skip interaction checks
            warnings.append({"type": "unchecked_active_medication", "severity": "unknown", "match": "uncertain",
                "reason": f"Current medicine '{m}' could not be fully recognised, so interactions and duplicates with it were NOT checked. This is not a sign of safety.", "source": src})
        if cing & ning:
            warnings.append({"type": "duplicate_ingredient", "severity": "moderate", "match": "exact", "reason": f"Already taking {m} (same active ingredient: {', '.join(sorted(cing & ning))})", "source": src})
        seen = set()
        for x in cing:
            for y in ning:
                pair = frozenset({x, y})
                if x != y and pair in INTERACTIONS and pair not in seen:
                    seen.add(pair); sev, why = INTERACTIONS[pair]
                    warnings.append({"type": "interaction", "severity": sev, "match": "exact", "reason": f"{cl} + {m} ({x} with {y}): {why}", "source": src})
    return {"candidate": c, "warnings": warnings, "reference": REFERENCE,
        "disclaimer": "Absence of a warning does not mean a medicine is safe. This reference is incomplete. Clinician/pharmacist review is required; this tool never prescribes or changes medicines."}
