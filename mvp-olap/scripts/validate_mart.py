#!/usr/bin/env python3
"""Validate an independent data mart package.

A data mart package lives at data_marts/<mart_slug>/ and must contain exactly
four non-empty files:
  generator.py, schema.md, insights.md, mart.sql

The validator also enforces the core isolation rules on mart.sql:
  - only references objects in iceberg.<mart_slug>
  - no physical table DDL or data-writing statements
  - views use CREATE OR REPLACE VIEW
  - at least one reusable analytical view is defined
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_MARTS = ROOT / "data_marts"
REQUIRED_FILES = ("generator.py", "insights.md", "mart.sql", "schema.md")

THREE_PART_RE = re.compile(
    r"(?<![A-Za-z0-9_$])"
    r"([A-Za-z_][A-Za-z0-9_]*)\."
    r"([A-Za-z_][A-Za-z0-9_]*)\."
    r"([A-Za-z_][A-Za-z0-9_]*)"
)
WRITE_SQL_RE = re.compile(
    r"\b("
    r"INSERT\s+INTO|"
    r"UPDATE\s+[A-Za-z_][A-Za-z0-9_]*\s+SET|"
    r"DELETE\s+FROM|"
    r"MERGE\s+INTO|"
    r"CREATE\s+(OR\s+REPLACE\s+)?TABLE|"
    r"DROP\s+(TABLE|VIEW)|"
    r"ALTER\s+(TABLE|VIEW)|"
    r"TRUNCATE\s+TABLE|"
    r"CREATE\s+SCHEMA|"
    r"DROP\s+SCHEMA|"
    r"CREATE\s+(OR\s+REPLACE\s+)?MATERIALIZED\s+VIEW|"
    r"REFRESH\s+MATERIALIZED\s+VIEW|"
    r"CALL\s+[A-Za-z_][A-Za-z0-9_]*"
    r")\b",
    re.IGNORECASE,
)
VIEW_RE = re.compile(r"\bCREATE\s+OR\s+REPLACE\s+VIEW\b", re.IGNORECASE)
PLAIN_VIEW_RE = re.compile(r"\bCREATE\s+(?!OR\s+REPLACE\s+)VIEW\b", re.IGNORECASE)
MART_SCHEMA_RE = re.compile(
    r"^\s*MART_SCHEMA\s*=\s*[\"']([^\"']+)[\"']", re.MULTILINE
)


def strip_sql_noise(sql: str) -> str:
    """Remove SQL comments and single-quoted literals for static checks."""
    out: list[str] = []
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if ch == "-" and nxt == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            out.append(" ")
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (sql[i] == "*" and sql[i + 1] == "/"):
                i += 1
            i += 2
            out.append(" ")
            continue
        if ch == "'":
            i += 1
            while i < n:
                if sql[i] == "'" and i + 1 < n and sql[i + 1] == "'":
                    i += 2
                    continue
                if sql[i] == "'":
                    i += 1
                    break
                i += 1
            out.append("''")
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def resolve_mart_dir(target: str) -> Path:
    candidate = Path(target)
    if candidate.is_dir():
        return candidate.resolve()
    candidate = DATA_MARTS / target
    if candidate.is_dir():
        return candidate.resolve()
    return candidate


def validate_sql(mart_slug: str, path: Path) -> list[str]:
    errors: list[str] = []
    text = strip_sql_noise(path.read_text(encoding="utf-8"))

    for catalog, schema, obj in THREE_PART_RE.findall(text):
        if catalog != "iceberg" or schema != mart_slug:
            errors.append(
                f"mart.sql references {catalog}.{schema}.{obj}; "
                f"only iceberg.{mart_slug}.* is allowed"
            )

    for match in WRITE_SQL_RE.finditer(text):
        errors.append(
            f"mart.sql contains forbidden write/table statement: {match.group(0)!r}"
        )

    if PLAIN_VIEW_RE.search(text):
        errors.append("mart.sql must use CREATE OR REPLACE VIEW (not CREATE VIEW)")

    if not VIEW_RE.search(text):
        errors.append("mart.sql must define at least one CREATE OR REPLACE VIEW")

    return errors


def validate_generator(mart_slug: str, path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    match = MART_SCHEMA_RE.search(text)
    if not match:
        errors.append("generator.py must declare MART_SCHEMA = \"<mart_slug>\"")
    elif match.group(1) != mart_slug:
        errors.append(
            f"generator.py MART_SCHEMA is {match.group(1)!r}, expected {mart_slug!r}"
        )
    for schema in re.findall(r"\biceberg\.([A-Za-z_][A-Za-z0-9_]*)\.", text):
        if schema != mart_slug:
            errors.append(
                f"generator.py references iceberg.{schema}.*; "
                f"only iceberg.{mart_slug}.* is allowed"
            )
    return errors


def validate_markdown_scope(mart_slug: str, path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    for catalog, schema, obj in THREE_PART_RE.findall(text):
        if catalog == "iceberg" and schema != mart_slug:
            errors.append(
                f"{path.name} references {catalog}.{schema}.{obj}; "
                f"only iceberg.{mart_slug}.* is allowed"
            )
    return errors


def validate_mart(mart_dir: Path) -> list[str]:
    slug = mart_dir.name
    if not mart_dir.is_dir():
        return [f"data mart directory not found: {mart_dir}"]

    errors: list[str] = []
    entries = sorted(p.name for p in mart_dir.iterdir())
    expected = list(REQUIRED_FILES)
    missing = [name for name in expected if name not in entries]
    extra = [name for name in entries if name not in expected]
    if missing:
        errors.append(f"missing required file(s): {', '.join(missing)}")
    if extra:
        errors.append(
            "unexpected file(s) in package (exactly four files allowed): "
            + ", ".join(extra)
        )

    for name in expected:
        path = mart_dir / name
        if path.is_file() and path.stat().st_size == 0:
            errors.append(f"{name} is empty")

    if (mart_dir / "mart.sql").is_file():
        errors.extend(validate_sql(slug, mart_dir / "mart.sql"))
    if (mart_dir / "generator.py").is_file():
        errors.extend(validate_generator(slug, mart_dir / "generator.py"))
    for name in ("schema.md", "insights.md"):
        if (mart_dir / name).is_file():
            errors.extend(validate_markdown_scope(slug, mart_dir / name))

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate independent data mart package(s)."
    )
    parser.add_argument(
        "mart",
        nargs="?",
        help="mart slug under data_marts/ or a path to a mart directory",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="validate every directory under data_marts/",
    )
    args = parser.parse_args(argv)

    if args.all:
        if not DATA_MARTS.is_dir():
            print(f"ERROR: missing directory {DATA_MARTS}", file=sys.stderr)
            return 1
        dirs = sorted(p for p in DATA_MARTS.iterdir() if p.is_dir())
        if not dirs:
            print("No data mart packages found.")
            return 0
    else:
        if not args.mart:
            parser.error("provide a mart slug/path or use --all")
        dirs = [resolve_mart_dir(args.mart)]

    failed = False
    for mart_dir in dirs:
        errors = validate_mart(mart_dir)
        if errors:
            failed = True
            print(f"FAIL: {mart_dir.name}")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"OK: {mart_dir.name} (4 files)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
