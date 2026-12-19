#!/usr/bin/env python3
"""Regenerate CHANGELOG.md from the repository's git history.

Categories come from Conventional Commit types:
  feat -> Features, fix -> Bug Fixes, data -> Data & Schema,
  perf -> Performance, refactor -> Refactoring, docs -> Documentation,
  test -> Tests, chore/build/ci/style -> Maintenance, revert -> Reverts.
A commit with "!" after type/scope also appears under "Breaking Changes".
Commits that do not match the convention go to "Other". Merge commits and
docs(changelog) bookkeeping commits are skipped.

Only titles are stored: one line per commit, newest first inside each section.
Sections with no entries are omitted.

Usage:
  python scripts/update_changelog.py          # regenerate CHANGELOG.md
  python scripts/update_changelog.py --check  # exit 1 if out of date
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = ROOT / "CHANGELOG.md"

SECTION_ORDER = [
    "Breaking Changes",
    "Features",
    "Bug Fixes",
    "Data & Schema",
    "Performance",
    "Refactoring",
    "Documentation",
    "Tests",
    "Maintenance",
    "Reverts",
    "Other",
]

TYPE_TO_SECTION = {
    "feat": "Features",
    "fix": "Bug Fixes",
    "data": "Data & Schema",
    "perf": "Performance",
    "refactor": "Refactoring",
    "docs": "Documentation",
    "test": "Tests",
    "chore": "Maintenance",
    "build": "Maintenance",
    "ci": "Maintenance",
    "style": "Maintenance",
    "revert": "Reverts",
}

# <type>(<scope>)!: <summary>   (scope and "!" are optional)
COMMIT_RE = re.compile(
    r"^(?P<type>[A-Za-z]+)"
    r"(?:\((?P<scope>[^)]*)\))?"
    r"(?P<breaking>!)?"
    r":\s+(?P<summary>.+)$"
)

HEADER = (
    "# Changelog\n\n"
    "Generated from git history by `scripts/update_changelog.py`. Do not edit by hand.\n"
    "Format: `- YYYY-MM-DD - <type>(<scope>): <title> (<short-hash>)`.\n"
)


def read_commits() -> list[tuple[str, str, str]]:
    """Return (short_hash, date, subject) for non-merge commits, newest first."""
    cmd = [
        "git",
        "-C",
        str(ROOT),
        "log",
        "--no-merges",
        "--date=short",
        "--pretty=format:%h%x1f%ad%x1f%s",
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr or "git log failed\n")
        raise SystemExit(proc.returncode or 1)

    commits: list[tuple[str, str, str]] = []
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\x1f")
        if len(parts) != 3:
            continue
        commits.append((parts[0], parts[1], parts[2]))
    return commits


def build_changelog(commits: list[tuple[str, str, str]]) -> str:
    sections: dict[str, list[str]] = {name: [] for name in SECTION_ORDER}

    for short_hash, date, subject in commits:
        match = COMMIT_RE.match(subject)
        breaking = False
        if match:
            commit_type = match.group("type").lower()
            scope = (match.group("scope") or "").strip()
            # Bookkeeping commits that update this file are not logged,
            # otherwise updating the changelog would require another update.
            if commit_type == "docs" and scope == "changelog":
                continue
            breaking = match.group("breaking") is not None
            section = TYPE_TO_SECTION.get(commit_type, "Other")
        else:
            section = "Other"

        entry = f"- {date} - {subject} ({short_hash})"
        sections[section].append(entry)
        if breaking:
            sections["Breaking Changes"].append(entry)

    lines = [HEADER.rstrip("\n")]
    for name in SECTION_ORDER:
        entries = sections[name]
        if not entries:
            continue
        lines.append("")
        lines.append(f"## {name}")
        lines.append("")
        lines.extend(entries)

    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Regenerate CHANGELOG.md from git history."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="do not write; exit 1 if CHANGELOG.md is out of date",
    )
    args = parser.parse_args(argv)

    content = build_changelog(read_commits())
    current = CHANGELOG.read_text(encoding="utf-8") if CHANGELOG.exists() else None

    if args.check:
        if current != content:
            print(
                "CHANGELOG.md is out of date; run: python scripts/update_changelog.py"
            )
            return 1
        print("CHANGELOG.md is up to date.")
        return 0

    if current == content:
        print("CHANGELOG.md is already up to date.")
        return 0

    with CHANGELOG.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
    print("CHANGELOG.md updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
