# Drop store_protocols' directive to import from db/store.py

## Priority
Low

## Summary

`scripts/db/store_protocols.py`'s module docstring still says "Stable import surface: use db/store.py for all imports", pointing at the facade module that was deleted in 2026-11-07 and that a compat check rejects.

## Background

`scripts/db/store_protocols.py` module docstring line: "Stable import surface: use db/store.py for all imports." No `scripts/db/store.py` exists. `docs/41_db/db_01` states "there is no `db.store` re-export module; do not add one" and `docs/41_db/db_04` section 1a states "The `db/store.py` re-export facade was deleted (2026-11-07) and must not be reintroduced"; `tests/tools/test_check_compat_shims.py` pins a `from db.store import` prohibition. The deletion procedure `implementations/done/20261107-091221_01_scripts_db_store.py.md` itself recorded that the `store_protocols.py` docstring mandated importing from `db.store` — the leftover line is still in HEAD. `tools/check_docs_consistency.py --domain db` reports `No issues found` because it validates doc symbol references, not source docstrings.

## Problem

A developer following the module's own guidance writes an import the repository forbids and the compat test rejects. Blast radius is small — the guard catches it — but the misinformation sits in the very file whose purpose is to state the import surface.

## Reason for Change

The facade deletion landed everywhere except this one docstring line; removing it closes the residue rather than adding new design.

## Implementation Intent

Replace the line with the `db_04` section 1a rule — contracts and helpers from `db.store_protocols`, SQLite implementations from `db.store_impl` — or delete the line entirely if `issues/20261221-055132_dbrev004_store-impl-unused-surface.md` removes `store_impl`.

## Target Files or Areas

- `scripts/db/store_protocols.py` (module docstring)

## Required Changes

- No surviving text in `scripts/db` directs imports to `db.store`.

## Constraints

- Docstring-only change; behavior unchanged.
- `tests/tools/test_check_compat_shims.py`'s prohibition stays intact.
- If `issues/20261221-055132_dbrev004_store-impl-unused-surface.md` lands first and removes the implementations, the replacement wording must not reference them.

## Acceptance Criteria

- `rg "db/store.py" scripts/db` returns no hits.

## Testing Expectations

None beyond the existing compat-shim test staying green.

## Documentation Impact

The docstring itself; no docs page change.

## Out of Scope

- The keep-or-remove decision for the store implementations (`issues/20261221-055132_dbrev004_store-impl-unused-surface.md`).

## Dependencies

- `implementations/done/20261107-091221_01_scripts_db_store.py.md` (landed) — the facade deletion that left this line.
- `issues/20261221-055132_dbrev004_store-impl-unused-surface.md` — determines the replacement wording, not whether this fix happens.

## Unresolved Questions

- None.

## AI Implementation Instruction

One docstring line replacement.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-055133
- **Related target files**: `scripts/db/store_protocols.py`
