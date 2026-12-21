# Route the ambiguous undo reload through the validated history seam and fix the stat asymmetry

## Priority
Low

## Summary
`UndoService.undo_last_turn`'s ambiguous-match branch replaces `ctx.conv.history` with raw DB rows directly and returns before the `stat_turns` decrement the clean branch performs. The reload should go through the validated conversation-replacement seam, and both undo outcomes should adjust turn stats identically.

## Background
In `scripts/agent/services/undo_service.py`, the clean path cuts memory by the matched tail index and runs `ctx.stats.stat_turns = max(0, ctx.stats.stat_turns - 1)`. The ambiguous path (deleted rows do not form a matchable tail) reloads via `ctx.session.fetch_messages(...)`, assigns `ctx.conv.history = remaining`, logs the decision, and returns before reaching the `stat_turns` line. It never passes through `ConversationState.replace_history`/`ConversationStateManager.restore_messages`, and the fetched rows are not passed through `services/session_restore._validated_history` as other session-reload paths do.

## Problem
On an ambiguous undo the undo is invisible to turn statistics (`/stats` keeps counting the undone turn), and the replaced history skips the validation every other memory-reload path applies — the session runs with a history whose leading system-row invariant depends on the Orchestrator's next-turn re-sync rather than on the write seam itself.

## Reason for Change
The module's own parity contract is that memory and DB converge after undo; half the outcomes converge through the validated seam and half through a raw assignment, and the stat consequence differs between them. Small blast radius, visible in `/undo` + `/stats` behavior.

## Implementation Intent
Replace the direct assignment with the existing validated replacement call (`ctx.conv.replace_history(remaining)` or the session_restore-validated route), and move the `stat_turns` decrement so it applies on every successful undo outcome, including the reload branch.

## Target Files or Areas
- `scripts/agent/services/undo_service.py` (`undo_last_turn`)
- `scripts/agent/context.py` (`ConversationState.replace_history`) and `scripts/agent/services/session_restore.py` (seams reused)
- `tests/agent/services/` undo tests

## Required Changes
- Ambiguous-path history replacement goes through the validated seam.
- `stat_turns` decrement applies to both outcomes when rows were actually deleted.
- A test asserts stat parity and validated history after an ambiguous undo.

## Constraints
- The DB-delete-first ordering of the parity contract unchanged.
- `UndoReloadError` behavior when the reload itself fails unchanged.
- The compression-boundary gate (`_undo_blocked`) unchanged — blocked undos must not decrement.

## Acceptance Criteria
- An ambiguous-undo test asserts `stat_turns` decreased by exactly one and the replaced history passes validation.
- Existing undo tests (clean, blocked, reload-failure) stay green.

## Testing Expectations
Targeted pytest on the undo service test module; add the ambiguous-match stat case. No full-suite run.

## Documentation Impact
None expected. If undo documentation describes stat behavior, confirm the sentence covers both outcomes.

## Out of Scope
The match algorithm itself (`_match_deleted_tail` tolerance rules); undo-floor message id mechanics; the broader unowned-surface cleanup (`issues/20261221-010544_replrev007_unowned-public-surfaces.md`).

## Dependencies
- `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` (landed) — the history-replacement lock discipline the reload must now follow.

## Unresolved Questions
- Whether the clean path's own direct slicing (`ctx.conv.history = ctx.conv.history[:cut]`) should also move to `replace_history` in the same change (`Needs confirmation`; the issue only requires the reload branch).

## AI Implementation Instruction
Change only the ambiguous branch's assignment site and decrement placement plus tests. If `replace_history` cannot preserve the exact post-reload state (undo floor), report rather than bypassing the seam.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-012933
- **Related target files**: `scripts/agent/services/undo_service.py`, `scripts/agent/context.py`, `scripts/agent/services/session_restore.py`
