## Goal
- The removed-key shim is gone and the two old keys are refused by the unknown-key check.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `free_disk_warning_percent` and `free_disk_critical_percent` appear only in `writer_config.py` and its test.

## Problem
A migration shim with no remaining producer.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete `_REMOVED_KEYS` and `_refuse_removed_keys`.

## Requirements
- `REQ-001`: The shim is removed and both old keys still raise `WriterConfigError`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/writer_config.py` | Modify: delete `_REMOVED_KEYS`, `_refuse_removed_keys`, and its call. | The unknown-key check already fails closed. | REQ-001; AC-1 | `_refuse_removed_keys` in `load_writer_config` (checked in Step 2) | `tests/audit_store/test_writer_config.py` | Verified |
| `tests/audit_store/test_writer_config.py` | Modify: change the removed-key case to assert the unknown-key refusal. | It asserts the shim wording. | REQ-001; AC-1 | `test_a_removed_key_is_refused_by_name_with_its_replacement` (checked in Step 2) | `tests/audit_store/test_writer_config.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/audit_writer.toml` | Shipped configuration has neither key | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Loading a file with either `*_percent` key raises the unknown-key error that names the key and not its value.

## Tests
- Parametrized refusal of both keys.

## Documentation Impact
N/A: no document or config names the old keys.

## Assumptions
- No deployed configuration still carries the keys.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/writer_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_writer_config.py` | Modify | Low | N/A | N/A | rsynced |

## Design
The only observable difference is the message: no replacement key is suggested.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/audit_store/writer_config.py`, `tests/audit_store/test_writer_config.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/audit_store/test_writer_config.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A host file with an old key gets a less helpful message → **Mitigation**: Startup still fails closed and names the key.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-022135 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004312_01_scripts_audit_store_writer_config.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235645_audit003_remove-removed-key-shim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003041
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/audit_store/writer_config.py`, `tests/audit_store/test_writer_config.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/writer_config.py` | 1 | AC-1 | `tests/audit_store/test_writer_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_writer_config.py` | 1 | AC-1 | `tests/audit_store/test_writer_config.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004312 -->
