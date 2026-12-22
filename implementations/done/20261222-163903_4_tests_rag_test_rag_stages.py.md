## Goal
Pin at stage level that `RerankStage` reports the applied threshold only when the filter ran (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: new tests in `TestRerankStage`. Not in scope: existing tests, other classes.

## Assumptions
- Verified in Plan Step 2: `TwoStageFetchResult.min_score_applied` was set from the configuration unconditionally, so it reported a threshold on the disabled-rerank, exception-fallback, and skipped-after-upstream-failure paths, where no filter ran. The sentinel `0.0` means no score filter ran (the type is `float`; an explicit boolean is a separate issue, Plan UNK-01).
- Overlap judgment (Plan Step 8b): `scripts/rag/stage.py` is also edited by the dead-exports Plan (it removes two `__all__` entries, already landed) and the per-request-result Plan (adds result types, later); `tests/rag/test_rag_stages.py` is also edited by the MQE-context Plan (a different test class). All compatible; re-read the file before editing.
- The shared `mock_context` fixture is a `MagicMock(spec=PipelineContext)`, which cannot hold the real default; the new tests use a real `PipelineContext`.

## Design decisions
- Three tests, one per path, each with `rag_min_score=2.0` so a leaked configuration value cannot pass for the default.

## Alternatives considered
N/A: the design (a `PipelineContext` field written by the stage that ran the filter) was chosen in the Plan; reading a stage instance attribute from the lifecycle would couple the lifecycle to a stage.

## Implementation
### Target file
`tests/rag/test_rag_stages.py`

### Procedure
1. In `TestRerankStage` add `test_min_score_applied_set_after_successful_rerank` (new): real `PipelineContext`, `use_rerank=True`, the LLM mock returns hits; after `run`, `ctx.min_score_applied == 2.0`.
2. Add `test_min_score_applied_default_when_rerank_disabled` (new): `use_rerank=False`; after `run`, it is `0.0` and `cross_encoder_rerank` was not called.
3. Add `test_min_score_applied_default_on_rerank_error_fallback` (new): the LLM mock raises `RagRerankError`; after `run`, it is `0.0` and the fallback hits are in `ctx.reranked`.

### Method
Use `SimpleNamespace` configurations like the neighboring tests; the disabled-path configuration omits `rag_min_score` on purpose.

### Details
Build the context as `PipelineContext(query="q", merged=[...])` and reuse `mock_llm`.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: diagnostics value only; no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the three production files form one release unit and are reverted together).

## Validation plan
- `uv run pytest tests/rag/test_rag_stages.py -v` passes.
- Verify once that the first test fails without the production change in `scripts/rag/stages/rerank.py` (temporarily revert, run, restore).
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` passes.
- `uv run ruff format --check` and `uv run ruff check` on the changed file; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The three tests exist and pass; the success-path test fails without the production change (verified once).
- Lint, types, and gates pass.

## Out of Scope
- Production files and the lifecycle tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three `RerankStage` tests | Completed | 20261222-164915 | 20261222-164915 | Files: tests_rag_test_rag_stages.py.md |
| 2 | Run the targeted tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261222-164915 | 20261222-164915 | Targeted tests 129 passed; new tests fail on the old code (5 of 6); rag suites 1503 passed; full suite passed |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (stage-level tests)
- **Source issue**: `issues/20261221-041237_ragrev003_min-score-applied-misreport.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153002_ragrev003_min-score-applied-misreport.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-163903
- **Related target files**: `tests/rag/test_rag_stages.py`
