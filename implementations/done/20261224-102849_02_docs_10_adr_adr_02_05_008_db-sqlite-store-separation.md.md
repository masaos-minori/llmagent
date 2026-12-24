## Goal
Correct the backup-method statements for rag, session, and workflow as a pending amendment, and close AAL-044 when the owner states it (`REQ-001`, `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- Background line 69, the Recovery Policy Matrix `Backup method` row (line 98), a new pending bullet, and the AAL-044 bullet (OWNER-GATED part).

## Assumptions
- `scripts/db/rotation.py` `archive_db_file` takes the copy through the SQLite online backup API and verifies the archive; `rotate_all_dbs` calls it for rag, session, and workflow (checked at plan and procedure time).

- OWNER GATE: approving AAL-021, AAL-022, AAL-023, and AAL-044 needs an approver role, date, and reference stated by the owner; none is recorded (ledger: request of 2026-12-19 unanswered). The implementer MUST NOT write approval text. Parts of this document that record an approval are `Deferred until the owner states it`; the parts that do not (the backup-method pending amendment) are implemented now.
- Cross-plan: this Plan and the store-count Plan both edit the ADR-008 document and the ledger; they touch different lines (compatible), and the store-count Plan is sequenced after this one.

## Design decisions
- State the implemented behavior: online backup API with a verified archive, as the audit column already does.
- The correction is a decision-text change, so it is written as a `Current Decision Approval (pending)` bullet tied to a new ledger entry.

## Alternatives considered
- Pending notes in dependent documents: rejected in the Plan Design (churn). Changing `rotation.py` to copy files: rejected (no reason; the online backup API is the stronger behavior).

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Procedure
- Line 69: replace 'Backups are periodic file copies (`rotate_all_dbs()`), not continuously verified Snapshots' with: backups are periodic copies taken through the SQLite online backup API by `rotate_all_dbs()` and verified once at archive time, not continuously verified Snapshots.
- Line 98: replace 'regular file copy via `rotate_all_dbs()`' in the `rag.sqlite` and `session.sqlite` cells with 'copy taken through the SQLite online backup API by `rotate_all_dbs()`, verified at archive time', and 'archived via `rotate_all_dbs()` but no automated restoration' (`workflow.sqlite`) with the same method plus 'no automated restoration'.
- Add a pending bullet after the last Approval Record bullet citing the new ledger ID (see document 03), with no approver or date.
- AAL-044 (OWNER-GATED, Deferred): after the owner states it, replace the AAL-044 pending bullet near line 414 with the owner-sourced approval.

### Method
- Use Edit with enough surrounding cell text to be unique; the row is a single Markdown table line, keep the column count.

### Details
- Do not edit the `audit.sqlite` cells, line 100 or line 101; the plan limits the change to the method statements.
- The ledger ID is the next free one at edit time; this Plan is applied before the store-count Plan.

## Compatibility considerations
- Documentation only; no tool, schema, or code behavior changes. ADR cross references use Decision Detail numbers, which do not change.

## Security considerations
N/A: documentation only; no approval text is invented, see Assumptions.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_invariant_matrix.py`
- `uv run pytest tests/audit_store/test_maintenance_backup.py -q` (backup behavior the text now describes)

## Completion criteria
- The three statements name the online backup API; the pending bullet cites its ledger ID; AAL-044 stays pending unless the owner stated approval.

## Out of Scope
- Store-count wording (the store-count Plan).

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261224-095251_adrrev003_owner-approval-aal-backup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100244_adrrev003_owner-approval-aal-backup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102849
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
