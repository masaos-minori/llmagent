## Goal
Close the three pending approvals of Decision Details 15 to 17 once the owner states them (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- `### Approval Record` bullets citing AAL-021, AAL-022, AAL-023 (lines 491-493). OWNER-GATED.

## Assumptions
- Nothing in this document can be implemented before the owner states approver (role), date, and reference for each entry, or rejects the change.

- OWNER GATE: approving AAL-021, AAL-022, AAL-023, and AAL-044 needs an approver role, date, and reference stated by the owner; none is recorded (ledger: request of 2026-12-19 unanswered). The implementer MUST NOT write approval text. Parts of this document that record an approval are `Deferred until the owner states it`; the parts that do not (the backup-method pending amendment) are implemented now.
- Cross-plan: this Plan and the store-count Plan both edit the ADR-008 document and the ledger; they touch different lines (compatible), and the store-count Plan is sequenced after this one.

## Design decisions
- On approval: replace each pending bullet with a normal `Current Decision Approval` bullet in the minimal form of governance_01 (Acceptance Evidence Standard), citing the owner-stated role, date, and reference. On rejection: revert the decision text of that Decision Detail and drop the bullet.

## Alternatives considered
- Pending notes in dependent documents: rejected in the Plan Design (churn). Changing `rotation.py` to copy files: rejected (no reason; the online backup API is the stronger behavior).

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
- Obtain the owner statement for AAL-021, AAL-022, and AAL-023 (see Assumptions).
- Edit the three bullets at lines 491-493 accordingly; keep unrelated Approval Record bullets untouched.

### Method
- Use Edit on the exact bullet text. Never infer an approver or date.

### Details
- Run `uv run python tools/generate_adr_authority.py --check` after the edit; the approval state is not part of the generated block but the check is cheap.
- Status in this run: Deferred, the owner has not answered.

## Compatibility considerations
- Documentation only; no tool, schema, or code behavior changes. ADR cross references use Decision Detail numbers, which do not change.

## Security considerations
N/A: documentation only; no approval text is invented, see Assumptions.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py` (a cited AAL ID must have a ledger entry, so edit together with document 03)
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No pending bullet remains for AAL-021/022/023 and each is replaced by an owner-sourced approval or a reverted decision.

## Out of Scope
- Decision Details 15 to 17 wording beyond the approval state.

- The EventBus backup cell (UNK-02), `rotation.py` behavior, and the code behind the ADR-003 decisions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Blocked | — | — | Deferred: AAL-021/022/023 need the owner statement (approver role, date, reference); none recorded |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Blocked | — | — | Deferred: AAL-021/022/023 need the owner statement (approver role, date, reference); none recorded |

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
- **Source issue**: issues/20261224-095251_adrrev003_owner-approval-aal-backup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100244_adrrev003_owner-approval-aal-backup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102849
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
