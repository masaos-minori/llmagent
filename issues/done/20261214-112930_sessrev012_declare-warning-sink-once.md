# Give the persistence warning sink one declared owner

## Priority
Low

## Summary
`SessionPersister` accepts a `WarningSink` protocol, `AgentREPL` passes its CLI view, and `SessionTransitionService.for_context()` passes a private `_LogWarningSink` defined in another module. Three modules implement the same one-method sink with no declared conformance, and the same finalization warning reaches the terminal or the log depending on which entry point started the finalization. Declare one sink and one selection rule.

## Background
- `scripts/agent/session_persister.py` defines `class WarningSink(Protocol)` with the note "`CLIView` satisfies it", and uses it for four warning sites in the persistence path (`self._view.write_warning(...)`).
- `scripts/agent/cli_view.py` implements `write_warning()` by delegating to `self._port.write_warning()`, where the port is the command-layer `OutputPort` in `scripts/agent/commands/output_port.py`.
- `scripts/agent/services/session_transition.py` defines `class _LogWarningSink` whose single method logs `"Session finalization: %s"`, and `for_context()` builds the persister with it: `SessionPersister(ctx, store, _LogWarningSink())`.
- `AgentREPL.__init__` builds the shutdown persister with the live view: `SessionPersister(self._ctx, self._diagnostic_store, self._view)`.
- `SessionTransitionService.for_context()` is the construction used by `/clear new` (`scripts/agent/services/conversation_service.py`) and `/session load` (`scripts/agent/commands/cmd_session.py`).
So a finalization warning raised during `/clear new` is written to the log, while the same warning raised during REPL shutdown is written to the terminal. Neither `_LogWarningSink` nor `CLIView` declares that it implements `WarningSink`, and tests pass `MagicMock()` as the sink.
(Explicit in code, Confidence: High.)

## Problem
The sink is a presentation decision made independently at each construction site, and the site that has no view is the one the user is actively waiting on. An operator running `/clear new` who should see "session finalization skipped this section" sees nothing in the terminal; the message is only in the log file. Conversely, a headless path that has no view must not print. Today the correct choice is re-derived per call site rather than owned by one place, and adding a fifth persistence warning site silently inherits whichever sink that path happened to construct.
The protocol also sits in the consumer module, so the port vocabulary is split: the sink type lives with the persister, the real output port lives in the command layer, and the fallback implementation lives in a third module.

## Reason for Change
`issues/20261214-111829_sessrev005_report-summary-read-failures.md` adds more warning lines on this same persistence path. Deciding where those warnings go should be one small change made before, not three call-site edits after.

## Implementation Intent
One sink type describes "non-fatal persistence warnings" and every implementer declares it. One factory rule selects the sink: use the CLI view when the calling context has a view, otherwise use the logging fallback. The selection lives with the object that builds the persister, so `for_context()` and `AgentREPL` ask the same rule instead of each hard-coding a sink. Keep the message content identical so existing log-scanning behavior is unaffected.

## Target Files or Areas
- `scripts/agent/session_persister.py`
- `scripts/agent/services/session_transition.py`
- `scripts/agent/repl.py`
- `scripts/agent/cli_view.py`
- `scripts/agent/commands/output_port.py`
- `tests/agent/test_session_persister.py`, `tests/agent/services/test_session_transition.py`

## Required Changes
- Decide where the sink protocol lives (with the output-port types or with the persister) and make `CLIView` and the logging fallback state that they satisfy it.
- Replace `_LogWarningSink` with the shared fallback implementation, keeping its "never raises" property.
- Make the persister construction choose the sink by one rule instead of hard-coding one per call site.
- Keep `SessionPersister`'s constructor accepting an injected sink, so tests can still inject a recorder.

## Constraints
- The logging fallback must never raise: finalization warnings run during shutdown and transition rollback.
- SQLite error text on this path stays masked via `format_sqlite_error()` (`plans/done/20261126-210258_cliplc009_redaction-stderr-diagnostics.md`).
- `tests/agent/test_session_persister.py` injects recording sinks; the constructor signature must stay injectable.
- Do not change which warnings are emitted, only where they go (`sessrev005` owns the new lines).
- Output-port design belongs to `issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md`, `issues/20261214-102127_replrev009_collapse-cli-view-delegation.md` and `issues/20261214-102128_replrev010_dedup-output-port-writes.md`; this issue must not redefine `OutputPort`.

## Acceptance Criteria
- Exactly one logging-based warning-sink implementation exists in the agent package, and it is reachable from both the REPL shutdown path and the transition path.
- `SessionTransitionService.for_context()` and `AgentREPL` select their sink through the same rule.
- A `/clear new` finalization warning is visible to the operator running the command, and a headless finalization warning is not printed.
- Every implementer states the protocol it satisfies, and `rg "write_warning" scripts/agent` shows no new ad-hoc sink class.

## Testing Expectations
- New test: build a `SessionTransitionService` through `for_context()` in a context that has a view and assert the warning reaches that view; build one without a view and assert it reaches the log instead.
- Existing sink-recording tests in `tests/agent/test_session_persister.py` stay green.
- `uv run pytest tests/agent/test_session_persister.py tests/agent/services/test_session_transition.py tests/agent/test_repl.py`, then `uv run pytest tests/agent`; `uv run mypy scripts/agent` to confirm protocol conformance is checked statically.

## Documentation Impact
Update required: state in `docs/23_agent/agent_09_01_data-layer-session-db.md` (or the shutdown chapter) that session-finalization warnings go to the active output sink and fall back to the log. One or two sentences; no sink-implementation table.

