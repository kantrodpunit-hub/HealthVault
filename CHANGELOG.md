# CHANGELOG

## Step 3: medicine list (Kaggle dataset) with search-and-pick

### Added
- `drugs` + `drug_sources` tables; `backend/app/drugs.py` (import, search, `/drugs/search`, `/drugs/meta`, `/drugs/{id}`); `backend/import_drugs.py` (accepts the Kaggle `.csv` or `.zip`); `bash run.sh --drugs FILE`.
- Search: names starting with the query first, then products whose name or ingredients contain every word; case-insensitive; hyphen/space tolerant; discontinued hidden unless asked; limit capped at 25; `%`/`_` are never wildcards.
- `DrugPicker` (accessible combobox: debounced, keyboard, stale-response guard) used in medication history, the patient safety check and doctors' prescribing. Doctors cannot free-type. Patients may opt in to plain text for a medicine not on the list (labelled "not checked").
- Records store `drug_id` plus an **ingredient snapshot**, so old records stay checkable after a re-import. The server overrides any client-sent name.
- Safety engine accepts `{name, ingredients}`: resolves ingredients one by one (spelling aliases such as Amoxycillin, salt words, "A / B" names). Unrecognised ingredients are reported as "not checked" (partial match), never skipped. Ingredient-level history search (checking Dolo finds an earlier Crocin entry).
- `seed.py --reset` keeps the imported list; loads a 40-row bundled sample (`backend/data/sample_drugs.csv`, placeholder manufacturer) only when no list exists.
- Prices in the source file are **not imported** (the app shows no prices).

### Verified in the build sandbox
- Backend `pytest`: **121 passed** (98 before; 23 new in `tests/test_drugs.py`; 3 prescribing tests updated to pick from the list).
- Frontend `tsc` clean, `vite build` OK, preview (mock) build OK; end-to-end UI tests **5 passed** against the real API (updated to pick from the dropdown; new checks that doctors cannot free-type and an unknown name offers no plain-text escape for them).
- Scale check with a **synthetic** 250,000-row file in the dataset's column layout (the real Kaggle file could not be downloaded here): import 11 s; search 60-160 ms per query on SQLite in the sandbox. `bash run.sh --reset --drugs <file>` ran end to end.

### NOT verified
- The real Kaggle file itself (column names are taken from its published description; the importer fails with a clear message if they differ). Real-browser click-testing of the dropdown. PostgreSQL (search uses `LIKE` there instead of the SQLite index range scan). Dataset licence and terms.

### Known limits
- Safety coverage did not grow: only about 50 ingredients have rules. Needs a reviewed interaction source.
- Allergy entry is still free text (the safety check matches it by name/class); an ingredient picker for allergies is the natural next step.
- Existing databases must be rebuilt (`python seed.py --reset`): no migrations yet.

## Step 2: verification pass (first time the Step 1 work was actually run)

### Verified (run for real this pass)
- Backend: `pytest` **61 passed** (all earlier tests plus the ~20 account tests that Step 1 could not run).
- Frontend: `tsc --noEmit` clean, `vite build` OK.
- End-to-end UI tests against a freshly seeded backend: **5 passed** (jsdom, not a real browser).

