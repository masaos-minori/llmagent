## Goal

Make the `_call` helper construct a real `ToolExecutionContext` instead of relying on the removed
field default (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/test_tool_run_recorder.py` is modified by this document.

## Assumptions

- Lands with the Plan Phase 1 fixture retarget, before the source row (row 1) removes the default.
- The recorder reads `pc.call_id` / `original_call`, not the context, so the file's assertions on
  plan-shape payload keys (`mode`, `scheduling_mode`, `has_side_effect`, lines 83-94) are
  unaffected (Plan evidence).

## Design decisions

- Pass a real `ToolExecutionContext` with `call_id=call_id` in the helper's `PreparedToolCall`
  construction at line 43; import the class following the file's existing import style.

## Alternatives considered

N/A: fixed by the Plan decision.

## Implementation
### Target file
`tests/agent/test_tool_run_recorder.py`

### Procedure
1. In helper `_call`, add `context=ToolExecutionContext(call_id=call_id, tool=name, args_hash=...,
   operation="call_tool", execution_mode="applied")` to the `PreparedToolCall` construction
   (line 43); add the import if the file does not have one yet.

### Method
One keyword addition (plus one import if needed); no assertion changes.

### Details

- Keep the helper's existing shape otherwise; deterministic keys (`call_id`) preserved.

## Compatibility considerations

N/A: assertions unaffected (Plan evidence).

## Security considerations

N/A: test-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_run_recorder.py`; then the full tool-runtime group per the
  Plan's Validation plan and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The helper supplies a real context; the file's tests pass unchanged in their assertions.

## Out of Scope

- Source modules (rows 1-3 documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the context argument to the `_call` helper as described | Completed | — | — | Lands with the Phase 1 fixture retarget Claim-verified against current source; executed in Plan Phase 1 order (fixture retargets first). |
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
- **Related target files**: `tests/agent/test_tool_run_recorder.py`
