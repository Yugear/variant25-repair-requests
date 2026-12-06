#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "Проверка конфигурации Docker Compose..."
docker compose config --quiet

echo "Сборка и запуск приложения..."
docker compose up -d --build

echo "Ожидание готовности приложения..."
for attempt in $(seq 1 30); do
  if curl --fail --silent "http://localhost:${APP_PORT:-8000}/health" >/dev/null; then
    echo "Развертывание успешно. Документация API: http://localhost:${APP_PORT:-8000}/docs"
    exit 0
  fi
  sleep 2
done

echo "Приложение не стало доступно. Последние журналы:" >&2
docker compose logs --tail=100 app >&2
exit 1
