# HealthVault (prototype)
Rule-based decision-support prototype. **It uses no AI, LLM or machine learning.** Every output is meant to be traceable to a named rule, a dataset version or reviewed content. NOT clinically validated; not for real diagnosis or prescribing.

## Quickest way to run it locally (one command)
    bash run.sh            # first run installs everything and seeds SYNTHETIC demo data; later runs start in seconds; Ctrl-C stops both servers
    bash run.sh --reset    # rebuild the demo database
    bash run.sh --lan      # also open it to your local network (e.g. your phone on the same Wi-Fi; home network only, demo logins have a known password)
    bash run.sh test       # full automated check
Opens http://localhost:5173. Logs are in `.run/`. Development only (`APP_ENV=development`).

## Medicine list (Kaggle dataset): search-and-pick instead of typing
Medicines are chosen from a searchable dropdown (brand or generic name; shows ingredients, pack and manufacturer). A small 40-row SAMPLE is loaded automatically so the demo works. To use the real list:

1. Download "A-Z Medicine Dataset of India" (author *shudhanshusingh*) from Kaggle: either in the browser (Download button gives a `.zip`), or with the CLI: `pip install kaggle`, put your API token in `~/.kaggle/kaggle.json`, then `kaggle datasets download -d shudhanshusingh/az-medicine-dataset-of-india` (check the exact name on the dataset page).
2. Import it (about 10-60 s for ~250k rows; the `.zip` can be used as is):

       bash run.sh --drugs ~/Downloads/az-medicine-dataset-of-india.zip     # imports, then starts the app
       # or, without starting the app:  cd backend && . .venv/bin/activate && python import_drugs.py path/to/file.zip

3. `bash run.sh --reset` rebuilds the demo accounts but **keeps** the imported list. Re-importing replaces it (a failed import never wipes the current list).

How it behaves: doctors can only prescribe a medicine picked from the list (discontinued products hidden). Patients pick too; if something is not on the list they can explicitly choose "use as plain text", which is stored but never checked by ingredient and is labelled as such. The server takes the name and ingredients from the list, not from what the browser sends. **Prices are not imported.** The list gives names and ingredients only: the safety rules still cover only the ingredients in `safety.py`, and every other ingredient shows as "not checked". Licence and terms of the dataset are not yet checked: see `docs/DATA_SOURCES.md`.

## Test it on Kali (one command)
Prerequisites (once): `sudo apt update && sudo apt install -y python3 python3-venv python3-pip nodejs npm curl git`. Node must be 18 or newer (`node -v`); if the Kali package is older, install Node with nvm.

    unzip healthvault-v2.zip && cd healthvault-v2      # or wherever you extracted it
    bash scripts/kali_test.sh

The script creates `backend/.venv` (nothing is installed system-wide), runs the backend tests, installs the frontend and type-checks it, starts a freshly seeded backend on port 8000, runs the end-to-end UI tests against it, and prints `ALL CHECKS PASSED` or the names of the failed stages. It needs internet for pip and npm, and a free port 8000. If a stage fails, copy the output (and `/tmp/healthvault-backend.log`) back so it can be fixed.

To try the app by hand afterwards:

    cd backend && . .venv/bin/activate && python seed.py --reset && uvicorn app.main:app --reload     # terminal 1
    cd frontend && npm run dev                                                                          # terminal 2: http://localhost:5173

## Run locally
Backend (terminal 1):

    cd backend && pip install -r requirements.txt
    python seed.py --reset            # synthetic demo data (refuses to run if APP_ENV=production)
    uvicorn app.main:app --reload     # API docs: http://localhost:8000/docs

Frontend (terminal 2):

    cd frontend && npm install && npm run dev     # http://localhost:5173

Demo logins (password `demo-password-123`): `demo.patient@example.test`, `demo.admin@example.test`.
Tests: `cd backend && python -m pytest -q` (no paid services; the suite now also includes tests/test_safety_engine.py and tests/test_account.py).

## Upgrading an existing database
This version adds tables and columns (the medicine list, `drug_id` and `ingredients` on prescriptions). If you ran an older version, delete `backend/healthvault.db` and run `python seed.py --reset` (the demo data is rebuilt; any accounts you created are lost).
Demo logins (password `demo-password-123`): `demo.patient@example.test`, `alder@example.test` (doctor), `demo.admin@example.test`, `lab1@example.test` (lab staff). Lab accounts are created by admins/seed only.

## Pathology labs, booking, prescribing
- Doctor appointments: doctors set working days/hours on My profile; patients pick a free slot from a doctor's profile and may tick "share my record".
- Lab tests: browse labs, book tests (visit or home collection, time window). Lab staff publish results; values outside the lab's printed range are flagged, and the report appears in the patient's Lab reports. Patients can also type in older reports (marked unverified) and share any report with a chosen doctor, per report and revocable.
- Doctors write prescriptions in the patient's record (requires the patient to have shared their record). Allergy, interaction and duplicate checks run first; serious warnings must be acknowledged with a written reason. Prescriptions appear in the patient's app as clinician-confirmed and can't be deleted by the patient.
- Health guide: curated catalog of common medicines (with brand names), conditions and lab tests. "Generic and cheaper options" explains same-ingredient generics; the app has NO price data and shows none.

