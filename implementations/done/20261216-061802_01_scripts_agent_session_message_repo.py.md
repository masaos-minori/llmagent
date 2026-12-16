## Goal

- Give the repository one private row-building step (working name `_build_message_rows(session_id, entries, *, log_context)`, exact name at implementation) owning role validation, `content` normalization (`None` to `""`), `_tool_calls_json` conversion, and 5-tuple construction for `save()`, `save_many()`, `replace_messages()`, and `save_phase_grouped()`, and close `save_phase_grouped()`'s silent skip by counting and warning before its connection opens (REQ-001 to REQ-004).

## Scope

**Release unit**: failing test + helper extraction + accounting change

## Assumptions

- Verified at HEAD 146f02001 (508 lines): `save()` `:74-112`, `save_many()` `:114-166`, `replace_messages()` `:168-216`, `save_phase_grouped()` `:390-427` (its `SQLiteHelper.open(write_mode=True)` is `:421` and `begin_immediate()` `:424`), `restore_session_image()` `:284-337`, `_INSERT_MESSAGE_SQL` `:23`, `_tool_calls_json` `:42`; each of the four entry points builds the 5-tuple inline today with the identical `content if content is not None else ""` normalization.
- The `sessrev013` fixture migration (procedure `implementations/20261216-044110_07_tests_agent_test_session_message_repo.py.md`) already landed on the test side before this Plan; this file itself is not touched by it, so line numbers here are the execution-time anchors.
- The helper returns `(rows: list[tuple], invalid_roles: tuple[str, ...])` and stays private; its annotation is pinned by mypy (AC-7), with a `MessageRow` type alias allowed (`UNK-01` decided in this commit).
- Commit order is the Plan's Dependency graphing: commit 1 (phase 2) adds the failing test (its message records the failure mode - counter flat, no log); commit 2 (phase 3) is the helper extraction plus the four routings plus the save_phase_grouped accounting in one commit so the suite is green again; commit 3 (phase 4) is the doc prose. Phases 2-3 are Release unit 1 and revert together; phase 1 is baseline capture, phase 5 the gates.
- Verified at HEAD 146f02001: no commits between evidence revision e18fd3440 and HEAD touch the three target files; the entry points are `save()` `:74-112`, `save_many()` `:114-166`, `replace_messages()` `:168-216`, `save_phase_grouped()` `:390-427` (`scripts/agent/session_message_repo.py`, 508 lines); `TurnPersistence._validate_phase_group` is `scripts/agent/turn_persistence.py:130-146` and the boundary-side `user` default `:233`.

## Design decisions

- Each entry point keeps its own decision on `invalid_roles` (new) with byte-identical wordings (REQ-002): `save()` counter + `Invalid role %r; message not saved` or the strict raise `Cannot save message with invalid role {role!r} (strict mode)`; `save_many()` counter + `Persistence skipped: %d messages had invalid roles`; `replace_messages()` counter + per-row `replace_messages: skipping invalid role %r` or the strict raise `Cannot replace messages with invalid role {role!r} (strict mode)`; `save_phase_grouped()` counter + the same aggregate warning shape as `save_many()` (`UNK-02`: prefer the exact shared wording; the new test asserts the substring `invalid roles`).
- `save_phase_grouped()` filters, counts, and warns before `SQLiteHelper.open` (REQ-003): the no-connection property of `test_all_invalid_roles_returns_without_write` (`tests/agent/test_session_message_repo.py:1014-1018`) and the single `begin_immediate` all-or-none transaction stay.
- The `_memory_injected` / `_ephemeral` filter stays in `replace_messages()`, first and uncounted; the helper never references those keys (REQ-004, AC-3). The accounting consequence for invalid+ephemeral overlap rows (counted - uncounted, still not written) is recorded in the helper or module docstring (AC-4).
- The `user` default-role rule stays confined to `replace_messages()`; the helper docstring states the rule and that `stat_skipped_invalid_role` counts invalid-role skips only (REQ-005: `LLMMessage` requires `role` per `scripts/shared/types.py:19-20`).

## Alternatives considered

- Include `restore_session_image()` (`:284-337`) in the helper: rejected - trusted re-inserted rows with explicit ids through `_INSERT_MESSAGE_SQL_WITH_IDS` and no role validation are a different contract (Plan Design decision 2).
- Pull the `LLMMessage` dict mapping (with its ephemeral flags) into the helper: rejected - it would leak the ephemeral rule into `save()` paths.
- Validate roles before the ephemeral filter in `replace_messages()`: rejected - it would need the flag threaded through the helper, re-opening the forbidden leak (Plan Design decision 3).

## Implementation

### Target file
`scripts/agent/session_message_repo.py`

### Procedure

