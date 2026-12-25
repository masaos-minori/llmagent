## Goal
State in ADR-013 that a grant is evaluated when a Subscribe is opened and does not close an established SSE stream, as a pending amendment (`REQ-007`: Decision Detail 20).

## Scope
**Release unit**: pending-amendment ledger
Phase 3 of the Plan; adds decision text, so it is written in the pending form and tracked by AAL-058.

## Assumptions
- `## Status` stays `Accepted`; the implementer writes no approval text, approver, or date, and the pending bullet is the only Approval Record edit (governance_01 "ADR Pending Amendment Form").
- The ledger entry (document 01 of this Plan, Phase 1) exists before this document is applied; they are committed together (release unit).
- `scripts/eventbus/subscribe_route.py:320` applies `effective_topics` when the stream opens and the live loop holds no grant check (checked in Step 3).
- The repository owner may instead choose a live re-check (Plan UNK-01); then this document is withdrawn per governance_01 "Withdrawal of pending text" and a code issue is filed.

## Design decisions
- Add Decision Detail 20 directly after Decision Detail 19, which already bounds the expiry window, so the two read together.
- Use the number 20: no Decision Detail above 19 exists (`rg -n "^2[0-9]\. " docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` finds none, checked in Step 3).

## Alternatives considered
Rejected: leave the behavior undocumented (a later reviewer reports a false violation), or change the code to match the ADR (see the Plan's Design "Rejected" list).

## Implementation
### Target file
`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

### Procedure
1. Re-read Decision Detail 19 (line 119) and the Approval Record (line 294 to 307).
2. Add Decision Detail 20 and the pending bullet.

### Method
Insert a numbered Decision Detail in the existing `N. **Title.** text` style; the pending bullet follows the ADR-009 form.

### Details
- After Decision Detail 19, add: `20. **Established streams.** A grant is evaluated when a Subscribe is opened. Removal or expiry of the grant does not close an established SSE stream; it takes effect at the next Subscribe, so the exposure is bounded by the stream's lifetime in addition to the window in Decision Detail 19.`
- Approval Record: after the last `Current Decision Approval` bullet (line 305), add: `- **Current Decision Approval (pending)**: ADR-013 Decision Detail 20 states that a grant is evaluated when a Subscribe is opened and that removal or expiry of the grant does not close an established SSE stream, as the Subscribe route already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-058.`

## Compatibility considerations
N/A: documentation only; Decision Detail 19 and the existing rejection rules are unchanged

## Security considerations
N/A: documentation only; the pending text describes existing behavior and changes no control

## Rollback considerations
N/A: revert the commit; withdrawal of pending text follows governance_01 "Reading an Accepted ADR with Pending Amendments"

## Validation plan
- `uv run python tools/check_adr_structure.py` (the pending bullet resolves its ledger entry), `tools/check_adr_reference.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_authority.py`, `tools/check_known_deviation_sync.py`.
- `uv run pytest tests/eventbus/test_eventbus_consumer_authorization.py -q`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Decision Detail 20 exists after 19; one pending bullet cites `AAL-058`; `## Status` is `Accepted`; the checkers pass.

## Out of Scope
- A grant re-check in the live loop; Decision Detail 19; approving the bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add Decision Detail 20 and the pending bullet | Completed | 20261225-103612 | 20261225-103612 | Files: docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md. |
| 2 | Run the ADR checkers, the EventBus authorization tests and the documentation gates | Completed | 20261225-103612 | 20261225-103612 | documentation-only: ADR checkers, run_validation_gates and 353 cited tests passed |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-101436_adramd001_reconcile-adr-wording-with.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-101926
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
