## Goal
The reload test asserts that no method of the history manager is called, so it does not pass vacuously on a mock (REQ-001).

## Scope
**Release unit**: members and tests
- In scope: `tests/agent/commands/test_agent_cmd_config.py`.
- Out of scope: Other tests of the module.

## Assumptions
- No caller outside `scripts/` and `tests/` uses the removed members (Plan Assumptions).
- `LLMClient.apply_config` and `ConfigReloadService.apply_config_dict` are unrelated and stay.

## Design decisions
- Delete dead members and rename one method; no behavior change.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_config.py`

### Procedure
In `test_startup_only_history_limits_are_not_synced` replace `hist_mgr.apply_config.assert_not_called()` by `assert hist_mgr.method_calls == []`.

### Method
Edit the file.

### Details
Only that assertion changes; other tests of the module are untouched.

## Compatibility considerations
Production behavior is unchanged: the removed members have no production caller and the removed branch is unreachable.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_config.py -q -p no:randomly`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-4`: the reload test passes with the method-call assertion.

## Out of Scope
- Other tests of the module.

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-003106_sessref007_history-manager-dead-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021838_sessref007_history-manager-dead-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-122232
- **Related target files**: `tests/agent/commands/test_agent_cmd_config.py`
