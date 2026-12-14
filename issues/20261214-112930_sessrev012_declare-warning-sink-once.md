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

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-112930
- **Related target files**: `scripts/agent/session_persister.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/repl.py`, `scripts/agent/cli_view.py`, `scripts/agent/commands/output_port.py`, `tests/agent/test_session_persister.py`, `tests/agent/services/test_session_transition.py`
