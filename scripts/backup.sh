#!/bin/bash
set -e

cd "$(dirname "$0")/.."

mkdir -p backups

FILE="backups/hr_$(date +%Y%m%d_%H%M%S).db"

docker compose exec -T app python -c "import sqlite3; src=sqlite3.connect('/app/data/hr.db'); dst=sqlite3.connect('/tmp/hr_backup.db'); src.backup(dst); dst.close(); src.close()"

MSYS_NO_PATHCONV=1 docker cp hr_app:/tmp/hr_backup.db "$FILE"

docker compose exec -T app rm /tmp/hr_backup.db

echo "Backup created: $FILE"
ls -lh "$FILE"