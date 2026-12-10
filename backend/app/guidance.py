"""Deterministic symptom routing. Weighted keyword rules, not a diagnosis. NOT clinically reviewed."""
import re
from sqlalchemy import select
from . import models as m, catalog
# key: (label, specialty, "strong terms", "weak terms", [test ids], urgent-if)
P = {
 "heart": ("Heart and blood pressure", "cardiology", "palpitation|high blood pressure|high bp|irregular heartbeat|racing heart|swollen ankle", "dizz|tired on exertion", ["lipid","electrolytes","tsh","kft"], "chest pain, fainting or breathlessness"),
 "resp": ("Breathing and lungs", "pulmonology", "cough|wheez|phlegm|asthma", "fever|night sweat", ["cbc","crp","esr"], "breathlessness, blue lips or coughing blood"),
 "ent": ("Ear, nose and throat", "ent", "sore throat|ear pain|earache|sinus|blocked nose|hoarse|tonsil|ringing in", "fever|runny nose|sneez", ["cbc","crp"], "drooling, or inability to swallow or open the mouth"),
 "gut": ("Stomach and liver", "gastroenterology", "stomach|abdom|diarrh|loose motion|constipat|acidity|heartburn|vomit|jaundice|yellow eyes|bloat", "nausea|appetite", ["cbc","lft","stool","electrolytes"], "severe or worsening belly pain, black stool or no fluids staying down"),
 "sugar": ("Blood sugar and hormones", "endocrinology", "thirst|frequent urinat|weight gain|weight loss|thyroid|diabet|hair (fall|loss)|cold intolerance", "tired|fatigue|blurred vision", ["fbs","hba1c","thyroid"], "confusion, fruity breath or extreme drowsiness"),
 "urine": ("Urinary and kidney", "urology", "burning.{0,15}urin|painful urination|blood in (the )?urine|kidney|flank pain", "frequent urinat|fever", ["urine","urineculture","creat","kft"], "fever with back pain, or being unable to pass urine"),
 "neuro": ("Brain and nerves", "neurology", "headache|migraine|numb|tingling|tremor|memory|vertigo", "dizz|blurred vision", ["cbc","b12","electrolytes"], "sudden severe headache, weakness, confusion or vision loss"),
 "joint": ("Bones and joints", "orthopaedics", "joint|knee|back pain|shoulder|neck pain|sprain|swelling in.{0,10}(leg|hand)", "stiff|ache", ["esr","crp","uric","vitd","calcium"], "a limb you cannot move or bear weight on, or a hot swollen joint"),
 "skin": ("Skin", "dermatology", "rash|itch|acne|eczema|hives|skin|mole", "hair (fall|loss)", ["cbc"], "a rapidly spreading or blistering rash"),
 "mind": ("Mood and sleep", "psychiatry", "anxi|depress|panic|insomnia|can'?t sleep|stress|low mood", "tired|fatigue", ["tsh","b12","vitd"], "any thought of harming yourself or others"),
 "women": ("Women's health", "gynaecology", "period|menstru|pregnan|vaginal|pelvic", "cramp", ["cbc","ferritin","tsh","urine"], "heavy bleeding, severe pelvic pain or any bleeding in pregnancy"),
 "fever": ("Fever and infection", "general medicine", "fever|chills|body ache", "weak|sweat", ["cbc","dengue","malaria","urine","crp"], "stiff neck, confusion, rash that does not fade, or bleeding gums"),
 "blood": ("Tiredness and nutrition", "general medicine", "tired|fatigue|weakness|pale", "dizz|hair (fall|loss)", ["cbc","ferritin","b12","vitd","tsh"], "fainting or breathlessness at rest"),
}
def _days(s):
    x = re.search(r"(\d+)\s*(hour|day|week|month|year)", (s or "").lower())
    return None if not x else int(x[1]) * {"hour": 0, "day": 1, "week": 7, "month": 30, "year": 365}[x[2]]
def assess(db, main, associated, duration, severity, history):
    neg = r"\b(?:no|not|without|denies)\s+(?:any\s+)?\w+"
    head, rest = (re.sub(neg, " ", t.lower()) for t in (main, " , ".join(associated)))
    hits = []
    for k, (label, spec, strong, weak, tests, urgent) in P.items():
        score, found = 0, []
        for terms, w in ((strong, 3), (weak, 1)):
            for t in terms.split("|") if "(" not in terms else re.split(r"\|(?![^()]*\))", terms):
                for text, boost in ((head, 2), (rest, 1)):
                    x = re.search(r"\b(?:" + t + r")\w*", text)
                    if x: score += w * boost; found.append(x[0]); break
        if score >= 3: hits.append((score, k, found))
    hits.sort(key=lambda h: -h[0]); hits = hits[:3]
    days, reasons, level = _days(duration), [], 0
    def raise_(n, why):
        nonlocal level
        level = max(level, n); reasons.append(why)
    text = head + " " + rest
    if (severity or 0) >= 7: raise_(2, f"severity {severity}/10")
    if re.search(r"black stool|blood in|stiff neck|pregnan.*(pain|bleed)|(pain|bleed).*pregnan", text): raise_(2, "a warning feature in your description")
    if days is not None and days >= 3 and "fever" in text: raise_(2, "fever for 3 days or more")
    if days is not None and days >= 14: raise_(1, "lasting two weeks or more")
    if (severity or 0) >= 4: raise_(1, f"moderate severity {severity}/10")
    if history and hits: raise_(1, "you have recorded conditions: " + ", ".join(history[:3]))
    pathway = ["Self-care and monitoring is reasonable. Book a visit if it persists beyond a few days or worsens.",
               "Book an appointment within the next few days.", "Get seen by a doctor today or within 24 hours."][level]
    specs = [P[k][1] for _, k, _ in hits] or ["general medicine"]
    ids = list(dict.fromkeys(t for _, k, _ in hits for t in P[k][4][:4]))[:6]
    docs = []
    for p, u in db.execute(select(m.DoctorProfile, m.User).join(m.User, m.User.id == m.DoctorProfile.user_id).where(m.DoctorProfile.accepting_patients)):
        want = specs + ["general medicine"]
        if p.specialty.lower() in want:
            docs.append((want.index(p.specialty.lower()), not p.credentials_verified, -(p.years_experience or 0),
                         {"id": u.id, "name": u.full_name, "specialty": p.specialty, "location": p.location, "years": p.years_experience, "verified": p.credentials_verified}))
    labs = [{"id": l.id, "name": l.name, "city": l.city, "home_collection": l.home_collection, "offers": len(set(ids) & set(l.test_ids)), "of": len(ids)} for l in db.scalars(select(m.Lab))]
    return {"urgency": ["routine", "soon", "urgent"][level], "care_pathway": pathway, "why": reasons,
            "areas": [{"area": P[k][0], "specialty": P[k][1], "matched": f, "urgent_if": P[k][5]} for _, k, f in hits],
            "suggested_specialty": specs[0],
            "suggested_tests": [{"id": i, "name": catalog.LAB_TEST_BY_ID[i]["name"], "prep": catalog.LAB_TEST_BY_ID[i]["prep"]} for i in ids],
            "doctors": [d[-1] for d in sorted(docs, key=lambda d: d[:3])][:4],
            "labs": sorted([l for l in labs if l["offers"]], key=lambda l: -l["offers"])[:3]}
