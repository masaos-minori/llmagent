# Give the message-role guard and insert-row construction one owner in `SessionMessageRepository`

## Priority
Medium

## Summary
`SessionMessageRepository.save()`, `save_many()`, `replace_messages()` and `save_phase_grouped()` each re-implement the same two steps — validate the role against `self._valid_roles` and build the `(session_id, role, content, tool_calls_json, tool_call_id)` insert tuple — with different accounting. Consolidate them behind one private row-building step so a skipped write is reported the same way by every entry point.

## Background
The strict-turn-persistence work (`plans/done/20261126-211240_cliplc010_strict-turn-persistence.md`, status In Progress) already moved *pre-write phase-group validation* to `TurnPersistence` and made the repository write methods return the inserted-row count. That plan deliberately preserved the repository's non-strict skip-and-warn contract for non-turn callers (decision D2). What it did not touch is where the role check and the insert-tuple construction live, or how a skipped row is accounted for inside the repository.
(Explicit in code, Confidence: High.)

## Problem
The four entry points express the same rule differently:
- `save()` counts a skipped row in `stat_skipped_invalid_role` and logs `Invalid role %r; message not saved`; under `strict_mode` it raises.
- `save_many()` filters the group through `if role in self._valid_roles`, adds the filtered count to `stat_skipped_invalid_role`, and logs a single aggregate warning.
- `replace_messages()` reads `role` with `msg.get("role", "user")`, raises under `strict_mode` with a different message, and logs a per-row warning; it also skips rows carrying `_memory_injected` or `_ephemeral`, a filter no other entry point applies.
- `save_phase_grouped()` filters invalid roles silently: no `stat_skipped_invalid_role` increment and no log, even though its docstring states "Invalid roles are skipped" and it returns a row count the caller compares against the group size.

Consequence: for a phase-group write from a non-turn caller, a dropped row is indistinguishable from a group that legitimately contained fewer rows — the skipped-row counter stays flat, nothing is logged, and only the return value differs. `replace_messages()` is the only place that reads a `user` default role, so the "which role is assumed when one is missing" rule has a single owner that the others do not share.

## Reason for Change
The strict-turn-persistence work is still open, and its inserted-count comparison makes the repository's row counts part of the turn-persistence contract. Building the row/role validation into one internal step now keeps that comparison honest for non-turn callers too, and prevents a fifth entry point from copying one of the four variants.

## Implementation Intent
One private step owns: role validation (including the default-role question), the ephemeral/memory-injected skip rule, and the insert-tuple construction, returning the rows to write plus the number skipped. Each public entry point keeps its own transaction shape (`executemany` versus `begin_immediate`), its own strict-mode behavior, and its own return value; only the shared step is unified. `stat_skipped_invalid_role` becomes the single skipped-row account for every entry point.

## Target Files or Areas
- `scripts/agent/session_message_repo.py`
- `tests/agent/test_session_message_repo.py`
- `scripts/agent/turn_persistence.py` (read-only: verify the boundary's pre-write validation is unaffected)

## Required Changes
- Extract the shared role validation and insert-tuple construction into one private helper used by `save()`, `save_many()`, `replace_messages()` and `save_phase_grouped()`.
- Make `save_phase_grouped()` account for skipped rows the same way `save_many()` does (counter plus warning).
- Decide and record whether `replace_messages()`'s `user` default role is a rule the other entry points should also apply.
- Keep the `_memory_injected` / `_ephemeral` filter behavior of `replace_messages()` unchanged, and state whether it belongs in the shared step or stays entry-point specific.

## Constraints
- The non-strict skip-and-warn contract is pinned by `tests/agent/test_session_message_repo.py` and by decision D2 of `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md`; it must not be tightened silently.
- `save_phase_grouped()` must keep its single `begin_immediate` transaction and its all-or-none behavior (AC-005 of that plan).
- The strict-mode raise behavior and its message wording are asserted by existing tests; wording changes need a test update in the same change.
- `replace_messages()`'s "nothing persisted returns `None`" contract is pinned and must stay.

## Acceptance Criteria
- One private helper produces every `session_messages` insert row; no public entry point builds the tuple inline.
- A role rejected by any entry point increments `stat_skipped_invalid_role` and produces a log line.
- `save()`, `save_many()`, `replace_messages()` and `save_phase_grouped()` keep their documented return values.
- The default-role rule is stated in the module docstring or the helper's docstring.

## Testing Expectations
- Extend `tests/agent/test_session_message_repo.py`: a `save_phase_grouped()` group containing one invalid role asserts the skipped counter and the warning, in addition to the returned row count.
- Keep the pinned skip-and-warn and `replace_messages` return-contract tests green.
- `uv run pytest tests/agent/test_session_message_repo.py tests/agent/test_turn_persistence.py tests/agent/test_regression_undo_artifact.py`, then the full suite.
- `uv run ruff check scripts/agent` and `uv run mypy scripts/agent`.

## Documentation Impact
Update required: `docs/23_agent/agent_09_01_data-layer-session-db.md` should state the skipped-row accounting rule and the default-role rule as repository behavior. Describe the policy, not a per-method handling table. Regenerate the reference index if the private helper changes any listed signature.

## Out of Scope
- `TurnPersistence`'s pre-write group validation and compensation status (owned by the open strict-turn-persistence plan).
- `MessageRoleConfig` and the definition of the valid-role set.
- Adding new entry points or changing `strict_mode` configuration.

## Dependencies
- `plans/done/20261126-211240_cliplc010_strict-turn-persistence.md` (In Progress) — this issue depends on its completed inserted-count rows of `scripts/agent/session_message_repo.py` and must be re-verified against current source after that plan closes, because its pre-write validation may already reject the invalid-role group this issue covers for the turn path.

## Unresolved Questions
- Needs confirmation: whether `save_phase_grouped()`'s silent skip is an intentional AC-005 design (the group is validated by the boundary first, so a skipped row signals a caller bug) or an oversight. Check `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` and the strict-turn-persistence plan decisions before choosing between "report it" and "raise it".
- Needs confirmation: whether the `user` default role in `replace_messages()` is required by the compression path (`HistoryManager` snapshots may omit `role`), which decides if the rule belongs in the shared step.

## AI Implementation Instruction
Refactor inside `SessionMessageRepository` only; do not change `TurnPersistence`, the valid-role source, or `strict_mode` semantics. Preserve every public signature and return contract. Land the skipped-row accounting change for `save_phase_grouped()` with a test that fails before the change. If the silent skip turns out to be a documented decision, record that in the module docstring instead of changing behavior, and report it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111826
- **Related target files**: `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`, `scripts/agent/turn_persistence.py`
