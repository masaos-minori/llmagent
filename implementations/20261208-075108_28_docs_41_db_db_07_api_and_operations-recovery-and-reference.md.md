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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Must land with rows 27, 30 |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | `check_docs_consistency.py --domain db` |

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
