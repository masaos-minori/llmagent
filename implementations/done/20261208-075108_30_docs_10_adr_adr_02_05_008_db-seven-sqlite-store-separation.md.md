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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-070000 | 20261208-071000 | Four audit cells amended: recovery source (verified generation, identity row + whole hash chain + stream heads), manual restore (operator-initiated, offline, activated by rename, keeps the replaced file, refuses while the socket answers), backup method (online backup API copy into the configured backup root), physical integrity verification (INV-14 applied to a copy, installation marker rule not used). Plus the amendment entry: the pending approval bullet in `### Approval Record` and its ledger entry `AAL-044`. |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261208-071000 | 20261208-072000 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_adr_structure, check_adr_preservation, check_needs_confirmation_inventory, check_tool_descriptions_sync and the rest of `run_validation_gates.py` pass. `--domain governance` is not a supported domain; the ADR checkers are the applicable ones for this file. Full suite deferred to the end of the batch. |

### Findings

- Assumption confirmed: the four cells read `not applicable` or `none` before this change, so the change is an amendment. Since no maintainer approval for the changed decision text is recorded, the required form is the pending bullet plus its ledger entry, which is `AAL-044`; the ledger's active entries end at `AAL-023` and `AAL-043` is the highest identifier ever cited, so the new entry takes `AAL-044` rather than reusing a retired id.
- The amendment entry cannot be read as a decision-list identifier edit: the Recovery Policy Matrix is a table whose rows carry no `DD-NN`, so "the entry that carries their identifiers" is the approval-ledger entry the pending bullet cites. The cells cite the live items that already govern them (`ADR-008 DD-10`, `DD-15`, `DD-16`, `DD-21`, `DD-28`, `INV-14`), and the invariant itself is unchanged.
- Sentence-level mapping for `check_adr_preservation`: the added attributions are citations, not decision text. `DD-10` in the Backup method and Backup-retention rows names the per-store rule those rows state; `DD-15` in the recovery-source row names the independent verification the cell applies; `DD-16` in the recovery-source and manual-restore rows names staging and activation; `DD-21` in the WAL checkpoint row names sidecar handling; `DD-28` in the recovery-source and manual-restore rows names the audit store item. The reported Approval-section change is the pending bullet itself, which is the record the change requires.
- Scope: the audit cells of the Backup-retention and WAL checkpoint rows are also falsified by this Plan, because the store now has a backup copy and its retained generation count comes from configuration. They are outside the procedure's four target rows; kept with the owner's confirmation on 2026-12-08 so the matrix agrees with itself and with `docs/41_db/db_08_active_databases.md` (row 27), which points at this matrix for the audit classification.
- Size gate: the file is 66597 bytes against the 65536 byte limit (65168 at HEAD), and no compression of the amendment brings it under, because the four cells and the approval entry together add about 1 KB above the 368 bytes of headroom. Per the owner-approved per-file exception rule of `docs/00_governance/governance_04_documentation-checks.md`, the owner approved a ceiling of 66597 for this ADR in `tools/_docs_size_exceptions.py` on 2026-12-08, recorded with the procedure id. `tests/tools/test_check_docs_structure.py`'s class docstring claimed the shipped table is empty, which this entry makes stale, so that sentence was reworded; its tests install synthetic ceilings and do not read the accepted entries.
- The ledger entry lands in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, which is row 32's target file. Row 32 changes only the `NC-004` entry, so the two rows meet in the same document without touching each other.
- The wording of the four cells matches row 27's audit classification, which is the other half of the same change.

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
