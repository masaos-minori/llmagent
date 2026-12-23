# Move the store protocols into the shared vector validation module

## Priority
Low

## Summary
`db/store_protocols.py` is under 2 KB and overlaps the shared vector validation rules.

## Background
- It has nine production importers; `shared/vector_validation.py` already owns the blob rules and all importers may use it. ADR-019 does not cover `scripts/db`.

## Problem
A small module beside its natural owner.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move the contents and leave no shim. The owner's 2026-12-23 merge instruction applies.

## Target Files or Areas
- `scripts/db/store_protocols.py`
- `scripts/shared/vector_validation.py`

## Required Changes
- Move the definitions, delete the module, update imports, patch strings, docstrings, and documents.

## Constraints
- `uv run lint-imports` passes; if a contract forbids it, stop and report.

## Acceptance Criteria
- No `db.store_protocols` reference remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the citations in `docs/01_overview/`, `docs/21_rag/`, `docs/23_agent/`, `docs/40_shared/`, `docs/41_db/`, `docs/90_deployment/`, and `docs/91_security/`, including the stale `store_impl.py` reference in `db_04`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-000125
- **Related target files**: `scripts/db/store_protocols.py`, `scripts/shared/vector_validation.py`
