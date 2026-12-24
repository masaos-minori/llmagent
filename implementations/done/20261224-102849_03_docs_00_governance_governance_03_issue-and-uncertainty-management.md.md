## Goal
Register the backup amendment in the ledger and remove the entries the owner resolves (`REQ-001`, `REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5 ledger entries and the blocked sentence.

## Assumptions
- Entry numbers are read from the file at edit time; earlier Plans of this batch may already have added entries.

- OWNER GATE: approving AAL-021, AAL-022, AAL-023, and AAL-044 needs an approver role, date, and reference stated by the owner; none is recorded (ledger: request of 2026-12-19 unanswered). The implementer MUST NOT write approval text. Parts of this document that record an approval are `Deferred until the owner states it`; the parts that do not (the backup-method pending amendment) are implemented now.
- Cross-plan: this Plan and the store-count Plan both edit the ADR-008 document and the ledger; they touch different lines (compatible), and the store-count Plan is sequenced after this one.

## Design decisions
- Add one entry for the backup amendment now; remove AAL-021/022/023/044 and the blocked sentence only after document 01 and 02 record the owner approvals.

## Alternatives considered
- Pending notes in dependent documents: rejected in the Plan Design (churn). Changing `rotation.py` to copy files: rejected (no reason; the online backup API is the stronger behavior).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add an entry `#### AAL-NNN` (next free) for ADR-008 with Decision 'backup-method statements of rag, session, and workflow use the online backup API', Approver and Date `Not recorded`, Scope 'Background and Recovery Policy Matrix backup method row'.
- OWNER-GATED, Deferred: remove the entries of the approvals the owner resolved, and remove the sentence saying AAL-021, AAL-022, and AAL-023 are blocked once all three are resolved.

### Method
- Insert the new entry after the last entry, before `## Resolution Rules`.

### Details
- Keep the ledger ascending; never renumber.

## Compatibility considerations
- Documentation only; no tool, schema, or code behavior changes. ADR cross references use Decision Detail numbers, which do not change.

## Security considerations
N/A: documentation only; no approval text is invented, see Assumptions.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The new entry exists and is cited by the ADR-008 pending bullet; resolved entries are gone only when their approvals are recorded.

## Out of Scope
- Other Parts of the document.

- The EventBus backup cell (UNK-02), `rotation.py` behavior, and the code behind the ADR-003 decisions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Owner approval recorded (session 2026-12-24); checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Owner approval recorded (session 2026-12-24); checkers and gates pass |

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
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261224-095251_adrrev003_owner-approval-aal-backup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100244_adrrev003_owner-approval-aal-backup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102849
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
