# Dipakai oleh install.sh, dev.sh, start.sh, stop.sh. Mendeteksi Termux vs Linux.
if [ -n "${TERMUX_VERSION:-}" ] || [ "${PREFIX:-}" = "/data/data/com.termux/files/usr" ] || [ "$(uname -o 2>/dev/null)" = "Android" ]; then
  PLATFORM=termux
else
  PLATFORM=linux
fi
have() { command -v "$1" >/dev/null 2>&1; }
docker_ok() { have docker && docker info >/dev/null 2>&1; }
load_env() { if [ -f .env ]; then set -a; . ./.env; set +a; fi; }
compose_cmd() { if docker compose version >/dev/null 2>&1; then echo "docker compose"; elif have docker-compose; then echo "docker-compose"; fi; }
new_key() { head -c 32 /dev/urandom | base64 | tr '+/' '-_' | tr -d '\n'; }   # format kunci Fernet valid
ensure_env() {
  [ -f .env ] || cp .env.example .env
  if grep -q '^RAESYA_MASTER_KEY=$' .env; then
    sed -i "s|^RAESYA_MASTER_KEY=.*|RAESYA_MASTER_KEY=$(new_key)|" .env
    echo "Master key dibuat di .env (JANGAN dihapus/dibagikan; tanpanya token bot tidak bisa didekripsi)"
  fi
  chmod 600 .env 2>/dev/null || true
}
