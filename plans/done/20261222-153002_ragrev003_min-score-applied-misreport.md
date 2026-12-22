## Goal
- Make `TwoStageFetchResult.min_score_applied` report the score threshold only when the rerank score filter actually ran, and `0.0` (the documented "no score filter" sentinel) on every other path, so diagnostics stop claiming a filter that did not execute.

## Priority
Medium

## Scope
- **In-Scope**: a stage-to-lifecycle channel for the applied threshold (one `PipelineContext` field set by `RerankStage`), the lifecycle's construction of `TwoStageFetchResult` from it, and tests that pin every path with a non-zero threshold.
- **Out-of-Scope**: the filter itself and the content of rerank and fallback results; threshold tuning; rerank scoring semantics; the `PipelineDiagnostics.to_dict` key shape; an explicit boolean replacing the sentinel (a possible later issue); any diagnostics key other than `min_score_applied`.
- **Dependencies**: the pipeline-state plan (per-request result object) changes the same fetch-result construction in `scripts/rag/stage_lifecycle.py` and must come after this Plan; the dead-exports plan edits `scripts/rag/stage.py` `__all__` only. Both are named by title (see Assumptions for the overlap judgment).

## Background
Verified at current source (Step 2, 2026-12-22):
- `Explicit in code`: `RagPipelineStageLifecycle.run` (`scripts/rag/stage_lifecycle.py` `:138-142`) builds `TwoStageFetchResult(hits=ctx.reranked, min_score_applied=self._cfg.rag_min_score, ...)` unconditionally (checked in Step 2).
- `Explicit in code`: the only score filter is the `if rag_min_score > 0.0:` branch of `RagLLM.cross_encoder_rerank` (`scripts/rag/llm_client.py` `:206`); `_rerank_fallback` (`scripts/rag/stages/rerank.py` `:38-42`) slices and deduplicates with no filter and runs when `use_rerank=False` and on `RagRerankError` (`:62-67`) (checked in Step 2).
- `Explicit in code` (not in the Issue): when an upstream stage fails the lifecycle records `RerankStage` as SKIPPED (`dependency_failed:<stage>`, `scripts/rag/stage_lifecycle.py` `:121-134`), `ctx.reranked` stays empty, and the configured threshold is still reported (checked in Step 2).
- `Explicit in code` (edge): `cross_encoder_rerank` returns `[]` before any LLM call when `candidates` is empty (`scripts/rag/llm_client.py` `:190-191`); a rerank call that returned counts as "filter applied", so this empty case reports the configured value (checked in Step 2).
- `Explicit in code`: `PipelineDiagnostics.to_dict` exports `fetch.min_score_applied` (`scripts/rag/diagnostics.py` `:62`); the field comment in `scripts/rag/models_data.py` `:88` already defines `0.0` as "no score filter"; production `config/rag_pipeline_mcp_server.toml` sets `rag_min_score = 2.0` with `use_rerank = true`; no document under `docs/` mentions the field (checked in Step 2).
- `Verified by test` (correction): `tests/rag/test_stage_lifecycle.py::test_min_score_applied_in_fetch_result` (`:215-222`) patches `_run_stage` and uses `rag_min_score=0.0`, so it passes for the old and any new implementation; it pins nothing (checked in Step 2).
- Coverage baseline at HEAD (targeted run, Step 5): `scripts/rag/stage.py` 100%, `scripts/rag/stages/rerank.py` 100%, `scripts/rag/stage_lifecycle.py` 100%; 1493 tests of `tests/rag` and `tests/mcp_servers/rag_pipeline` passed before any change.
- Path B: 5 target rows (more than 3 files).

## Problem
The diagnostics field misstates the filter exactly in the degraded paths operators investigate, and consumers cannot tell score-filtered hits from unfiltered fallback hits.

## Reason for Change
Diagnostics must report what the executed path did; the field already defines the `0.0` sentinel for "no filter" and the lifecycle never writes it. Not time-sensitive; the cost of waiting is misleading diagnostics during rerank incidents.

## Implementation Intent
- Add one field to `PipelineContext`, `min_score_applied`, defaulting to `0.0` (no filter ran). `PipelineContext` is already the channel from stages to the lifecycle (`reranked`, `augment_result`, `search_diagnostics`).
- `RerankStage.run` sets it to `cfg.rag_min_score` only after `cross_encoder_rerank` returned, i.e. on the path that executes the filter. The `use_rerank=False` path, the `RagRerankError` fallback, and a stage skipped after an upstream failure never set it, so the default is correct by construction.
- The lifecycle builds `TwoStageFetchResult` from `ctx.min_score_applied` instead of the configuration.
- Keep the `0.0` sentinel (no boolean), no key change in `to_dict`, and no change to which hits are returned.

