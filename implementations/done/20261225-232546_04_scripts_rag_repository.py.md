## Goal
Use the shared builder; collapse the log branches.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- rag/sudachi_tokenizer imports sudachipy lazily, so importing retrieval does not load it; chunking loads it at import as before.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/rag/repository.py`
### Procedure
Use the shared builder; collapse the log branches.
### Method
Direct edit.
### Details
REQ-001: One `Dictionary(dict=...).create()` call in scripts/rag, in a module that imports sudachipy only inside its functions.
REQ-002: repository.py has no `type: ignore` and one FTS log call with the same text.

## Compatibility considerations
Module-internal names move; no deploy layout change.

## Security considerations
N/A: no security control involved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag tests/deploy -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- The POS filter sets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-232836 | 20261225-232836 |  |
| 2 | Run the validation | Completed | 20261225-232836 | 20261225-232836 |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-211414_ragtok001_share-sudachi-tokenizer-builder.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-232539_ragtok001_share-sudachi-tokenizer-builder.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-232546
- **Related target files**: `scripts/rag/repository.py`
