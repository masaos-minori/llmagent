## Goal
- Replace the statement that no backup schedule is defined by code, and rewrite the audit entry's recovery classification and backup method to match the backup path this Plan creates (REQ-010; AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/41_db/db_08_active_databases.md`: the statement at `docs/41_db/db_08_active_databases.md:25` and the audit entry's recovery classification at `docs/41_db/db_08_active_databases.md:88`.

## Assumptions
- Current-behavior wording, no implementation narrative (`docs/00_governance/governance_01_documentation-policy.md` rule 4).
- The claim at line 25 is falsified only for the audit store, so the sentence must say that the audit store's backup is defined by code while the other stores' rotation stays the operations specification's; the sentence is shared by the other stores, so it cannot be deleted.
- Cross-plan overlap: this document is also a docs target of the executed retention Plan (id `auditops001`) and the capacity Plan (id `auditops002`); re-read before writing.

## Design decisions
- The audit entry keeps its recovery classification pointer to ADR-008's matrix and states the changed cell values, so the classification and the matrix (row 30) agree in the same change.

## Alternatives considered
- N/A: the statement is factually falsified by this Plan, so the only open question is the wording, not the placement.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
- At line 25, state that the audit store's backup and its retained generations are defined by code, and keep the rotation statement for the other stores.
- In the audit entry, rewrite the recovery classification to the amended matrix values (backup source, manual restore, backup method, physical integrity verification) and name the retention count as configuration.

### Method
- N/A: documentation change.

### Details
- Only what a reader cannot infer from the requirement text: that a restore is operator-initiated and refuses while the Writer answers.

## Compatibility considerations
- `docs checkers for the db domain` (`rules/tool-gates.md`), and `tools/check_docs_consistency.py --domain db` reads the store names and paths against `scripts/`.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Static | `uv run python tools/check_docs_consistency.py --domain db` | Pass |
| Docs gates | Static | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria
- The document no longer states that no backup schedule is defined by code for the audit store, the audit entry's classification matches the amended ADR-008 cells, and the checkers pass.

## Out of Scope
- The ADR-008 matrix itself (row 30), the recovery policy section in `db_07` (row 28).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-055500 | 20261208-060500 | Line 25 keeps the rotation statement for the other stores and states the audit store as the one store whose verified backup path and generation count are defined by code. The audit entry's classification states the four amended cell values: verified generation as the recovery source, operator-initiated validated manual restore, the online backup API copy with the retained generation count, and physical integrity verification before acceptance. |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261208-060500 | 20261208-061000 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_docs_consistency --domain db, check_needs_confirmation_inventory all pass. Full suite deferred to the end of the batch. |

### Findings

- A claim in the same document, outside the two listed targets, is falsified by this Plan: the capacity paragraph asserted that no verified-backup producer exists in the repository. The backup path is one for `audit.sqlite`, so the sentence now states only what stays true, that the collector measures no backup age for any store.
- Confirmed against source: the copy is taken through the online backup API (`scripts/audit_store/maintenance_backup.py`, `run_backup()`), the retained count is `backup_generations`, verification of a copy compares the identity row, the chain, and the stream heads without the installation marker rule, and restore refuses while the maintenance socket answers (`scripts/audit_store/maintenance_restore.py`, `refuse_live_writer()`).
- The classification wording matches the values row 30 amends, and the two rows land in the same commit; `INV-14` becomes applicable to this store through that row.
- This procedure is archived before row 30 is written, because the memo order puts row 30 after it. The pairing the plan requires is met at commit time: both rows are in the same batch commit, so the document and the matrix it points to change together.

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
- **Requirement ID**: `REQ-010` (the active-database document matches the implemented backup path)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `docs/41_db/db_08_active_databases.md`
