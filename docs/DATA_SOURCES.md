# Data sources (status: honest inventory, nothing here is "approved")

## What the app uses today
| Data | Where | Source | Status |
|---|---|---|---|
| Medication safety rules (interactions, classes, combination products) | `backend/app/safety.py`, `backend/app/catalog.py` | Written by the developers as a **test fixture** | **Not a clinical reference. Not reviewed.** Version label `0.1-fixture`. Every result says the reference is incomplete. |
| Medicine / condition / lab-test catalog | `backend/app/catalog.py` | Developer-written starter lists | Not reviewed by a clinician. Brand names are examples only. |
| Symptom guidance and emergency red flags | `backend/app/main.py`, `backend/app/triage.py` | Developer-written rules | Not reviewed. Each response lists rule IDs and says so. |
| Similar cases, doctor outcome statistics | seed data | **Synthetic** | Labelled synthetic in the UI. Never use real patient data here. |
| Medicine list for pickers (product names + the ingredients each listing prints) | `drugs` table, loaded by `backend/import_drugs.py` | Kaggle "A-Z Medicine Dataset of India" (shudhanshusingh), a third-party compilation; a **40-row bundled sample** is used until it is imported | **Not clinically reviewed. Licence and terms NOT yet checked** (see below). Carries no interactions, dosing or prices. Provenance (file name, SHA-256, row counts, import time) is stored in `drug_sources` and shown by `GET /drugs/meta`. |
| Prices | none | none | The app stores and shows no prices. The Kaggle file has a price column; the importer deliberately discards it. |

## Sources checked during development (this matters for the next step)
- **NLM RxNav drug-interaction API: discontinued.** A web check in Oct 2026 found NLM retired this free service in January 2024. There is therefore **no free, official, structured drug-interaction dataset** to import. An interaction dataset must be licensed (or clinician-authored and reviewed), and you must supply it.
- **RxNorm (US National Library of Medicine):** NLM's "Current Prescribable Content" subset is described as available without a UMLS licence, with an attribution requirement; the full RxNorm release needs a free UMLS licence. **Re-read the current Terms of Service before use**: https://www.nlm.nih.gov/research/umls/rxnorm/docs/termsofservice.html
  - **India caveat:** RxNorm covers U.S. products. Indian brands (Dolo, Crocin, Combiflam...) will mostly not be in it. It can still normalise *generic ingredient names*, which are the same worldwide, but brand->ingredient mapping for India needs an Indian source.
- **openFDA / DailyMed drug labels:** **not yet checked** (terms, attribution, and the fact that they describe U.S.-approved labels). Do not rely on them until checked.

## Candidate India-specific sources (names only; licences and formats NOT checked)
- CDSCO approved-drug information; Indian Pharmacopoeia Commission publications; the National List of Essential Medicines; Pradhan Mantri Bhartiya Janaushadhi Pariyojana (Jan Aushadhi) product list for generic prices. For each: confirm the licence/terms of reuse, the data format, and the update date **before** importing. Show price only with its source and date.

## The Kaggle medicine list (added in Step 3)
- **What it gives us:** about 250,000 Indian product listings with name, manufacturer, pack size, discontinued flag and up to two printed ingredients with strengths. It replaces free typing with a search-and-pick list for patients' medication history, the safety check and doctors' prescribing.
- **What it does NOT give us:** any interaction, contraindication, dose, or class information. The safety engine's rules still cover only the ingredients in `safety.py` (about 50). Every other ingredient is reported as **"not checked"**, never as safe. Picking from a 250,000-item list therefore makes *names* reliable, not *safety checks* complete. Closing that gap needs a reviewed interaction source (see above).
- **Data quality is unverified.** It is a third-party compilation of product pages, not a regulator's register. Spelling variants ("Amoxycillin"), salt forms ("Diclofenac Potassium") and "A / B" alternative names occur; `safety.resolve_ingredient` maps the common ones (aliases and salt words are developer-entered, unreviewed). Combination and unusual listings may be wrong or incomplete. Discontinued products are hidden from doctors by default.
- **Licence / terms: NOT checked. Do this before any use beyond a private prototype.** Read the licence on the dataset's Kaggle page and the terms of the site the data was originally collected from. Commercial or public deployment may not be allowed. Record the answer here.
- **Reproducibility:** each import replaces the list and stores the file's SHA-256, so any record can be traced to the exact file. Prescriptions and history entries also keep a *snapshot* of the ingredients they were saved with, so re-importing a newer file never changes old records.

## Rules for any future import
Record per record: source name, version, import date, licence. Show them on every warning. A medicine that is not matched stays "not checked". "No warning found" is never shown as "safe".
