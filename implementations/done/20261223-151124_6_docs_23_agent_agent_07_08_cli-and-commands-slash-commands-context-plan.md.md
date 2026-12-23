## Goal
The matching sentence has the same wording (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`.
- Out of scope: Other paragraphs.

## Assumptions
- Owner decision option A (delete the dormant stage, document refusal) was adopted under the standing instruction recorded in the Plan Design.
- `InjectionValidationError` stays: `on_user_prompt` still raises it for an empty query.

## Design decisions
- Delete the stage and its pass-through parameters; `REDUCTION_ORDER` stays the single owner of the order.

## Alternatives considered
N/A: the Plan Design recorded option B and why it was rejected.

## Implementation
### Target file
`docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`

### Procedure
Rewrite the matching reduction sentences with the wording of row 5.

### Method
Edit the document.

### Details
Replace `When the payload exceeds the budget, content is reduced in this order: ...` through the `REASON_IRREDUCIBLE_OVERFLOW` sentence by the same two sentences as row 5; keep the final pointer to `agent_11_01`.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`: no error.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: the two sentences are identical.

## Out of Scope
- Other paragraphs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-151832 | 20261223-151832 | Implemented; tests pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-151832 | 20261223-151832 | Implemented; tests pass |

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
- **Source issue**: issues/20261223-003116_memref002_dormant-snippet-trimming-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014956_memref002_dormant-snippet-trimming-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151124
- **Related target files**: `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`