## Out of Scope
- `OutputPort` and `CliOutputPort` design and their REPL wiring.
- Adding persistence warnings (`sessrev005`).
- Log level and formatting choices outside this path.

## Dependencies
- `issues/20261214-111829_sessrev005_report-summary-read-failures.md` (blocks in practice): land the new warning lines first so the sink rule is designed against the final set of warnings.
- `issues/20261214-111830_sessrev006_move-session-stat-helpers.md` touches the same `session_transition.py` import block; sequence the two edits.

## Unresolved Questions
- Needs confirmation: whether writing finalization warnings to the terminal during `/clear new` and `/session load` is the intended operator-visible behavior, or whether the log-only sink is a deliberate choice to keep those commands quiet. Confirm with the owner of the bounded-shutdown design before changing user-visible output.
- Needs confirmation: whether `AgentContext` should carry the sink (making selection automatic) or whether the sink stays an injected collaborator per construction site.

## AI Implementation Instruction
Unify the sink and the selection rule; do not change which warnings exist or their text. Keep injection available for tests. Write the two-case test (view present, view absent) first. If the operator-visible decision is unresolved, implement the shared fallback with an injected sink and record the open question rather than changing command output on assumption.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The three-way split and the per-site selection are exactly as described; the warning-site count is five (not four), and there are pending procedures from replrev009/010 sitting on this issue's target rows.

- Confirmed: `WarningSink(Protocol)` at `scripts/agent/session_persister.py:59-63` ("``CLIView`` satisfies it"), consumed via `self._view.write_warning(...)` at **five** sites — `:159`, `:336`, `:437`, `:458`, `:464` (the issue's "four" is wrong; the fifth is the stale-generation/skip path near `capture_snapshot`). `CLIView` (`scripts/agent/cli_view.py:72`, under the `WriterBase` ABC whose `write_warning` stub raises at `:53-54`) implements it as `self._port.write_warning(msg)` (`:187-189`). `_LogWarningSink` (`scripts/agent/services/session_transition.py:46-51`, logs `"Session finalization: %s"`, never raises) is hard-coded in `for_context()` (`:100`); `AgentREPL` builds the shutdown persister with the live view (`scripts/agent/repl.py:97-99`). `for_context()` production callers: `cmd_session.py:539` (`/session load`) and `conversation_service.py:36` (`/clear new`) — confirmed.
- Pending shared rows (dependency the issue misses): the replrev009 and replrev010 plans are Frozen and in `plans/done/`, but their procedures are **pending** in `implementations/`: `20261215-121126_02_scripts_agent_cli_view.py.md` and `20261215-121220_02_scripts_agent_commands_output_port.py.md` (both plans' Execution Status "In Progress"). They edit `cli_view.py` and `commands/output_port.py` — rows this issue also touches. Sequence: replrev009/010 procedures land first; the `session_transition.py` import block is additionally shared with `sessrev006`.
- Protocol-home decision (recommended): keep `WarningSink` in `session_persister.py`. It is the consumer-side narrow port (the repo pattern `context.py::ToolCallRecorder` follows), and moving it to `commands/output_port.py` would force the persistence/services path to import upward from the command layer — the same direction violation `sessrev006` is removing. "Every implementer states the protocol" is satisfied by docstring sentences on `CLIView` and the shared log sink, not by importing the Protocol into `cli_view.py` (that would add a `cli_view -> session_persister` edge); `mypy` checks structural conformance at each `SessionPersister(...)` construction site (Testing Expectations already require this).
- Selection-rule decision (recommended, resolves Unresolved Question 2): the sink stays an **injected collaborator**, not an `AgentContext` field — `AgentContext`/`AppServices` are state/service containers (`context.py:417-456`) and the CLI presentation port is owned by the command layer (Out-of-Scope row defers `OutputPort` design). Concretely: publish one `LogWarningSink` next to the protocol (replacing `_LogWarningSink`, same message text, still never-raises), and extend `for_context(cls, ctx, *, view: WarningSink | None = None)` — command handlers that have a port (`cmd_session._out`, the `/clear` handler's out) pass it down through `clear_conversation(ctx, out=...)`; callers with no port keep the logging fallback. `AgentREPL` keeps passing `self._view`. One rule, no AgentContext surface.
- Unresolved Question 1 recommendation (owner confirmation needed before landing, per AC-52): make finalization warnings terminal-visible when the entry point has a port (`/clear new`, `/session load`), log-only for headless paths. This is a deliberate user-visible change; the sentence in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` — "A failed finalization of the previous session only logs a warning" — must be updated in the same change (it is the doc row describing today's log-only behavior). `docs/23_agent/agent_09_01_data-layer-session-db.md` currently has no finalization-warning text, so the issue's doc option resolves to agent_07_07 plus one sentence in the shutdown chapter (`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` neighborhood).
- Injectable-signature constraint confirmed live: `tests/agent/test_session_persister.py` asserts through an injected recording view (`view.write_warning.assert_not_called` `:115`; `assert_called_once` + message content `:159-173`, `:194`, `:214`, `:528`), so the third constructor parameter must stay a plain injected `WarningSink`. Message-text pins (e.g. "Session persistence failed" `:160`) constrain the "keep the content identical" requirement. `format_sqlite_error()` masking on this path (`session_persister.py:244`, `:454`) is unchanged by this issue.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-112930
- **Related target files**: `scripts/agent/session_persister.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/repl.py`, `scripts/agent/cli_view.py`, `scripts/agent/commands/output_port.py`, `tests/agent/test_session_persister.py`, `tests/agent/services/test_session_transition.py`
