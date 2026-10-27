"""Curated reference catalogs. General information only: NOT dosing advice and not a statistical ranking of 'most prescribed'.
Brand names are examples that vary by country; always confirm with a pharmacist. No price data is stored (none is invented)."""
CATALOG_VERSION = "2026-10 curated v1"
def _m(generic, category, uses, brands, note, syn=()):
    return {"generic": generic, "category": category, "uses": uses, "brands": list(brands), "note": note, "synonyms": list(syn)}
MEDICINES = [
 _m("paracetamol", "Pain and fever relief", "Mild to moderate pain (headache, toothache, body ache) and fever.", ["Dolo", "Crocin", "Calpol", "Tylenol"], "Stay within the maximum daily amount on the label or from your doctor; too much can seriously damage the liver. Many cold and flu products also contain it.", ["acetaminophen"]),
 _m("ibuprofen", "NSAID painkiller", "Pain, inflammation and fever (headache, dental pain, period pain, sprains).", ["Brufen", "Advil", "Nurofen"], "Best taken with food. Can irritate the stomach and affect kidneys; often avoided with ulcers, kidney disease or late pregnancy unless a doctor advises."),
 _m("diclofenac", "NSAID painkiller", "Pain and inflammation in joint, muscle and back conditions.", ["Voveran", "Voltaren"], "Same cautions as other NSAIDs: stomach, kidney and heart risks, especially with long use."),
 _m("naproxen", "NSAID painkiller", "Pain and inflammation (arthritis, gout flares, period pain).", ["Naprosyn", "Aleve"], "Same cautions as other NSAIDs."),
 _m("aspirin", "Antiplatelet / NSAID", "Low dose: lowers the risk of clots (heart attack, stroke) only when a doctor advises. Higher doses: pain and fever.", ["Ecosprin", "Disprin"], "Raises bleeding risk. Not for children or teens with viral illness (Reye syndrome)."),
 _m("amoxicillin", "Antibiotic (penicillin)", "Bacterial infections of the ear, throat, sinuses, chest, urinary tract and others.", ["Mox", "Novamox", "Amoxil"], "Does not work on viral colds or flu. Tell your doctor about any penicillin allergy."),
 _m("azithromycin", "Antibiotic (macrolide)", "Bacterial infections of the airways, skin and some other sites.", ["Azithral", "Zithromax"], "Does not work on viral infections."),
 _m("ciprofloxacin", "Antibiotic (fluoroquinolone)", "Urinary and some gut and other bacterial infections.", ["Ciplox", "Cipro"], "Can affect tendons and nerves; usually kept for when other antibiotics are unsuitable."),
 _m("cefixime", "Antibiotic (cephalosporin)", "Bacterial infections such as urinary tract, throat and ear infections.", ["Zifi", "Suprax"], "Tell your doctor about any penicillin allergy."),
 _m("doxycycline", "Antibiotic (tetracycline)", "Acne, respiratory infections and some tick-borne and other infections.", ["Doxt-SL", "Vibramycin"], "Take with a full glass of water and stay upright; can increase sun sensitivity; avoided in pregnancy and young children."),
 _m("metronidazole", "Antimicrobial", "Anaerobic bacterial and parasitic infections (amoebiasis, giardiasis, dental and pelvic infections).", ["Flagyl", "Metrogyl"], "Avoid alcohol during treatment and for the period your doctor or pharmacist advises."),
 _m("omeprazole", "Acid reducer (PPI)", "Acid reflux, heartburn and stomach or duodenal ulcers.", ["Omez", "Prilosec"], "Long-term use should be reviewed by a doctor."),
 _m("pantoprazole", "Acid reducer (PPI)", "Acid reflux, heartburn and stomach or duodenal ulcers.", ["Pan", "Pantocid", "Protonix"], "Long-term use should be reviewed by a doctor."),
 _m("famotidine", "Acid reducer (H2 blocker)", "Heartburn, acid reflux and ulcers.", ["Famocid", "Pepcid"], "Dose may need adjusting in kidney disease."),
 _m("ondansetron", "Anti-nausea", "Nausea and vomiting (gastroenteritis, after surgery, during chemotherapy).", ["Emeset", "Zofran"], "Can cause constipation and, rarely, heart rhythm changes."),
 _m("domperidone", "Anti-nausea / gut motility", "Nausea and bloating.", ["Domstal", "Motilium"], "Short-term use only; can affect heart rhythm in some people."),
 _m("metformin", "Diabetes (biguanide)", "Type 2 diabetes, usually the first medicine used.", ["Glycomet", "Glucophage"], "Usually taken with meals; kidney function is checked during treatment."),
 _m("glimepiride", "Diabetes (sulfonylurea)", "Type 2 diabetes.", ["Amaryl"], "Can cause low blood sugar, especially if meals are skipped."),
 _m("amlodipine", "Blood pressure (calcium channel blocker)", "High blood pressure and angina (chest pain from heart disease).", ["Amlong", "Norvasc"], "Ankle swelling is a common side effect."),
 _m("telmisartan", "Blood pressure (ARB)", "High blood pressure; lowers cardiovascular risk in some patients.", ["Telma", "Micardis"], "Not for use in pregnancy."),
 _m("losartan", "Blood pressure (ARB)", "High blood pressure, diabetic kidney disease and heart failure.", ["Losar", "Cozaar"], "Not for use in pregnancy."),
 _m("ramipril", "Blood pressure (ACE inhibitor)", "High blood pressure, heart failure and after a heart attack.", ["Cardace", "Tritace"], "A dry cough is common; not for use in pregnancy."),
 _m("atenolol", "Beta blocker", "High blood pressure, angina and some heart rhythm problems.", ["Tenormin", "Aten"], "Do not stop suddenly without medical advice."),
 _m("metoprolol", "Beta blocker", "High blood pressure, angina, heart failure and heart rhythm problems.", ["Metolar", "Lopressor"], "Do not stop suddenly without medical advice."),
 _m("atorvastatin", "Cholesterol (statin)", "High cholesterol; lowers the risk of heart attack and stroke.", ["Atorva", "Lipitor"], "Report unexplained muscle pain."),
 _m("rosuvastatin", "Cholesterol (statin)", "High cholesterol; lowers the risk of heart attack and stroke.", ["Rosuvas", "Crestor"], "Report unexplained muscle pain."),
 _m("clopidogrel", "Antiplatelet", "Prevents clots after a heart attack, stent or stroke.", ["Clopilet", "Plavix"], "Raises bleeding risk; do not stop without asking the prescriber."),
 _m("warfarin", "Anticoagulant (blood thinner)", "Prevents and treats blood clots (atrial fibrillation, deep vein thrombosis, mechanical valves).", ["Warf", "Coumadin"], "Needs regular INR blood tests and interacts with many medicines, including common painkillers and antibiotics."),
 _m("levothyroxine", "Thyroid hormone", "Underactive thyroid (hypothyroidism).", ["Thyronorm", "Eltroxin", "Synthroid"], "Usually taken on an empty stomach; dose is adjusted using TSH blood tests."),
 _m("cetirizine", "Antihistamine", "Allergic rhinitis (hay fever), hives and itching.", ["Cetzine", "Zyrtec"], "May cause drowsiness."),
 _m("levocetirizine", "Antihistamine", "Allergic rhinitis, hives and itching.", ["Levocet", "Xyzal"], "May cause drowsiness."),
 _m("fexofenadine", "Antihistamine", "Allergic rhinitis and hives; generally less sedating.", ["Allegra"], "Avoid taking with fruit juice."),
 _m("montelukast", "Asthma / allergy controller", "Prevents asthma symptoms and treats allergic rhinitis.", ["Montair", "Singulair"], "Report mood or sleep changes to your doctor."),
 _m("salbutamol", "Reliever inhaler (bronchodilator)", "Quick relief of wheeze and breathlessness in asthma and COPD.", ["Asthalin", "Ventolin"], "If you need it more often than usual, see a doctor.", ["albuterol"]),
 _m("prednisolone", "Corticosteroid", "Inflammatory, allergic and autoimmune conditions; asthma flare-ups.", ["Wysolone", "Omnacortil"], "Do not stop suddenly after long use; can raise blood sugar and blood pressure."),
 _m("folic acid", "Vitamin supplement", "Folate-deficiency anemia; advised before and in early pregnancy.", ["Folvite"], "Dose depends on the reason; follow your doctor's advice."),
 _m("cholecalciferol", "Vitamin supplement (vitamin D3)", "Treats and prevents vitamin D deficiency.", ["Uprise-D3", "Calcirol"], "Dose and schedule depend on blood levels.", ["vitamin d3", "vitamin d"]),
 _m("ferrous sulfate", "Iron supplement", "Iron-deficiency anemia.", [], "Can darken stools and cause constipation or stomach upset.", ["iron"]),
 _m("loperamide", "Anti-diarrheal", "Short-term relief of non-bloody diarrhea in adults.", ["Imodium"], "Not for bloody diarrhea, fever, or young children."),
 _m("oral rehydration salts", "Rehydration", "Replaces fluid and salts lost in diarrhea and vomiting.", ["Electral", "ORSL"], "The most important treatment for most diarrhea; seek care if unable to keep fluids down.", ["ors"]),
 _m("clotrimazole", "Antifungal (topical)", "Fungal skin infections such as ringworm and athlete's foot, and candidiasis.", ["Candid"], "Complete the course even if skin looks better."),
]
DIAGNOSES = [(n, d, s) for n, d, s in [
 ("Hypertension (high blood pressure)", "Persistently raised blood pressure; often has no symptoms but raises the risk of heart attack, stroke and kidney disease.", "cardiology"),
 ("Type 2 diabetes mellitus", "The body does not use insulin well, leading to high blood sugar over time.", "endocrinology"),
 ("Hypothyroidism", "Underactive thyroid; can cause tiredness, weight gain, feeling cold.", "endocrinology"),
 ("High cholesterol (dyslipidemia)", "Abnormal blood fats that raise cardiovascular risk.", "cardiology"),
 ("Coronary artery disease", "Narrowed heart arteries that can cause angina or heart attack.", "cardiology"),
 ("Heart failure", "The heart does not pump as well as the body needs; causes breathlessness and swelling.", "cardiology"),
 ("Asthma", "Airways that narrow and become inflamed, causing wheeze, cough and breathlessness.", "pulmonology"),
 ("COPD", "Long-term lung disease with airflow limitation, usually linked to smoking.", "pulmonology"),
 ("Allergic rhinitis", "Allergic inflammation of the nose: sneezing, itching, runny or blocked nose.", "general medicine"),
 ("Common cold / acute upper respiratory infection", "Usually viral and self-limiting; antibiotics do not help.", "general medicine"),
 ("Acute pharyngitis / tonsillitis", "Sore throat from viral or bacterial infection.", "general medicine"),
 ("Sinusitis", "Inflammation of the sinuses, often after a cold.", "ENT"),
 ("Otitis media", "Middle-ear infection, common in children.", "ENT"),
 ("Pneumonia", "Infection of the lung tissue; can cause fever, cough and breathlessness.", "pulmonology"),
 ("Urinary tract infection", "Bacterial infection of the bladder or urinary tract: burning urination, frequency.", "general medicine"),
 ("Gastroesophageal reflux disease (GERD)", "Stomach acid flowing back into the food pipe, causing heartburn.", "gastroenterology"),
 ("Gastritis / peptic ulcer", "Inflammation or sores in the stomach or duodenal lining.", "gastroenterology"),
 ("Acute gastroenteritis", "Infection causing diarrhea and vomiting; hydration is the key treatment.", "general medicine"),
 ("Irritable bowel syndrome", "Long-term gut condition with pain, bloating and altered bowel habits.", "gastroenterology"),
 ("Fatty liver disease", "Fat build-up in the liver, often linked to obesity and diabetes.", "gastroenterology"),
 ("Iron-deficiency anemia", "Too little iron to make hemoglobin; causes tiredness and pallor.", "general medicine"),
 ("Vitamin D deficiency", "Low vitamin D; can cause bone and muscle aches.", "general medicine"),
 ("Vitamin B12 deficiency", "Low B12; can cause anemia, tingling and tiredness.", "general medicine"),
 ("Migraine", "Recurrent severe headaches, often with nausea and light sensitivity.", "neurology"),
 ("Tension-type headache", "Common band-like headache linked to stress or posture.", "general medicine"),
 ("Low back pain", "Very common; most episodes improve with time and activity.", "orthopedics"),
 ("Osteoarthritis", "Wear of joint cartilage causing pain and stiffness.", "orthopedics"),
 ("Rheumatoid arthritis", "Autoimmune joint inflammation causing swelling and morning stiffness.", "rheumatology"),
 ("Dengue fever", "Mosquito-borne viral fever; platelet counts are monitored.", "general medicine"),
 ("Malaria", "Mosquito-borne parasitic infection causing cyclical fever.", "general medicine"),
 ("Typhoid (enteric fever)", "Bacterial infection spread through contaminated food and water.", "general medicine"),
 ("Tuberculosis", "Bacterial infection, usually of the lungs, needing months of combined treatment.", "pulmonology"),
 ("Depression", "Persistent low mood or loss of interest that affects daily life.", "psychiatry"),
 ("Anxiety disorder", "Excessive, persistent worry with physical symptoms.", "psychiatry"),
 ("Atopic dermatitis (eczema)", "Dry, itchy, inflamed skin, often starting in childhood.", "dermatology"),
 ("Acne vulgaris", "Blocked and inflamed skin pores, common in teenagers and young adults.", "dermatology"),
 ("Fungal skin infection (tinea)", "Ringworm and similar infections causing itchy, scaly patches.", "dermatology"),
 ("Chronic kidney disease", "Gradual loss of kidney function; monitored with creatinine and urine tests.", "nephrology"),
 ("Polycystic ovary syndrome (PCOS)", "Hormonal condition with irregular periods and raised androgens.", "gynecology"),
 ("Obesity", "Excess body fat that raises the risk of diabetes, heart disease and joint problems.", "endocrinology"),
 ("Insomnia", "Difficulty falling or staying asleep.", "general medicine"),
 ("Conjunctivitis", "Red, irritated eye from infection or allergy.", "ophthalmology")]]
