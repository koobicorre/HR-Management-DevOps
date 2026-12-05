#!/bin/bash
set -e

cd "$(dirname "$0")/.."

echo "Stopping HR Management System"

docker compose stop
docker compose ps -a

echo "Application stopped successfully"