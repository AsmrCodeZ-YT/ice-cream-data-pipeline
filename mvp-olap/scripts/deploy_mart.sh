#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ $# -ne 1 ]; then
  echo "Usage: $0 <mart_slug>" >&2
  exit 2
fi

MART_SLUG="$1"
case "${MART_SLUG}" in
  ''|*[!a-z0-9_]*)
    echo "Invalid mart slug: ${MART_SLUG}" >&2
    exit 2
    ;;
esac

MART_DIR="${ROOT}/data_marts/${MART_SLUG}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
TRINO_CONTAINER="${TRINO_CONTAINER:-trino}"

python3 "${ROOT}/scripts/validate_mart.py" "${MART_SLUG}"

echo "==> Generating synthetic data for ${MART_SLUG}"
"${PYTHON_BIN}" "${MART_DIR}/generator.py"

echo "==> Applying mart.sql via Trino into iceberg.${MART_SLUG}"
docker exec -i "${TRINO_CONTAINER}" trino --catalog iceberg --schema "${MART_SLUG}" \
  < "${MART_DIR}/mart.sql"

echo "==> Objects in iceberg.${MART_SLUG}"
docker exec -i "${TRINO_CONTAINER}" trino --execute \
  "SHOW TABLES IN iceberg.${MART_SLUG}"
