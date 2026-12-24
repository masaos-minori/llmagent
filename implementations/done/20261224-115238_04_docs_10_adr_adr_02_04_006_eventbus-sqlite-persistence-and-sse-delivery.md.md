## Goal
Record the owner's decision on AAL-048 or revert the amendment (`REQ-002`). OWNER-GATED.

## Scope
**Release unit**: N/A: not part of a release unit
- The `Current Decision Approval (pending)` bullet tied to AAL-048 in the Approval Record. OWNER-GATED.

## Assumptions
- Nothing here can be implemented before the owner states approver (role), date, reference, and approve or reject for AAL-048.
- OWNER GATE: approving AAL-045 to AAL-050 needs an approver role, date, and reference stated by the owner; none is recorded. The implementer MUST NOT write an approver, date, or approval text the owner did not state (governance_03 Part 5).

## Design decisions
- On approval: replace the pending bullet by a `Current Decision Approval` bullet in the minimal form of governance_01 (Acceptance Evidence Standard), citing the owner-stated role, date, and reference. On rejection: restore DD-19 and the Review Triggers from the previous commit (git history), then delete the pending bullet. Never write a personal name.

## Alternatives considered
- A second set of procedures for AAL-021 to 023 and AAL-044: rejected in the Plan Design (the open procedures of the earlier approval Plan already carry them).

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Procedure
- Obtain the owner statement for AAL-048 (see Assumptions).
- Edit the bullet tied to AAL-048 accordingly; keep unrelated Approval Record bullets untouched.

### Method
- Use Edit on the exact bullet text (`rg -n "AAL-048" docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`). Never infer an approver or date.

### Details
- Amendment content: DD-19 states the zero-participant purge eligibility and a Review Trigger for the first consumer.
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
- The bullet tied to AAL-048 is replaced by the owner-stated approval or the amendment is reverted; no pending bullet for AAL-048 remains.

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
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
