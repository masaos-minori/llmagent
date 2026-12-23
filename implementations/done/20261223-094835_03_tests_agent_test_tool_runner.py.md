## Goal
- Modify the imports of the writers and the `caplog` logger name of the recorder-failure case. Reason: The functions and their log channel move.

## Scope
**Release unit**: move writers
- One file: `tests/agent/test_tool_runner.py`.

## Assumptions
- Repository evidence (from the Plan): Import of `_record_pending_state` and `_finalize_state`; `test_recorder_failure_is_non_fatal` captures `agent.tool_runner` (checked in Step 3).
- The new module is larger than 2 KB, so the ADR-019 small-leaf merge rule does not apply.
- Keeping the underscore names follows the `tool_call_identity` split; renaming is not a move.
- The ADR-003 edit changes a code citation, not a decision.

## Design decisions
- Module `agent.tool_state_rows` imports `tool_call_identity`, `tool_policy`, `tool_result_audit`, `tool_exceptions`; it does not import `tool_runner`, so no cycle.
- Its logger is `logging.getLogger(__name__)`; the two best-effort warnings therefore appear under `agent.tool_state_rows`.
- `run_store_call(...)` stays at the call sites in `tool_runner`, so offload and order are unchanged.
- `test_orchestrator` source-boundary list: not affected: the module imports no server safety entry point.
- Consumer scan: `rg` for the moved names over `scripts/`, `tests/`, `docs/` finds only the targets.
- Module size: the new module is far below the gate; `tool_runner.py` shrinks by about 130 lines.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/test_tool_runner.py`
### Procedure
- Import the writers from `agent.tool_state_rows` and capture that logger in `test_recorder_failure_is_non_fatal`.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Change the `caplog` logger name to `agent.tool_state_rows`; repoint any patch target that names a moved symbol's dependency in `agent.tool_runner`.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check tests/` reports nothing.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-4` (REQ-003): All existing tests pass with only import, patch-target and logger-name edits.

## Out of Scope
- Behavior changes; the approval wrapper; `_recorded_call` and `_grant_denied_result`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-180613 | 20261223-180646 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - the moved functions call the shared predicate; Gated: plans/20261223-020529_mcpcallref007_named-tool-result-type.md phase all - the type change comes before the move; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it edits tool_runner.py and test_tool_runner.py first |
| 2 | Add or update tests per Validation plan | Completed | — | 20261223-180646 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - the moved functions call the shared predicate; Gated: plans/20261223-020529_mcpcallref007_named-tool-result-type.md phase all - the type change comes before the move; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it edits tool_runner.py and test_tool_runner.py first |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261223-180646 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - the moved functions call the shared predicate; Gated: plans/20261223-020529_mcpcallref007_named-tool-result-type.md phase all - the type change comes before the move; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it edits tool_runner.py and test_tool_runner.py first |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261223-003817_mcpcallref009_extract-toolcall-state-writers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020654_mcpcallref009_extract-toolcall-state-writers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094835
- **Related target files**: `tests/agent/test_tool_runner.py`
