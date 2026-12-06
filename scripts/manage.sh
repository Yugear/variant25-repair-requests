#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

case "${1:-}" in
  up)      docker compose up -d --build ;;
  down)    docker compose down ;;
  restart) docker compose restart ;;
  ps)      docker compose ps ;;
  logs)    docker compose logs -f --tail=100 "${2:-app}" ;;
  stats)   docker stats --no-stream ;;
  backup)  "$ROOT_DIR/scripts/backup.sh" ;;
  *)
    echo "Использование: $0 {up|down|restart|ps|logs [app|db]|stats|backup}" >&2
    exit 1
    ;;
esac
