## Goal
Describe that `run_refiner` returns the refine result together with its stage record and that the refiner holds no cross-request state (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the `run_refiner` description and the `Integration with RagPipeline` paragraph. Not in scope: the refiner fallback counters section.

## Assumptions
- The documented behavior is that of the code procedures of this Plan; this edit follows them so the text matches the code.
- Overlap judgment (Plan Step 8b): no other Frozen Plan targets this file; the MQE-context and vec0 Plans edited other sections of the neighboring RAG documents.

## Design decisions
- State intent and boundaries (per-request result, snapshot semantics, stateless refiner), not code listings (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Alternatives considered
N/A: a single-section documentation edit.

## Implementation
### Target file
`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`

### Procedure
1. In the `run_refiner(reranked, query)` section, replace the side-effect sentence (appends a `StageResult` to the refiner) with: it returns the `RefineResult` together with the stage record under the `refiner` stage name, `success` when it produced text and `degraded` when it handed over to raw chunks.
2. In `Integration with RagPipeline`, replace the statement that the class maintains its own `StageResult` tracking with: the class holds no per-request state; `RagPipeline` merges the returned record with the run's stage results.

### Method
Keep the existing note that the failure reason is recorded in the stage result and in `get_diagnostics()["fallback_reasons"]`.

### Details
Do not name `reset_request_state` or `last_stage_results` as existing members.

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
- Any other statement of `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`.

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
- **Related target files**: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`
