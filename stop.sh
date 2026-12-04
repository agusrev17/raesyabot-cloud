#!/usr/bin/env bash
# Hentikan dev server dan/atau Docker Compose. Opsi --bots: hentikan juga semua container bot.
set -uo pipefail
cd "$(dirname "$0")"
. scripts/env.sh
for f in logs/dev-backend.pid logs/dev-frontend.pid; do
  [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null && echo "Dihentikan: $f"; rm -f "$f"
done
if [ "$PLATFORM" = linux ] && docker_ok; then
  COMPOSE=$(compose_cmd)
  if [ -n "$COMPOSE" ]; then RAESYA_HOST_BASE="$(pwd)" $COMPOSE down 2>/dev/null && echo "Docker Compose dihentikan."; fi
  if [ "${1:-}" = "--bots" ]; then
    docker ps -q --filter "name=raesyabot-" | xargs -r docker stop && echo "Container bot dihentikan."
  fi
fi
exit 0
