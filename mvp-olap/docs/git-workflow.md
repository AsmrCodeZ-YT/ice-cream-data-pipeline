# Git Workflow and Changelog - Coffee Shop OLAP MVP

This repository is documented commit by commit. Every commit is a state of the
project, and every state appears in the changelog as a one-line title grouped
by category.

Applies to the whole git repository (repo root is the parent of `mvp-olap/`).

## 1. Policy

- Commit directly on `main` (solo project). Do not create feature branches
  unless the user asks for a different flow.
- Commits are authorized after a task is verified and its docs are updated
  (user instruction, 2026-12-20). Push only when the user explicitly asks.
- Never rewrite, amend, rebase, squash, or force-push history that already
  exists. Legacy commits stay as they are.
- One logical change per commit. Never mix a feature with a fix, or task files
  with unrelated working-tree changes. Split the work into multiple commits
  when a task spans categories.
- Stage only the files that belong to the task (see section 3).
- Commit messages, docs, and changelog entries are written in English.

## 2. Commit message convention (Conventional Commits)

```text
<type>(<scope>)!: <summary>
```

- `scope` and `!` are optional; `!` marks a breaking change.
- `summary`: imperative, lowercase start, no trailing period. Keep the whole
  header at or under 72 characters.
- Optional body: blank line, then why/what changed. Footer
  `BREAKING CHANGE: ...` is allowed for details.

| Type | When to use | Changelog section |
|---|---|---|
| `feat` | New capability: new view, mart, table, workflow, dashboard | Features |
| `fix` | Fixes incorrect behavior / a bug | Bug Fixes |
| `data` | Seed/fixture data, dataset parameters, schema or catalog changes that are data-level changes, not new capabilities or fixes | Data & Schema |
| `perf` | Performance improvement without behavior change | Performance |
| `refactor` | Restructuring code/SQL without behavior change | Refactoring |
| `docs` | Documentation only (including agent docs) | Documentation |
| `test` | Tests only | Tests |
| `chore` | Tooling, config, dependencies, housekeeping | Maintenance |
| `build` | Build / packaging / Docker build changes | Maintenance |
| `ci` | CI configuration | Maintenance |
| `style` | Formatting only, no logic change | Maintenance |
| `revert` | Reverts a previous commit | Reverts |
| anything else | Legacy or non-conventional history | Other |

Scopes (fixed list, pick the closest area):

`olap`, `views`, `mart`, `trino`, `superset`, `infra`, `docs`, `changelog`,
`oltp`, `repo`.

- Use `docs(changelog)` only for changelog bookkeeping commits; those are
  excluded from the generated changelog.
- Breaking change example: `feat(mart)!: rename daily_sales date column`.
  It appears under `Breaking Changes` and under `Features`.

Examples:

```text
feat(views): add vw_sales_performance reporting view
fix(trino): point sales view at the existing mart
data(olap): raise bulk seed to 1000 purchases
docs(olap): document the git workflow
chore(infra): align compose env file paths
docs(changelog): record abc1234
```

## 3. Staging hygiene

- Run `git status --short` before staging anything.
- Stage explicit paths only: `git add <path> ...` (one path per file you
  intentionally changed).
- Never use `git add -A`, `git add .`, or `git add -u`.
- Current working tree contains changes that belong to the user and must NOT
  be committed without a dedicated request: the modified `.gitignore` and the
  deletions of `mvp-olap/generate_data.py` and `mvp-olap/t.py`.
- Current working-tree `.gitignore` ends with `*`, so new untracked files are
  ignored. Do not edit `.gitignore` as a side effect. When committing a
  newly created file, stage it with `git add -f <path>` and mention it in the
  report. (Only the intended files.)
- Do not commit local/generated artifacts (e.g. `.ipynb_checkpoints`,
  `__pycache__`, `warehouse/`, `db/`) unless the task is explicitly about
  them. `CHANGELOG.md` is the only generated file the workflow commits.
- Never commit unverified or broken work; verify first, then commit.

## 4. Changelog

Single file at the repository root: `CHANGELOG.md`. It is generated from git
history and must never be edited by hand.

Generator: `scripts/update_changelog.py` (Python 3 standard library only).

```bash
python scripts/update_changelog.py          # rebuild CHANGELOG.md from git log
python scripts/update_changelog.py --check  # exit 1 if out of date, write nothing
```

What the generator does:

- Reads non-merge commits from `git log` (newest first) with date and subject.
- Groups them by category (mapping table in section 2) into one file, in this
  section order: Breaking Changes, Features, Bug Fixes, Data & Schema,
  Performance, Refactoring, Documentation, Tests, Maintenance, Reverts, Other.
- Keeps only titles: `- YYYY-MM-DD - <type>(<scope>): <summary> (<short-hash>)`.
  No bodies, no descriptions.
- Omits empty sections; newest entry first inside each section.
- Skips merge commits and `docs(changelog)` bookkeeping commits.
- Puts commits that do not match the convention into `Other`.
- Content is deterministic; re-running twice gives no diff.

### Rhythm after every verified change

```bash
git status --short
git add <explicit paths>
git commit -m "feat(scope): short summary"

python scripts/update_changelog.py
git add -f CHANGELOG.md
git commit -m "docs(changelog): record <short-hash>"

python scripts/update_changelog.py --check
```

- `<short-hash>` is the hash of the change commit just made (e.g. `abc1234`).
- If `CHANGELOG.md` did not change, skip the bookkeeping commit.
- The `docs(changelog)` commit itself is excluded from the log, so the check
  passes without a new entry.

### Legacy history

Commits before 2026-12-20 predate this convention (`Initial commit`,
`feat(newinit)`, `feat(save)`, `feat(website)`). They are backfilled as-is:
legacy `feat(...)` commits land in Features, `Initial commit` lands in Other,
merge commits are omitted. Do not rewrite them.

## 5. Changing the workflow

- New type, section, or section order: update
  `scripts/update_changelog.py` (`TYPE_TO_SECTION`, `SECTION_ORDER`), update
  this file, and append an entry in `mvp-olap/docs/decisions.md`.
- Never create a commit type outside the table above without recording it.
- Never hand-edit `CHANGELOG.md`; regenerate it with the script.
