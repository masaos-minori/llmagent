# Give compressed history one commit owner across the turn path and the compact command

## Priority
Medium

## Summary
History compression is committed through two independent owners: the turn path goes through the compensating `TurnPersistence` boundary with a lock-guarded history swap, while the `/compact` command rewrites session message rows and sets the undo floor directly against `AgentSession`, with no compensation route. One commit helper (or an explicit non-compensating decision) should own both.

## Background
`scripts/agent/commands/cmd_context.py` `_cmd_compact` runs `force_compress`, then calls `ctx.session.replace_messages(ctx.conv.history)` and sets `ctx.conv.undo_floor = len(ctx.conv.history)`, with the in-file comment that this "mirrors the manager path in row 08". The turn path performs the same three operations (compress, rewrite the session message rows, move the undo floor) inside `TurnPersistence`, which records a `CompensationStatus`, restores the pre-rewrite session image on failure, and degrades the session; the in-memory swap goes through `scripts/agent/context.py` `swap_history` from `scripts/agent/conversation_state_manager.py` `handle_history_compression`. `scripts/agent/turn_persistence.py` states the boundary rule that no turn-path component may call `ctx.session.save*` directly (AC-001).

## Problem
A failed `/compact` row rewrite has no compensation route: the in-memory history and the session rows can diverge with no recovery, while the identical turn-path failure is compensated and recorded. The undo-floor rule and the compress-then-rewrite sequence live in two places that must be changed together, and the command path satisfies AC-001 only because it calls a differently named wrapper.

## Reason for Change
Two owners for one commit operation is a correctness gap on failure (no compensation for the command path) and a duplication hazard on success; the file's own "mirrors the manager path" comment shows the duplication is already maintained by hand.

## Implementation Intent
Route command-path compression through the same persistence seam the turn path uses (the boundary created for the turn, or a command-scoped equivalent), extracting one "commit compressed history" helper both call; alternatively, record an explicit owner decision that the command path is intentionally non-compensating and pin that decision in `turn_persistence.py`'s boundary rule text and in a characterization test.

## Target Files or Areas
- `scripts/agent/commands/cmd_context.py` (`_cmd_compact`)
- `scripts/agent/turn_persistence.py` (seam and AC-001 rule text)
- `scripts/agent/conversation_state_manager.py` (`handle_history_compression`, reference path)
- `tests/agent/commands/` compact tests and `tests/agent/test_turn_persistence.py`

## Required Changes
- One commit helper (compress result → session rows → undo floor) shared by both paths, or a recorded decision explaining why they differ.
- `/compact` failure behavior stated and tested: either compensated like the turn path, or explicitly degraded with the degradation reported.
- AC-001 wording updated to name the command path's relationship to the rule.

## Constraints
- `swap_history` stays the only in-memory swap under the conversation lock.
- Compensation record fields unchanged.
- `/undo` semantics (undo floor position after compression) unchanged for both paths.
- Cross-check with the commands-domain review pass before implementing; this finding surfaced in the REPL-runtime pass but its primary target is under `scripts/agent/commands/`.

## Acceptance Criteria
- A failed compact-path row rewrite leaves memory and session rows in a state the shipped decision defines (compensated or degraded), with a test asserting it.
- `rg` for `replace_messages(` shows the command path calling the shared commit helper (or the recorded decision explaining the exemption).
- Existing compact and turn-persistence tests pass.

## Testing Expectations
Targeted pytest on the `/compact` command tests and `tests/agent/test_turn_persistence.py`; add one failure-injection case for the compact path. No full-suite run.

## Documentation Impact
If the CLI/commands documentation describes `/compact` failure behavior, keep it aligned with the chosen outcome. No new documentation page needed.

## Out of Scope
The ambient-boundary contract (issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md); compression algorithm behavior (selection policy, fallback truncation); `/undo` command implementation itself.

## Dependencies
- `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` (landed) — the locked swap this helper must reuse.
- `scripts/agent/turn_persistence.py` AC-001 — the boundary rule whose wording this issue must update.

## Unresolved Questions
- Whether AC-001 is intended to cover the command path (`不明`, boundary owner's reading).
- Whether the owner wants the command path compensating or explicitly degraded.

## AI Implementation Instruction
Land the ownership decision first. If routing through the seam requires a command-scoped boundary factory that the turn path does not use, record it in `turn_persistence.py` rather than duplicating compensation logic in the command. Do not weaken the turn path's existing compensation to reach parity.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-010542
- **Related target files**: `scripts/agent/commands/cmd_context.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`
