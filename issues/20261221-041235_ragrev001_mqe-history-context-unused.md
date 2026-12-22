# Wire history_context into MQE or retract the schema field

## Priority
Medium

## Summary

`history_context` is threaded four layers from the MCP tool schema into `PipelineContext` and then dropped: `MqeStage.run` calls `_run_mqe(ctx.query, cfg, llm)`, which calls `llm.expand_queries(query)` without the context argument, so the `Context:` branch of `_mqe_prompt` is unreachable in production. The tool schema still advertises "Recent user utterances used only for MQE" to LLM callers.

## Background

The `rag_run_pipeline` and `rag_debug_pipeline` tool schemas describe `history_context` as "Recent user utterances used only for MQE". `rag_pipeline_service.run_pipeline` joins it and passes it to `RagPipeline.augment`; `RagPipeline.run` → `RagPipelineStageLifecycle.run` stores it in `PipelineContext.history_context` (`scripts/rag/stage_lifecycle.py` builds `PipelineContext(query=query, history_context=history_context)`). But `scripts/rag/stages/mqe.py` `_run_mqe` calls `llm.expand_queries(query)` — `rg` finds no production call site passing the `context` argument, so the `Context:` prefix branch of `_mqe_prompt` never fires. `tests/rag/test_stage_lifecycle.py::test_history_context_propagated` pins propagation to the context object only, not use by MQE.

Adversarial verification (2026-12-22, against current source):

- `Explicit in code` (confirmed): `MqeStage.run` calls `_run_mqe(ctx.query, ...)`, `_run_mqe` calls `llm.expand_queries(query)`, and the only `expand_queries(` call site in `scripts/` is that one. `RagLLM.expand_queries(query, context="")` and the `if context:` branch of `_mqe_prompt` exist and are unreachable from production.
- `Explicit in code` (confirmed, new): no code under `scripts/agent` or `scripts/shared` sets `history_context`; the value comes only from the calling LLM through the tool argument, so the field is filled only when the LLM chooses to send it.
- `Explicit in code` (new, wiring safety): `_mqe_prompt` appends the context after `template.format(...)` with an f-string, so braces in a user utterance cannot break the template.
- `Explicit in code` (new, sizing): the schema allows 10 entries of 1000 characters, so up to about 10,000 characters can reach the MQE prompt. `_MQE_MAX_TOKENS` bounds the output only, so the input size is bounded by the schema alone (`Needs confirmation` that the configured LLM context window holds it).
- `Verified by test` (new, correction to Target Files): wiring breaks existing assertions. `tests/rag/test_rag_pipeline_stage.py` (`test_mqe_enabled_calls_llm_expand`, `llm.expand_queries.assert_called_once_with("hello")`) pins the single-argument call, and the `_run_mqe` tests in `tests/rag/test_rag_stages.py` call `_run_mqe(query, cfg, llm)` positionally. Both must change with the wiring.
- `Documentation only` (new): `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` says `expand_queries(query)` is called and "context is applied via prompt templates in `cfg`, not as a direct parameter". That sentence contradicts the wiring route and must be rewritten; `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` only states the bounds of `history_context` and stays valid.
- `Strongly implied by code` (correction): the issue says ragrem001 "decided to keep the bounded retention". The ragrem001 plan (`plans/done/20261206-193117_ragrem001_rag-runtime-tool-contracts.md`, REQ-005) bounded the field in the schema; it does not decide wire versus retract. The tilt toward wiring rests on that recent investment, not on an explicit decision.

## Problem

A tool parameter advertised to LLM callers is a no-op: paraphrase quality is silently below the documented contract, and callers spend schema budget on an unused field.

## Reason for Change

A shipped tool schema must describe what the pipeline actually does; the full plumbing and the `_mqe_prompt` design both indicate wiring MQE to the context was the intent.

## Implementation Intent

Decision issue with two routes: pass `ctx.history_context` from `MqeStage.run` through `_run_mqe` into `expand_queries` (activating the existing `_mqe_prompt` context branch), or retract the schema field and the four layers of plumbing in one change. ragrem001 already decided to keep the field's bounded retention, which tilts toward the wiring route.

## Target Files or Areas

- `scripts/rag/stages/mqe.py` (`MqeStage.run`, `_run_mqe`)
- `scripts/rag/llm_client.py` (`expand_queries`, reference)
- `scripts/rag/llm_prompts.py` (`_mqe_prompt`, reference)
- `scripts/mcp_servers/rag_pipeline/` tool schema (reference under the wiring route)
- `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py` (existing `assert_called_once_with("hello")`)
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` (MQE stage description)

## Required Changes

- Wiring route (selected, see Unresolved Questions): `MqeStage.run` passes `ctx.history_context` through `_run_mqe` into `expand_queries`, a test asserts the `Context:` branch fires when history is present, and the existing single-argument assertions are updated.
- Rewrite the `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` sentence that says the context is not a direct parameter.
- Retraction route: schema field, service join, and pipeline parameters removed together.

## Constraints

- The bounded-retention decision of ragrem001 stays.
- MQE degradation semantics (fallback to `[query]` on failure, ragrev001 landed) unchanged.

## Acceptance Criteria

- Behavior matches the tool schema text (or the schema text no longer promises MQE context).
- A test pins the chosen behavior end to end at the stage boundary.

## Testing Expectations

Targeted pytest on `tests/rag/test_stage_lifecycle.py` and the stage tests. No full-suite run.

## Documentation Impact

RAG pipeline docs describing MQE inputs must match the chosen route; tool schema text updated under retraction.

## Out of Scope

MQE prompt wording quality; refiner use of history (none today).

## Dependencies

- `issues/done/` ragrem001 (landed) — the bounded-retention decision on the field.
- `issues/done/20261108-131003_ragrev001_mqe-malformed-response-abort.md` (landed) — the MQE degradation contract.

## Unresolved Questions

- Wire vs retract: the verification supports wiring, so the wiring route is selected for the Plan (decision taken on 2026-12-22 on this recommendation; the owner may still reverse it before the Plan is implemented). Reasons: wiring threads one existing argument through an existing prompt branch with no tool-contract change, while retraction changes two tool schemas, `RagRunRequest`, the service join, and `tests/shared/test_rag_tools_consistency.py`, and breaks LLM callers that already send the field.
- Whether the configured MQE LLM context window holds a 10,000-character context (`Needs confirmation`; check the production `rag_pipeline_mcp_server.toml` LLM settings during implementation, and truncate only if the window is smaller).

## AI Implementation Instruction

Wiring route by default: smallest diff is threading one existing argument through the existing prompt branch.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-041235
- **Related target files**: `scripts/rag/stages/mqe.py`, `scripts/rag/stage_lifecycle.py`