## Requirements
- `REQ-001`: `min_score_applied` equals `cfg.rag_min_score` when the rerank stage ran `cross_encoder_rerank` to completion, and `0.0` when rerank is disabled, when it fell back after `RagRerankError`, and when the rerank stage was skipped after an upstream failure.
- `REQ-002`: rerank and fallback result content and the `PipelineDiagnostics.to_dict` key shape are unchanged.
- `REQ-003`: tests pin each path with a non-zero `rag_min_score` (rerank active, `use_rerank=False`, rerank-failure fallback, skipped after an upstream failure), and the weak lifecycle test is replaced by one that fails on the old behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/stage.py` | Modify: add `min_score_applied: float = 0.0` to `PipelineContext` with a one-line comment that `0.0` means no score filter ran | the stage needs a channel to report the applied value to the lifecycle | REQ-001; AC-1; AC-2 | `scripts/rag/stage.py` `PipelineContext` `:45-59` carries `reranked`, `augment_result`, `search_diagnostics` as stage outputs (checked in Step 3) | `tests/rag/test_rag_stages.py`; `tests/rag/test_stage_lifecycle.py` | Verified |
| `scripts/rag/stages/rerank.py` | Modify: set `ctx.min_score_applied = self._cfg.rag_min_score` in `RerankStage.run` only after the `_rerank` call returned with `use_rerank` true, leaving the default on the disabled and fallback paths | only the executed filter path may report the threshold | REQ-001; REQ-002; AC-1; AC-2 | `scripts/rag/stages/rerank.py` `_rerank` `:18-35`, `_rerank_fallback` `:38-42`, `RerankStage.run` `:62-67`; filter at `scripts/rag/llm_client.py` `:206` (checked in Step 2) | `tests/rag/test_rag_stages.py` | Verified |
| `scripts/rag/stage_lifecycle.py` | Modify: build `TwoStageFetchResult.min_score_applied` from `ctx.min_score_applied` | the lifecycle reported the configuration regardless of the executed path | REQ-001; AC-1; AC-3 | `scripts/rag/stage_lifecycle.py` `:138-142` and the SKIPPED recording `:121-134` (checked in Step 2) | `tests/rag/test_stage_lifecycle.py` | Verified |
| `tests/rag/test_rag_stages.py` | Modify: in `TestRerankStage`, add tests with a real `PipelineContext` and `rag_min_score=2.0` for rerank success (reports 2.0), `use_rerank=False` (0.0), and `RagRerankError` fallback (0.0) | stage-level pin of REQ-001 | REQ-001; REQ-003; AC-1 | `tests/rag/test_rag_stages.py` `TestRerankStage` `:1244` and the `mock_context` fixture `:26-36` (a `MagicMock(spec=PipelineContext)`) (checked in Step 2) | itself | Verified |
| `tests/rag/test_stage_lifecycle.py` | Modify: replace `test_min_score_applied_in_fetch_result` with tests that use `rag_min_score=2.0`: the value follows the context, defaults to 0.0 when no stage sets it, and is 0.0 when rerank was skipped after an upstream failure | the existing test cannot tell the paths apart | REQ-003; AC-3; AC-4 | `tests/rag/test_stage_lifecycle.py` `test_min_score_applied_in_fetch_result` `:215-222` and `test_failed_stage_skips_remaining_stages` `:254-278` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/llm_client.py` | The only score filter (`:206`) and the empty-candidates early return (`:190`) | `scripts/rag/stages/rerank.py`; REQ-001 |
| `scripts/rag/models_data.py` | `TwoStageFetchResult` field comment defining the `0.0` sentinel (`:88`) | `scripts/rag/stage_lifecycle.py`; REQ-001 |
| `scripts/rag/diagnostics.py` | `to_dict` exports `min_score_applied` (`:62`); the key shape must not change | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): with `rag_min_score=2.0`, the rerank stage leaves `ctx.min_score_applied` at 2.0 after a successful `cross_encoder_rerank`, and at 0.0 for `use_rerank=False` and for `RagRerankError`.
- AC-2 (REQ-002): the returned hits of the rerank and fallback paths are identical to before, and `PipelineDiagnostics.to_dict` keeps its keys.
- AC-3 (REQ-001): the lifecycle's `last_fetch_result.min_score_applied` equals `ctx.min_score_applied`, and is 0.0 when `RerankStage` was skipped after an upstream failure while `rag_min_score` is 2.0.
- AC-4 (REQ-003): the replaced lifecycle test fails against the old unconditional implementation.

