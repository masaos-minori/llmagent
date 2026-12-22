## Goal
- Make the `history_context` argument of `rag_run_pipeline` and `rag_debug_pipeline` reach the MQE prompt, so the schema text "Recent user utterances used only for MQE" is true, and pin the behavior with a test at the stage boundary.

## Priority
Medium

## Scope
- **In-Scope**: threading `ctx.history_context` from `MqeStage.run` through `_run_mqe` into `RagLLM.expand_queries`; the tests that pin the old single-argument call and the new behavior; the documentation sentence that says the context is not a direct parameter.
- **Out-of-Scope**: MQE prompt wording and quality; refiner use of history (none today); the tool schemas, `RagRunRequest`, and the service join (unchanged: the wiring route keeps them); the bounded-retention limits of the field; truncating the context (only if UNK-01 shows a need).
- **Dependencies**: N/A: none. The vec0 plan edits the KNN bullet of the same document, a different section; named by title only.

## Background
Verified at current source (Step 2, 2026-12-22):
- `Explicit in code`: `MqeStage.run` calls `_run_mqe(ctx.query, self._cfg, self._llm)` (`scripts/rag/stages/mqe.py` `:49`), and `_run_mqe` calls `llm.expand_queries(query)` (`:25`). The only `expand_queries(` call site in `scripts/` is that line (checked in Step 2).
- `Explicit in code`: `RagLLM.expand_queries(query, context="")` (`scripts/rag/llm_client.py` `:139`) passes `context` to `_mqe_prompt` (`:151`), whose `if context:` branch (`scripts/rag/llm_prompts.py` `:132-133`) prepends `Context: ...`. That line is uncovered at the coverage baseline, confirming nothing reaches it (checked in Step 2).
- `Explicit in code`: `history_context` is threaded from the tool argument through `RagRunRequest` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` `:231`), the service join (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` `:175`, `:208`), `RagPipeline.augment` and `run` (`scripts/rag/pipeline.py` `:146`, `:175`), and `RagPipelineStageLifecycle.run` (`scripts/rag/stage_lifecycle.py` `:109-112`) into `PipelineContext.history_context` (`scripts/rag/stage.py` `:48`), and then dropped (checked in Step 2).
- `Explicit in code`: no code under `scripts/agent` or `scripts/shared` sets `history_context`; only the calling LLM fills it (checked in Step 2).
- `Explicit in code`: `_mqe_prompt` appends the context with an f-string after `template.format(...)`, so braces in an utterance cannot break the template; the schema allows 10 entries of 1000 characters, so up to about 10,000 characters can reach the prompt, while `_MQE_MAX_TOKENS` bounds the output only (checked in Step 2).
- `Verified by test` (existing pins that change): `tests/rag/test_rag_pipeline_stage.py::TestMqeStage::test_mqe_enabled_calls_llm_expand` asserts `llm.expand_queries.assert_called_once_with("hello")` (`:121`); the `_run_mqe` tests in `tests/rag/test_rag_stages.py` (`TestRunMqe`, `:1075`) call `_run_mqe(query, cfg, llm)` positionally and keep working if the new parameter has a default (checked in Step 2).
- `Documentation only` (contradiction): `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` `:33` says the stage "calls `RagLLM.expand_queries(query)` ... (context is applied via prompt templates in `cfg`, not as a direct parameter)". `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` `:34` states only the bounds and stays valid (checked in Step 2).
- Correction to the Issue: the "bounded retention" decision cited from the ragrem001 plan is the schema bound (REQ-005 there), not a wire-versus-retract decision; the wiring choice here rests on its smaller change and on avoiding a tool-contract change.
- Coverage baseline at HEAD (targeted run, Step 5): `scripts/rag/stages/mqe.py` 100%, `scripts/rag/llm_prompts.py` 92% (the `Context:` line `:133` uncovered); 1493 tests passed before any change.
- Path B: 4 target rows (more than 3 files).

