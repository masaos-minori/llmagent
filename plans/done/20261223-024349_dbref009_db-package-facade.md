## Goal
- Importing a `db` submodule no longer loads unrelated submodules, because `scripts/db/__init__.py` holds only a docstring.

## Priority
Low

## Scope
- **In-Scope**: Removing every import and `__all__` from `scripts/db/__init__.py`, and replacing the test that pins the facade.
- **Out-of-Scope**: Submodule contents, the `scripts/eventbus/db.py` facade, and the imports between submodules.
- **Dependencies**: The dbref008 and dbref010 Issues edit the same re-export list and are planned after this one; this Plan waits for neither.

## Background
The package docstring says to import from `db.*` submodules directly, yet the body imports most of them. Earlier work removed other re-export facades from the package.

## Problem
Importing any `db.x` first runs the package body, so `db.helper` loads recovery, maintenance, consistency and rotation code.

## Reason for Change
The facade widens every process's import graph and keeps names alive that no code reads through the package.

## Implementation Intent
Reduce `__init__.py` to its docstring and replace the pinning test with an import-isolation test.

## Requirements
- `REQ-001`: `scripts/db/__init__.py` contains only the module docstring: no import and no `__all__`; the docstring no longer calls the module list a public API.
- `REQ-002`: A test proves in a fresh interpreter that importing `db.helper` does not import `db.recovery`, and `from db import <submodule>` keeps working.
- `REQ-003`: Every consumer keeps working: no code relies on the package loading a submodule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/db/test_db_public_api.py` | Modify: replace the four facade tests with one subprocess test for import isolation and one for `from db import create_schema`. | The existing tests require `__all__` and the write gate names on the package. | REQ-002 / AC-1, AC-2 | `test_db_all_exists`, `test_db_all_symbols_exist`, `test_db_wildcard_import_works`, `test_write_gate_symbols_are_exported` (checked in Step 2) | itself | Verified |
| `scripts/db/__init__.py` | Modify: delete the re-export imports and `__all__` and reword the docstring header. | The eager imports load unrelated submodules. | REQ-001, REQ-003 / AC-3, AC-4 | The import block and `__all__` in `scripts/db/__init__.py`; no `from db import <symbol>` exists in `scripts/`, `tests/`, `tools/` or `deploy/` (checked in Step 2) | `tests/db/test_db_public_api.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_suppression_justification.py` | Lists the test file in its allow-list; the path stays, so no edit is needed. | REQ-002 |
| `tools/check_db_separation.py` | Imports `db.schema_sql` as a submodule. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-002): In a fresh interpreter, `import db.helper` leaves `db.recovery` out of `sys.modules`.
- `AC-2` (REQ-002): `from db import create_schema` succeeds.
- `AC-3` (REQ-001): `rg -n '^(from|import|__all__)' scripts/db/__init__.py` returns nothing.
- `AC-4` (REQ-003): `uv run pytest` shows no new failure against `tools/known_test_failures_baseline.txt`, and `mypy` and `lint-imports` pass.

## Tests
- `REQ-002`: new subprocess cases, so that modules cached by other tests cannot hide an import.
- `REQ-003`: full `pytest` run, `mypy` and `lint-imports`, because import order can change.

## Documentation Impact
N/A: no document names the package-level names.

## Assumptions
- The write gate names are dropped from the package too: their consumers import `db.write_gate` directly (`rg`, checked in Step 2). This follows the Issue's recommended option.
- Overlap judgment: the dbref002 and dbref004 Plans list `scripts/db/__init__.py` only as a reference file and state that they re-export nothing; compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/db/test_db_public_api.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/__init__.py` | Modify | Medium | 4 | High (89% single author) | not applicable (rsynced) |

## Design
Path B: the package's `__all__` is a public interface. Decision: remove the facade completely rather than keep `__all__` for the write gate names, because no code reads them through the package; the test file is rewritten in place instead of deleted, so the path in `tools/check_suppression_justification.py` stays valid.

Consumer scan (`rg`, checked in Step 3): no `from db import <symbol>` and no attribute access through a bare `import db` outside the pinning test; the pytest root conftest and `tools/check_db_separation.py` import submodules only (the only `from db import` outside the pinning test is the conftest submodule import of create_schema, which keeps working). Import probe (checked in Step 3): with an empty stand-in package every `db` submodule imports alone, so no submodule depends on the package body to resolve a cycle; `db.helper` then loads only `config`, `models`, `store_protocols` and `write_gate`. Fallout check: no file gains production code; no inventory or pinned count changes. Persisted schema: not touched.

## Implementation steps
1. **Phase 1: Replace the pinning test**
   - [ ] Rewrite `tests/db/test_db_public_api.py` with the two subprocess cases (REQ-002).
2. **Phase 2: Remove the facade**
   - [ ] Delete the imports and `__all__` from `scripts/db/__init__.py` and reword its docstring header (REQ-001).
3. **Phase 3: Verification**
   - [ ] Run the full `pytest` suite, `mypy` and `lint-imports` for `scripts/db/__init__.py` (REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/__init__.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: facade | **Phases**: 1, 2 | **Reason**: the old tests fail without the facade and the new isolation test fails with it

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/__init__.py` | Static | AC-3 `rg` | No match | Matches (the import block and `__all__`) |
| `db.helper` import | Unit | fresh interpreter `import db.helper`, then check `sys.modules` | `db.recovery` absent | `db.recovery` present |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 751 passed |
| `tests/` | Full suite | `uv run pytest -q -n auto` | No new failure against `tools/known_test_failures_baseline.txt` | 20564 passed, 14 skipped |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: An import order that the package body established disappears. → **Mitigation**: Probe of every submodule in isolation, full test run and `lint-imports`.
- **Risk**: A consumer outside the repository reads a package-level name. → **Mitigation**: The package is internal to the deployed tree; `rg` over code, tools and deploy scripts found none.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write isolation tests | Completed | — | 20261223-170306 |  |
| 2 | Reduce the package body | Completed | — | 20261223-170306 |  |
| 3 | Run the checks | Completed | — | 20261223-170306 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-164115_02_scripts_db___init__.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004408_dbref009_db-package-facade.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024349
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/db/test_db_public_api.py`, `scripts/db/__init__.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Acceptance Criteria | `tests/db/test_db_public_api.py` | 1 | AC-1, AC-2 | `tests/db/test_db_public_api.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/db/__init__.py` | 2, 3 | AC-3 | `tests/db/test_db_public_api.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes | `scripts/db/__init__.py` | 2, 3 | AC-4 | `tests/db/test_db_public_api.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-164115 -->
