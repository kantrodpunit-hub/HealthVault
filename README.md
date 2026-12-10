# HealthVault (prototype)

Health records, symptom routing, doctor and lab booking, and an emergency QR card. FastAPI backend, React frontend.

> **Student/demo prototype. Not a medical device and not clinically reviewed.** Use synthetic data only.

## Run it
Needs Linux, macOS-like shell or WSL with Python 3 (with venv), Node 18+, npm, curl, and `setsid` (standard on Linux).

    bash run.sh

Open http://localhost:5173. The first run installs everything and loads demo data. Ctrl-C stops it.

## Open it on a phone
    bash run.sh --lan

Connect the phone to the same Wi-Fi and open the `App:` address that is printed. Use a trusted home network only: the demo passwords are public.

## Demo logins
See [DEMO_ACCOUNTS.md](DEMO_ACCOUNTS.md).

## Features
- Allergies, diagnoses, medicines and medication safety checks
- Symptom guidance with urgency, suggested specialists, tests and labs
- Lab reports that show which results are high or low
- Emergency card as a QR code, with patient-chosen contents
- Doctor appointments, lab booking and price comparison (demo prices)
- Doctor, lab and admin dashboards

## More
Testing, medicine list import and configuration: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).
