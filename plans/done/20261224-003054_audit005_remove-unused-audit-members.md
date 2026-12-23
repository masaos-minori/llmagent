## Goal
- Unused audit store members are removed and two stale docstrings are correct.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after audit001 and audit004.

## Background
- `PROTECTED_REASONS`, `capacity.sample(data_dir=)`, `StoreIdentity.marker_name`, `ResolveResult.run_id` and `operation_id`, `run_resolve(run_id=)`, and `client.UnavailableWriter` have no production use.
- `maintenance_protocol.py` says seven kinds but has eight; `identity.py` states an old `user_version`.

## Problem
Unused surface and stale docstrings.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete members with no production use, move the unavailable-writer double into its test, and fix the docstrings.

## Requirements
- `REQ-001`: `PROTECTED_REASONS`, `sample(data_dir=)`, `StoreIdentity.marker_name`, `ResolveResult.run_id` and `operation_id`, `run_resolve(run_id=)`, and `client.UnavailableWriter` are removed.
- `REQ-002`: The maintenance protocol docstring lists eight kinds and the identity docstrings state `user_version` 2.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Modify: delete `PROTECTED_REASONS` and the comment saying tests pin the set. | Nothing reads it. | REQ-001; AC-1 | `rg PROTECTED_REASONS` (checked in Step 2) | `tests/audit_store/test_retention.py` | Verified |
| `scripts/audit_store/capacity.py` | Modify: drop the `data_dir` parameter of `sample` and use the store parent. | Only tests pass it. | REQ-001; AC-1 | `capacity.sample` caller in `writer_server._sample` (checked in Step 2) | `tests/audit_store/test_capacity.py` | Verified |
| `scripts/audit_store/identity.py` | Modify: delete `StoreIdentity.marker_name` and correct the `user_version` wording in both docstrings. | No production reader, and the version is 2. | REQ-001, REQ-002; AC-1, AC-2 | `AUDIT_USER_VERSION = 2` (checked in Step 2) | `tests/audit_store/test_identity.py` | Verified |
| `scripts/audit_store/maintenance_resolve.py` | Modify: reduce `ResolveResult` to `resolved` and remove the `run_id` parameter of `run_resolve`. | Only `resolved` is read. | REQ-001; AC-1 | `result.resolved` in `writer_server` (checked in Step 2) | `tests/audit_store/test_maintenance_resolve.py` | Verified |
| `scripts/audit_store/writer_server.py` | Modify: stop passing `run_id` to `run_resolve`. | The parameter is removed. | REQ-001; AC-1 | `KIND_RESOLVE` branch of `_execute` (checked in Step 2) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/client.py` | Modify: delete `UnavailableWriter`. | Processes bind `SocketWriter`. | REQ-001; AC-1 | `rg UnavailableWriter` hits only tests (checked in Step 2) | `tests/audit_store/test_client.py` | Verified |
| `scripts/audit_store/maintenance_protocol.py` | Modify: correct the docstring to eight kinds including `resolve`. | `MAINTENANCE_KINDS` has eight members. | REQ-002; AC-2 | `KIND_RESOLVE` (checked in Step 2) | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `tests/audit_store/test_capacity.py` | Modify: stop passing `data_dir`. | The parameter is removed. | REQ-001; AC-1 | `data_dir=tmp_path` (checked in Step 2) | `tests/audit_store/test_capacity.py` | Verified |
| `tests/audit_store/test_identity.py` | Modify: delete the `marker_name` assertion. | The field is removed. | REQ-001; AC-1 | `identity.marker_name` (checked in Step 2) | `tests/audit_store/test_identity.py` | Verified |
| `tests/audit_store/test_maintenance_backup.py` | Modify: stop passing `marker_name` to `StoreIdentity`. | The field is removed. | REQ-001; AC-1 | `marker_name=""` (checked in Step 2) | `tests/audit_store/test_maintenance_backup.py` | Verified |
| `tests/audit_store/test_maintenance_resolve.py` | Modify: stop passing `run_id` to `run_resolve`. | The parameter is removed. | REQ-001; AC-1 | `run_id="run-1"` (checked in Step 2) | `tests/audit_store/test_maintenance_resolve.py` | Verified |
| `tests/audit_store/test_client.py` | Modify: define the unavailable-writer double locally. | The production class is removed. | REQ-001; AC-1 | `mod.UnavailableWriter()` (checked in Step 2) | `tests/audit_store/test_client.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/socket_writer.py` | Production writer | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'PROTECTED_REASONS|data_dir|marker_name|UnavailableWriter' scripts/audit_store` returns nothing and the audit tests pass.
- `AC-2` (`REQ-002`): Both docstrings match `MAINTENANCE_KINDS` and `AUDIT_USER_VERSION`.

