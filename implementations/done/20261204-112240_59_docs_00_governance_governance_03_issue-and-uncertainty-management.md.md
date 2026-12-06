## Goal

Update the `NC-004` evidence and its delegated reference to the migrated model.

## Scope
**Release unit**: F documentation

Phase 8 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 59): Modify: update the audit entry `NC-004` when the consumers write through the client. Its approval half is recorded (2026-12-03); its remaining question, the canonical audit query interface, is owned by Plan `auditsql005`, so this Plan changes only the entry's evidence and the delegated reference, and MUST NOT close the entry.

## Assumptions

- `NC-004` (Part 2, lines 406-423, Evidence field at 413) records that the Agent still writes JSON-lines records; that claim becomes stale once the consumers write through the client.

## Design decisions

- The entry stays open until Plan `auditsql005` decides the query interface; only the evidence and the delegated reference change.

## Alternatives considered

N/A: closing the entry would decide a question owned by another Plan.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
Rewrite the Evidence field to state the client model and point the delegated reference at the reading doc; do not close the entry.

### Method
Edit only the `NC-004` entry (Part 2); `SHARED-009` (line 294, Part 1) is cited as evidence and is not a target of this change.

### Details
Shared row with Plan `auditsql004`, which files the Needs Confirmation items there after this Plan; the evidence update belongs here. `AAL-043` is already removed from the ledger.



## Compatibility considerations

Read by the docs consistency gate for stale claims and NC markers.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs: pass, no stale claim, no unregistered NC marker.

## Completion criteria

`NC-004` no longer states that the Agent writes JSON-lines records and stays open for the query interface.

## Out of Scope

The query interface decision owned by Plan `auditsql005`; `SHARED-009`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to docs/00_governance/governance_03_issue-and-uncertainty-management.md; NC-004 recorded with the field mapping decision (call/op/path/session/event/ts and `server_key` as the client-stamped `service`) |
| 2 | Update the entry text per Procedure | Completed | 20261206-090121 | 20261206-090121 |  |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate |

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
- **Requirement ID**: REQ-015 (the stale claim in the governance issue-and-uncertainty record is resolved)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
