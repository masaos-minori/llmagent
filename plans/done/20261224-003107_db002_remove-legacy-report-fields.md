## Goal
- The session consistency report has no legacy memory fields.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- The module says the legacy memories and memory_links fields are no longer read and stay at their defaults; the canonical DDL has no such tables.

## Problem
Dead report fields and checks.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the three fields, their assignments, and checks.

## Requirements
- `REQ-001`: `memories`, `orphaned_memory_link_count`, and `affected_orphaned_memory_link_pairs` are removed.
- `REQ-002`: The governance record no longer says the report keeps them.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/models.py` | Modify: delete the three fields of `SessionConsistencyReport`. | They are always zero or None. | REQ-001; AC-1 | `SessionConsistencyReport` (checked in Step 2) | `tests/db/test_session_consistency.py` | Verified |
| `scripts/db/session_consistency.py` | Modify: delete the legacy initializers, constructor arguments, the predicate clause, and the docstring mentions. | Nothing collects them. | REQ-001; AC-1 | `check_session_consistency`, `is_consistent` (checked in Step 2) | `tests/db/test_session_consistency.py` | Verified |
| `scripts/db/recovery_verification.py` | Modify: delete the `orphan_mem_links` summary entry. | The field is removed. | REQ-001; AC-1 | `_session_inconsistency_detail` (checked in Step 2) | `tests/db/test_db_recovery.py` | Verified |
| `tests/db/test_session_consistency.py` | Modify: delete the legacy field assertions. | The fields are removed. | REQ-001; AC-1 | `report.memories` (checked in Step 2) | `tests/db/test_session_consistency.py` | Verified |
| `tests/db/test_db_recovery.py` | Modify: drop the legacy fields from `_session_report` and the expected detail text. | The fields are removed. | REQ-001; AC-1 | `orphaned_memory_link_count=3` (checked in Step 2) | `tests/db/test_db_recovery.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: remove the sentence that the report keeps the historical counts. | It becomes false. | REQ-002; AC-2 | `scripts/db/models.py` citation (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | Declares no memory table | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'orphaned_memory_link|orphan_mem_links' scripts tests` returns nothing and the DB tests pass.
- `AC-2` (`REQ-002`): `governance_03` matches the code.

## Tests
- Existing consistency and recovery tests.

## Documentation Impact
`governance_03` observed-implementation sentence.

## Assumptions
- No consumer outside `scripts/db` reads the fields.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/models.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/session_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/recovery_verification.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_session_consistency.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_db_recovery.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | not applicable |

## Design
The report is an in-memory dataclass with keyword construction only; no persisted shape changes.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/db/models.py`, `scripts/db/session_consistency.py`, `scripts/db/recovery_verification.py`, `tests/db/test_session_consistency.py`, `tests/db/test_db_recovery.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/db/test_db_recovery.py tests/db/test_session_consistency.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A positional constructor breaks → **Mitigation**: All constructions use keywords.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024320 |  |
| 2 | Documentation | Completed | — | 20261224-024320 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004418_01_scripts_db_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004418_02_scripts_db_session_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004418_03_scripts_db_recovery_verification.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004418_04_tests_db_test_session_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004418_06_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000124_db002_remove-legacy-report-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003107
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/db/models.py`, `scripts/db/session_consistency.py`, `scripts/db/recovery_verification.py`, `tests/db/test_session_consistency.py`, `tests/db/test_db_recovery.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/db/models.py` | 1 | AC-1 | `tests/db/test_session_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/session_consistency.py` | 1 | AC-1 | `tests/db/test_session_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/recovery_verification.py` | 1 | AC-1 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_session_consistency.py` | 1 | AC-1 | `tests/db/test_session_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_db_recovery.py` | 1 | AC-1 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004418 -->