### Bugs found by running the tests, and fixed
1. **Wrong "today" in the UI (real bug).** The server rejects dates before today on the *clinic* clock (IST), but `todayIso()` used the *browser's* timezone. Any user whose browser date was behind the clinic's (e.g. early morning IST viewed from another timezone, or a UTC machine) could pick "today" and get "That date has passed". `todayIso()` now uses the clinic timezone (`VITE_CLINIC_TZ`, default `Asia/Kolkata`; keep equal to backend `CLINIC_TZ`).
2. **Upcoming vs past appointments** compared clinic-local appointment times to the browser's UTC time (same cause). Now uses `nowClinicIso()`.
3. **Stale responses (real bug).** `useAsync` let a slow older response overwrite a newer one (e.g. changing the appointment date quickly could show the previous date's slots). Only the latest request may now update state.
4. **Flaky e2e test:** the booking test grabbed time-slot buttons before the new date's slots had loaded. It now retries until the slots for the chosen date are present.
5. **Stale UI text:** the lab booking form said slot capacity is not checked; it is (409 when full). Text corrected.

### Still NOT verified
- Real-browser testing, Docker / PostgreSQL, `scripts/kali_test.sh` end to end on Kali (its stages were run by hand here on Ubuntu).
- Everything under "Not done" in Step 1 below is still open.

## Step 1: bug review, fixes and features (this pass; India)

### Bugs found by code review and fixed
1. **Safety:** an unrecognised *current* medicine silently skipped all interaction/duplicate checks. Now an explicit `unchecked_active_medication` warning ("NOT checked ... not a sign of safety") is added.
2. **Safety:** class-level allergies ("NSAIDs", "penicillins") were not understood; strengths/forms ("500 mg tablet", "Dolo 650") made known medicines "unrecognised"; combination products could not be checked per ingredient. Fixed (see README). Two combination brands (Combiflam, Augmentin) are developer-entered and unreviewed.
3. **Time:** appointments and lab dates used the server clock. Now the clinic clock (IST, `CLINIC_TZ`).
4. **Double booking:** only an application check existed. Added a database partial-unique index plus a 409 on conflict.
5. **Login:** response time revealed whether an email exists (no hashing for unknown emails). Now constant work; added a per-email lockout across IPs.
6. **Consent:** granting twice created duplicate active consents. Now idempotent.
7. **Registration** race on a duplicate email returned 500; now 409.
8. **Validation:** doctor work_end before work_start (silently empty slots) and prescription end_date before start_date are now rejected (422).

### Features added
Access log, stop-sharing-with-everyone, change password, signed-in devices / log out everywhere, JSON export, account deletion (+ docs/RETENTION.md), lab slot capacity, global rate limit, security headers, `/health` and `/ready`, `scripts/kali_test.sh`.

### Docs added (documents, not claims)
docs/DATA_SOURCES.md, docs/COMPLIANCE.md (India questions for counsel), docs/CLINICAL_SAFETY.md (hazard log + validation plan), docs/RETENTION.md.

### Verified in the build sandbox
- `tests/test_safety_engine.py`: **8/8 passed** (run for real, pure Python).
- `py_compile` of all backend code and tests: OK. TypeScript syntax-only parse of edited frontend files: no errors.

### NOT verified (sandbox has no network, so pytest/FastAPI/npm could not be installed)
- All API tests, including the new `tests/test_account.py` (about 20 tests) and the 36 earlier ones: **not run**.
- End-to-end UI tests: **not run**. Frontend type-check/build: **not run**.
- Run `bash scripts/kali_test.sh` and send back the output.

### Not done (still open)
Real reference data (no licensed interaction dataset exists to import; see DATA_SOURCES.md), password reset by email, email verification, 2FA, PDF export, rescheduling, doctor/lab credential-document upload and admin queue, notifications, Alembic and Postgres, Docker verification, CI, accessibility audit, privacy policy and terms drafts, clinical content review workflow, symptom questionnaire. Needs humans: clinical review, legal review, penetration test, real-user testing.

## Step 0: "No AI" product decision (this pass)

### Done
- Removed all LLM/AI code paths and config: `LLM_PROVIDER` (config + `.env.example`), the `ai_status` response field,
  the `ai_suggested` provenance value (backend comment and frontend label), and "AI" from the product name
  (FastAPI title, page title, PWA manifest, nav, landing page, README).
- `possible_explanations` removed from the symptom response (the product must never output a diagnosis).
- Symptom check renamed "Symptom guidance". Each response now returns `rules_applied` (rule IDs + descriptions) and
  `content_status` (`reviewed: false`, reviewer/date/source null). The UI shows "Where this guidance comes from" and a
  "Not clinically reviewed" note. Deterministic emergency red-flag rules are unchanged and still short-circuit first.
- Updated `backend/tests/test_core.py` and `frontend/src/e2e.test.tsx` to match.

### Verified (in the build sandbox)
- `python -m py_compile` on every backend file and test: OK.
- TypeScript *syntax-only* parse of the edited frontend files: no syntax errors.
- Grep for `AI|LLM|ai_status|ai_suggested|possible_explanations`: only the intentional "uses no AI" statements remain.

### NOT verified (could not run: sandbox has no package-index/network access, no Docker, no PostgreSQL)
- Backend test suite (36 tests): NOT RUN (pytest/FastAPI/SQLAlchemy not installable here).
- End-to-end UI tests (5): NOT RUN.
- Full frontend type-check/build: NOT RUN (no node_modules).
- Run `cd backend && python -m pytest -q` and the e2e steps in README before trusting this change.

### Still open from this step
- The structured symptom questionnaire and care-pathway content (versioned, with source and last-reviewed date) is NOT built.
  It needs clinician-authored content; the data format and loader can be built, the content cannot be invented.
- The care-pathway sentences currently in `main.py` were written by the developers and are labelled unreviewed.