## End-to-end tests (real UI code against the real API)
    cd backend && rm -f e2e.db && DATABASE_URL=sqlite:///./e2e.db uvicorn app.main:app --port 8000   # terminal 1
    cd frontend && npm run test:e2e                                                                 # terminal 2
Needs the seeded demo data (`DATABASE_URL=sqlite:///./e2e.db python seed.py --reset` before starting the server). Drives registration, doctor and lab booking, lab report delivery and sharing, in-app prescribing with an allergy override, allergies, medication history, safety warnings, emergency symptom alert, doctor sharing/revoking and silent token refresh through the React screens (jsdom, not a real browser).

## Docker (not yet tested; no Docker in the build sandbox)
    cp .env.example .env     # set SECRET_KEY and DB_PASSWORD
    docker compose up --build
    docker compose exec backend python seed.py --reset   # demo data, development only
App: http://localhost:8080 · API docs: http://localhost:8000/docs

## Implemented
- Privacy and account (Settings): patient access log (who viewed what and when), stop sharing with everyone, change password (ends all sessions), signed-in devices and log out everywhere, JSON data export, account deletion with a documented retention split (docs/RETENTION.md).
- Operations: `/health` and `/ready`, security headers (nosniff, frame deny, no-store, CSP for the API, HSTS in production).
- Medication safety now also: strips strength/form words ("Paracetamol 500 mg", "Dolo 650"), splits combinations, models two combination brands, understands class-level allergies (NSAIDs, penicillins), and flags every unrecognised *current* medicine as "not checked" instead of skipping it silently.
- Refresh sessions: 15-min access tokens, 7-day rotating refresh tokens (hashed in DB, reuse revokes all sessions, logout revokes).
- Rate limiting: login lockout (5 failures / 5 min per IP+email, plus a per-email cap across IPs) and a global per-IP limit (`RATE_LIMIT_PER_MIN`, default 600). In-memory, so single-process only.
- Auth (scrypt + short-lived JWT), backend role checks, per-patient ownership (404 for others' IDs), revocable read-only doctor consent, audit log.
- Allergies / diagnoses / medication history with provenance + verified flag; removal keeps history.
- Deterministic medication safety engine (allergy, class, duplicate, interaction, prior reaction; unknowns reported as unchecked).
- Deterministic emergency red-flag triage. "Symptom guidance" returns generic, rule-labelled next-step text (each response lists the rule IDs applied and states that the wording is not clinically reviewed). It never outputs a diagnosis or probability.
- Doctor directory, transparent ranking (Wilson lower bound; suppressed below 30 known outcomes / 6 months), admin-only credential verification.
- Emergency card: patient-selected details as an offline QR code.
- React UI: landing, login/register, patient dashboard, allergies, medical history, medication history (search/filter), symptom check, medication safety report, emergency card, doctor directory/profile/compare, sharing settings, doctor dashboard (read-only patient view), admin credential review.

## Known limitations / not built
- Catalogs (medicines, conditions, lab tests) are curated starter lists written for this prototype, not statistical "most prescribed" data, and have not been clinically reviewed. Brand names are examples and vary by country.
- No prices, no pharmacy ordering, no payments, no reminders or notifications, no PDF upload/OCR for reports. Appointment and lab dates use the clinic clock (IST by default, `CLINIC_TZ`); slots cannot be double-booked (database rule) and lab time windows have a capacity limit (`LAB_SLOT_CAPACITY`).
- Lab and doctor credentials are not independently verified. Prescriptions are records inside this app; they are not legally valid e-prescriptions.
- Medication reference is a small TEST FIXTURE; real reference data (RxNorm + drug labels + a licensed interaction dataset) is workstream 1 and not yet done. Note: RxNorm and DailyMed are U.S.-centric; see CHANGELOG.md.
- No structured symptom questionnaire or condition-specific care pathways yet (they need clinician-authored, versioned content). No dosage/contraindication rules.
- Not built: password reset by email, email verification, two-factor sign-in, PDF export, appointment rescheduling, Alembic migrations, doctor/lab credential-document upload. SQLite by default; PostgreSQL and Docker Compose are untested.
- Frontend uses plain controlled forms rather than React Hook Form/Zod/shadcn/Recharts; outcome CIs are drawn with CSS.
- Frontend is type-checked, built and covered by 5 end-to-end tests (jsdom, against the real API); it has not been click-tested in a real browser.
- Compliance is not assessed. See docs/COMPLIANCE.md (India: questions for counsel), docs/CLINICAL_SAFETY.md, docs/DATA_SOURCES.md, docs/RETENTION.md.
