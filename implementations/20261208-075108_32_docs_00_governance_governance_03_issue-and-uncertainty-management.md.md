## Goal
- Resolve `NC-004` with the resolution reference to the query interface, following the removal convention of the uncertainty document (REQ-010; AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: the `NC-004` entry at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:265`.

## Assumptions
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md:230` states that a resolved item is removed from the active inventory, not kept with a closed-out status, so the change is the entry's removal plus the resolution reference where the document records resolutions.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md:551` requires implementation evidence before a design-vs-code conflict is closed, so this row lands after the query interface exists in `scripts/audit_store/maintenance_query.py` (row 10) and its tests pass; a documentation-only edit cannot close it.
- The entry's Resolution Target is the decision recorded in ADR-006 Decision item 14, so the resolution reference must name that decision, not this Plan.
- Identifiers are append-only (`docs/00_governance/governance_01_documentation-policy.md:374`), so removing the entry does not renumber the list.
- Cross-plan overlap: this document is also a docs target of the executed retention Plan (id `auditops001`); re-read before writing.

## Design decisions
- The documents that cite `NC-004` as open are updated in the same change (rows 29 and 31), so no citation points at a removed entry.

## Alternatives considered
- Keeping the entry with a closed status: rejected by the document's own removal rule.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Remove the `NC-004` entry at line 265 and record the resolution reference: the query interface defined by `docs/41_db/db_10_audit_store.md` (row 26) and the decision at ADR-006 Decision item 14.

### Method
- N/A: documentation change.

### Details
- Keep the entry's fields in the resolution reference only where the document's convention records them; do not restate the issue text.

## Compatibility considerations
- `docs checkers for the governance domain` (`rules/tool-gates.md`); `tools/check_workitem_traceability.py` reports an unregistered Needs-Confirmation marker, so no new marker is introduced here.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit; rows 29 and 31 must be reverted with it.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Static | `uv run python tools/run_validation_gates.py` | Pass |
| Docs gates | Static | `uv run python tools/check_docs_consistency.py --domain governance` | Pass |

## Completion criteria
- `NC-004` no longer appears in the active inventory, the resolution reference names the query interface and ADR-006 Decision item 14, and no remaining document cites it as open.

## Out of Scope
- The documents that cite the entry (rows 29, 31), the query interface itself (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Blocked by the implementation-evidence rule until row 10 lands |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | `run_validation_gates.py`, `check_docs_consistency.py --domain governance` |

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
- **Requirement ID**: `REQ-010` (the open question about the query interface is resolved)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
