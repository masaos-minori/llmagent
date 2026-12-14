# Tighten factory.py builder helpers and single-source the derived LLM URL

## Priority
Low

## Summary
Clean up `scripts/agent/factory.py`: delete the unused `_logger`, drop the single-field `HistoryManagerResult` dataclass, give `init_tracer` its real return type (`TracerProtocol`), and give the derived `build_llm_url(ctx.cfg.llm.llm_url)` value one owner instead of three independent derivations.

## Background
`factory.py` builds all agent services into `ctx.services` (`build_agent_context`). `build_llm_url` is a shared helper in `scripts/shared/llm_client.py:29`; the agent repeats the same derivation expression in three places: `factory.py:151` (HistoryManager), `startup_component_init.py:66` (assigns `ctx.conv.llm_url`), and `services/session_title.py:63` (re-derives per request). `HistoryManagerResult` was introduced as a builder-result wrapper but only ever wraps one field. `init_tracer` returns `build_tracer(...)`, which `scripts/shared/otel_tracer.py:52` already types as `TracerProtocol`, yet declares `-> object`.

## Problem
- `_logger = logging.getLogger(__name__)` (`factory.py:41`) has no references in the file (Explicit in code); `import logging` at line 17 exists only for it. The `rules/coding.md` unused-logger exemption covers only the exact `logger = logging.getLogger(__name__)` form, so `_logger` is dead code (Confidence: High).
- `HistoryManagerResult` (line 62) is a frozen dataclass with a single field `history_manager`, constructed and consumed only inside `factory.py` (lines 146-148): pure ceremony.
- `init_tracer(ctx: AgentContext) -> object` (line 164) erases the `TracerProtocol` type at the factory boundary; callers lose static checking on tracer methods.
- Three copies of `build_llm_url(ctx.cfg.llm.llm_url)` mean a URL-derivation fix (e.g. the completed `mcpdl005`/title-model follow-ups for `/v1/completions`) must be applied at each site (Explicit in code, Confidence: High).

## Reason for Change
The factory is the wiring hub of the startup path; wrapper and typing noise there propagates into every consumer, and the URL duplication is a live drift risk already exercised by past LLM-URL fixes.

## Implementation Intent
Delete `_logger` and the now-unused `import logging`. Have `_build_history_manager` return `HistoryManager` directly and remove `HistoryManagerResult`. Annotate `init_tracer` with `TracerProtocol` imported under `TYPE_CHECKING` from `shared.otel_tracer`. For the LLM URL, designate `ctx.conv.llm_url` (assigned once at `startup_component_init.py:66`) as the canonical derived value and consume it from the other two sites where the context is available.

## Target Files or Areas
- `scripts/agent/factory.py` (lines 17, 41, 62, 146-151, 164)
- `scripts/agent/startup_component_init.py` (line 66, current canonical assignment)
- `scripts/agent/services/session_title.py` (line 63, re-derivation)

## Required Changes
- Remove `_logger` and the `import logging` that only serves it.
- Delete `HistoryManagerResult`; `_build_history_manager` returns `HistoryManager`, and `build_agent_context` uses the value directly.
- Change `init_tracer` return annotation to `TracerProtocol`.
- In `factory.py:151` and `services/session_title.py:63`, consume the canonical `ctx.conv.llm_url` (set before services are built) instead of re-deriving; if a context is not guaranteed initialized at a call site, keep the local derivation and record why in a comment.

## Constraints
- `ctx.conv.llm_url` is assigned in `ComponentInitializer._initialize` (`startup_component_init.py:66`) before `build_agent_context` finishes? Verify the ordering: `_build_history_manager` runs inside `build_agent_context`; if the assignment happens after service construction today, the factory site must keep deriving or the assignment must move earlier without changing observable startup order.
- `HistoryManager`'s and `session_title`'s request behavior must not change (same final URL string, same `/v1/completions` handling per completed follow-ups).
- Type annotations only for `init_tracer`; no tracer behavior change.

## Acceptance Criteria
- `rg "_logger" scripts/agent/factory.py` matches nothing; `import logging` is gone unless another use exists.
- `HistoryManagerResult` is absent from the repository.
- `init_tracer` is annotated `-> TracerProtocol` and mypy passes on `factory.py` and its consumers.
- `build_llm_url(ctx.cfg.llm.llm_url)` appears at most once in `scripts/agent` (or each remaining copy carries a documented reason).

## Testing Expectations
- No new test behavior required; existing `tests/agent/test_agent_factory.py`, `tests/agent/test_startup_component_init.py`, and session-title tests (`tests/agent/` session title coverage) pass.
- `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run bandit` on edited files.

## Documentation Impact
`docs/23_agent/agent_02_runtime-architecture.md` describes factory wiring only at stage level; no change expected. Verify no doc quotes `HistoryManagerResult`.

## Out of Scope
- The `on_client_created` leak-window hook design (deliberate outcome of `plans/done/20261101-144316_factorycleanup001_factory-leaks-client-on-build-failure.md`; its split ownership between `factory.py` and `startup_component_init.py` stays).
- `scripts/rag` consumers of `build_llm_url` (`rag/pipeline.py:118`, `rag/llm_client.py:71`) — different config objects, owned by the RAG review tasks.

## Dependencies
- Shares construction wiring with `issues/20261214-092813_startuprev007_context-config-io-extraction.md`; land either first, the second rebases.

## Unresolved Questions
- Exact initialization order of `ctx.conv.llm_url` relative to `_build_history_manager` must be confirmed during implementation (`Needs confirmation`; the constraint above covers both outcomes).

## AI Implementation Instruction
Delete-and-annotate changes only, plus one canonical-value substitution. Do not move the `ctx.conv.llm_url` assignment unless the ordering check in Constraints proves it safe, and never change the derived URL string.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092814
- **Related target files**: `scripts/agent/factory.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/services/session_title.py`
