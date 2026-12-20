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
OUT_DIR="${ROOT}/dist/marts"
OUT_ZIP="${OUT_DIR}/${MART_SLUG}.zip"

python3 "${ROOT}/scripts/validate_mart.py" "${MART_SLUG}"

mkdir -p "${OUT_DIR}"
rm -f "${OUT_ZIP}"

python3 - "${MART_DIR}" "${OUT_ZIP}" <<'PY'
import sys
import zipfile
from pathlib import Path

mart_dir = Path(sys.argv[1])
out_zip = Path(sys.argv[2])
files = ("generator.py", "insights.md", "mart.sql", "schema.md")
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for name in files:
        zf.write(mart_dir / name, arcname=name)
print(f"Created {out_zip}")
with zipfile.ZipFile(out_zip) as zf:
    for info in zf.infolist():
        print(f"  {info.filename} ({info.file_size} bytes)")
PY
