#!/usr/bin/env bash
# HealthVault local runner (development only). One command:   bash run.sh
#   bash run.sh            set up if needed, start backend + frontend, Ctrl-C stops both
#   bash run.sh --reset    same, but rebuild the SYNTHETIC demo database first
#   bash run.sh --lan      also listen on your network so a phone on the same Wi-Fi can open it
#   bash run.sh --drugs FILE   import the medicine list from the Kaggle CSV (or the .zip you downloaded), then start. Re-run with --drugs only to replace it.
#   bash run.sh test       run the full automated check (backend tests, type-check, e2e)
# Uses APP_ENV=development with demo accounts that have a KNOWN password. Never expose this to the internet.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"; cd "$ROOT"
RED=$'\e[31m'; GRN=$'\e[32m'; YEL=$'\e[33m'; OFF=$'\e[0m'
die() { echo "${RED}$*${OFF}"; exit 1; }
[ "${1:-}" = "test" ] && exec bash scripts/kali_test.sh
RESET=0; LAN=0; DRUGS=""
while [ $# -gt 0 ]; do case "$1" in --reset) RESET=1;; --lan) LAN=1;; --drugs) shift; DRUGS="${1:-}"; [ -n "$DRUGS" ] || die "--drugs needs a file path"; [ -f "$DRUGS" ] || die "File not found: $DRUGS"; DRUGS="$(cd "$(dirname "$DRUGS")" && pwd)/$(basename "$DRUGS")";; -h|--help) sed -n 2,9p "$0"; exit 0;; *) die "Unknown option '$1' (try --help)";; esac; shift; done

# ---- prerequisites (clear messages instead of stack traces)
need() { command -v "$1" >/dev/null 2>&1 || die "Missing '$1'. Install with: $2"; }
need python3 "sudo apt update && sudo apt install -y python3 python3-venv python3-pip"
need node "sudo apt install -y nodejs npm   (Node 18+; use nvm if older)"; need npm "sudo apt install -y npm"; need curl "sudo apt install -y curl"
[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ] || die "Node is too old; need 18+ (see https://github.com/nvm-sh/nvm)"
python3 -c 'import venv, ensurepip' 2>/dev/null || die "python3-venv missing: sudo apt install -y python3-venv"
busy() { (echo > /dev/tcp/127.0.0.1/"$1") 2>/dev/null; }
for p in 8000 5173; do busy "$p" && die "Port $p is already in use. Stop that process first (see: ss -ltnp | grep $p)."; done

# ---- one-time / when-changed setup (skipped when nothing changed)
mkdir -p .run
stamp() { sha256sum "$@" 2>/dev/null | sha256sum | cut -d' ' -f1; }
cd "$ROOT/backend"
[ -d .venv ] || { echo "${YEL}Creating Python environment...${OFF}"; python3 -m venv .venv || die "venv creation failed"; }
. .venv/bin/activate
if [ "$(stamp requirements.txt)" != "$(cat "$ROOT/.run/py.stamp" 2>/dev/null)" ]; then
  echo "${YEL}Installing backend dependencies...${OFF}"; pip install -q --upgrade pip && pip install -q -r requirements.txt || die "pip install failed (internet needed)"
  stamp requirements.txt > "$ROOT/.run/py.stamp"
fi
cd "$ROOT/frontend"
if [ ! -d node_modules ] || [ "$(stamp package-lock.json)" != "$(cat "$ROOT/.run/npm.stamp" 2>/dev/null)" ]; then
  echo "${YEL}Installing frontend dependencies...${OFF}"; npm ci --no-audit --no-fund >"$ROOT/.run/npm.log" 2>&1 || npm install --no-audit --no-fund >>"$ROOT/.run/npm.log" 2>&1 || die "npm install failed; see .run/npm.log"
  stamp package-lock.json > "$ROOT/.run/npm.stamp"
fi

# ---- network settings
HOST=127.0.0.1; IPADDR=localhost; ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
if [ "$LAN" = 1 ]; then
  IPADDR=$(hostname -I 2>/dev/null | awk '{print $1}'); [ -n "$IPADDR" ] || die "Could not detect your LAN IP (hostname -I)"
  HOST=0.0.0.0; ORIGINS="$ORIGINS,http://$IPADDR:5173"
fi
export APP_ENV=development DATABASE_URL="sqlite:///./healthvault.db" CORS_ORIGINS="$ORIGINS"

# ---- demo data (synthetic) on first run or --reset
cd "$ROOT/backend"
if [ "$RESET" = 1 ] || [ ! -f healthvault.db ]; then
  echo "${YEL}Seeding synthetic demo data...${OFF}"; python seed.py --reset >"$ROOT/.run/seed.log" 2>&1 || { tail -15 "$ROOT/.run/seed.log"; die "Seeding failed"; }
fi

# ---- medicine list: the real dataset if given; otherwise seeding already loaded the small bundled sample
if [ -n "$DRUGS" ]; then
  echo "${YEL}Importing medicine list (about a minute for 250k rows)...${OFF}"
  python import_drugs.py "$DRUGS" || die "Medicine import failed (see message above)"
fi

# ---- start both servers in their own process groups so Ctrl-C stops everything
PIDS=()
cleanup() { trap - EXIT INT TERM; echo; echo "Stopping..."; for p in "${PIDS[@]}"; do kill -- -"$p" 2>/dev/null; done; sleep 1; for p in "${PIDS[@]}"; do kill -9 -- -"$p" 2>/dev/null; done; exit 0; }
trap cleanup EXIT INT TERM
setsid python -m uvicorn app.main:app --host "$HOST" --port 8000 >"$ROOT/.run/backend.log" 2>&1 & PIDS+=($!)
cd "$ROOT/frontend"
VITE_API_URL="http://$IPADDR:8000" setsid npm run dev -- --host "$HOST" --port 5173 --strictPort >"$ROOT/.run/frontend.log" 2>&1 & PIDS+=($!)

waitfor() { for i in $(seq 1 40); do curl -fs "$1" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
waitfor http://127.0.0.1:8000/ready || { tail -20 "$ROOT/.run/backend.log"; die "Backend did not start (log: .run/backend.log)"; }
waitfor http://127.0.0.1:5173/ || { tail -20 "$ROOT/.run/frontend.log"; die "Frontend did not start (log: .run/frontend.log)"; }

echo; echo "${GRN}HealthVault is running.${OFF}"
echo "  App:       http://$IPADDR:5173"
echo "  API docs:  http://$IPADDR:8000/docs"
[ "$LAN" = 1 ] && echo "  ${YEL}LAN mode: reachable by anyone on your network. Demo accounts have a known password. Home network only.${OFF}"
echo "  Logins (password demo-password-123): demo.patient@example.test | alder@example.test (doctor) | lab1@example.test (lab) | demo.admin@example.test"
echo "  Logs: .run/backend.log  .run/frontend.log      Press Ctrl-C to stop."
wait
