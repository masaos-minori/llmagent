## Goal
The tail-start method is public because another module calls it (REQ-003).

## Scope
**Release unit**: members and tests
- In scope: `scripts/agent/history_selection_policy.py`.
- Out of scope: Selection behavior.

## Assumptions
- No caller outside `scripts/` and `tests/` uses the removed members (Plan Assumptions).
- `LLMClient.apply_config` and `ConfigReloadService.apply_config_dict` are unrelated and stay.

## Design decisions
- Delete dead members and rename one method; no behavior change.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`scripts/agent/history_selection_policy.py`

### Procedure
Rename `_protect_tail_start` to `protect_tail_start` (new) and update its call in `select_turns_to_compress`.

### Method
Edit the file.

### Details
The body is unchanged; the docstring stays. `rg -n '_protect_tail_start' scripts tests` returns nothing afterwards (the call in `history.py` is changed by row 1).

## Compatibility considerations
Production behavior is unchanged: the removed members have no production caller and the removed branch is unreachable.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_history_selection_policy.py tests/agent/test_history_manager.py -q -p no:randomly`: pass.
- `rg -n '_protect_tail_start' scripts tests`: no hit.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: no `_protect_tail_start` remains.

## Out of Scope
- Selection behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-122455 | 20261223-122455 | Implemented; gates and tests/agent pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-122455 | 20261223-122455 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-122455 | 20261223-122455 | Implemented; gates and tests/agent pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-003106_sessref007_history-manager-dead-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021838_sessref007_history-manager-dead-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-122232
- **Related target files**: `scripts/agent/history_selection_policy.py`
