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

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The carry-over bug is real and structurally confirmed; several Background citations are stale and two documented "facts" do not exist in the current tree, so the plan must be written against the current code, not the issue's line numbers.

- Confirmed defect: `reset_session_stats()` (`scripts/agent/commands/mixin_base.py:19-27`) zeroes only `stat_turns`, `stat_tool_calls`, `stat_tool_errors`, `stat_latency`. `RuntimeStats` (`scripts/agent/context.py:278-292`) holds nine fields, including `stat_input_tokens: int | None`, `stat_output_tokens: int | None`, `stat_serialization_events`, `stat_serialization_total_overhead_ms` and `stat_partial_completions` — none of which are reset. The transition paths call reset in `_commit` (`scripts/agent/services/session_transition.py:187`, `/session load`) and `_commit_clear` (`:195`, `/clear new`), so the carry-over for `stat_partial_completions`, `stat_input_tokens`, `stat_output_tokens` is confirmed. `SessionPersister.capture_snapshot()` (`scripts/agent/session_persister.py:165-185`) reads the seven-field set (turns, tool_calls, tool_errors, partial_completions, input_tokens, output_tokens, latency) into `SessionStatsSnapshot` (`:68-77`), as Background says.
- Correction (snapshot location): `SessionTransitionSnapshot` is defined in `scripts/agent/services/session_transition.py:55-64` — not `models.py:54` (stale reference). `_capture()` deep-copies the whole `ctx.stats` (`:76`) and `_rollback()` (`:197-208`) restores **every** `dataclasses.fields(snapshot.stats)` by loop. The disagreement is therefore exact: rollback restores all nine `RuntimeStats` fields, reset zeroes four, the summary reports seven. The plan must define the per-session set once and make all three derive from it (AC-2).
- `getattr(..., 0)` reads confirmed at `scripts/agent/session_persister.py:415-423` — five reads: `parse_errors`, `heartbeat_timeouts`, `reconnects` from `ctx.services.llm` (`:386`), `compress_count`, `fallback_truncate_count` from `services.hist_mgr` (`:388`), both `None`-guarded. Counter owners confirmed: `stat_reconnects`/`stat_heartbeat_timeouts`/`stat_parse_errors` initialized in `scripts/shared/llm_client.py:78-81` (issue's `:212-213`, `:238-240`, `:276-277` are stale); `stat_compress_count`/`stat_fallback_truncate_count` at `scripts/agent/history.py:115`, `:117` (issue's `:71-72` stale); `HistoryManager._reset_for_testing()` at `history.py:522-525` (issue's `:344-351` stale), documented tests-only. `shared` is the leaf layer per `.importlinter` `shared-is-leaf`, so the LLM-side reset must be a plain public method on `LLMClient` called from the agent layer, as the Constraint says.
- Correction (docs): the claim "`agent_04_01:218` states 'Session-scoped statistics: Reset on session restart'" — **no such text exists** in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (`rg restart|per-session` finds nothing); `:44` describes transition snapshot/commit/rollback semantics but never states counter scope. Likewise "`agent_03_03:104` states 'The only reset point ... is the session start'" — **not found**; the live claim is `agent_03_03:216`: `stat_partial_completions` "Resets on session restart" (issue cites `:221` — stale line). The `:216` claim contradicts the code (reset does not touch the field; only a process restart re-initializes `RuntimeStats`) — this is the documentation half of the bug the plan must fix.
- Correction (memory fields gone): the Constraint's "memory-related `RuntimeStats` fields" (`stat_memory_consistency_failures`, `stat_memory_circuit_open`, `stat_memory_fts_fallback_count`, keep-decision recorded in `implementations/done/20261204-233016_58_scripts_agent_context.py.md:14`) no longer exist — `rg stat_memory scripts/` matches nothing and `RuntimeStats` has no such fields at HEAD. The out-of-scope boundary is already satisfied; the plan should not reserve work for them.
- Dependency state update: `replrev012` is not an open issue — it is archived (`issues/done/20261214-102130_replrev012_close-stats-type-holes.md`), its plan is Frozen in `plans/done/20261215-115739_replrev012_close-stats-type-holes.md`, and its procedure `implementations/20261215-121242_02_scripts_agent_commands_cmd_config_stats.py.md` is **pending** (plan Execution Status "In Progress"). That procedure deletes the unchecked `_safe` helper in `cmd_config_stats.py` in favor of `_int_safe`. Shared rows: this issue's Testing Expectations touch `tests/agent/commands/test_agent_cmd_config.py` and `/stats` reads (`cmd_config_stats.py:77-103`), which that pending procedure also edits — the plans must sequence replrev012's procedure first and inherit its typed-access decision (strict helper or direct reads; no new loose `getattr` helper anywhere).
- Pinned behavior the plan must not break: the roundtrip fixture `tests/agent/test_session_persister.py::_ctx` sets `ctx.services = None` (`:95`), and `TestPersistSessionDiagnosticsRoundTrip.EXPECTED_KEYS` (`:299-325`) pins all twenty summary keys, so typed-access replacement must keep `None`-collaborator behavior (key present, value 0) or the orjson roundtrip fails. `tests/agent/services/test_session_transition.py` pins `ctx.stats.stat_turns == 0` after `clear_new` (`:349`); the reset patch targets `agent.services.session_transition.reset_session_stats` (`test_session_transition.py:257`, `:361`; `test_conversation_service.py:214`) patch the imported name and stay valid after the sessrev006 relocation.
- Unresolved Question (consumer compensation, `不明`) resolved from sessrev005's verification: there is no `session_summaries` table and no in-repo programmatic reader — the summary is a `session_diagnostics` row with `kind='session_summary'`, read only by documentation-driven sqlite queries (`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md:96-123`). Nothing compensates for carry-over; historical rows keep their values and the docs change should state that pre-change rows are not retroactively corrected.
- Owner-recommendation for the counter-ownership questions (unanswered in the issue): (a) `stat_partial_completions` — treat as **per-session**: the docs already claim session-restart reset (`agent_03_03:216`) and the summary labels it per-session; reset it in the declared set. (b) `stat_serialization_events` / `stat_serialization_total_overhead_ms` — **not** in the summary; they are consumed by `/context` analysis within the live session; reset them in the declared set for coherence (they are per-round data like `stat_latency`), but this is a behavior change, so flag it in the plan as a confirmation item. (c) LLM-client and history-manager counters — report as **process-lifetime** in the summary with an explicit label (do not add cross-layer reset calls in this step): the summary is a per-session record, and `LLMClient`/`HistoryManager` outlive sessions; a plain reset method on `LLMClient` plus wiring is a separate, larger cross-layer change the issue's own alternatives already defer. If the owner later decides on reset, the method must live in `shared` with no upward reference.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111831
- **Related target files**: `scripts/agent/commands/mixin_base.py`, `scripts/agent/session_persister.py`, `scripts/agent/context.py`, `scripts/shared/llm_client.py`, `scripts/agent/history.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/test_session_persister.py`