## Tests
- Stage tests (`tests/rag/test_rag_stages.py`, REQ-001, REQ-003): three tests on `RerankStage` as in the target row.
- Lifecycle tests (`tests/rag/test_stage_lifecycle.py`, REQ-001, REQ-003): value follows the context; default 0.0 with `rag_min_score=2.0`; skipped-after-failure reports 0.0.
- Regression: `tests/rag` and `tests/mcp_servers/rag_pipeline` stay green (1493 passed at baseline).
- diff-cover: the changed `scripts/` lines are executed by the new tests (`rules/toolchain.md` section 7).

## Documentation Impact
N/A: no document under `docs/` mentions `min_score_applied` (checked by `rg`, Step 2); the field's semantics sentence in `scripts/rag/models_data.py` already states the sentinel.

## Assumptions
- Boolean versus sentinel: the sentinel is kept (decision taken on the Issue's recommendation, Step 2); an explicit boolean stays a possible later issue.
- A rerank call that returned counts as "filter applied", including the empty-candidates case, which reports the configured value because the filter is vacuously applied.
- Overlap judgment (Step 8b): `scripts/rag/stage.py` is also a target of the dead-exports plan, which edits only `__all__` lines, and of the pipeline-state plan, which comes later; both are compatible and sequenced (the pipeline-state plan declares a `Depends on` for this Plan). `scripts/rag/stage_lifecycle.py` is also a target of the pipeline-state plan, which builds on this Plan's `ctx.min_score_applied`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any consumer distinguishes a configured `0.0` from a skipped filter and needs an explicit boolean | No consumer of `min_score_applied` outside diagnostics export was found | Revisit only if a consumer appears; file a separate issue for the boolean | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/stage.py` | Modify | Medium: `PipelineContext` is read by every stage; the added field has a default, so no constructor call changes | 4 | High (91% single author) | not applicable (rsynced) |
| `scripts/rag/stages/rerank.py` | Modify | Low: one assignment on the success path | 2 | High (96% single author) | not applicable (rsynced) |
| `scripts/rag/stage_lifecycle.py` | Modify | Low: one argument of one constructor call | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_stages.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_stage_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3): `rag.stage` is imported by every stage module and the lifecycle; the added field has a default, so no existing `PipelineContext(...)` construction changes; `lint-imports` reports 10 contracts kept at HEAD and no import is added.
- Consumer scan: `min_score_applied` readers are `scripts/rag/diagnostics.py` (export) and the tests listed; the constructor `TwoStageFetchResult(...)` has one production call site (the lifecycle). No signature changes.
- Why a context field: stages already report outputs through `PipelineContext` and the lifecycle already reads `ctx.search_diagnostics` for its result; the alternative of reading `RerankStage` state from the lifecycle would couple the lifecycle to a stage instance attribute.
- Default-by-construction: every path that never reaches the filter (disabled, exception fallback, skipped after upstream failure) leaves the default, so no per-path code is needed.
- Predictable fallout: module sizes are far below the 32768 B gate; no `tools/` change; not a generated-reference domain; no pinned count depends on `PipelineContext` fields (`rg` over `tests/`, Step 3).
- Persisted schema check: not applicable.
- Operational dependency inspection (Step 3): no process holds `/opt/llm/db/rag.sqlite`; no MCP server is listening on the development host; the change is diagnostics-only and needs the normal deploy.

## Implementation steps
1. **Phase 1: Context field and stage**
   - [ ] Add the `min_score_applied` field to `PipelineContext` (REQ-001; `scripts/rag/stage.py`).
   - [ ] Set it in `RerankStage.run` after the successful rerank call (REQ-001; REQ-002; `scripts/rag/stages/rerank.py`).
2. **Phase 2: Lifecycle**
   - [ ] Build the fetch result from `ctx.min_score_applied` (REQ-001; `scripts/rag/stage_lifecycle.py`).