## Problem
A tool parameter advertised to LLM callers is a no-op: paraphrase quality is silently below the documented contract, and callers spend schema budget on an unused field.

## Reason for Change
A shipped tool schema must describe what the pipeline does. The plumbing and the `Context:` branch of the prompt already exist, so wiring is the smaller change; retraction would alter two tool schemas, the request model, the service join, a consistency test, and the contract LLM callers rely on.

## Implementation Intent
- Wiring route (decision taken on the Issue's recommendation after verification, Step 2; the owner may reverse it before implementation): `_run_mqe` gains a `context` parameter with an empty default, `MqeStage.run` passes `ctx.history_context`, and `_run_mqe` forwards it as the `context` keyword of `expand_queries`.
- Failure semantics stay as they are: `RagExpansionError` still falls back to `[query]` with the reason `mqe_exception`, and a configuration defect in the prompt template still raises unconverted.
- Pin the behavior where the issue asks, at the stage boundary: with a history, the prompt sent to the LLM carries the `Context:` prefix; without it, the prompt is unchanged.
- Update the one existing assertion that pinned the single-argument call, and rewrite the documentation sentence that contradicts the wiring.

## Requirements
- `REQ-001`: `MqeStage.run` forwards `ctx.history_context` to `RagLLM.expand_queries`, so the `Context:` prompt branch fires in production when a history is present, and the prompt is unchanged when it is empty.
- `REQ-002`: MQE degradation (`RagExpansionError` falls back to the original query) and prompt-template defect behavior are unchanged.
- `REQ-003`: tests pin the forwarding at the `MqeStage` boundary and update the existing single-argument assertion.
- `REQ-004`: the MQE stage description in the documentation states that the history context is passed to the expansion and no longer says it is not a direct parameter.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/stages/mqe.py` | Modify: add an empty-default `context` parameter to `_run_mqe`, forward it as the `context` keyword of `expand_queries`, and pass `ctx.history_context` from `MqeStage.run` | the context is dropped between `PipelineContext` and `expand_queries` | REQ-001; REQ-002; AC-1; AC-2 | `scripts/rag/stages/mqe.py` `_run_mqe` `:17-25` and `MqeStage.run` `:46-49`; `scripts/rag/llm_client.py` `expand_queries` `:139`, `:151` (checked in Step 2) | `tests/rag/test_rag_stages.py`; `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `tests/rag/test_rag_stages.py` | Modify: add tests that `MqeStage.run` with a history context sends a prompt starting with `Context:` (real `RagLLM` with a patched `_call_llm`), that an empty history leaves the prompt unchanged, and that `_run_mqe` forwards the context keyword | pins REQ-001 and the unchanged failure path at the stage boundary | REQ-001; REQ-002; REQ-003; AC-1; AC-2; AC-3 | `tests/rag/test_rag_stages.py` `TestMqeStage` `:981`, `TestRunMqe` `:1075`, and the real-client pattern at `:1005-1022` (checked in Step 2) | itself | Verified |
| `tests/rag/test_rag_pipeline_stage.py` | Modify: change the pinned call to `assert_called_once_with("hello", context="")` and add a variant with a non-empty history context | the old assertion pins the single-argument call that this Plan removes | REQ-003; AC-3 | `tests/rag/test_rag_pipeline_stage.py` `test_mqe_enabled_calls_llm_expand` `:115-121` (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify: rewrite the `use_mqe=True` bullet of `### 5.1 MqeStage` to say the history context is passed to the expansion | the sentence says the context is not a direct parameter | REQ-004; AC-4 | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` `:33` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/llm_client.py` | `expand_queries(query, context="")` already accepts the context and keeps the failure conversion | `scripts/rag/stages/mqe.py`; REQ-001; REQ-002 |
| `scripts/rag/llm_prompts.py` | `_mqe_prompt` builds the `Context:` prefix after `format`, so utterances cannot break the template | REQ-001 |
| `scripts/rag/stage.py` | `PipelineContext.history_context` carries the value | REQ-001 |
| `tests/rag/test_stage_lifecycle.py` | `test_history_context_propagated` pins propagation to the context only and stays valid | REQ-003 |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | States the bounds of `history_context`; stays valid | REQ-004 (not changed) |

## Acceptance Criteria
- AC-1 (REQ-001): `MqeStage.run` with `ctx.history_context="previous turn"` makes the prompt sent to the LLM start with `Context: previous turn`.
- AC-2 (REQ-001, REQ-002): with an empty history the prompt equals the previous one, and a `RagExpansionError` still yields `[ctx.query]` with the reason `mqe_exception`.
- AC-3 (REQ-003): the updated and added tests pass, and the stage-boundary test fails against the old `_run_mqe` (checked once locally).
- AC-4 (REQ-004): the documentation no longer contains the sentence that the context is not a direct parameter and states the pass-through.

## Tests
- Stage-boundary tests (`tests/rag/test_rag_stages.py`, REQ-001 to REQ-003): history present and absent, plus `_run_mqe` keyword forwarding.
- Updated and added pipeline-stage tests (`tests/rag/test_rag_pipeline_stage.py`, REQ-003).
- Regression: `tests/rag` and `tests/mcp_servers/rag_pipeline` stay green (1493 passed at baseline).
- diff-cover: the changed `scripts/` lines are executed by the new tests (`rules/toolchain.md` section 7).

## Documentation Impact
Yes (REQ-004): the MQE stage description in `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` must state that the history context is passed to the expansion; the target document comes from the RAG pipeline row of `docs/00_index.md`. The tool schema text is unchanged and now true.

## Assumptions
- Wiring is selected over retraction (Step 2; reasons in Reason for Change). If the owner reverses this before implementation, this Plan is withdrawn and a retraction Plan is written; no part of it is shared.
- The `expand_queries` keyword name `context` is stable (`rg` finds the only definition and no other caller, Step 2).
- Overlap judgment (Step 8b): `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` is also a target of the vec0 plan, which edits the SearchStage KNN bullet; this Plan edits the MqeStage bullet, so they are compatible. `tests/rag/test_rag_stages.py` is also a target of the min-score plan, which edits `TestRerankStage`; this Plan edits `TestMqeStage` and `TestRunMqe`, so they are compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the configured MQE LLM context window holds a 10,000-character context | The production LLM context size was not checked on this host (no connectivity to the LLM) | During implementation read the MQE LLM settings in `config/rag_pipeline_mcp_server.toml`; truncate in a follow-up only if the window is smaller | False |
| UNK-02 | Whether the calling LLM actually sends `history_context` in practice | No call logs reviewed | Read `/opt/llm/logs` tool-call records after deploy; informational only | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/stages/mqe.py` | Modify | Low: one stage, one caller, defaulted parameter | 1 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_stages.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline_stage.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3): `rag.stages.mqe` imports `rag.llm_client` and `rag.stage`; the change adds no import; `lint-imports` reports 10 contracts kept at HEAD.
- Consumer scan: `_run_mqe` is called by `MqeStage.run` and the `TestRunMqe` tests only; `expand_queries` has one production caller; the new parameter has a default, so no other caller changes.
- Keyword forwarding: passing `context=` by keyword keeps the call self-describing and lets the existing positional-argument tests of `_run_mqe` stay valid.
- Behavior change: only MQE prompts of runs that carry a history change; every other run sends the same prompt as before.
- Predictable fallout: module sizes are far below the 32768 B gate; no `tools/` change; not a generated-reference domain; no pinned count depends on these signatures.
- Persisted schema check: not applicable.
- Operational dependency inspection (Step 3): no process holds `/opt/llm/db/rag.sqlite`; no MCP server listens on the development host; the production effect appears only after the normal deploy.

## Implementation steps
1. **Phase 1: Forward the context**
   - [ ] Add the `context` parameter to `_run_mqe`, forward it as a keyword, and pass `ctx.history_context` from `MqeStage.run` (REQ-001; REQ-002; `scripts/rag/stages/mqe.py`).
2. **Phase 2: Tests**
   - [ ] Add the stage-boundary tests (history present, absent, keyword forwarding) (REQ-001; REQ-002; REQ-003; `tests/rag/test_rag_stages.py`).
   - [ ] Update the pinned `expand_queries` call and add the history variant (REQ-003; `tests/rag/test_rag_pipeline_stage.py`).
3. **Phase 3: Documentation**
   - [ ] Rewrite the MQE stage bullet (REQ-004; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the fast validation gates, the diff-cover run, and the docs consistency check (REQ-001; `scripts/rag/stages/mqe.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/stages/mqe.py` | Unit | `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py -v` | updated and new tests pass; the stage-boundary test fails on the old `_run_mqe` (checked once locally) |
| `scripts/rag/` and the rag pipeline service | Regression | `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` | all pass (1493 at baseline) |
| all changed Python files | Lint and types | `uv run ruff format --check` and `uv run ruff check` on the changed files; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | no finding |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Docs consistency | `uv run python tools/check_docs_consistency.py --domain rag` | exit 0 |
| whole diff | Gates and coverage | `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 | no Fail; `--fail-under=90` reached |

## Risks
- **Risk**: a 10,000-character context enlarges the MQE prompt beyond the LLM window and the MQE call fails → **Mitigation**: failure already degrades to the original query (`RagExpansionError` fallback, REQ-002); UNK-01 checks the window and a follow-up truncates only if needed.
- **Risk**: an untrusted utterance steers the MQE paraphrases (prompt injection) → **Mitigation**: the context only influences search queries, never the final answer prompt (stated in the `_mqe_prompt` docstring), and `_parse_mqe_response` caps and deduplicates the output.
- **Risk**: the wired field changes retrieval results for callers that already send a history → **Mitigation**: this is the documented contract; the change is limited to MQE queries of runs that carry a history.
- **Risk**: the owner prefers retraction → **Mitigation**: recorded in Assumptions; the Plan is withdrawn before implementation, which costs no code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Forward `ctx.history_context` through `_run_mqe` into `expand_queries` | Completed | — | 20261222-170837 |  |
| 2 | Add the stage-boundary tests and update the pinned call | Completed | — | 20261222-170837 |  |
| 3 | Rewrite the MQE stage documentation sentence | Completed | — | 20261222-170837 |  |
| 4 | Deploy hand-off and verification gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-165445_1_scripts_rag_stages_mqe.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-165445_4_docs_21_rag_rag_03_04_query_pipeline-search-stages.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-041235_ragrev001_mqe-history-context-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-153143
- **Evidence revision**: 1ce800106462dce4c7f1c05ee11d385612f37f9d
- **Related target files**: `scripts/rag/stages/mqe.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py`, `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; the only `expand_queries(` call drops the context (Step 2) | `scripts/rag/stages/mqe.py` | 1, 4 | AC-1, AC-2 | `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (degradation semantics unchanged) (Step 2) | `scripts/rag/stages/mqe.py` | 1, 4 | AC-1, AC-2 | `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-001 | Required Changes; the only `expand_queries(` call drops the context (Step 2) | `tests/rag/test_rag_stages.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (degradation semantics unchanged) (Step 2) | `tests/rag/test_rag_stages.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/test_rag_stages.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria; existing single-argument assertion found in Step 2 | `tests/rag/test_rag_stages.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria; existing single-argument assertion found in Step 2 | `tests/rag/test_rag_pipeline_stage.py` | 2 | AC-3 | `tests/rag/test_rag_pipeline_stage.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact; contradicting sentence found in Step 2 | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | 3 | AC-4 | Validation plan row 4 (docs consistency check) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-165445 -->
