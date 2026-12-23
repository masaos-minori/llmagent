# Remove the eager re-export facade from db/__init__.py

## Priority
Low

## Summary
`db/__init__.py` imports nearly every db submodule to re-export names that production code never imports from the package.

## Background
`Explicit in code`: the module docstring says to import from `db.*` submodules directly. A search found no `from db import <symbol>` in `scripts/`; `tests/conftest.py` imports a submodule, and `tests/db/test_db_public_api.py` pins `__all__` including the write gate names. Earlier work removed other re-export facades from the db package.

Verification (2026-12-23, adversarial re-check): Confirmed. The only `from db import ...` in `scripts/`, `tests/`, `tools/` and `deploy/` is the submodule import `from db import create_schema` in `tests/conftest.py`. The write gate consumers import `db.write_gate` directly. The package API was kept and extended on purpose before: `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` added the gate names because "`db` publishes its public API through `__all__`, which a test pins", and the `db.store` facade removal left the existing `__all__` as out of its scope. Neither names a consumer that needs the package-level names, and no rule requires them. `scripts/eventbus/db.py` is a different facade with its own retention decision.

## Problem
Importing any `db.x` first runs the package body, which loads recovery, maintenance, consistency and rotation code.

## Reason for Change
It widens every process's import graph and keeps unused names alive.

## Implementation Intent
Reduce `__init__.py` to a docstring and remove the test that pins the facade.

## Target Files or Areas
- `scripts/db/__init__.py`
- `tests/db/test_db_public_api.py`

## Required Changes
- Remove the re-exports and `__all__`.
- Remove or rewrite the public-API test.
- Fix any import that relied on the package loading a submodule.

## Constraints
- `from db import <submodule>` keeps working.

## Acceptance Criteria
- Importing `db.helper` does not import `db.recovery`.
- All tests and `lint-imports` pass.

## Testing Expectations
- Run the full `pytest` suite, `mypy` and `lint-imports`, because import order can matter.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Submodule contents.

## Dependencies
- `issues/20261223-004407_dbref008_unused-rotate-db.md` and `issues/20261223-004409_dbref010_unused-db-symbols.md` edit the same re-export list; do this issue first so they have less to change.

## Unresolved Questions
N/A: recommended option is to remove the facade, including the write gate names, because no code reads them through the package

## AI Implementation Instruction
Search for attribute access through `db.` in tests and patch strings before removing.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004408
- **Related target files**: `scripts/db/__init__.py`, `tests/db/test_db_public_api.py`
