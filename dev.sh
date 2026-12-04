#!/usr/bin/env bash
# Mode development: backend (uvicorn) + frontend (Vite). Tidak butuh Docker.
set -euo pipefail
cd "$(dirname "$0")"
. scripts/env.sh
[ -d .venv ] && [ -d frontend/node_modules ] || { echo "Jalankan ./install.sh terlebih dahulu."; exit 1; }
ensure_env
load_env
mkdir -p logs
. .venv/bin/activate
PORT="${RAESYA_PORT:-8000}"

cleanup() { kill "${BACK:-}" "${FRONT:-}" 2>/dev/null || true; rm -f logs/dev-*.pid; echo "Dihentikan."; }
trap cleanup INT TERM EXIT

(cd backend && exec uvicorn app.main:app --host 127.0.0.1 --port "$PORT" --reload) >logs/dev-backend.log 2>&1 &
BACK=$!; echo $BACK > logs/dev-backend.pid
(cd frontend && exec npx vite --host 127.0.0.1) >logs/dev-frontend.log 2>&1 &
FRONT=$!; echo $FRONT > logs/dev-frontend.pid

echo "Backend : http://127.0.0.1:$PORT   (log: logs/dev-backend.log)"
echo "Frontend: http://localhost:5173    (log: logs/dev-frontend.log)"
if ! docker_ok; then echo "Catatan: Docker tidak tersedia, tombol Start bot hanya aktif di server Linux ber-Docker."; fi
echo "Tekan Ctrl+C untuk berhenti."
wait
