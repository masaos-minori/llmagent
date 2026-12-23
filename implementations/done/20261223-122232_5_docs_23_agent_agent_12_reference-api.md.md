## Goal
The API reference no longer lists `apply_config` for HistoryManager (REQ-004).

## Scope
**Release unit**: members and tests
- In scope: `docs/23_agent/agent_12_reference-api.md`.
- Out of scope: The `On Failure` sentence.

## Assumptions
- No caller outside `scripts/` and `tests/` uses the removed members (Plan Assumptions).
- `LLMClient.apply_config` and `ConfigReloadService.apply_config_dict` are unrelated and stay.

## Design decisions
- Delete dead members and rename one method; no behavior change.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`docs/23_agent/agent_12_reference-api.md`

### Procedure
Remove the trailing ``, `apply_config(...)` `` from the `**Primary API:**` line under `## HistoryManager`.

### Method
Edit the document.

### Details
Only that line changes; the `LLMClient` section keeps its own `apply_config`.

## Compatibility considerations
Production behavior is unchanged: the removed members have no production caller and the removed branch is unreachable.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`: no error.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-5`: the HistoryManager section does not mention `apply_config`.

## Out of Scope
- The `On Failure` sentence.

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-003106_sessref007_history-manager-dead-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021838_sessref007_history-manager-dead-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-122232
- **Related target files**: `docs/23_agent/agent_12_reference-api.md`
