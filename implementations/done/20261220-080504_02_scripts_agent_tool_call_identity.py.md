## Goal

Delete the empty-string fallback branch in `scripts/agent/tool_call_identity.py` (REQ-002, the
fallback is removed once `context` is required) and update the docstring (REQ-003, no sentence may
describe a `None`-context fallback).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/tool_call_identity.py` is modified by this document.

## Assumptions

- This change lands after `PreparedToolCall.context` becomes required (row 1 document); while
  `context` is still optional, a `None` context could reach this function.

## Design decisions

- `return pc.context.call_id if pc.context else ""` (line 25) becomes `return pc.context.call_id`;
  no alternative guard is introduced because the dataclass field is now guaranteed.

## Alternatives considered

N/A: fixed by the Plan decision; the Path C split itself (module kept) is a recorded decision.

## Implementation
### Target file
`scripts/agent/tool_call_identity.py`

### Procedure
1. Replace the conditional return at line 25 with the direct attribute access.
2. Update the docstrings that describe the empty-string fallback for a missing context; keep the
   module docstring's ADR citation (line 3, cited by the Plan as a Path C decision record) intact.

### Method
One-line expression change plus docstring wording; no import changes.

### Details

- Callers of `_logical_call_id` keep the same behavior for every valid contract path; only the
  previously possible `None` shape changes, and that shape no longer exists after row 1.

## Compatibility considerations

- The module is cited by four docs and ADR-003 as a Path C split; this change does not move or
  merge the file, so citations stay valid.

## Security considerations

N/A: no trust boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Tests: `uv run pytest tests/agent/test_tool_runner.py` (the denial test exercises the empty
  `call_id` path, not the removed fallback), then the full tool-runtime group per the Plan.
- Gates: `uv run python tools/run_validation_gates.py`; diff coverage per `rules/toolchain.md`
  section 7 threshold 90 when the change lands.

## Completion criteria

- No `if pc.context else ""` branch remains; the docstrings match the required contract; the ADR
  citation line is unchanged; the targeted tests pass.

## Out of Scope

- Merging this module into another file (exempt by the recorded Path C decision).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Lands after row 1 (required field) Claim-verified against current source; executed in Plan Phase 1 order (fixture retargets first). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test file | Completed | — | — | Targeted pair: 233 passed; primary mypy clean; ruff clean; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20204 passed/1 skipped; diff-cover 100%. Step 5/6 N/A: no task-scope mapping in docs/00_index.md and no doc claim affected. |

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
- **Requirement ID**: `REQ-002` (delete empty-string fallback), `REQ-003` (docstring update)
- **Source issue**: issues/20261219-215124_mcpcallrev004_legacy-null-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-000602_mcpcallrev004_legacy-null-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080504
- **Related target files**: `scripts/agent/tool_call_identity.py`
