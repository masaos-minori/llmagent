## Goal
- Modify the citation in the "Intent gate before dispatch" bullet. Reason: It names the old location.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`.

## Assumptions
- Repository evidence (from the Plan): `scripts/agent/tool_runner.py::_record_pending_state()` (checked in Step 3).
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
`docs/22_mcp/mcp_03_01_dispatch-and-routing.md`
### Procedure
- Update the citation in the `Intent gate before dispatch` bullet.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `scripts/agent/tool_state_rows.py::_record_pending_state()`; change only the location.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-5` (REQ-003): No document cites the moved functions at `tool_runner.py`.

## Out of Scope
- Behavior changes; the approval wrapper; `_recorded_call` and `_grant_denied_result`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-180743 | 20261223-180751 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - the moved functions call the shared predicate; Gated: plans/20261223-020529_mcpcallref007_named-tool-result-type.md phase all - the type change comes before the move; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it edits tool_runner.py and test_tool_runner.py first |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | 20261223-180751 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - the moved functions call the shared predicate; Gated: plans/20261223-020529_mcpcallref007_named-tool-result-type.md phase all - the type change comes before the move; Gated: plans/20261223-014640_sessref003_remove-unused-save-many.md phase all - it edits tool_runner.py and test_tool_runner.py first |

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
- **Related target files**: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`
