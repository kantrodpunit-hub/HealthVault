#!/usr/bin/env bash
# One-command test run for Kali / Debian / Ubuntu. Run from the project root:  bash scripts/kali_test.sh
# Steps: venv + deps -> backend tests -> frontend install + type-check -> seeded backend -> end-to-end UI tests.
# Needs internet (pip + npm). Uses ports 8000. Nothing is installed system-wide (Python deps go in backend/.venv).
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
RED=$'\e[31m'; GRN=$'\e[32m'; YEL=$'\e[33m'; OFF=$'\e[0m'; FAILED=()
step() { echo; echo "${YEL}== $* ==${OFF}"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "${RED}Missing '$1'.${OFF} Install with: $2"; exit 2; }; }
need python3 "sudo apt update && sudo apt install -y python3 python3-venv python3-pip"
need node    "sudo apt install -y nodejs npm   (Node 18+ required; if 'node -v' is older, use https://github.com/nvm-sh/nvm)"
need npm     "sudo apt install -y npm"
need curl    "sudo apt install -y curl"
NODE_MAJOR=$(node -p 'process.versions.node.split(".")[0]'); [ "$NODE_MAJOR" -ge 18 ] || { echo "${RED}Node $NODE_MAJOR is too old; need 18+.${OFF}"; exit 2; }
python3 -c 'import venv, ensurepip' 2>/dev/null || { echo "${RED}python3-venv missing.${OFF} sudo apt install -y python3-venv"; exit 2; }
if (echo > /dev/tcp/127.0.0.1/8000) 2>/dev/null; then echo "${RED}Port 8000 is already in use. Stop that process first.${OFF}"; exit 2; fi

step "1/5 Backend: virtualenv and dependencies"
cd "$ROOT/backend"
[ -d .venv ] || python3 -m venv .venv
# shellcheck disable=SC1091
. .venv/bin/activate
pip install -q --upgrade pip && pip install -q -r requirements.txt || { echo "${RED}pip install failed${OFF}"; exit 1; }

step "2/5 Backend tests (pytest)"
python -m pytest -q || FAILED+=("backend tests")

step "3/5 Frontend: npm install + TypeScript type-check"
cd "$ROOT/frontend"
npm install --no-audit --no-fund || { echo "${RED}npm install failed${OFF}"; exit 1; }
npx tsc --noEmit || FAILED+=("frontend type-check")

step "4/5 Start a fresh seeded backend on :8000"
cd "$ROOT/backend"; rm -f e2e.db
export DATABASE_URL=sqlite:///./e2e.db RATE_LIMIT_PER_MIN=0
python seed.py --reset >/dev/null || { echo "${RED}seed failed${OFF}"; exit 1; }
python -m uvicorn app.main:app --port 8000 >/tmp/healthvault-backend.log 2>&1 & BACK=$!
trap 'kill $BACK 2>/dev/null' EXIT
for i in $(seq 1 30); do curl -fs http://127.0.0.1:8000/health >/dev/null && break; sleep 1; done
curl -fs http://127.0.0.1:8000/ready >/dev/null || { echo "${RED}Backend did not become ready. Log:${OFF}"; tail -30 /tmp/healthvault-backend.log; exit 1; }

step "5/5 End-to-end UI tests (vitest against the real backend)"
cd "$ROOT/frontend" && npm run test:e2e || FAILED+=("end-to-end tests")

echo
if [ ${#FAILED[@]} -eq 0 ]; then echo "${GRN}ALL CHECKS PASSED${OFF}"; else echo "${RED}FAILED: ${FAILED[*]}${OFF}  (backend log: /tmp/healthvault-backend.log)"; exit 1; fi
