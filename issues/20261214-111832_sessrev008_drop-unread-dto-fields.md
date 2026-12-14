# Delete the session-pipeline DTO fields nothing reads

## Priority
Low

## Summary
`SessionRestoreResult.n_messages` and `SessionTransitionSnapshot.correlation_id` are written but never read by production code. `n_messages` duplicates `fetched` by definition, and `correlation_id` duplicates what `refresh_session_correlation()` recomputes. Delete both, or state why each must stay.

## Background
- `SessionRestoreResult` (`scripts/agent/services/models.py`) documents "`n_messages` mirrors `fetched`" and is constructed in `scripts/agent/services/session_restore.py` where the restore outcome is built. Its production consumer is `scripts/agent/commands/cmd_session.py`'s `_load_session()`, which prints `session_id`, `fetched`, `synthesized`, `dropped` and `restored`. Repository search finds `n_messages` read only inside `tests/agent/test_session_restore.py`, including an assertion that `r.n_messages == r.fetched`.
- `SessionTransitionSnapshot` (`scripts/agent/services/session_transition.py`) carries `correlation_id`, set in `_capture()` as the session id string or `None`. `_rollback()` restores history, `undo_floor`, identity, and every `stats` field, then calls `_refresh_correlation()`; it never reads `snapshot.correlation_id`. `_refresh_correlation()` delegates to `refresh_session_correlation()`, which performs the same `str(session_id)` encoding from the live session.
(Explicit in code, Confidence: High.)

## Problem
Both fields create a second place that must agree with an existing rule:
- `n_messages` is a second name for an already-reported count. Keeping it means every change to what "messages restored" means has to be applied twice, and a test exists whose only purpose is to assert the two stay equal.
- `correlation_id` captures a value the transition never puts back. A reader of `_rollback()` can conclude the MCP correlation id is restored from the snapshot, when in fact it is recomputed from the restored identity — the opposite of the snapshot model's stated purpose ("Immutable copy of every field a transition commit changes").
Both fields also mislead the generated reference index into presenting them as part of the session contract.

## Reason for Change
The transition model and the restore result model are the interfaces other session work builds on. Removing fields that only their own tests read makes "what a transition snapshots" mean exactly what `_rollback()` restores, which matters while the transition and stats work (`sessrev006`, `sessrev007`) is being changed.

## Implementation Intent
A snapshot type's fields are the set the rollback restores; a result DTO's fields are the set a caller consumes. Delete the two fields and the assertions that only test their equality, and let `SessionTransitionSnapshot` describe only what `_capture()` captures and `_rollback()` puts back.

## Target Files or Areas
- `scripts/agent/services/models.py`
- `scripts/agent/services/session_restore.py`
- `scripts/agent/services/session_transition.py`
- `scripts/agent/commands/cmd_session.py`
- `tests/agent/test_session_restore.py`

## Required Changes
- Remove `SessionRestoreResult.n_messages`, its construction, and the tests that assert it mirrors `fetched`.
- Remove `SessionTransitionSnapshot.correlation_id` and its assignment in `_capture()`.
- Update the two dataclass docstrings so they describe the remaining fields.
- Regenerate the reference index rows that list these dataclasses.

## Constraints
- `tests/agent/test_session_restore.py` uses `n_messages` in several assertions; replace those assertions with `fetched` rather than deleting coverage of the counts.
- The transition's rollback ordering (history, `undo_floor`, identity, stats, then correlation refresh) must stay in the same order; only the unread field is removed.
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` documents the transition snapshot; keep it consistent.

## Acceptance Criteria
- `SessionRestoreResult` has no `n_messages` attribute and no code assigns it.
- `SessionTransitionSnapshot` has no `correlation_id` attribute.
- No assertion in `tests/agent/test_session_restore.py` compares two names for the same count.
- `SessionTransitionSnapshot`'s docstring and `_rollback()` agree on what is snapshotted.

## Testing Expectations
- Behavior-preserving deletion: `uv run pytest tests/agent/test_session_restore.py tests/agent/services/test_session_transition.py tests/agent/commands/test_agent_cmd_session.py` unchanged in outcome.
- `uv run mypy scripts/agent` catches any remaining read of a removed field.
- Regenerate and check the generated reference index with `tools/generate_reference_table.py`.

## Documentation Impact
Update required: the dataclass rows in the generated subpackage index, and the sentence in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` that lists what a transition snapshots. Do not add field tables.

## Out of Scope
- Fields a previous cycle explicitly decided to keep as orphans: `SessionPersistenceSnapshot.history` and `turn_id`, and the memory-finalization state on `AgentSession` — see `implementations/done/20261204-233016_63_scripts_agent_session_persister.py.md`.
- `SessionStatsSnapshot`'s field set (owned by `issues/20261214-111831_sessrev007_reset-all-session-counters.md`).
- Adding new fields to the transition snapshot.

## Dependencies
- `issues/20261214-111830_sessrev006_move-session-stat-helpers.md` (blocks): the stats-related fields of `SessionTransitionSnapshot` are being reworked there, so this deletion should not run concurrently in the same file.

## Unresolved Questions
- Needs confirmation: whether `n_messages` is cited by any external documentation or export tooling as the name of "messages restored". Search `docs/` for the field name before deleting it.

## AI Implementation Instruction
Delete only the two fields and their construction/assertions; do not rename or repurpose them. Keep every other count (`fetched`, `synthesized`, `dropped`, `restored`) and the rollback order intact. Replace, rather than drop, the tests that assert the removed equality. Report if a documentation page cites either field name.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111832
- **Related target files**: `scripts/agent/services/models.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/test_session_restore.py`
