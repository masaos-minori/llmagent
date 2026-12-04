## Goal

Replace the local record shapes with the contract shape so no shape has a local copy.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 07): Modify: the approval, request, execution, and readiness record shapes are replaced by the contract shape.

## Assumptions

- Naming decisions are taken by Plan `auditsql004`, which is frozen; this row applies them and does not rename a field, so the assertions that name a field are moved as a unit.

## Design decisions

- The shape cannot have a local copy; `ToolApprovalEvent` is a definition, not an exception.

## Alternatives considered

N/A: a local shape copy is what the Plan removes.

## Implementation
### Target file
`scripts/agent/shared/models.py`

### Procedure
Replace the approval, request, execution, and readiness record shapes with the contract shape.

### Method
Read the shape from the contract defined by Plan `auditsql002`; keep field names as the contract decides them.

### Details
`ToolApprovalEvent` currently carries both `task_linkage` and `turn_id`; the assertions that name a field move to `tests/agent/test_audit_log_format.py` as a unit (Plan row 40, covered by this document).



## Compatibility considerations

The shape is read across the `agent` layer; consumers read fields through the definition, so no field rename belongs to this row.

## Security considerations

N/A: record shape only.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_audit_log_format.py -q`.
- Full validation per `rules/toolchain.md`; migrated assertions are `contract` tests against the closed vocabularies.
- Test scope covered by row 40 of the frozen table: `tests/agent/test_audit_log_format.py` — — Assert the contract shape for approval, request, execution, and readiness records; move the field-meaning assertions, do not delete them. Run `uv run pytest tests/agent/test_audit_log_format.py -q`. Run `uv run pytest tests/agent/test_audit_log_format.py -q`.

## Completion criteria

No local record shape remains in this module and the moved assertions pass without weakening.

## Out of Scope

Field naming owned by Plan `auditsql004`; the emission sites in Phase 5 rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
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
- **Requirement ID**: REQ-005 (one record shape), REQ-007 (field meanings, no `ts` on single-source events)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/shared/models.py`
