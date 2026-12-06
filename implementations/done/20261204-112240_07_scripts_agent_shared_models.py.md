## Goal

Replace the local record shapes with the contract shape so no shape has a local copy.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 07): Modify: the approval, request, execution, and readiness record shapes are replaced by the contract shape.

## Assumptions

- Naming decisions are taken by Plan `auditsql004`, which is frozen; this row applies them and does not rename a field, so the assertions that name a field are moved as a unit.

## Design decisions

- The shape cannot have a local copy; `ToolApprovalEvent` is a definition, not an exception.

Step 3a findings (re-measured 2026-12-04):

- The module holds three shapes, not four: `ToolApprovalEvent` (approval), `ToolExecEvent`
  (execution), `ApprovalGrant` (grant proof, never serialized as a record). The plan row names
  four shapes; `ApprovalGrant` is not an emitted record shape, so it stays. Recorded as the row's reading.
- Field mapping for non-contract fields was undecided in the plan and docs. Owner decision of
  2026-12-04 (this session, recorded for the governance doc row 59):
  - `DETAILS_ALLOW_LIST` in `scripts/audit_store/events.py` is extended for `tool_exec` with
    `operation_type`, `resource_scope`, `dedup_state`, `execution_snapshot_json`, `artifact_uri`
    and for `tool_approval` with `operation_type`, `resource_scope`, `risk`, `decision`,
    `preview_source`, `fallback_reason`. Non-contract fields are carried as string values.
  - `is_error` maps to `outcome` (`error`/`ok`); `decision` maps to `outcome` where the value fits the
    closed vocabulary (`approved`/`auto` -> `allowed`, `denied`/`plan_blocked` -> `rejected`, `dry_run` keeps
    `outcome=""` and stays as the details key); `mcp_request_id` -> `request_id`, `ts` -> `occurred_at`,
    `error_type` -> `error_code`, `task_linkage` -> `task_id`, `event` -> `event_type` per the normalization map.
  - Path-like or URL-like values are carried as sha256 hex before entering `details_json`; the
    REQ-009 reject itself is unchanged. The `idempotency_key` is carried hashed, never raw.
  - `args_preview` content is replaced by the contract preview keys (`args_preview_length`,
    `args_preview_hash`, `args_preview_truncated`) computed from the masked args.
- Unit execution (user decision of 2026-12-04): this row lands as one unit with the Phase 5 emitter
  rows (14-17) and the Phase 7 test row 40; affected test files whose procedures are not in this batch
  are updated minimally and reported as gaps.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/shared/models.py |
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
- **Requirement ID**: REQ-005 (one record shape), REQ-007 (field meanings, no `ts` on single-source events)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/shared/models.py`
