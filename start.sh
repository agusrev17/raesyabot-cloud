#!/usr/bin/env bash
# Mode production: Docker Compose (VPS Ubuntu/Debian).
set -euo pipefail
cd "$(dirname "$0")"
. scripts/env.sh
if [ "$PLATFORM" = termux ]; then
  echo "Mode production butuh Docker, tidak tersedia di Termux/Android."
  echo "Gunakan ./dev.sh untuk mengembangkan/menguji, atau jalankan start.sh di VPS Linux."
  exit 1
fi
docker_ok || { echo "Docker belum terpasang/aktif (lihat README bagian Instalasi VPS)."; exit 1; }
COMPOSE=$(compose_cmd); [ -n "$COMPOSE" ] || { echo "Docker Compose plugin tidak ditemukan."; exit 1; }
ensure_env
mkdir -p data uploads logs
export RAESYA_HOST_BASE="$(pwd)"   # path host, dipakai agar bind-mount bot benar saat backend berjalan di container
$COMPOSE up -d --build
echo "RaesyaBot Cloud berjalan di http://127.0.0.1:${RAESYA_PORT:-8000} (hanya localhost; untuk remote lihat README)"
