#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -ne 1 || ! -s "$1" ]]; then
  echo "Usage: $0 path/to/backup.dump" >&2
  exit 2
fi
if [[ ! -f .env ]]; then echo "Missing .env" >&2; exit 1; fi
set -a
# shellcheck disable=SC1091
source .env
set +a
: "${POSTGRES_USER:?POSTGRES_USER is required}"
: "${POSTGRES_DB:?POSTGRES_DB is required}"
echo "WARNING: this will replace database objects in $POSTGRES_DB."
read -r -p "Type RESTORE to continue: " answer
[[ "$answer" == "RESTORE" ]] || { echo "Cancelled."; exit 1; }
docker compose exec -T db pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB" < "$1"
echo "Restore command completed. Verify application readiness and OCR data."
