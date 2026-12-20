## Goal

Make `PreparedToolCall.context` required (REQ-001, the default serves tests only) and update the
field comment (REQ-003, the comment must no longer describe a `None` shape).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/tool_preparation.py` is modified by this document.

## Assumptions

- The fixture retarget (Plan Phase 1, rows 4-6 documents) lands before this change; removing the
  default would otherwise break helpers that rely on it.
- The production construction always passes `context=new_execution_context(...)` (lines 309, 315),
  so no production call site changes.

## Design decisions

N/A: the decision is fixed by the Plan (required field); no design choice remains for this file.

## Alternatives considered

N/A: fixed by the Plan decision.

## Implementation
### Target file
`scripts/agent/tool_preparation.py`

### Procedure
1. Remove the `= None` default from `context: ToolExecutionContext | None = None` (line 85), making
   the field required.
2. Update the field comment (lines 83-84): remove the "None only in legacy fixtures" sentence; keep
   the one-clause statement that execution and the gateway deny calls without the logical call id.

### Method
Single field change plus a comment edit; no other code in the file is touched.

### Details

- The type stays `ToolExecutionContext` (drop the `| None`).

## Compatibility considerations

- Keyword construction at test helpers must supply `context` after the change (handled by the row
  4-6 documents landing first); production callers unaffected (Plan evidence).

## Security considerations

N/A: no trust boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Tests: `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_approval_preflight.py
  tests/agent/test_tool_run_recorder.py` (retargeted helpers), then the full tool-runtime group per
  the Plan's Validation plan.
- Gates: `uv run python tools/run_validation_gates.py`; diff coverage per `rules/toolchain.md`
  section 7 threshold 90 when the change lands.

## Completion criteria

- `context` has no default; the comment describes the required contract; the retargeted tests pass.

## Out of Scope

- Test helper changes (rows 4-6 documents); the idempotency-key contract itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Lands after the row 4-6 fixture retarget (Plan Phase 1 order) Claim-verified against current source; executed in Plan Phase 1 order (fixture retargets first). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test files | Completed | — | — | Targeted pair: 233 passed; primary mypy clean; ruff clean; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20204 passed/1 skipped; diff-cover 100%. Step 5/6 N/A: no task-scope mapping in docs/00_index.md and no doc claim affected. |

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
- **Requirement ID**: `REQ-001` (required context field), `REQ-003` (comment update)
- **Source issue**: issues/20261219-215124_mcpcallrev004_legacy-null-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-000602_mcpcallrev004_legacy-null-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080504
- **Related target files**: `scripts/agent/tool_preparation.py`
