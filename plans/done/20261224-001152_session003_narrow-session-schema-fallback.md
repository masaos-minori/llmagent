## Goal
- Report a missing session schema only when the sessions table is missing.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- A `sqlite_master` pre-flight already detects a missing table. The fallback also converts any error with code 1, for example a missing column, although the docstring says unrelated errors propagate.

## Problem
Operators are told to initialize the database for unrelated failures.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Keep the `sqlite_master` pre-flight and delete the broad exception mapping.

## Requirements
- `REQ-001`: A missing `sessions` table raises `SchemaMissingError`.
- `REQ-002`: Any `sqlite3.OperationalError` from the insert propagates unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_store_repo.py` | Modify: remove the try/except around the pre-flight and insert, drop the unused `sqlite3` import and correct the `create_session` docstring. | Code 1 covers unrelated failures such as a missing column. | REQ-001, REQ-002; AC-1, AC-2 | create_session except sqlite3.OperationalError branch (checked in Step 2) | `tests/agent/test_session_store_repo.py`, `tests/agent/test_agent_session.py` | Verified |
| `tests/agent/test_session_store_repo.py` | Modify: change the vanished-table test to expect the original error and update the module docstring. | The fallback is removed. | REQ-001, REQ-002; AC-1, AC-2 | test_maps_sqlite_error_to_schema_missing_error (checked in Step 2) | `tests/agent/test_session_store_repo.py` | Verified |
| `tests/agent/test_agent_session.py` | Modify: change the after-pre-flight fallback test to expect `OperationalError` and rename the class. | The fallback is removed. | REQ-001, REQ-002; AC-1, AC-2 | TestStartSchemaMissingFallback (checked in Step 2) | `tests/agent/test_agent_session.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repl_input_loop.py` | Handler of SchemaMissingError. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The unseeded-database tests raise `SchemaMissingError`.
- `AC-2` (`REQ-002`): Tests with an injected insert error, including one with error code 1, receive the original `OperationalError`.

## Tests
- tests/agent/test_session_store_repo.py
- tests/agent/test_agent_session.py

## Documentation Impact
None: no document describes the fallback.

## Assumptions
- No caller depends on the mapping beyond the `SchemaMissingError` handler in `repl_input_loop.py`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_store_repo.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_session_store_repo.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_agent_session.py` | Modify | Low | N/A | N/A | rsynced |

## Design
The pre-flight and insert run unguarded inside the same connection block.

## Implementation steps
1. **Phase 1: Narrow mapping**
   - [ ] Delete the fallback and update tests. (REQ-001, REQ-002; `scripts/agent/session_store_repo.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_agent_session.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/test_session_store_repo.py tests/agent/test_agent_session.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A table dropped between pre-flight and insert now surfaces as a raw SQLite error → **Mitigation**: Accepted: the message still names the missing table.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Narrow mapping | Completed | — | 20261224-013438 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003520_01_scripts_agent_session_store_repo.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234644_session003_narrow-session-schema-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001152
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/session_store_repo.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_agent_session.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/session_store_repo.py` | 1 | AC-1, AC-2 | `tests/agent/test_session_store_repo.py`, `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/session_store_repo.py` | 1 | AC-1, AC-2 | `tests/agent/test_session_store_repo.py`, `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_session_store_repo.py` | 1 | AC-1, AC-2 | `tests/agent/test_session_store_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_session_store_repo.py` | 1 | AC-1, AC-2 | `tests/agent/test_session_store_repo.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_agent_session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_agent_session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003520 -->
