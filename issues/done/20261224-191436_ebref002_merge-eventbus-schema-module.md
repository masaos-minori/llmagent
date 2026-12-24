# eventbus/schema.py is under 2 KB and its pragmas belong to the connection owner

## Priority
Low

## Summary
Merge `scripts/eventbus/schema.py` into `scripts/eventbus/db_conn.py`.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
`schema.py` is under 2 KB and holds the pragmas and schema initialization that only `open_db()` runs; `db_tools.py` reads its schema path. `db_conn.py` imports it at the bottom of its setup under a comment about a circular import that does not exist, and `docs/41_db/db_08_active_databases.md` must explain that the connection owner takes its pragmas from another module.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Move the two functions and the path constant into `db_conn.py`, delete `schema.py`, and repoint imports.

## Target Files or Areas
- `scripts/eventbus/schema.py`
- `scripts/eventbus/db_conn.py`
- `scripts/eventbus/db_tools.py`
- `tests/eventbus/test_eventbus_db_migration.py`
- `tests/db/test_create_schema.py`
- `docs/41_db/db_08_active_databases.md`
- `rules/persisted-schema-change.md`

## Required Changes
- Merge and delete the module.
- Repoint imports and documentation.

## Constraints
- `schema.sql`, the fingerprint check, and pragma values must not change.

## Acceptance Criteria
- `rg -n 'eventbus\.schema|eventbus/schema\.py' scripts tests docs tools` finds nothing.
- Event Bus and schema tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/eventbus/` and `tests/db/test_create_schema.py`.

## Documentation Impact
Update the connection-owner row in `db_08` and the module path in `rules/persisted-schema-change.md`.

## Out of Scope
- `_constants.py` and `json_utils.py`, which have several importers.

## Dependencies
Shares `db_conn.py` with issues/20261224-191435_ebref001_remove-dead-eventbus-code.md; apply after it.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191436
- **Related target files**: `scripts/eventbus/schema.py`, `scripts/eventbus/db_conn.py`, `scripts/eventbus/db_tools.py`, `tests/eventbus/test_eventbus_db_migration.py`, `tests/db/test_create_schema.py`, `docs/41_db/db_08_active_databases.md`
