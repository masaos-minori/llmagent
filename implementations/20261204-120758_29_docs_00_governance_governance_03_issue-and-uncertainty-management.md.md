## Goal

File the Needs Confirmation items for the reconciliation details.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 29): Modify: file the Needs Confirmation items for the reconciliation details that remain undecided.

## Assumptions

- `UNK-06` is open: what counts as evidence that a write landed when the Writer is unavailable, and how a human reconciles it, is the item to file; `not_reconcilable` and `reconciler_failed` codes exist without an audit-side rule.
- `docs/00_index.md` MCP known-issues row maps the governance doc.
- In `docs/00_governance/governance_03_issue-and-uncertainty-management.md` `NC-004` is open at line 406 for the audit query interface, and `SHARED-009` is recorded at line 294: the Writer and `audit.sqlite` are not implemented.

## Design decisions

- The governance doc is the inventory of unconfirmed claims and the docs gate reads it; shared row with Plan `auditsql003` row 59, which updates the `NC-004` evidence, so only the new items belong here.

## Alternatives considered

N/A: closing `NC-004` would decide a question owned by Plan `auditsql005`.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
Add the Needs Confirmation entries for the reconciliation evidence rule; do not close `NC-004`.

### Method
Register each item with its evidence gap and the resolution path per `rules/workflow-lifecycle.md`.

### Details
Lightweight docs row.



## Compatibility considerations

Read by the docs consistency gate for stale claims and NC markers.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs: pass, no stale claim, no unregistered NC marker.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The reconciliation items are registered in the governance doc and `NC-004` stays open.

## Out of Scope

The `NC-004` evidence update owned by Plan `auditsql003` row 59; the query interface owned by Plan `auditsql005`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add the Needs Confirmation entries per Procedure | Pending | — | — | |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Pending | — | — | |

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
- **Requirement ID**: REQ-012; AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
