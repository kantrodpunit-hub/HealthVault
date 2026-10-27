# Data sources (status: honest inventory, nothing here is "approved")

## What the app uses today
| Data | Where | Source | Status |
|---|---|---|---|
| Medication safety rules (interactions, classes, combination products) | `backend/app/safety.py`, `backend/app/catalog.py` | Written by the developers as a **test fixture** | **Not a clinical reference. Not reviewed.** Version label `0.1-fixture`. Every result says the reference is incomplete. |
| Medicine / condition / lab-test catalog | `backend/app/catalog.py` | Developer-written starter lists | Not reviewed by a clinician. Brand names are examples only. |
| Symptom guidance and emergency red flags | `backend/app/main.py`, `backend/app/triage.py` | Developer-written rules | Not reviewed. Each response lists rule IDs and says so. |
| Similar cases, doctor outcome statistics | seed data | **Synthetic** | Labelled synthetic in the UI. Never use real patient data here. |
| Prices | none | none | The app stores and shows no prices. |

## Sources checked during development (this matters for the next step)
- **NLM RxNav drug-interaction API: discontinued.** A web check in Oct 2026 found NLM retired this free service in January 2024. There is therefore **no free, official, structured drug-interaction dataset** to import. An interaction dataset must be licensed (or clinician-authored and reviewed), and you must supply it.
- **RxNorm (US National Library of Medicine):** NLM's "Current Prescribable Content" subset is described as available without a UMLS licence, with an attribution requirement; the full RxNorm release needs a free UMLS licence. **Re-read the current Terms of Service before use**: https://www.nlm.nih.gov/research/umls/rxnorm/docs/termsofservice.html
  - **India caveat:** RxNorm covers U.S. products. Indian brands (Dolo, Crocin, Combiflam...) will mostly not be in it. It can still normalise *generic ingredient names*, which are the same worldwide, but brand->ingredient mapping for India needs an Indian source.
- **openFDA / DailyMed drug labels:** **not yet checked** (terms, attribution, and the fact that they describe U.S.-approved labels). Do not rely on them until checked.

## Candidate India-specific sources (names only; licences and formats NOT checked)
- CDSCO approved-drug information; Indian Pharmacopoeia Commission publications; the National List of Essential Medicines; Pradhan Mantri Bhartiya Janaushadhi Pariyojana (Jan Aushadhi) product list for generic prices. For each: confirm the licence/terms of reuse, the data format, and the update date **before** importing. Show price only with its source and date.

## Rules for any future import
Record per record: source name, version, import date, licence. Show them on every warning. A medicine that is not matched stays "not checked". "No warning found" is never shown as "safe".
