#!/usr/bin/env bash
# Instalasi mode development/native. Mendeteksi Termux atau Linux otomatis.
set -euo pipefail
cd "$(dirname "$0")"
. scripts/env.sh
echo "== RaesyaBot Cloud installer (platform: $PLATFORM) =="
mkdir -p data uploads logs

if [ "$PLATFORM" = termux ]; then
  pkg update -y
  pkg install -y python nodejs unzip python-cryptography
  VENV_FLAGS="--system-site-packages"   # pakai cryptography bawaan pkg (tanpa compile)
else
  have python3 || { echo "python3 belum terpasang (sudo apt install python3 python3-venv python3-pip)"; exit 1; }
  have node || { echo "Node.js belum terpasang (butuh >= 18, mis. sudo apt install nodejs npm)"; exit 1; }
  VENV_FLAGS=""
fi

[ -d .venv ] || python3 -m venv $VENV_FLAGS .venv || { echo "Gagal membuat venv (Debian/Ubuntu: sudo apt install python3-venv)"; exit 1; }
REQ=backend/requirements.txt
if [ "$PLATFORM" = termux ]; then
  sed 's/\[standard\]//' "$REQ" > logs/.requirements.termux.txt   # komponen ekstra uvicorn sering gagal build di Android
  REQ=logs/.requirements.termux.txt
fi
if ! .venv/bin/pip install -r "$REQ"; then
  if [ "$PLATFORM" = termux ]; then
    echo "pip gagal, mencoba dengan toolchain Rust (butuh beberapa menit)..."
    pkg install -y rust binutils
    .venv/bin/pip install -r "$REQ"
  else
    exit 1
  fi
fi

ensure_env
(cd frontend && npm install)
mkdir -p data uploads logs
echo
echo "Selesai. Mode development : ./dev.sh   -> buka http://localhost:5173"
[ "$PLATFORM" = linux ] && echo "Mode production (Docker)  : ./start.sh -> buka http://localhost:8000"
exit 0
