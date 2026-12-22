## Goal
Change the outcome sentence so it says the outcome is derived once per request and returned in the per-request result (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the one sentence naming `RagPipeline.last_outcome`. Not in scope: the rest of the overview.

## Assumptions
- The documented behavior is that of the code procedures of this Plan; this edit follows them so the text matches the code.
- Overlap judgment (Plan Step 8b): no other Frozen Plan targets this file; the MQE-context and vec0 Plans edited other sections of the neighboring RAG documents.

## Design decisions
- State intent and boundaries (per-request result, snapshot semantics, stateless refiner), not code listings (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Alternatives considered
N/A: a single-section documentation edit.

## Implementation
### Target file
`docs/21_rag/rag_03_01_query_pipeline-overview.md`

### Procedure
1. Rewrite the sentence that says the per-run outcome is exposed as `RagPipeline.last_outcome`: the outcome is derived once per request from the recorded stage results and the search diagnostics and is returned in the request's `AugmentRunResult`; `RagPipeline.last_outcome` mirrors the latest completed run.

### Method
Keep the sentence that it is a decision value, not presentation text, and the vocabulary reference.

### Details
No code listing.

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
- Any other statement of `docs/21_rag/rag_03_01_query_pipeline-overview.md`.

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
- **Related target files**: `docs/21_rag/rag_03_01_query_pipeline-overview.md`
