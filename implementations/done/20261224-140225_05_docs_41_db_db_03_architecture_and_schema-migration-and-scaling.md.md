## Goal
Remove the dangling plan id (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The bullet at line 123.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Correcting the count to six: rejected in the Plan Design (the owner `db_08` already lists the attributes).

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure
- Replace `so eligibility is the blocker set only (Plan UNK-04).` by `so eligibility is the blocker set only.`

### Method
- Use Edit anchored on `(Plan UNK-04)`.

### Details
- Keep the rest of the bullet.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/41_db/*.md"`
- `uv run python tools/check_docs_consistency.py --domain db`
- `rg -n "UNK-0[0-9]|\{defer" docs --glob '!docs/10_adr/**'`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `UNK-04` no longer appears in the document.

## Out of Scope
- Other bullets.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Source issue**: issues/20261224-134341_dbdoc001_db-docs-count-refs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134741_dbdoc001_db-docs-count-refs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-140225
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
