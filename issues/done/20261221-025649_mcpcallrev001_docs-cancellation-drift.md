# Align the tool-execution docs with the cancellation-skips-completion contract

## Priority
Medium

## Summary
`docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` states two invariants the shipped code no longer honors: that every declared call gets exactly one `role='tool'` row "normally or by raising", and that a call aborted by cancellation leaves its `tool_call_state` row `pending`. Since the toolrun001 fix, cancellation raises before any completion runs, and a call aborted while awaiting transport sits in the `dispatched` state, not `pending`. Correct the docs to the toolrun001 decision.

## Background
The doc states "when `execute_all_tool_calls()` ends, normally or by raising, history and the saved batch hold exactly one `role='tool'` row per declared call" and "A call aborted by a `BaseException` (e.g. cancellation) never reaches the finalize step, so its row stays `pending`." `scripts/agent/tool_runner.py` `execute_all_tool_calls` places `except asyncio.CancelledError: raise` before `except BaseException:` (commit `24dac993a`, "Implements toolrun001"), so cancellation never runs `finish(...)`; `tests/agent/test_tool_runner.py::test_cancellation_skips_completion_no_synthesized_rows` pins this with `save_phase_grouped.assert_not_called()`. The state vocabulary also moved: `_recorded_call` writes `dispatch_starting` then `dispatched` via `_finalize_state` before the transport await, so an aborted in-flight row is `dispatched` and is classified by `scripts/agent/workflow/tool_call_state_ops.py` `_STALE_OUTCOME_UNKNOWN_STATES = ("dispatched", "response_received")`. Consequently `scripts/agent/tool_round_completion.py::_synthesize_cancelled_rows`'s dispatched partition and the `ToolCallStopReason.ROUND_INFLIGHT` outcome-unknown text (the inflightcancel001 fix body) are unreachable on the cancellation route and reachable only via a non-CancelledError `BaseException`. `check_docs_consistency.py --domain agent` reports "No issues found" with this drift present.

## Problem
Operators and maintainers modeling tool-round failure from the docs expect a synthesized answer row for every declared call and a `pending` stale row; the shipped behavior is "no rows synthesized on cancellation" and "row stays dispatched". The stale rows' only surfacing route is the workflow-side `classify_stale_pending` / `build_turn_control_message` consumption, which the docs do attribute to the workflow but tie to the wrong state name.

## Reason for Change
toolrun001 deliberately changed the behavior and pinned it in tests; the docs page describing the same contract was not updated, and `check_docs_consistency` cannot see this class of claim drift.

## Implementation Intent
Rewrite the two sentences of `agent_06_01`: state that a cancelled round synthesizes no rows (toolrun001's decision) and that the exception propagates unchanged; state that an aborted dispatched call's row stays in the dispatch-stage states (`dispatched`/`response_received`) and is surfaced only workflow-side. Record the owner's keep-or-remove decision on `ToolCallStopReason.ROUND_INFLIGHT` as reachable vocabulary (see Unresolved Questions), and if kept, state its reach condition.

## Target Files or Areas
- `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`
- `scripts/agent/tool_runner.py` and `scripts/agent/tool_round_completion.py` (reference; code behavior is the source of truth here)
- `scripts/agent/workflow/tool_call_state_ops.py` (stale-state names to cite)

## Required Changes
- Both invariant sentences updated to the shipped behavior.
- The dispatched-case paragraph names the actual states instead of `pending`.
- A keep-or-remove decision recorded for `ToolCallStopReason.ROUND_INFLIGHT` wording.

## Constraints
- No production behavior change: toolrun001's cancellation contract and its pinned tests stay.
- `classify_stale_pending` / `build_turn_control_message` behavior is owned by the workflow and untouched.
- Docs content policy: contract statements, no code plumbing narration.

## Acceptance Criteria
- `agent_06_01` no longer claims synthesized rows on cancellation or `pending` as the aborted-row state.
- Docs and `tests/agent/test_tool_runner.py`'s pinned behavior agree.

## Testing Expectations
None beyond docs review (no behavior change). `uv run python tools/check_docs_consistency.py --domain agent` must stay clean.

## Documentation Impact
This is the documentation change itself.

## Out of Scope
The cancellation semantics themselves (settled by toolrun001); the workflow stale-row consumption logic; whether `_synthesize_cancelled_rows`'s dispatched partition deserves a direct test.

## Dependencies
- `issues/done/20261118-141420_toolrun001_round-completion-cancellation-window.md` (landed, commit `24dac993a`) — the behavior the docs must catch up to.
- `issues/done/20261101-073608_inflightcancel001_cancelled-call-reported-unexecuted.md` (landed) — the dispatched-case wording origin.

## Unresolved Questions
- Whether `ToolCallStopReason.ROUND_INFLIGHT` stays in the vocabulary: no executed production path reaches it today (only non-CancelledError `BaseException`, e.g. `KeyboardInterrupt` mid-gather), and `tests/agent/test_tool_round_completion.py` exercises it only at unit level (`Needs confirmation`, owner decision recorded by this issue).

## AI Implementation Instruction
Docs-only edit plus the recorded decision sentence. If keeping `ROUND_INFLIGHT`, cite its reach condition exactly as the code produces it; do not add or remove stop-reason members.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-025649
- **Related target files**: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_round_completion.py`
