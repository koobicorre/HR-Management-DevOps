#!/bin/bash
set -e

cd "$(dirname "$0")/.."

FILE=$(ls -t backups/hr_*.db | head -n 1)

MSYS_NO_PATHCONV=1 docker cp "$FILE" hr_app:/tmp/hr_restored.db

docker compose exec -T app python -c "import sqlite3; db=sqlite3.connect('/tmp/hr_restored.db'); print('Integrity:', db.execute('PRAGMA integrity_check').fetchone()[0]); print('Employees:', db.execute('SELECT COUNT(*) FROM employees').fetchone()[0]); print('Departments:', db.execute('SELECT COUNT(*) FROM departments').fetchone()[0]); print('Positions:', db.execute('SELECT COUNT(*) FROM positions').fetchone()[0])"

echo "Test database restored successfully"