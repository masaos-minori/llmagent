## Goal
Register the INV-03 amendment in the approval ledger (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5, after the last entry.

## Assumptions
- The ID is read from the file at edit time; earlier plans of this batch may have added entries.

- The production verify stage is the no-op `verify_fn` in `scripts/agent/workflow_engine_adapter.py` (line 170); the state-machine behavior is covered by the unit test the matrix row cites.
- The pending form is used because the invariant text is approved decision text; the owner approval is not recorded and is not written here.

## Design decisions
- Copy the layout of the last entry; approver and date `Not recorded`.

## Alternatives considered
- Deleting INV-03: rejected in the Plan Design (loses the tested state-machine guarantee).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add `#### AAL-NNN` with ADR `ADR-001`, Decision 'INV-03 narrowed to the state-machine distinction between execution failure and verification failure', Approver and Date `Not recorded`, Scope 'INV-03'.

### Method
- Insert after the last `#### AAL-` entry, before `## Resolution Rules`.

### Details
- The ID MUST equal the one cited by document 01.

## Compatibility considerations
- Documentation only; Decision Detail 7 and the invariant ID stay, so the index matrix row and its test citation remain valid.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The entry exists and is cited.

## Out of Scope
- Other entries.

- Adding a real verify stage (UNK-01), Decision Detail 7, and the matrix row in `adr_01_index.md`.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-095252_adrrev004_adr001-inv03-verify.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100407_adrrev004_adr001-inv03-verify.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102937
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
