## Goal
Register the ADR-006 amendment in the approval ledger (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5, after the last entry.

## Assumptions
- The ID is read from the file at edit time.

- Retention is disabled by default (`retention_enabled = false` in `config/eventbus.toml`); the deployed value is unknown (UNK-01) and is not asserted anywhere.
- The pending form is used; the owner approval is not recorded and is not written here.
- Cross-plan: the store-count Plan also edits ADR-006 and the ledger on different lines (compatible).

## Design decisions
- Copy the layout of the last entry; approver and date `Not recorded`.

## Alternatives considered
- Registering participants at authorization time now: rejected in the Plan Design (a design change without a consumer to validate it).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add `#### AAL-NNN` with ADR `ADR-006`, Decision 'Decision Detail 19 zero-participant purge eligibility and the first-consumer Review Trigger', Approver and Date `Not recorded`, Scope 'Decision Detail 19 and Review Triggers'.

### Method
- Insert after the last `#### AAL-` entry, before `## Resolution Rules`.

### Details
- The ID MUST equal the one cited by document 01.

## Compatibility considerations
- Documentation and one added test; no schema, API, or retention behavior changes.

## Security considerations
N/A: documentation and a test; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The entry exists and is cited.

## Out of Scope
- Other entries.

- Changing retention behavior, registering participants, and the ADR-006 / ADR-013 consistency question (UNK-02, the matrix-consistency Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-095253_adrrev005_eventbus-zero-participants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100523_adrrev005_eventbus-zero-participants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103023
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
