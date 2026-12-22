## Goal
Set `ctx.min_score_applied` in `RerankStage.run` only on the path where the cross-encoder filter executed (REQ-001, REQ-002).

## Scope
**Release unit**: min-score-channel

In scope: `RerankStage.run`. Not in scope: `_rerank`, `_rerank_fallback`, `get_status`.

## Assumptions
- Verified in Plan Step 2: `TwoStageFetchResult.min_score_applied` was set from the configuration unconditionally, so it reported a threshold on the disabled-rerank, exception-fallback, and skipped-after-upstream-failure paths, where no filter ran. The sentinel `0.0` means no score filter ran (the type is `float`; an explicit boolean is a separate issue, Plan UNK-01).
- Overlap judgment (Plan Step 8b): `scripts/rag/stage.py` is also edited by the dead-exports Plan (it removes two `__all__` entries, already landed) and the per-request-result Plan (adds result types, later); `tests/rag/test_rag_stages.py` is also edited by the MQE-context Plan (a different test class). All compatible; re-read the file before editing.
- This procedure uses the field added by the previous procedure of this Plan (the same release unit).

## Design decisions
- Set the value after the `_rerank` call returned and only when `self._cfg.use_rerank` is true: the disabled path (`use_rerank=False`) and the `RagRerankError` fallback leave the default.
- Read `rag_min_score` only inside the `use_rerank` branch, because test configurations for the disabled path do not define it.

## Alternatives considered
N/A: the design (a `PipelineContext` field written by the stage that ran the filter) was chosen in the Plan; reading a stage instance attribute from the lifecycle would couple the lifecycle to a stage.

## Implementation
### Target file
`scripts/rag/stages/rerank.py`

### Procedure
1. In `RerankStage.run`, inside the `try` block, after `ctx.reranked = await _rerank(...)` returns, add `if self._cfg.use_rerank: ctx.min_score_applied = self._cfg.rag_min_score`.
2. Leave the `except RagRerankError` branch unchanged, so the fallback keeps the default.

### Method
An exception raised by `_rerank` skips the assignment because the statement follows the call.

### Details
Do not move the assignment before the call: a failed rerank must not report a threshold.

## Compatibility considerations
N/A: internal stage behavior; the only observable change is the diagnostics value.

## Security considerations
N/A: diagnostics value only; no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the three production files form one release unit and are reverted together).

## Validation plan
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` passes.
- `uv run ruff format --check` and `uv run ruff check` on the changed file; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `min_score_applied` is set after a successful rerank with `use_rerank` true and left at `0.0` on the disabled and fallback paths.
- Lint, types, tests, and gates pass.

## Out of Scope
- Changing `_rerank`, the fallback, or the status logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-164012 | 20261222-164915 | Files: scripts/rag/stages/rerank.py |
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
- **Requirement ID**: `REQ-001` (report the applied value), `REQ-002` (only when the filter ran)
- **Source issue**: `issues/20261221-041237_ragrev003_min-score-applied-misreport.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153002_ragrev003_min-score-applied-misreport.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-163903
- **Related target files**: `scripts/rag/stages/rerank.py`
