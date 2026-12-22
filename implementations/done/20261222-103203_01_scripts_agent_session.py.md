## Goal
Give `AgentSession` the public seam `TurnPersistence` needs while keeping the repository contracts the boundary relies on (`REQ-004`: public seam with repository contracts).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verified in Step 3a: the repository returns the written count from `save`, `save_many`, and `save_phase_grouped`, and `replace_messages` returns `int | None`; the existing `AgentSession.save` and `save_many` drop the value.
- The current-session `replace_messages(messages)` stays unchanged for `scripts/agent/commands/cmd_context.py:231`.
- Plan UNK-05 recommendation applies: widen `save` and `save_many` to `int` instead of adding a second method name.

## Design decisions
- Every new method is a one-to-one delegation with the repository's own return value and no added logic; only `replace_session_messages` (new) differs from the repository by name, because `replace_messages` is taken.
- No guard for a missing session id is added to the new methods: the boundary already rejects a missing `session_id` before writing (`_validate_phase_group`, `_rewrite_with_pre_image_capture`).

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/session.py`

### Procedure
- Change the return annotation of `save` and `save_many` to `int` and return the repository result.
- Add delegating methods `save_phase_grouped(messages)`, `get_valid_roles()`, `capture_session_image(session_id)`, `restore_session_image(session_id, image, undo_floor, marker)`, `delete_messages_from(session_id, marker)`, each returning what the repository returns.
- Add `replace_session_messages(session_id, messages)` (new) delegating to `self._message_repo.replace_messages(session_id, messages)` without the current-session guard, returning `int | None`.

### Method
- Edit the `SessionMessageRepository delegation` block of `scripts/agent/session.py` (`:167-198`); mirror the repository signatures in `scripts/agent/session_message_repo.py` (`:168` `:279` `:303` `:330` `:436` `:473`).
- Import `SessionImage` for the annotations from the module that defines it (it already imports `SessionMessageRepository` from `agent.session_message_repo`).

### Details
- Keep docstrings in the existing one-line `Delegate to the message repo` style; keep `from __future__ import annotations`.
- Module size is 14588 B against the 32768 B gate; the additions are about 1.5 kB.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_agent_session.py tests/agent/test_turn_persistence.py -q`
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts/agent/session.py`, and the fast gates of `rules/toolchain.md`; diff-scoped coverage `--fail-under=90` (the new methods are exercised through `TurnPersistence` once `seq` 02 lands).

## Completion criteria
- `save` and `save_many` return the written count; the six delegating methods and `replace_session_messages` (new) exist with the repository's return types.
- `replace_messages(messages)` is unchanged.

## Out of Scope
- Routing `TurnPersistence` through the seam (`seq` 02) and its tests (`seq` 03).
- Any change to `scripts/agent/session_message_repo.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Widen `save` and `save_many` and add the delegating methods | Completed | 20261222-160731 | 20261222-161009 | Files: scripts/agent/session.py. Added in the seq 02 cycle: the save content parameter widened to str or None to match the repository signature (mypy to_thread arg-type finding); fallout, no caller or test changed. |
| 2 | Run the validation sequence (`rules/toolchain.md`); tests are covered by `seq` 03 | Completed | 20261222-162532 | 20261222-162532 | Step 3e passed (ruff format/check, mypy 707 files, lint-imports 10 kept, bandit, run_validation_gates: all listed gates Pass, 3 gates need a runtime argument). Step 4 targeted run: 195 passed (test_agent_session, test_turn_persistence, test_undo_db_memory_parity, test_regression_undo_artifact, test_session_message_repo); no test change here (pins land in seq 03). Row held In Progress: select_cycle_tests.py --dry-run scoped this cycle to the filtered full suite because the modified procedure .md is invisible to testmon, and batch mode runs the full suite once at the end of the batch. End-of-batch filtered full suite: pytest rc=0, 20273 passed, 1 skipped (156 deselected of 20430 collected) at 20261222-161554; coverage measured at the release-unit end diff-cover run. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (public seam with repository contracts)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/session.py`