3. **Phase 3: Tests**
   - [ ] Add the three `RerankStage` tests with a real context (REQ-001; REQ-003; `tests/rag/test_rag_stages.py`).
   - [ ] Replace the weak lifecycle test and add the default and skipped-path tests (REQ-003; `tests/rag/test_stage_lifecycle.py`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the fast validation gates, the diff-cover run, and confirm one fallback run exports `min_score_applied` 0.0 (REQ-001; `scripts/rag/stage_lifecycle.py`).

### Release units
**Unit**: min-score-channel | **Phases**: 1, 2 | **Reason**: Phase 1 adds the context field that Phase 2 reads, and the lifecycle test of Phase 3 needs both; reverting only Phase 1 leaves the lifecycle reading a missing attribute.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/stages/rerank.py` | Unit | `uv run pytest tests/rag/test_rag_stages.py -k "RerankStage" -v` | the three new tests pass |
| `scripts/rag/stage_lifecycle.py` | Unit | `uv run pytest tests/rag/test_stage_lifecycle.py -v` | the replaced and new tests pass; the replaced test fails on the old code (checked once locally) |
| `scripts/rag/` and the rag pipeline service | Regression | `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` | all pass (1493 at baseline) |
| all changed Python files | Lint and types | `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | no finding |
| whole diff | Gates and coverage | `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 | no Fail; `--fail-under=90` reached |

## Risks
- **Risk**: a consumer treats the reported value as the configuration and now sees `0.0` on degraded runs → **Mitigation**: that is the intended correction; the field comment already defines `0.0` as no filter, and `rg` found no consumer beyond the diagnostics export.
- **Risk**: adding a field to a widely used dataclass breaks a positional construction → **Mitigation**: the field is last and defaulted, and the existing construction sites use keywords (`PipelineContext(query=..., history_context=...)`, checked in Step 3).
- **Risk**: the pipeline-state plan edits the same lifecycle lines → **Mitigation**: that plan declares `Depends on` for this Plan, so it builds on `ctx.min_score_applied`.
- **Risk**: the new `MagicMock(spec=PipelineContext)` based tests accept any attribute and hide a missing field → **Mitigation**: the new stage tests use a real `PipelineContext`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `PipelineContext.min_score_applied` and set it in `RerankStage.run` | Completed | — | 20261222-164930 |  |
| 2 | Build the fetch result from `ctx.min_score_applied` in the lifecycle | Completed | — | 20261222-164930 |  |
| 3 | Add and replace the stage and lifecycle tests | Completed | — | 20261222-164930 |  |
| 4 | Deploy hand-off and verification gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-163903_1_scripts_rag_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-163903_2_scripts_rag_stages_rerank.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-163903_3_scripts_rag_stage_lifecycle.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261222-163903_4_tests_rag_test_rag_stages.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-163903_5_tests_rag_test_stage_lifecycle.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-041237_ragrev003_min-score-applied-misreport.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-153002
- **Evidence revision**: 1ce800106462dce4c7f1c05ee11d385612f37f9d
- **Related target files**: `scripts/rag/stage.py`, `scripts/rag/stages/rerank.py`, `scripts/rag/stage_lifecycle.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_lifecycle.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; unconditional construction and the SKIPPED path verified in `scripts/rag/stage_lifecycle.py` (Step 2) | `scripts/rag/stage.py` | 1 | AC-1, AC-2 | `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; unconditional construction and the SKIPPED path verified in `scripts/rag/stage_lifecycle.py` (Step 2) | `scripts/rag/stages/rerank.py` | 1 | AC-1, AC-2 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (content and key shape unchanged); `scripts/rag/diagnostics.py` export (Step 2) | `scripts/rag/stages/rerank.py` | 1 | AC-1, AC-2 | `tests/rag/test_rag_stages.py` | Explicit in issue |
| REQ-001 | Required Changes; unconditional construction and the SKIPPED path verified in `scripts/rag/stage_lifecycle.py` (Step 2) | `scripts/rag/stage_lifecycle.py` | 2, 4 | AC-1, AC-3 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; unconditional construction and the SKIPPED path verified in `scripts/rag/stage_lifecycle.py` (Step 2) | `tests/rag/test_rag_stages.py` | 3 | AC-1 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes and Acceptance Criteria; existing test cannot distinguish paths (Step 2) | `tests/rag/test_rag_stages.py` | 3 | AC-1 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes and Acceptance Criteria; existing test cannot distinguish paths (Step 2) | `tests/rag/test_stage_lifecycle.py` | 3 | AC-3, AC-4 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-163903 -->