## Tests
- Existing audit tests, adjusted.

## Documentation Impact
N/A: generated references do not list the removed members.

## Assumptions
- No consumer serializes `StoreIdentity` or `ResolveResult` as a whole.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/capacity.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/identity.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/maintenance_resolve.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/writer_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/client.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/maintenance_protocol.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_capacity.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_identity.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_maintenance_backup.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_maintenance_resolve.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_client.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`absent.sqlite` under `tmp_path` has `tmp_path` as parent, so the capacity tests keep their meaning. No persisted schema or manifest field changes. `run_purge(run_id=)` is a different function and stays.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001, REQ-002; `scripts/audit_store/retention.py`, `scripts/audit_store/capacity.py`, `scripts/audit_store/identity.py`, `scripts/audit_store/maintenance_resolve.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/client.py`, `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_capacity.py`, `tests/audit_store/test_identity.py`, `tests/audit_store/test_maintenance_backup.py`, `tests/audit_store/test_maintenance_resolve.py`, `tests/audit_store/test_client.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/audit_store/test_capacity.py tests/audit_store/test_client.py tests/audit_store/test_identity.py tests/audit_store/test_maintenance_backup.py tests/audit_store/test_maintenance_resolve.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Removing the wrong `run_id` → **Mitigation**: Only `run_resolve` changes; purge and backup keep theirs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-022205 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004332_01_scripts_audit_store_retention.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004332_02_scripts_audit_store_capacity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004332_03_scripts_audit_store_identity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004332_04_scripts_audit_store_maintenance_resolve.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004332_05_scripts_audit_store_writer_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004332_06_scripts_audit_store_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004332_07_scripts_audit_store_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004332_10_tests_audit_store_test_maintenance_backup.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235647_audit005_remove-unused-audit-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003054
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/audit_store/retention.py`, `scripts/audit_store/capacity.py`, `scripts/audit_store/identity.py`, `scripts/audit_store/maintenance_resolve.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/client.py`, `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_capacity.py`, `tests/audit_store/test_identity.py`, `tests/audit_store/test_maintenance_backup.py`, `tests/audit_store/test_maintenance_resolve.py`, `tests/audit_store/test_client.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/retention.py` | 1 | AC-1 | `tests/audit_store/test_retention.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/capacity.py` | 1 | AC-1 | `tests/audit_store/test_capacity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/identity.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_identity.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/identity.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_identity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_resolve.py` | 1 | AC-1 | `tests/audit_store/test_maintenance_resolve.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/writer_server.py` | 1 | AC-1 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/client.py` | 1 | AC-1 | `tests/audit_store/test_client.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-2 | `tests/audit_store/test_maintenance_protocol.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_capacity.py` | 1 | AC-1 | `tests/audit_store/test_capacity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_identity.py` | 1 | AC-1 | `tests/audit_store/test_identity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_maintenance_backup.py` | 1 | AC-1 | `tests/audit_store/test_maintenance_backup.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_maintenance_resolve.py` | 1 | AC-1 | `tests/audit_store/test_maintenance_resolve.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_client.py` | 1 | AC-1 | `tests/audit_store/test_client.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004332 -->