LAB_TESTS = [{"id": i, "name": n, "category": c, "measures": d, "prep": p} for i, n, c, d, p in [
 ("cbc", "Complete blood count (CBC)", "Hematology", "Red cells, white cells, hemoglobin and platelets; helps look for anemia, infection and platelet problems.", "Usually none."),
 ("hb", "Hemoglobin", "Hematology", "The oxygen-carrying protein in red blood cells; used to check for anemia.", "Usually none."),
 ("esr", "ESR", "Hematology", "A non-specific marker of inflammation.", "Usually none."),
 ("fbs", "Fasting blood glucose", "Diabetes", "Blood sugar after fasting.", "Usually 8 to 12 hours without food (water is fine). Follow your lab's instructions."),
 ("ppbs", "Post-meal blood glucose", "Diabetes", "Blood sugar about 2 hours after a meal.", "Follow your lab's instructions on timing."),
 ("hba1c", "HbA1c", "Diabetes", "Average blood sugar over roughly the last 3 months.", "Usually no fasting needed."),
 ("lipid", "Lipid profile", "Heart", "Cholesterol (total, LDL, HDL) and triglycerides.", "Some labs ask for 9 to 12 hours fasting, others accept non-fasting. Follow your lab's instructions."),
 ("lft", "Liver function tests (LFT)", "Liver", "Liver enzymes and bilirubin; shows how the liver is doing.", "Follow your lab's instructions."),
 ("kft", "Kidney function tests (KFT)", "Kidney", "Creatinine, urea and related markers of kidney function.", "Follow your lab's instructions."),
 ("creat", "Serum creatinine", "Kidney", "A waste product used to estimate kidney function.", "Usually none."),
 ("uric", "Uric acid", "Metabolic", "Raised levels are linked to gout.", "Follow your lab's instructions."),
 ("tsh", "TSH", "Thyroid", "Thyroid-stimulating hormone; the main screening test for thyroid function.", "Usually none."),
 ("thyroid", "Thyroid profile (T3, T4, TSH)", "Thyroid", "Thyroid hormones and TSH together.", "Usually none."),
 ("vitd", "Vitamin D (25-OH)", "Vitamins", "Vitamin D level in the blood.", "Usually none."),
 ("b12", "Vitamin B12", "Vitamins", "B12 level; low levels can cause anemia and nerve symptoms.", "Follow your lab's instructions."),
 ("ferritin", "Serum ferritin / iron studies", "Hematology", "Iron stores and iron availability.", "Follow your lab's instructions."),
 ("urine", "Urine routine and microscopy", "Urine", "Looks for infection, blood, protein and sugar in urine.", "Midstream sample in a clean container."),
 ("urineculture", "Urine culture and sensitivity", "Urine", "Grows bacteria to identify infection and the antibiotics that work.", "Clean-catch midstream sample; ideally before starting antibiotics if your doctor advises."),
 ("crp", "C-reactive protein (CRP)", "Inflammation", "A marker of inflammation or infection.", "Usually none."),
 ("dengue", "Dengue NS1 antigen / IgM", "Infection", "Detects dengue infection; timing in the illness matters.", "Usually none."),
 ("malaria", "Malaria antigen / smear", "Infection", "Detects malaria parasites.", "Usually none."),
 ("electrolytes", "Serum electrolytes (sodium, potassium)", "Metabolic", "Salt balance; relevant to dehydration, kidney and heart conditions.", "Usually none."),
 ("calcium", "Serum calcium", "Metabolic", "Calcium level in blood.", "Follow your lab's instructions."),
 ("ptinr", "PT / INR", "Clotting", "Blood clotting time; used to monitor warfarin.", "Usually none; tell the lab you take warfarin."),
 ("hbsag", "Hepatitis B surface antigen", "Infection", "Screens for hepatitis B infection.", "Usually none."),
 ("stool", "Stool routine and microscopy", "Stool", "Looks for infection, parasites and blood.", "Sample in a clean container as the lab instructs.")]]
LAB_TEST_BY_ID = {t["id"]: t for t in LAB_TESTS}
LAB_SLOTS = ["07:00-09:00", "09:00-11:00", "11:00-13:00", "15:00-17:00"]
def _find(name):
    k = name.strip().lower()
    for md in MEDICINES:
        if k == md["generic"] or k in md["synonyms"] or k in [b.lower() for b in md["brands"]]: return md
def get_medicine(name): return _find(name)
def search_medicines(q=None, limit=30):
    out = []
    for md in MEDICINES:
        if q:
            k = q.strip().lower(); mb = next((b for b in md["brands"] if k in b.lower()), None)
            if not (k in md["generic"] or any(k in s for s in md["synonyms"]) or mb or k in md["uses"].lower() or k in md["category"].lower()): continue
            out.append({**md, "matched_brand": mb})
        else: out.append({**md, "matched_brand": None})
    return out[:limit]
def search_diagnoses(q=None):
    k = (q or "").lower(); return [{"name": n, "description": d, "specialty": s} for n, d, s in DIAGNOSES if not k or k in n.lower() or k in d.lower() or k in s]
