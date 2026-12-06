#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ $# -ne 1 ]]; then
  echo "Использование: $0 backups/имя_копии.dump" >&2
  exit 1
fi
BACKUP_FILE="$1"
[[ -f "$BACKUP_FILE" ]] || { echo "Файл не найден: $BACKUP_FILE" >&2; exit 1; }

read -r -p "ВНИМАНИЕ: данные текущей БД будут перезаписаны. Продолжить? [y/N] " answer
[[ "$answer" == "y" || "$answer" == "Y" ]] || { echo "Восстановление отменено."; exit 0; }

docker compose exec -T db sh -c 'pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < "$BACKUP_FILE"
echo "Восстановление завершено из файла: $BACKUP_FILE"
