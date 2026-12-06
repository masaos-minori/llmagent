## Goal

Migrate the emitter to the client and stop putting a turn ID in `task_id`.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 14): Modify: emit through the client; `task_id` stops receiving a turn ID.

## Assumptions

- Field meanings are decided by Plan `auditsql004` (frozen); this row applies them at the emission site.

## Design decisions

- Single-source events must not carry `ts`; `task_id` and `turn_id` are distinct fields.

## Alternatives considered

N/A: the emitter writing its own shape is what the Plan removes.

## Implementation
### Target file
`scripts/agent/audit_event_emitter.py`

### Procedure
Emit through the client; assign `turn_id` to the turn field, not `task_id`.

### Method
Replace the `audit_logger` writes at lines 71-73 and 135-139 with the client append, using the contract shape of Plan row 7.

### Details
Lines 77 and 88 currently put `current_turn_id` in `task_id`; the field-meaning assertions are asserted in `tests/agent/test_audit_log_format.py` as a unit.



## Compatibility considerations

119 internal importers read the emitter; the shape move is asserted, not renamed here.

## Security considerations

Fail-closed: an unavailable state replaces the silent write.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_audit_log_format.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope covered by row 40 of the frozen table: `tests/agent/test_audit_log_format.py` — — Assert the field meanings after migration: task_id is the task, turn_id is the turn, no ts on single-source events. Run `uv run pytest tests/agent/test_audit_log_format.py -q`. Run `uv run pytest tests/agent/test_audit_log_format.py -q`.

## Completion criteria

The emitter has no `audit_logger` write and the moved assertions pass.

## Out of Scope

Vocabulary naming owned by Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/audit_event_emitter.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_audit_log_format.py: 32 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-005 (one record shape), REQ-007 (field meanings), REQ-008 (single-source events carry no `ts`)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/audit_event_emitter.py`
