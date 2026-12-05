#!/bin/bash
set -e

cd "$(dirname "$0")/.."

echo "Starting HR Management System"

docker compose config --quiet
docker compose up -d --build --wait
docker compose ps

echo "Application started successfully"