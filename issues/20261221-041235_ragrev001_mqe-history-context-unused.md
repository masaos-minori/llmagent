# Wire history_context into MQE or retract the schema field

## Priority
Medium

## Summary

`history_context` is threaded four layers from the MCP tool schema into `PipelineContext` and then dropped: `MqeStage.run` calls `_run_mqe(ctx.query, cfg, llm)`, which calls `llm.expand_queries(query)` without the context argument, so the `Context:` branch of `_mqe_prompt` is unreachable in production. The tool schema still advertises "Recent user utterances used only for MQE" to LLM callers.

## Background

The `rag_run_pipeline` and `rag_debug_pipeline` tool schemas describe `history_context` as "Recent user utterances used only for MQE". `rag_pipeline_service.run_pipeline` joins it and passes it to `RagPipeline.augment`; `RagPipeline.run` → `RagPipelineStageLifecycle.run` stores it in `PipelineContext.history_context` (`scripts/rag/stage_lifecycle.py` builds `PipelineContext(query=query, history_context=history_context)`). But `scripts/rag/stages/mqe.py` `_run_mqe` calls `llm.expand_queries(query)` — `rg` finds no production call site passing the `context` argument, so the `Context:` prefix branch of `_mqe_prompt` never fires. `tests/rag/test_stage_lifecycle.py::test_history_context_propagated` pins propagation to the context object only, not use by MQE.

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
- `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_rag_stages.py`

## Required Changes

- Wiring route: `expand_queries` receives the history context and a test asserts the `Context:` branch fires when history is present.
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

- Wire vs retract is the owner decision (`Needs confirmation`, recorded by this issue); the review recommends wiring given ragrem001's retention decision.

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
