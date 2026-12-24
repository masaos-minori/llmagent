## Goal
Remove the ledger entries of the resolved IDs AAL-045 to AAL-050 (`REQ-003`). OWNER-GATED.

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5: the entries `#### AAL-045` through `#### AAL-050`, only for IDs the owner resolved. OWNER-GATED.

## Assumptions
- OWNER GATE: approving AAL-045 to AAL-050 needs an approver role, date, and reference stated by the owner; none is recorded. The implementer MUST NOT write an approver, date, or approval text the owner did not state (governance_03 Part 5).
- Cross-plan: the earlier approval Plan's open procedure removes AAL-021, 022, 023, 044 from the same file; each removes different entries.

## Design decisions
- Remove only the entries whose ADR bullet was replaced or reverted by documents 01 to 05; never renumber the remaining entries.

## Alternatives considered
- A second set of procedures for AAL-021 to 023 and AAL-044: rejected in the Plan Design (the open procedures of the earlier approval Plan already carry them).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- After documents 01 to 05 record the owner decisions, delete each resolved `#### AAL-0NN` entry block of AAL-045 to AAL-050.

### Method
- Use Edit per entry; read the entry first; keep the blank-line layout between entries.

### Details
- Status in this run: Deferred, the owner has not answered.
- If the owner leaves an ID undecided, keep its entry and its pending bullet.

## Compatibility considerations
- Documentation only; decision text changes only by reverting a rejected amendment.

## Security considerations
N/A: documentation only; no approval text is invented, see Assumptions.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No ledger entry remains for an ID without a pending bullet, and no pending bullet cites a removed entry.

## Out of Scope
- Entries of other IDs.

- AAL-021, 022, 023, 044 (the earlier approval Plan's procedures) and the Decision Detail 16 wording Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied in session 2026-12-24; checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied in session 2026-12-24; checkers and gates pass |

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
- **Source issue**: issues/20261224-113006_adrfu005_owner-approval-ten-aal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-114124_adrfu005_owner-approval-ten-aal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115238
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
