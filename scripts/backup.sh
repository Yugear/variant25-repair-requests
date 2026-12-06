#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
mkdir -p backups
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_FILE="backups/repair_requests_${TIMESTAMP}.dump"

if ! docker compose ps --status running --services | grep -qx db; then
  echo "Ошибка: контейнер базы данных не запущен. Сначала выполните docker compose up -d db." >&2
  exit 1
fi

docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$BACKUP_FILE"
test -s "$BACKUP_FILE"
echo "Резервная копия создана: $BACKUP_FILE"
