## Goal
- The Event Bus connection owner holds its pragmas and schema initialization.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `schema.sql`, the fingerprint check, `_constants.py`, and `json_utils.py`.
- **Dependencies**: Shares `scripts/eventbus/db_conn.py` with the ebref001 Plan; apply after it.

## Background
`scripts/eventbus/schema.py` is under 2 KB and serves `db_conn.open_db()` and the DDL path read by `db_tools.py`.

## Problem
A small module exists apart from its owner, with a comment citing a circular import that does not exist.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Move the path constant and two functions into `db_conn.py` and delete the module.

## Requirements
- `REQ-001`: `db_conn.py` defines `_SCHEMA_PATH`, `_apply_eventbus_pragmas`, and `_init_schema` unchanged and `schema.py` is gone.
- `REQ-002`: Importers, rules, and documents point at `db_conn.py`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/schema.py` | Delete after the move | Merged into the owner | REQ-001 | defines `_SCHEMA_PATH`, `_apply_eventbus_pragmas`, `_init_schema` (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |
| `scripts/eventbus/db_conn.py` | Modify by receiving the schema code | It is the connection owner | REQ-001 | `from eventbus.schema import (` (checked in Step 3) | `tests/eventbus/test_eventbus_db_migration.py` | Verified |
| `scripts/eventbus/db_tools.py` | Modify the schema path import | The module moves | REQ-002 | `from eventbus.schema import _SCHEMA_PATH` (checked in Step 3) | `tests/eventbus` | Verified |
| `tests/eventbus/test_eventbus_db_migration.py` | Modify tests of removed or moved names | It imports from `eventbus.schema` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/db/test_create_schema.py` | Modify tests of removed or moved names | It imports `_init_schema` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify the affected statements | It names `schema.py` | REQ-002 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `rules/persisted-schema-change.md` | Modify the affected statements | It names `schema.py::_init_schema` | REQ-002 | text names a removed or moved item (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/schema.sql` | DDL read by the moved function | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Schema and migration tests pass.
- `AC-2` (`REQ-002`): `rg -n 'eventbus\.schema\b|eventbus/schema\.py' scripts tests docs rules tools` finds nothing.

## Tests
- `REQ-001`: Existing pragma and schema creation tests with new imports.
- `REQ-002`: Validation gates for documents.

## Documentation Impact
Update `db_08` and `rules/persisted-schema-change.md`.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/schema.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/db_conn.py` | Modify | Medium | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/db_tools.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/eventbus/test_eventbus_db_migration.py` | Modify | Low | N/A | N/A | None |
| `tests/db/test_create_schema.py` | Modify | Low | N/A | N/A | None |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | N/A | N/A | None |
| `rules/persisted-schema-change.md` | Modify | Low | N/A | N/A | None |

## Design
`db_tools.py` already belongs to the same package and layer, so importing the path from `db_conn` adds no new layer edge.

## Implementation steps
1. **Phase 1: Merge**
   - [ ] Delete after the move (`scripts/eventbus/schema.py`; REQ-001)
   - [ ] Modify by receiving the schema code (`scripts/eventbus/db_conn.py`; REQ-001)
   - [ ] Modify the schema path import (`scripts/eventbus/db_tools.py`; REQ-002)
2. **Phase 2: Tests**
   - [ ] Modify tests of removed or moved names (`tests/eventbus/test_eventbus_db_migration.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/db/test_create_schema.py`; REQ-002)
3. **Phase 3: Documents**
   - [ ] Modify the affected statements (`docs/41_db/db_08_active_databases.md`; REQ-002)
   - [ ] Modify the affected statements (`rules/persisted-schema-change.md`; REQ-002)
4. **Phase 4: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: schema-merge | **Phases**: 1, 2 | **Reason**: importers break until repointed

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/eventbus tests/db/test_create_schema.py -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: `db_tools` importing `db_conn` pulls in more at import time → **Mitigation**: `db_conn` imports only standard library and Event Bus modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Merge | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Documents | Pending | — | — | |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192340_01_scripts_eventbus_schema.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192340_02_scripts_eventbus_db_conn.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192340_03_scripts_eventbus_db_tools.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192340_04_tests_eventbus_test_eventbus_db_migration.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192340_05_tests_db_test_create_schema.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192340_06_docs_41_db_db_08_active_databases.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192340_07_rules_persisted-schema-change.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191436_ebref002_merge-eventbus-schema-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191936
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/eventbus/schema.py`, `scripts/eventbus/db_conn.py`, `scripts/eventbus/db_tools.py`, `tests/eventbus/test_eventbus_db_migration.py`, `tests/db/test_create_schema.py`, `docs/41_db/db_08_active_databases.md`, `rules/persisted-schema-change.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/schema.py` | 1 | AC-1 | `tests/db/test_create_schema.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/db_conn.py` | 1 | AC-1 | `tests/eventbus/test_eventbus_db_migration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/db_tools.py` | 1 | AC-2 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/eventbus/test_eventbus_db_migration.py` | 2 | AC-2 | `tests/eventbus/test_eventbus_db_migration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/db/test_create_schema.py` | 2 | AC-2 | `tests/db/test_create_schema.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_08_active_databases.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/persisted-schema-change.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192340 -->
