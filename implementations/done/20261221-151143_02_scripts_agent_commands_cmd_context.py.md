## Goal

Make `_ContextMixin._cmd_undo` async and await the service call so the async `undo_last_turn` conversion (plan Step 1) keeps the caller chain valid (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 2 of `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`. One file is modified: this module, one handler. Its test row (`tests/agent/commands/test_agent_cmd_context.py`) fails companion condition 2 — named in `Related Tests` of two Plan rows (this row and row 3) — so it has its own procedure document (seq 05), not a companion here.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `_cmd_undo` is `scripts/agent/commands/cmd_context.py:153-175` (sync), the service call is at `:161`, the lazy import at `:155-157`; confirmed.
- The registry dispatches coroutine handlers via `_invoke_handler` (`scripts/agent/commands/registry.py:114,122`; corrected citation in the Plan this cycle), so an async handler is supported without further change (AC-4).
- Overlap judgment with cmdrev004 (from the Plan Assumptions): cmdrev004 touches `_cmd_history` only (`:191`); no shared statement with this row; either order is safe.

## Design decisions

- Minimal conversion: only the handler keyword and the awaited call change; output-writing logic and the `UndoReloadError` handling stay as is.

## Alternatives considered

- N/A: single-handler conversion, no alternative route.

## Implementation
### Target file
`scripts/agent/commands/cmd_context.py`

### Procedure

`def _cmd_undo(self) -> None` (`:153`) becomes `async def` and `undo_last_turn(self._ctx)` (`:161`) becomes `await undo_last_turn(self._ctx)` (REQ-003). No other change.

### Method

One keyword change and one `await`; the handler is already reached through the coroutine-dispatch path once `command_defs_list.py` sets `is_async=True` (plan Step 2, same step).

### Details

- The registry fail-fast (`scripts/agent/commands/registry.py:78-84`) must see `is_async=True` for this handler in the same commit as the flag change.

## Compatibility considerations

- The dispatcher already awaits coroutine handlers for other commands (`/clear`, `/compact`, `scripts/agent/commands/cmd_context.py:132`); no dispatcher change.
- The behavior locks run through the converted call and patch sites in the row 5 document (`tests/agent/commands/test_agent_cmd_context.py`, own procedure document, seq 04; REQ-005, AC-3, AC-4).

## Security considerations

- N/A: no trust boundary or config change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Converted module (behavior locks) | `uv run pytest tests/agent/commands/test_agent_cmd_context.py` | Identical asserted outcomes |
| Gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding |

## Completion criteria

- `_cmd_undo` is a coroutine handler matching `CommandDef.is_async=True`, and the cmd-context behavior locks pass unchanged (REQ-003, REQ-005, AC-3, AC-4).

## Out of Scope

- The `/undo` flag itself (row 3); output-writing logic; other command handlers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Make `_cmd_undo` async and await the service call per Procedure (REQ-003) | Completed | 20261221-171049 | 20261221-171049 | Files changed: `scripts/agent/commands/cmd_context.py` — `def _cmd_undo` → `async def _cmd_undo` (`:153`), `result = undo_last_turn(self._ctx)` → `await undo_last_turn(self._ctx)` (`:161`). No other change; landed with the row 3 flag change and the row 1 service conversion. Citation re-verified at HEAD `376b6c5e8` before the edit. |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-171049 | 20261221-171049 | Gates fast mode Pass (module size, mock patch targets, docstrings, metadata field policy, ADR checks, test taxonomy, ruff format/check), except `generate_reference_table.py --check`, which reports drift on the `undo_last_turn`/`_cmd_undo` rows until plan row 6 (procedure document 06) regenerates the guarded block — same change set, recorded not bypassed. `tests/agent/commands/test_agent_cmd_context.py` 67 passed with identical assertions (behavior locks); registry consistency/dispatch files 22 passed (`is_async=True` fail-fast sees the coroutine handler; AC-4). Red-first verified: with rows 2/3 stashed the converted file failed 12 TestCmdUndo tests, green after. Plan-batch end full suite (20261221-172733): 20278 passed / 1 skipped; the only failure `tests/agent/test_turn_persistence.py::TestOffloadedWrites::test_locked_write_does_not_stall_event_loop` is timing-bound and passed 3/3 isolated — classified flaky, not caused by this change set; diff-cover 100% (0 missed of 6 changed lines). |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/20261221-012933_sessrev003_undo-ambiguous-path-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-151143
- **Related target files**: `scripts/agent/commands/cmd_context.py`
