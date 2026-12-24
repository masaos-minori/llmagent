## Goal
Remove the description of the deleted method from the supporting-components document (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the change to `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`.
- Out of scope: see Out of Scope.

## Assumptions
- The code change of seq 01 removes the method.

## Design decisions
- Rewrite two passages only.

## Alternatives considered
N/A: small wording or removal change

## Implementation
### Target file
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Procedure
Edit the `ETagManager` paragraph at line 31 and the both-validators-absent bullet at line 53.

### Method
Edit text.

### Details
- Line 31: delete the sentence that starts with "`resolve_incoming()` returns the winning values", and change "and the resolution in `ETagManager` share" to "and the guard in `ETagManager` share".
- Line 53: end the bullet as "`is_stale_incoming()` returns `False`, and a replace writes the incoming values (section 4.9)."

## Compatibility considerations
N/A: no runtime behavior changes

## Security considerations
N/A: no security-relevant behavior

## Rollback considerations
N/A: revert the commit

## Validation plan
- `rg -n "resolve_incoming" docs` returns no match.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- The document no longer names the removed method.

## Out of Scope
- Other sections of the document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261224-162644 | 20261224-163710 | Files: docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md |
| 2 | Run the validation in Validation plan | Completed | 20261224-163710 | 20261224-163710 | run_validation_gates.py checkers passed; no resolve_incoming left in docs |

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
- **Requirement ID**: `REQ-003`: describe only the remaining behavior.
- **Source issue**: issues/20261224-154127_etag001_remove-unused-resolve-incoming.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-155327_etag001_remove-unused-resolve-incoming.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-160758
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
