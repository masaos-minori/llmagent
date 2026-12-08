## Goal
- Record the audit store in the recovery policy section and in the drill inventory, so the documented recovery sequence covers the restore path this Plan creates (REQ-010, REQ-011; AC-7, AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`: sections 9.5, 9.7, 12 and 13.

## Assumptions
- Current-behavior wording, no implementation narrative (`docs/00_governance/governance_01_documentation-policy.md` rule 4).
- The audit store is not one of the eight stores in the recovery-drill store map, so the inventory entry must state that the audit drill is `tests/integration/test_audit_recovery_drill.py` (row 23) and that `scripts/db/recovery_drill.py` does not own audit behavior.
- Cross-plan overlap: this document is also a docs target of the executed retention Plan (id `auditops001`); re-read the sections before writing.

## Design decisions
- The recovery policy section states the audit store's classification through the ADR-008 matrix cells, so the recovery document and the matrix agree on the same wording.

## Alternatives considered
- Adding the audit store to the drill's store map: rejected, the audit store has no DB-layer schema module and its identity rule is owned by `scripts/audit_store/identity.py`.

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Procedure
- In section 9.5, state the audit store's recovery classification: the verified backup generation as the source, an operator-initiated validated restore, and the refusal while the Writer answers.
- In section 9.7, name the physical integrity verification of a copy before acceptance.
- In sections 12 and 13, add the audit drill to the inventory with its test path.

### Method
- N/A: documentation change.

### Details
- Only what a reader cannot infer from the requirement text: that the original file is preserved when a failure is not understood.

## Compatibility considerations
- `docs checkers for the db domain` (`rules/tool-gates.md`) and `tools/generate_reference_table.py --check` for the drill inventory, which lists test files by name.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Static | `uv run python tools/check_docs_consistency.py --domain db` | Pass |
| Docs gates | Static | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria
- The recovery policy section and the drill inventory name the audit store's backup source, validated restore, and the drill test, and the checkers pass.

## Out of Scope
- The ADR-008 matrix (row 30), the runbook rewrite (row 29).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-061500 | 20261208-062500 | §9.5: the audit store's classification as the ADR-008 column, the validated generation as the source, operator-initiated validated restore, and the two refusals. §9.7: physical integrity verification of a copy before acceptance (INV-14) and the per-domain audit entry. §12: the audit drill inventory entry with its test path and the statement that `scripts/db/recovery_drill.py` owns no audit behavior. §13: the drill named as that store's recovery-path check. |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261208-062500 | 20261208-063000 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_docs_consistency --domain db, generate_reference_table.py --check all pass. Full suite deferred to the end of the batch. |

### Findings

- Assumption confirmed: the drill harness covers the three Agent-side domain targets, and `audit.sqlite` is not in its store map, so the inventory entry states the drill as `tests/integration/test_audit_recovery_drill.py`.
- The step sequence written in §12 matches what the test asserts: append, backup, a damaged stored `record_hash` refused at Writer startup, offline restore of the validated generation, and the chain check after activation. The corruption is a stored field rather than file bytes, which is what lets the documented offline restore path open the damaged store.
- §9.7 asserted that no recovery step for the audit store is stated in this document. That sentence is falsified by this row, so it now points to §9.5 and states the verification rule.
- The preserved-original detail is stated in §9.5 as the file kept beside the activated candidate, which is the audit form of the sequence's preservation step.
- The wording matches the ADR-008 cells row 30 amends; that row is written after this one in the memo order and lands in the same commit, so the recovery document and the matrix agree at commit time.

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
- **Requirement ID**: `REQ-010` (the recovery document records the audit store), `REQ-011` (the drill inventory names the audit drill)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
