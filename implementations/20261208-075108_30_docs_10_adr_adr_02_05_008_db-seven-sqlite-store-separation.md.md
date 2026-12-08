## Goal
- Amend the audit column of the Recovery Policy Matrix so it records the backup source, manual restore, backup method and physical integrity verification that this Plan adds (REQ-010; AC-8).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`: the matrix rows at `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:94`, `:96`, `:98` and `:101`, and the amendment entry that carries their identifiers.

## Assumptions
- The four cells currently read `not applicable` or `none` for the audit column; they are falsified by this Plan, so the change is an amendment, not a wording fix, and `docs/00_governance/governance_01_documentation-policy.md:375` requires every item in an amended list to carry its identifier in the same change.
- `INV-14` at `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:279` (a restore candidate must be verified independently before it replaces the target) is the invariant the physical-integrity cell states for the audit store; the invariant itself is not changed.
- The wording must match `docs/41_db/db_08_active_databases.md` (row 27) in the same change, since that document points at this matrix for the audit classification.

## Design decisions
- The audit column keeps `not applicable` where nothing changes: automatic restore stays prohibited, so only the four cells this Plan makes true are amended.

## Alternatives considered
- N/A: the matrix cells state behavior, and the behavior changes by this Plan.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
- Amend the four audit cells: verified backup generation as the recovery source, operator-initiated validated manual restore, backup through the online backup API with retained generations, and physical integrity verification before acceptance.
- Add the amendment entry with its identifier for the same change.

### Method
- N/A: documentation change.

### Details
- Only what a reader cannot infer from the requirement text: that verification of a copy does not use the installation marker rule.

## Compatibility considerations
- `docs checkers for the governance domain` (`rules/tool-gates.md`), including the identifier and citation rules of `docs/00_governance/governance_01_documentation-policy.md`.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit; identifiers are append-only, so a rollback removes the amendment entry rather than renumbering it.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Static | `uv run python tools/check_docs_consistency.py --domain governance` | Pass |
| Docs gates | Static | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria
- The four audit cells state the implemented behavior, each amended item carries its identifier, and the matrix agrees with `docs/41_db/db_08_active_databases.md`.

## Out of Scope
- The audit store document (row 26), `INV-13` and `INV-15` (not changed).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Must land with rows 27, 28 |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | `check_docs_consistency.py --domain governance` |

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
- **Requirement ID**: `REQ-010` (the recovery matrix records the audit store's implemented recovery path)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
