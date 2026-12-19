## Goal
Correct the approval dry-run row so it no longer names a removed key as a current control.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the one table row at line 143 at plan time. Out of scope: every other row.

## Assumptions
- Decision (recommended default, resolved in the Plan): keep the removed-key hints and the generated table on the strength of the owner-approved 2026-12-06 ADR-015 amendment; an owner reversal is a Plan amendment before this procedure runs.
- Execution order: 2 (test first, then the source), 3 (regenerate), 4 (confirm the table, add the sentence), 5 (security row). The generator rewrites the manifest and the guarded block in one run; procedure 3 runs it and procedure 4 confirms and edits around the block.
- Plan Step 8b overlap judgment: no other Frozen Plan targets these files.

## Design decisions
- Describe the policy, not a key list: dry run is enforced from the producer-declared per-tool `preview_capability`.

## Alternatives considered
N/A: the Plan fixes the approach (keep, correct at the single source, regenerate).

## Implementation
### Target file
`docs/91_security/security_01_architecture-and-trust-boundaries.md`

### Procedure
Replace the second cell of the row.

### Method
Exact-text replacement; run the docs checkers.

### Details
Replace `| Approval dry-run | Enforced per `approval_dry_run_tools` |` with `| Approval dry-run | Enforced per the producer-declared per-tool `preview_capability` |`.

## Compatibility considerations
N/A: error-hint wording and documentation only; unknown-key rejection and its error prefix are unchanged.

## Security considerations
N/A: wording of an error hint and documentation only; no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "approval_dry_run_tools" docs/91_security/security_01_architecture-and-trust-boundaries.md` returns nothing.
- `uv run python tools/check_docs_structure.py` and `uv run python tools/run_validation_gates.py` pass.

## Completion criteria
- The row names the current source and no removed key.

## Out of Scope
- Any other line of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the approval dry-run row | Completed | 20261219-220011 | 20261219-220011 | Edited in the 2026-12-19 batch run; generator run twice, second run changed nothing; check_contract_drift.py: No drift found. |
| 2 | Run the docs structure checker and the validation gates | Completed | 20261219-220011 | 20261219-220011 | full suite 20181 passed 1 skipped (pytest -n logical --cov); diff-cover 100% (no changed executable line outside the earlier plan); run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/done/20261219-092850_adrclean004_removed-key-migration-table.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212606_adrclean004_removed-key-migration-table.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-214118
- **Related target files**: `docs/91_security/security_01_architecture-and-trust-boundaries.md`
