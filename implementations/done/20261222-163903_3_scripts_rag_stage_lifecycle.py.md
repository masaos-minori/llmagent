## Goal
Build `TwoStageFetchResult.min_score_applied` from `ctx.min_score_applied` instead of the configured threshold (REQ-001).

## Scope
**Release unit**: min-score-channel

In scope: the `TwoStageFetchResult(...)` construction in `RagPipelineStageLifecycle.run`. Not in scope: the stage loop, the SKIPPED recording, other fields.

## Assumptions
- Verified in Plan Step 2: `TwoStageFetchResult.min_score_applied` was set from the configuration unconditionally, so it reported a threshold on the disabled-rerank, exception-fallback, and skipped-after-upstream-failure paths, where no filter ran. The sentinel `0.0` means no score filter ran (the type is `float`; an explicit boolean is a separate issue, Plan UNK-01).
- Overlap judgment (Plan Step 8b): `scripts/rag/stage.py` is also edited by the dead-exports Plan (it removes two `__all__` entries, already landed) and the per-request-result Plan (adds result types, later); `tests/rag/test_rag_stages.py` is also edited by the MQE-context Plan (a different test class). All compatible; re-read the file before editing.
- The per-request-result Plan changes the same construction later and depends on this Plan.

## Design decisions
- One-token change: `min_score_applied=ctx.min_score_applied`; the `0.0` default covers every path where no filter ran, including a rerank stage skipped after an upstream failure.

## Alternatives considered
N/A: the design (a `PipelineContext` field written by the stage that ran the filter) was chosen in the Plan; reading a stage instance attribute from the lifecycle would couple the lifecycle to a stage.

## Implementation
### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure
1. In `scripts/rag/stage_lifecycle.py`, in the `TwoStageFetchResult(...)` construction after the stage loop, replace `min_score_applied=self._cfg.rag_min_score` with `min_score_applied=ctx.min_score_applied`.

### Method
No other line changes; `max_chunks_per_doc` keeps reading the configuration.

### Details
The nearby comment about the two-stage fetch result stays accurate.

## Compatibility considerations
N/A: `TwoStageFetchResult` keeps its type and field names; only the value changes on the paths where no filter ran.

## Security considerations
N/A: diagnostics value only; no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the three production files form one release unit and are reverted together).

## Validation plan
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` passes.
- `uv run ruff format --check` and `uv run ruff check` on the changed file; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The lifecycle no longer reads `rag_min_score` for the fetch result.
- Lint, types, tests, and gates pass.

## Out of Scope
- The documented `get_diagnostics` export and the per-request result type.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-164012 | 20261222-164915 | Files: scripts/rag/stage_lifecycle.py |
| 2 | Run the validation sequence (`rules/toolchain.md`); tests are in the test procedures of this Plan | Completed | 20261222-164915 | 20261222-164915 | Targeted tests 129 passed; rag suites 1503 passed; full suite passed; diff-cover: rag files 100%; the overall diff-cover Fail comes from another session's uncommitted scripts/agent edits, not from this change; no docs/00_index.md row matched, Steps 5-6 N/A |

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
- **Requirement ID**: `REQ-001` (build the fetch result from the context)
- **Source issue**: `issues/20261221-041237_ragrev003_min-score-applied-misreport.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153002_ragrev003_min-score-applied-misreport.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-163903
- **Related target files**: `scripts/rag/stage_lifecycle.py`
