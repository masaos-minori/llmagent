## Goal
Replace the lifecycle test that cannot tell the paths apart and pin the default and skipped paths (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `test_min_score_applied_in_fetch_result` and new tests next to it in `tests/rag/test_stage_lifecycle.py`. Not in scope: other tests.

## Assumptions
- Verified in Plan Step 2: `TwoStageFetchResult.min_score_applied` was set from the configuration unconditionally, so it reported a threshold on the disabled-rerank, exception-fallback, and skipped-after-upstream-failure paths, where no filter ran. The sentinel `0.0` means no score filter ran (the type is `float`; an explicit boolean is a separate issue, Plan UNK-01).
- Overlap judgment (Plan Step 8b): `scripts/rag/stage.py` is also edited by the dead-exports Plan (it removes two `__all__` entries, already landed) and the per-request-result Plan (adds result types, later); `tests/rag/test_rag_stages.py` is also edited by the MQE-context Plan (a different test class). All compatible; re-read the file before editing.
- The old test compared with `mock_cfg.rag_min_score`, which is `0.0` there, so it pinned nothing and would also have passed on the old behavior.

## Design decisions
- Use `rag_min_score=2.0` in the fixture configuration of the new tests so the configured threshold differs from the default.
- The `follows the context` test patches `_run_stage` with a side effect that sets `ctx.min_score_applied`.

## Alternatives considered
N/A: the design (a `PipelineContext` field written by the stage that ran the filter) was chosen in the Plan; reading a stage instance attribute from the lifecycle would couple the lifecycle to a stage.

## Implementation
### Target file
`tests/rag/test_stage_lifecycle.py`

### Procedure
1. Replace `test_min_score_applied_in_fetch_result` with `test_min_score_applied_follows_the_context` (new): configuration `rag_min_score=2.0`, a patched `_run_stage` that sets `ctx.min_score_applied = 2.0` for the rerank stage; assert `last_fetch_result.min_score_applied == 2.0`.
2. Add `test_min_score_applied_defaults_to_zero_when_no_stage_sets_it` (new): same configuration, `_run_stage` patched to a no-op; assert `0.0`.
3. Add `test_min_score_applied_zero_when_rerank_skipped_after_upstream_failure` (new): reuse the `fail_first_stage` pattern of `test_failed_stage_skips_remaining_stages` so the rerank stage is recorded SKIPPED; assert `0.0` with `rag_min_score=2.0`.

### Method
The fixtures `lifecycle` and `mock_cfg` exist; build the `rag_min_score=2.0` configuration by overriding the attribute on `mock_cfg` or a copy.

### Details
Keep the other fetch-result tests unchanged.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: diagnostics value only; no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit (the three production files form one release unit and are reverted together).

## Validation plan
- `uv run pytest tests/rag/test_stage_lifecycle.py -v` passes.
- Verify once that the first and third tests fail on the old lifecycle line (temporarily revert, run, restore).
- `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` passes.
- `uv run ruff format --check` and `uv run ruff check` on the changed file; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The old weak test is gone and the three new tests pass; at least the skipped-path test fails on the old behavior (verified once).
- Lint, types, and gates pass.

## Out of Scope
- Production files and the stage-level tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the weak test and add the default and skipped-path tests | Completed | 20261222-164915 | 20261222-164915 | Files: tests_rag_test_stage_lifecycle.py.md |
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
- **Requirement ID**: `REQ-003` (lifecycle-level tests)
- **Source issue**: `issues/20261221-041237_ragrev003_min-score-applied-misreport.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-153002_ragrev003_min-score-applied-misreport.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-163903
- **Related target files**: `tests/rag/test_stage_lifecycle.py`
