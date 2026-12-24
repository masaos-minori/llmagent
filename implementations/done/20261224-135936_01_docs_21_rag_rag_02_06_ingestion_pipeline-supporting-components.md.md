## Goal
Replace the `update()` retirement sentence by a current-state statement (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The paragraph after the ETagManager freshness description (lines 56-57).

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Leaving the history sentences: rejected (the documentation policy removes earlier-implementation descriptions).

## Implementation
### Target file
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Procedure
- Replace the two lines `The write entry point `update()` has been retired: freshness now persists only through `TransactionManager.commit` (...)` by: `Freshness persists only through `TransactionManager.commit` (`scripts/rag/ingestion/transaction_commit.py`); `ETagManager` never writes.`

### Method
- Use Edit anchored on `has been retired`; read the lines first.

### Details
- Keep the code path reference unchanged.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/21_rag/*.md"`
- `uv run python tools/check_docs_consistency.py --domain rag`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No `retired` or `has been` wording remains in the paragraph; the commit path reference stays.

## Out of Scope
- Other paragraphs of the document.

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
- **Source issue**: issues/20261224-133552_ragdoc002_rag-docs-history-narrative.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134746_ragdoc002_rag-docs-history-narrative.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-135936
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
