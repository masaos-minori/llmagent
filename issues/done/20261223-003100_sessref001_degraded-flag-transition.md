# Stop the degraded-session flag from surviving a session transition

## Priority
Medium

## Summary
A session marked degraded can only be recovered by exiting and restarting the process: the REPL gate refuses every input line including `/session load` and `/clear new`, and even a transition reached otherwise would not clear the flag. Make a session transition recover service, as the code docstring and the state model document, or correct both texts if restart-only recovery is intended.

## Background
The degraded flag was added so that a failed turn-rollback compensation blocks further turns (`plans/done/20261221-103723_sessrev002_compensation-failure-degraded-flag.md`). That plan relies on a session transition clearing the state. Clearing criteria for the *same* session were deferred (the `clear_degraded` seam).

Verification 2026-12-23: **Corrected** (the flag claim holds; the original premise that the operator can switch sessions is wrong).
- `scripts/agent/repl_input_loop.py` `_repl_loop` tests `ctx.session.is_degraded` before `_guarded_turn(line)`, and `_dispatch_line` (the slash-command router) is only reached through `_guarded_turn`. In the degraded state no slash command runs; only `/exit` (checked earlier by `_should_exit`) and EOF work.
- The only callers that change the session identity during a run are `/session load` and `/clear new` (`SessionTransitionService`), both slash commands. Changing how the flag is stored therefore has no user-visible effect on its own.
- The degraded check inside `/compact` (`cmd_context.py`) is likewise unreachable from the REPL while the gate refuses all lines.
- `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md` UNK-01 records a user decision (2026-11-27): implement marking and refusal only, keep the clearing hook as a seam, defer the clearing criteria. Its REQ-004 refuses "the next turn". The transition sentence in the state model was added by the same change (commit `1ea69ed7f`) and was never made true in code.
- `plans/done/20261221-103723_sessrev002_compensation-failure-degraded-flag.md` relies on transition-based recovery in its risk mitigation; that assumption is false.

## Problem
- `AgentSession.mark_degraded()` sets `_degraded`; only `clear_degraded()` resets it and it has no production caller. `switch_session()`, the `session_id` setter and `restore_identity()` do not touch it (Explicit in code).
- The REPL gate refuses every line, so the transition commands cannot be issued at all (Explicit in code).
- The `is_degraded` docstring and `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` state that a transition starts a fresh, non-degraded session (Documentation only).

## Reason for Change
After one compensation failure (itself following a persistence error) the only recovery is a process restart, while the documentation promises recovery by session transition. No data is lost by restarting, hence Medium.

## Implementation Intent
First obtain the owner decision in Unresolved Questions. Recommended option (A): let only `/session load` and `/clear new` pass the degraded gate, record the generation in `mark_degraded()` (for example `_degraded_generation`), and derive `is_degraded` by comparing it with the current generation, so a transition rollback through `restore_identity` keeps the old session degraded without extra code. Option (B): keep restart-only recovery and correct the docstring and the state model.

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/repl_input_loop.py`
- `tests/agent/test_turn_persistence.py`
- `tests/agent/test_agent_session.py`
- `tests/agent/test_repl_error_handling.py`
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

## Required Changes
Option A:
- Derive `is_degraded` from the generation recorded by `mark_degraded()`.
- Make `turn_boundary` use `is_degraded` (it reads `_degraded` directly today).
- In the REPL gate, dispatch `/session load <id>` and `/clear new` while degraded and refuse every other line. An allow-list is required: `/undo` has no degraded guard and must stay refused.
- Keep `clear_degraded()` as the documented same-session clearing seam.
- Add tests: mark, then `switch_session` (including the same id) and `start()`; mark, then a failed transition that calls `restore_identity`; a REPL-loop test that the two transition commands are dispatched and other lines are not.

Option B:
- Correct the docstring and the state-model sentence to say that only a restart recovers.

## Constraints
The same-session clearing criteria remain undecided and must not be invented here. The generation also gates task and snapshot freshness; its advancement rules must not change. A transition out of a degraded session runs old-session finalization (memory extraction from the rolled-back in-memory history); its failure only warns.

## Acceptance Criteria
Option A:
- In a degraded session, `/session load <id>` and `/clear new` entered at the REPL are dispatched; a normal turn, `/compact` and `/undo` are refused.
- After a successful transition, `is_degraded` is False.
- After a failed transition, the previous session is still degraded.

Option B:
- The docstring and the state model describe restart-only recovery and no text claims transition-based recovery.

## Testing Expectations
Unit tests for the cases above; run the existing turn-persistence, session-transition, REPL-loop (`test_degraded_session_refuses_next_turn` must stay green) and `/compact` tests.

## Documentation Impact
State which commands are accepted while degraded (Option A), or remove the transition-recovery statement (Option B).

## Out of Scope
Same-session clearing command or health check; rollback/compensation logic.

## Dependencies
N/A: none. Shares `scripts/agent/session.py` with sessref003 and `scripts/agent/repl_input_loop.py` with replref issues that edit the input loop; no required order.

## Unresolved Questions
Owner decision: does a session transition count as recovery (Option A), or does the 2026-11-27 decision to defer all clearing mean restart only (Option B)?

## AI Implementation Instruction
Do not implement before the owner decision. Do not reset the flag from individual command handlers.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003100
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl_error_handling.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_agent_session.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