1. In commit 2 (Plan phase 3): add the private helper; route `save()` (`:74-112`), `save_many()` (`:114-166`), `replace_messages()` (`:168-216`), and `save_phase_grouped()` (`:390-427`) through it; delete the four inline 5-tuple blocks; add the counter-plus-warning block to `save_phase_grouped()` ahead of `SQLiteHelper.open` (`:421`).
2. Write the default-role and counter-scope sentences plus the REQ-004 accounting consequence into the helper/module docstring; decide `UNK-01` (name/alias) and `UNK-02` (warning wording) here and report both.
3. Run `uv run pytest tests/agent/test_session_message_repo.py -q` (execution-time baseline + 1 - commit 1's failing test now passes) plus the boundary suites (`tests/agent/test_turn_persistence.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_undo_db_memory_parity.py`).

### Method

- Within-class extraction: every public signature, return contract, transaction shape, strict-mode semantics, and log wording is preserved; the only behavior delta is `save_phase_grouped()` gaining counter + log (the finding, pinned failing-first by commit 1).

### Details

- `replace_messages()` maps its `LLMMessage` dicts to the helper's 4-tuple shape (`role, content, tool_calls, tool_call_id`) after the ephemeral/memory-injected filter; its `role = msg.get("role", "user")` default stays at that mapping.
- The module shrinks slightly (four inline tuple blocks - one helper); `tools/check_module_size.py` headroom is reported at the gate.

## Compatibility considerations

- `TurnPersistence` consumers pre-validate groups at `scripts/agent/turn_persistence.py:130-146`, so turn callers never reach the new warning; non-turn callers gain a log line and counter movement no test forbids (REQ-002, cliplc010 D2).
- `scripts/agent/turn_persistence.py` and `scripts/agent/session.py` stay out of the diff (AC-5, AC-7 no-edit gate).

## Security considerations

- No new surface; dropped-row writes become observable through the counter and the warning, closing the invisible-drop hole.

## Rollback considerations

- Commit 2 reverts only together with commit 1 (Release unit 1 bottom-up): reverting the extraction alone leaves the pinned suite against four inline variants and the failing test red again.

## Validation plan

- `rg -n "_INSERT_MESSAGE_SQL" scripts/agent/session_message_repo.py`: the SQL constants plus call sites only; no entry-point body builds a 5-tuple inline; `restore_session_image()` still uses `_INSERT_MESSAGE_SQL_WITH_IDS` (AC-1).
- `uv run pytest tests/agent/test_session_message_repo.py -k "all_invalid_roles" -q`: passes with counting before the connection (REQ-003).
- Diff review: the ephemeral filter exists only in `replace_messages()` and the helper has no `_ephemeral` / `_memory_injected` reference (AC-3).
- `uv run ruff check scripts/agent` and `uv run mypy scripts/agent`: green with the helper fully annotated (AC-7).

## Completion criteria

- One private step builds every insert row of the four entry points; every invalid-role skip moves `stat_skipped_invalid_role` and logs, and the docstrings state the default-role and counter-scope rules (REQ-001 to REQ-005; AC-1 to AC-4).

## Out of Scope

- `TurnPersistence._validate_phase_group` and the boundary `user` default at `scripts/agent/turn_persistence.py:233` (read-only), `restore_session_image()`, the valid-role set definition, and `strict_mode` configuration.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extract the private helper, route the four entry points, add the save_phase_grouped accounting and the docstring rules in commit 2 | Completed | — | 2026-12-16 | REQ-001 to REQ-005; commit 1d9068ba5; Plan step 3; UNK-01/UNK-02 decided |
| 2 | Run the repo suite at baseline + 1 and the boundary suites; decide UNK-01/UNK-02 | Completed | — | 2026-12-16 | repo suite 80, -k all_invalid_roles 2, boundary 133; ruff/mypy green; AC-1/AC-3 rg clean |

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
- **Requirement ID**: REQ-001 to REQ-005
- **Source issue**: issues/20261214-111826_sessrev002_single-owner-message-writes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-184155_sessrev002_single-owner-message-writes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-061802
- **Related target files**: `scripts/agent/session_message_repo.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 3aafab2ae: all Assumptions anchors byte-identical (`save()` `:74-112`, `save_many()` `:114-166`, `replace_messages()` `:168-216`, `save_phase_grouped()` `:390-427` with `open` `:421` and `begin_immediate()` `:424`, `restore_session_image()` `:284-337`, `_INSERT_MESSAGE_SQL` `:23`, `_tool_calls_json` `:42`, 508 lines) - no drift annotation needed. Plan step 1 facts confirmed: `TurnPersistence._validate_phase_group` `scripts/agent/turn_persistence.py:130-146` pre-validates turn groups and the boundary `user` default is `:233`; baselines re-captured (repo suite 79, boundary suites 27/6/63/12/18/7 = 133, tests/agent 5770).
- Executed in commit 1d9068ba5: `_build_message_rows(self, session_id: int, entries: Sequence[tuple[str, str | None, object | None, str | None]]) -> tuple[list[MessageRow], tuple[str, ...]]` added after `__init__`; the four entry points routed; the four inline 5-tuple blocks deleted. UNK-01 outcome: the `log_context` parameter was dropped (REQ-002 byte-identical wordings require each entry point to own its log) and a `MessageRow` alias was added beside the `SessionImageRow` alias (module precedent). UNK-02 outcome: `save_phase_grouped()` reuses the exact `save_many()` wording "Persistence skipped: %d messages had invalid roles"; the new test asserts the substring `invalid roles`.
- One deliberate behavior delta beyond the warning: `replace_messages()` previously skipped invalid roles without incrementing `stat_skipped_invalid_role` (the gap in the four variants); it now increments per skipped row, and the strict raise still fires before any counter move or log - no test pinned the flat counter (`stat_skipped_invalid_role` appears in the suite only at `:198`, `:209`, `:235`, all `save`/`save_many` pins).
- Gates in the commit: repo suite 80 passed (79 + commit 1's test); `-k "all_invalid_roles"` 2 passed (no-connection property kept - filtering and counting run before `SQLiteHelper.open`); boundary suites 133 passed; ruff/format/mypy green; AC-1 - `rg -n "_INSERT_MESSAGE_SQL"` shows the constants plus the four routed call sites, `restore_session_image()` untouched on `_INSERT_MESSAGE_SQL_WITH_IDS`; AC-3 - the ephemeral keys match only in `replace_messages()`'s filter code and the module docstring, the helper body and docstring are key-free (the REQ-004 consequence sentence was moved to the module docstring for this reason); `scripts/agent/turn_persistence.py` and `scripts/agent/session.py` absent from the diff. Full gates Pass at base 3aafab2aeda9942b5888d529c068e228b07597ef; `check_module_size` ALL OK (module 546 lines, under the byte cap).
