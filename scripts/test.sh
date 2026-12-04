#!/usr/bin/env bash
# Jalankan seluruh tes otomatis + cek sintaks script.
set -e
cd "$(dirname "$0")/.."
for t in backend/tests/test_*.py; do echo "== $t"; python3 "$t" | tail -1; done
for s in install.sh dev.sh start.sh stop.sh scripts/env.sh; do bash -n "$s" && echo "sintaks OK: $s"; done
