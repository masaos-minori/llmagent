# Reset every per-session counter the session summary reports

## Priority
High

## Summary
`reset_session_stats()` zeroes `stat_turns`, `stat_tool_calls`, `stat_tool_errors` and `stat_latency`, but the session summary also reports `stat_partial_completions`, `stat_input_tokens`, `stat_output_tokens` and counters that live on the LLM client and the history manager. After `/clear new` or `/session load`, the new session's summary row carries the previous session's values. Define the per-session counter set once and reset exactly that set.

## Background
- `scripts/agent/commands/mixin_base.py`'s `reset_session_stats()` docstring states "Reset all per-session counters to zero." Its body assigns four fields of `RuntimeStats`.
- `SessionPersister.capture_snapshot()` builds `SessionStatsSnapshot` from `stat_turns`, `stat_tool_calls`, `stat_tool_errors`, `stat_partial_completions`, `stat_input_tokens`, `stat_output_tokens` and `stat_latency` — the snapshot model is the repository's own declaration of which statistics are per-session.
- `SessionTransitionSnapshot.stats` holds a deep copy of the whole `RuntimeStats`, and `SessionTransitionService._rollback()` restores every field of that copy. The forward path (`_commit`, `_commit_clear`) calls `reset_session_stats()`, which restores a subset.
- Foreign counters are read into the summary through defaults: `getattr(llm, "stat_parse_errors", 0)`, `getattr(llm, "stat_heartbeat_timeouts", 0)`, `getattr(llm, "stat_reconnects", 0)`, `getattr(hist_mgr, "stat_compress_count", 0)` and `getattr(hist_mgr, "stat_fallback_truncate_count", 0)`. `LLMClient` initializes the first three as instance attributes; `HistoryManager` initializes the last two and its only reset method is `_reset_for_testing()`, documented as tests-only.
- `scripts/agent/services/conversation_service.py`'s plain `/clear` result message tells the user "In-memory conversation history cleared and session stats reset."
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` documents `stat_turns` and `stat_partial_completions` as "Resets on session restart".
Search confirms no test asserts that `stat_partial_completions`, `stat_input_tokens` or `stat_output_tokens` survive a session transition; the carry-over is unpinned behavior, not a decided contract (Verified by repository search; `Needs confirmation` for intent).
(Explicit in code, Confidence: High.)

## Problem
A session transition resets part of the per-session state and keeps the rest, so `session_summaries` attributes one session's counters to another session: a fresh session that never called the LLM can be stored with the previous session's `input_tokens`, `output_tokens` and `partial_completions`, and with its parse-error, heartbeat-timeout, reconnect, compression and fallback-truncation counts. Three separate consequences follow:
- The persisted summary and any retention or health reading of it are wrong for every session created by `/clear new` or `/session load`.
- The `/clear` result message and `reset_session_stats()`'s own docstring overstate what happens.
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` and the code disagree about `stat_partial_completions`.
The `getattr(..., 0)` reads are also why no single function can enumerate "all per-session counters": the counters are spread over `RuntimeStats`, `LLMClient` and `HistoryManager`, and a missing or renamed attribute becomes a silent zero in the persisted summary rather than an error. `issues/20261214-102130_replrev012_close-stats-type-holes.md` reports the same getattr pattern in the `/stats` view.

## Reason for Change
Session summaries are written to the database and consumed after the fact, so a wrong attribution is not recoverable later. The snapshot model already declares the per-session field set, and the rollback path already restores the whole stats object: the forward path is the only place where the set is enumerated by hand, and it is out of date.

## Implementation Intent
One owner declares which statistics belong to a session and resets exactly those, on the same object the snapshot and rollback use. `SessionStatsSnapshot` (or `RuntimeStats` itself) is the natural declaration; the reset must cover `stat_partial_completions`, `stat_input_tokens` and `stat_output_tokens` in addition to the fields it resets today. Counters that live on `LLMClient` and `HistoryManager` need an explicit decision: either those objects expose a reset that the transition calls, or the summary documents them as process-lifetime counters and stops presenting them as per-session values. Remove the default-valued `getattr` reads so a missing counter is a type error, not a zero.

## Target Files or Areas
- `scripts/agent/commands/mixin_base.py` (relocated helper per `sessrev006`)
- `scripts/agent/session_persister.py`
- `scripts/agent/context.py` (`RuntimeStats`)
- `scripts/shared/llm_client.py`, `scripts/agent/history.py` (reset ownership)
- `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`
- `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/test_session_persister.py`

