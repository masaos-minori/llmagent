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

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. Both fields are confirmed write-only in production; one test-file target row is missing from the issue and the real file-sharing dependency is `sessrev007`, not `sessrev006`.

- `SessionRestoreResult` confirmed at `scripts/agent/services/models.py:128-142` (docstring "``n_messages`` mirrors ``fetched``" at `:133-134`, field at `:138`); constructed once at `scripts/agent/services/session_restore.py:247-254` with `n_messages=len(messages)` and `fetched=len(messages)` — identical expressions, so "duplicates by definition" is exact. The production consumer `cmd_session.py::_load_session` prints only `session_id`, `fetched`, `synthesized`, `dropped`, `restored` (`:548-550`); `rg n_messages scripts/` finds no production read outside the construction.
- `correlation_id` confirmed: defined `scripts/agent/services/session_transition.py:63`, assigned `:75` (`None if session_id is None else str(session_id)`), and read nowhere — `_rollback()` (`:197-208`) restores history, `undo_floor`, identity and all `stats` fields, then calls `_refresh_correlation()` (`:80-83`), which recomputes from the live session via `refresh_session_correlation()`. No test references `SessionTransitionSnapshot` directly (constructed only inside `_capture()`), so the deletion needs no test rewrite on the transition side.
- Omission (missing test target): `tests/agent/commands/test_agent_cmd_session.py:390-392` **constructs** `SessionRestoreResult(session_id=7, n_messages=9, ...)`; removing the field breaks this test with an unexpected-keyword error. The file is absent from Target Files but must be updated, and it is already a shared row of `sessrev003` (patch targets) and `sessrev004` (dict fixtures -> DTO), so the three plans must sequence edits to it explicitly.
- Test sites to replace confirmed in `tests/agent/test_session_restore.py`: `:70` (`state.result.n_messages == 1`), `:166-170` (`test_n_messages_reflects_fetched_count`), `:573` (`r.n_messages == r.fetched` inside `test_plain_rows_are_fetched_and_restored_only`, which already asserts `(fetched, synthesized, dropped, restored)` — replacing the last line with the existing `fetched` value preserves coverage).
- Name-collision caution: `ExportResult.n_messages` (`models.py:362`), `io_ports.py::write_file(n_messages)` and `export_formatter.write_export(..., n_messages, ...)` are a separate, live export API — out of scope and must not be renamed.
- Unresolved Question resolved: no documentation cites `SessionRestoreResult.n_messages` — the only `docs/` hit for the name is the unrelated `write_export` row in the generated index (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:184`). The generated index rows for the two dataclasses (`:214`, `:245`) render the class docstrings and regenerate via `tools/generate_reference_table.py`. Real doc row: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44` lists "correlation id" among the snapshotted fields in prose and must drop that item.
- Dependency correction: `sessrev006` touches `session_transition.py` only at the import line (`:29`) — it does not rework `SessionTransitionSnapshot`'s stats fields. The plan's real same-file contention is `sessrev007` (AC-2 reworks `_capture()`/`_rollback()`/the stats set in the same dataclass). Sequence: `sessrev006` -> `sessrev007` -> this deletion, or land this deletion first as a pure-field cleanup; the plans must pick one order for `session_transition.py` rather than leaving "not concurrently" implicit.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111832
- **Related target files**: `scripts/agent/services/models.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/test_session_restore.py`
