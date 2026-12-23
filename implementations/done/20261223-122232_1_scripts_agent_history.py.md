## Goal
HistoryManager has no unused reload or test-only member, no unreachable return, and calls only public selection policy methods (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: members and tests
- In scope: `scripts/agent/history.py`.
- Out of scope: `compress_turns`, `on_compress`, and the compression result fields.

## Assumptions
- No caller outside `scripts/` and `tests/` uses the removed members (Plan Assumptions).
- `LLMClient.apply_config` and `ConfigReloadService.apply_config_dict` are unrelated and stay.

## Design decisions
- Delete dead members and rename one method; no behavior change.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`scripts/agent/history.py`

### Procedure
Delete the two members, flatten the `summary_text is None` branch, and call the renamed policy method.

### Method
Edit the file.

### Details
- Delete the method `apply_config` and the method `_reset_for_testing`.
- In `compress()`: replace the `if summary_text is None:` block by `if summary_text is None:\n    return await self._fallback_truncate(history)` (drop the inner `if over_char or over_token` test and the `compression returned None` return).
- In `_build_protected_ids`: call `self._selection_policy.protect_tail_start(units, n_protect)`.
- Remove names that become unused.

### Companion test files
- `tests/agent/test_history_manager.py`
  - Procedure: Delete the class `TestApplyConfig` (with its section comment) and the test `test_reset_for_testing_clears_counters`; keep every other compression test.
  - Validation: `uv run pytest tests/agent/test_history_manager.py -q -p no:randomly`: pass.

## Compatibility considerations
Production behavior is unchanged: the removed members have no production caller and the removed branch is unreachable.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_history_manager.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/history.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: `rg -n 'def apply_config|_reset_for_testing|compression returned None' scripts/agent/history.py` returns nothing.

## Out of Scope
- `compress_turns`, `on_compress`, and the compression result fields.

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261223-003106_sessref007_history-manager-dead-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021838_sessref007_history-manager-dead-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-122232
- **Related target files**: `scripts/agent/history.py`, `tests/agent/test_history_manager.py`
