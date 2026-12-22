## Goal
Add the new fields of `PipelineRunResult`, describe `AugmentRunResult`, and state that the outcome is carried by the result and mirrored in `last_outcome` (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the `PipelineRunResult` and `PipelineOutcome` paragraphs and one new `AugmentRunResult` paragraph. Not in scope: other DTOs.

## Assumptions
- The documented behavior is that of the code procedures of this Plan; this edit follows them so the text matches the code.
- Overlap judgment (Plan Step 8b): no other Frozen Plan targets this file; the MQE-context and vec0 Plans edited other sections of the neighboring RAG documents.

## Design decisions
- State intent and boundaries (per-request result, snapshot semantics, stateless refiner), not code listings (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Alternatives considered
N/A: a single-section documentation edit.

## Implementation
### Target file
`docs/21_rag/rag_04_dto-models-types.md`

### Procedure
1. In the `PipelineRunResult` paragraph, add that it carries the run's fetch result and timings.
2. Add an `AugmentRunResult` paragraph after it: the per-request result of `RagPipeline.augment_run` holding the text, fetch result, timings, stage results (including the refiner record), diagnostics, and the derived outcome; the service reads it instead of the shared snapshot.
3. In the `PipelineOutcome` paragraph, say the outcome is derived once per request, carried by `AugmentRunResult`, and mirrored in `RagPipeline.last_outcome` as the latest-run snapshot.

### Method
Keep the vocabulary list of `PipelineOutcome` as it is.

### Details
Describe `last_*` as a latest-run snapshot of a shared instance, not request-scoped.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag` exits 0.
- `uv run python tools/run_validation_gates.py` reports no Fail.

## Completion criteria
- The statements named in Procedure match the code and the checker reports no finding.

## Out of Scope
- Any other statement of `docs/21_rag/rag_04_dto-models-types.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the statements named in Procedure | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |
| 2 | Run `uv run python tools/check_docs_consistency.py --domain rag` and the validation gates | Completed | 20261222-174300 | 20261222-174300 | ragrev002 implemented; batch validation passed |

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
- **Requirement ID**: `REQ-007` (documents match the code)
- **Source issue**: `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153302_ragrev002_pipeline-last-state-shared.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171905
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`