## Required Changes
- Define the per-session counter set in one place and make `reset_session_stats()` cover it, including `stat_partial_completions`, `stat_input_tokens` and `stat_output_tokens`.
- Decide and implement the ownership of `stat_parse_errors`, `stat_heartbeat_timeouts`, `stat_reconnects`, `stat_compress_count` and `stat_fallback_truncate_count`: reset them at the transition, or document them as process-lifetime and label them as such in the summary.
- Replace the `getattr(..., 0)` reads of those counters in `SessionPersister` with typed access.
- Correct `reset_session_stats()`'s "all per-session counters" wording to match the declared set, and align the `/clear` result message with it.

## Constraints
- `stat_input_tokens` and `stat_output_tokens` are `int | None`: the "not measured yet" value must stay distinguishable from a measured zero, so resetting must set `None`, not `0`.
- `SessionStatsSnapshot` and `SessionTransitionSnapshot` must keep describing the same set, otherwise rollback and reset disagree again.
- `HistoryManager._reset_for_testing()` is documented as tests-only; adding a production reset must not silently change compression behavior tests.
- `/stats` display behavior (`cmd_config_stats.py`) reads the same counters; changing reset semantics changes what `/stats` shows after `/clear`, which is a user-visible change to confirm.
- The memory-related `RuntimeStats` fields are outside this issue: `implementations/done/20261204-233016_58_scripts_agent_context.py.md` records a keep decision for them.
- `LLMClient` lives in the `shared` layer, which imports no `agent` module (`shared` is the leaf layer). A counter reset there must be a plain method the agent layer calls; do not introduce an upward reference from `shared` to `agent`.

## Acceptance Criteria
- After `/clear new` or `/session load`, a session summary written for the new session reports zeros (or "not measured") for every counter declared per-session.
- The declared per-session set exists in one place, and `reset_session_stats()`, `capture_snapshot()` and `_rollback()` all derive from it.
- No `getattr(..., 0)` read of a session counter remains in `scripts/agent/session_persister.py`.
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `reset_session_stats()`'s docstring and the `/clear` message agree with the code.

## Testing Expectations
- Regression test that fails before the change: set every per-session counter to a distinct nonzero value, run `/clear new` (or `SessionTransitionService.clear_new()`), write the summary, and assert the stored row reports the fresh-session values.
- Same-shape test for `/session load`.
- Typed-access change is covered by `uv run mypy scripts/agent`; a renamed counter attribute must fail statically.
- `/stats` display tests in `tests/agent/commands/test_agent_cmd_config.py` and `tests/agent/commands/test_agent_cmd_context.py` must be updated to the confirmed semantics, not left asserting stale values.
- `uv run pytest tests/agent`, `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`.

## Documentation Impact
Update required: the statistics table in `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` must state which counters are per-session and which are process-lifetime, and `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` should state where the per-session set is declared. State the policy; do not add a per-field table beyond the existing one.

## Out of Scope
- The memory-related `RuntimeStats` fields and their keep decision.
- `session_diagnostics` contents and the capacity/revalidation tracking in `SessionPersister`.
- Where the helpers physically live (`issues/20261214-111830_sessrev006_move-session-stat-helpers.md`).
- The `/stats` view-model deduplication (`issues/20261214-102130_replrev012_close-stats-type-holes.md`).

## Dependencies
- `issues/20261214-111830_sessrev006_move-session-stat-helpers.md` (blocks this issue: relocate first, then change semantics).
- `issues/20261214-111829_sessrev005_report-summary-read-failures.md` — same summary writer; land the "absent versus zero" reporting first so a reset change is not confused with a read failure.
- `issues/20261214-102130_replrev012_close-stats-type-holes.md` (open) — the same `getattr` counter-read pattern in the `/stats` path; share the typed-access decision.

## Unresolved Questions
- Needs confirmation: whether `stat_partial_completions` is intended to be per-session (the docs say it resets on session restart) or a cumulative process counter that the summary merely labels per-session. Confirm with the owner before changing behavior.
- Needs confirmation: whether `stat_serialization_events` and `stat_serialization_total_overhead_ms` are per-session state, or diagnostics that intentionally span sessions.
- Needs confirmation: whether the LLM-client and history-manager counters should be reset at a transition at all, or reported as process-lifetime totals with an explicit label in the summary.
- `不明`: whether any deployed `session_summaries` consumer already compensates for the carry-over. Inspect the readers before treating existing rows as a migration concern.

## AI Implementation Instruction
First write the failing regression test that proves the carry-over, then define the per-session set once and make reset, snapshot and rollback use it. Do not silently change `/stats` output: confirm the display semantics with the user if a `/stats` test must change. Do not reset the memory-related fields. If the counter-ownership question is unanswered, implement only the `RuntimeStats`-owned fields and record the rest as an open item instead of guessing.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111831
- **Related target files**: `scripts/agent/commands/mixin_base.py`, `scripts/agent/session_persister.py`, `scripts/agent/context.py`, `scripts/shared/llm_client.py`, `scripts/agent/history.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/test_session_persister.py`
