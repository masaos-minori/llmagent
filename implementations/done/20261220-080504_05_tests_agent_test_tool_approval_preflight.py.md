## Goal

Make the `_pc` helper construct a real `ToolExecutionContext` instead of relying on the removed
field default (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/test_tool_approval_preflight.py` is modified by this document.

## Assumptions

- Lands with the Plan Phase 1 fixture retarget, before the source row (row 1) removes the default.
- `ToolExecutionContext` is already imported (line 54); the helper's tests assert only approval
  outcomes and are insensitive to the context value (Plan evidence).

## Design decisions

- Use the same construction fields the `test_tool_runner.py` helper uses (call_id from the helper's
  `call_id` argument); no new import needed.

## Alternatives considered

N/A: fixed by the Plan decision.

## Implementation
### Target file
`tests/agent/test_tool_approval_preflight.py`

### Procedure
1. In helper `_pc` (lines 1231-1240), pass `context=ToolExecutionContext(call_id=call_id, tool=name,
   args_hash=..., operation="call_tool", execution_mode="applied")` to `PreparedToolCall`.

### Method
One keyword addition to the helper's constructor call; usages at lines 1114, 1148, 1247, 1257 stay
unchanged.

### Details

- Follow the helper style of this file for `args_hash` (no new helper function).

## Compatibility considerations

N/A: assertions unaffected (Plan evidence).

## Security considerations

N/A: test-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_approval_preflight.py`; then the full tool-runtime group per
  the Plan's Validation plan and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The helper supplies a real context; the file's tests pass unchanged in their assertions.

## Out of Scope

- Source modules (rows 1-3 documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the context argument to the `_pc` helper as described | Completed | — | — | Lands with the Phase 1 fixture retarget Claim-verified against current source; executed in Plan Phase 1 order (fixture retargets first). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Targeted pair: 233 passed; primary mypy clean; ruff clean; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20204 passed/1 skipped; diff-cover 100%. Step 5/6 N/A: no task-scope mapping in docs/00_index.md and no doc claim affected. |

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
- **Requirement ID**: `REQ-004` (fixture retarget to the real contract)
- **Source issue**: issues/20261219-215124_mcpcallrev004_legacy-null-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-000602_mcpcallrev004_legacy-null-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080504
- **Related target files**: `tests/agent/test_tool_approval_preflight.py`
