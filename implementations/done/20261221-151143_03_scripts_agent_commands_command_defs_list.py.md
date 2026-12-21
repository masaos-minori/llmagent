## Goal

Set the `/undo` `CommandDef.is_async` flag to `True` so the registry fail-fast invariant holds for the async `_cmd_undo` handler (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 3 of `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`. One file is modified: this module, one metadata flag.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): the `/undo` `CommandDef` is `scripts/agent/commands/command_defs_list.py:68-74` with `is_async=False` at `:71`; the fail-fast check is `scripts/agent/commands/registry.py:78-84`; confirmed.

## Design decisions

- Single flag change; no other def is touched.

## Alternatives considered

- N/A: metadata flag, no alternative.

## Implementation
### Target file
`scripts/agent/commands/command_defs_list.py`

### Procedure

`is_async=False` (`:71`) becomes `is_async=True` for the `/undo` def (REQ-003), in the same commit as the async `_cmd_undo` handler (plan Step 2) so the fail-fast never sees a mismatch.

### Method

One literal change.

### Details

- Registry construction with the flag is exercised by the cmd-context tests (AC-4).

## Compatibility considerations

- No other consumer reads `is_async` besides the registry validation and dispatch.

## Security considerations

- N/A: no trust boundary or config change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Registry construction | `uv run pytest tests/agent/commands/test_agent_cmd_context.py` | Passes with `is_async=True` |
| Gates | `uv run python tools/run_validation_gates.py` | ruff reports no finding |

## Completion criteria

- The `/undo` def declares `is_async=True` and the registry construction passes (REQ-003, AC-4).

## Out of Scope

- The handler conversion (row 2); the def's other fields.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Set `/undo` `is_async=True` per Procedure (REQ-003) | Completed | 20261221-171049 | 20261221-171049 | Files changed: `scripts/agent/commands/command_defs_list.py` — `/undo` `CommandDef.is_async` `False` → `True` (`:71`), one field, no other change. Citation re-verified at HEAD `376b6c5e8` before the edit. Landed with the row 2 handler change (same commit group). |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-171049 | 20261221-171049 | Gates fast mode Pass (same run as rows 2/5; `generate_reference_table.py --check` drift recorded until plan row 6, same change set). Registry consistency/dispatch files 22 passed: the fail-fast (`registry.py:78-84`) accepts the coroutine handler with `is_async=True`, and the mismatch-raises lock holds (AC-4). Red-first verified with the row 2 handler stashed (sync handler + `is_async=True` fails the locks); plan-batch end full suite (20261221-172733): 20278 passed / 1 skipped; the only failure `tests/agent/test_turn_persistence.py::TestOffloadedWrites::test_locked_write_does_not_stall_event_loop` is timing-bound and passed 3/3 isolated — classified flaky, not caused by this change set; diff-cover 100% (0 missed of 6 changed lines). |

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
- **Related target files**: `scripts/agent/commands/command_defs_list.py`
