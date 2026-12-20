#!/bin/bash
set -e

CATALOG="iceberg"
SCHEMA="reporting"
TRINO_CONTAINER="trino"
VIEWS_DIR="views"

echo "==> Ensuring schema ${CATALOG}.${SCHEMA} exists"
docker exec -i ${TRINO_CONTAINER} trino --catalog ${CATALOG} --schema ${SCHEMA} \
  --execute "CREATE SCHEMA IF NOT EXISTS ${SCHEMA}"

echo "==> Applying views from ${VIEWS_DIR}/"
shopt -s nullglob
files=(${VIEWS_DIR}/*.sql)
if [ ${#files[@]} -eq 0 ]; then
  echo "  (no .sql files in ${VIEWS_DIR}/)"
  exit 0
fi

for f in "${files[@]}"; do
  echo "  -> $(basename "$f")"
  docker exec -i ${TRINO_CONTAINER} trino --catalog ${CATALOG} --schema ${SCHEMA} < "$f"
done

echo "==> Current views in ${CATALOG}.${SCHEMA}"
docker exec -i ${TRINO_CONTAINER} trino --catalog ${CATALOG} --schema ${SCHEMA} \
  --execute "SHOW TABLES"

echo "==> Done."