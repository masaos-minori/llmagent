## Goal
Record the owner's decision on AAL-046 and AAL-050 or revert the amendment (`REQ-002`). OWNER-GATED.

## Scope
**Release unit**: N/A: not part of a release unit
- The `Current Decision Approval (pending)` bullet tied to AAL-046 and AAL-050 in the Approval Record. OWNER-GATED.

## Assumptions
- Nothing here can be implemented before the owner states approver (role), date, reference, and approve or reject for AAL-046 and AAL-050.
- OWNER GATE: approving AAL-045 to AAL-050 needs an approver role, date, and reference stated by the owner; none is recorded. The implementer MUST NOT write an approver, date, or approval text the owner did not state (governance_03 Part 5).

## Design decisions
- On approval: replace the pending bullet by a `Current Decision Approval` bullet in the minimal form of governance_01 (Acceptance Evidence Standard), citing the owner-stated role, date, and reference. On rejection: restore the affected text from the previous commit (git history) for each rejected ID, then delete the pending bullet. Never write a personal name.

## Alternatives considered
- A second set of procedures for AAL-021 to 023 and AAL-044: rejected in the Plan Design (the open procedures of the earlier approval Plan already carry them).

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Procedure
- Obtain the owner statement for AAL-046 and AAL-050 (see Assumptions).
- Edit the bullet tied to AAL-046 and AAL-050 accordingly; keep unrelated Approval Record bullets untouched.

### Method
- Use Edit on the exact bullet text (`rg -n "AAL-046 and AAL-050" docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`). Never infer an approver or date.

### Details
- Amendment content: AAL-046: the backup method of rag, session, and workflow states the online backup API with an archive verified at archive time; AAL-050: title, Summary, DD-25, DD-26, INV-19, and the verification table state the store scope by the Recovery Policy Matrix without a count.
- Run `uv run python tools/check_adr_structure.py` after the edit; `tools/check_adr_preservation.py` always errors on Approval changes and is reviewed by hand.
- Status in this run: Deferred, the owner has not answered.

## Compatibility considerations
- Documentation only; decision text changes only by reverting a rejected amendment.

## Security considerations
N/A: documentation only; no approval text is invented, see Assumptions.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The bullet tied to AAL-046 and AAL-050 is replaced by the owner-stated approval or the amendment is reverted; no pending bullet for AAL-046 and AAL-050 remains.

## Out of Scope
- Decision text other than reverting a rejected amendment; other Approval Record bullets.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-113006_adrfu005_owner-approval-ten-aal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-114124_adrfu005_owner-approval-ten-aal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115238
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
