# Clinical safety: hazard log and validation plan (DRAFT, not clinician-reviewed)

Status: written by developers. **No clinician has reviewed this.** "Mitigation in code" means a rule or test exists, not that it is clinically sufficient.

| ID | Hazard | Possible harm | Mitigation in code / process | Residual risk |
|---|---|---|---|---|
| H1 | Reference data is a small fixture, so most interactions are not known | A harmful combination shows no warning and is read as safe | Every result says "absence of a warning does not mean safe"; unknown medicines are labelled "not checked"; reference marked non-comprehensive | **High** until a licensed, reviewed dataset is integrated |
| H2 | A current medicine is unrecognised (e.g. an Indian brand) | Interactions with it are never checked | Engine now emits `unchecked_active_medication` for every unrecognised current medicine (tested) | Medium: still no check, only a visible gap |
| H3 | Wrong match from stripping strengths/forms ("Dolo 650" -> paracetamol) | Wrong ingredient assumed | Result shows `normalised` and asks the user to confirm; partial matches are flagged | Medium |
| H4 | Class allergy names or spellings not understood | Missed allergy | Unknown allergy names produce `unchecked_allergy`; "NSAIDs" and "penicillins" understood | Medium |
| H5 | Combination products with unknown contents | Duplicate ingredient or hidden allergen | Only two combinations are modelled (Combiflam, Augmentin; developer-entered). Others are "not recognised" | **High** for combinations |
| H6 | Stale reference data | Outdated warning logic | Version label only; no review date or update process yet | High |
| H7 | Wrong-patient record | Wrong allergy/medication shown to a doctor | Owner/consent checks on every endpoint; 404 for other IDs; doctors read-only; prescribing needs consent; tests | Medium: no patient-identity verification at registration |
| H8 | Patient-entered data is wrong or missing | False reassurance ("no allergies") | Provenance and "unverified" labels; `no_allergy_data` warning | Medium |
| H9 | Emergency keywords missed by the red-flag rules | Delayed care | Deterministic keyword rules shown first; wording is generic | **High**: keyword matching is not triage |
| H10 | Generic symptom guidance wording | Patient under- or over-reacts | Labelled unreviewed; never gives diagnoses or probabilities | Medium |
| H11 | Clinician ignores or overrides a warning | Harm | Serious warnings need an acknowledgement and written reason (stored) | Low-Medium |
| H12 | Time zone / date errors for appointments or active medicines | Missed visit; wrong "active" status | Clinic clock fixed to IST (tested) | Low |
| H13 | Double-booking | Missed or crowded appointment | Database-level unique slot rule + conflict error (tested) | Low |
| H14 | Doctor credentials shown as verified without evidence | Trust in an unqualified person | Verification is admin-only; **no evidence upload or audit of what was checked yet** | **High** |
| H15 | Synthetic data mistaken for real | Misleading outcomes | Synthetic labels throughout; seed refuses to run in production | Low |
| H16 | Outcome statistics misread | Poor doctor choice | Minimum sample and observation period; not severity-adjusted (stated) | Medium |

## Validation plan for an independent clinician / pharmacist
1. Review `catalog.py`, `safety.py`, `triage.py` and the symptom-guidance text line by line; mark each item accept / change / remove, with source and date.
2. Build a test set of at least 100 real-world-style medication lists (include Indian brands and combination tablets). Record, per case, expected warnings vs. actual; count misses and false alarms.
3. Review the red-flag keywords against local emergency guidance; test misspellings and Hindi/transliterated terms.
4. Walk the prescribing flow with 10 scenarios (allergy, duplicate, interaction, unrecognised medicine); confirm the clinician can see why each warning fired and its source.
5. Sign-off: nothing is shown as "reviewed" until a named reviewer and date are recorded.
