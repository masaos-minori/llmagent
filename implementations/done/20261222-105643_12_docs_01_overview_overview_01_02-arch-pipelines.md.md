## Goal
Update the module path citation for the MDQ/RAG classifier (`REQ-004`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 09.

## Design decisions
- Change the cited path only.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`docs/01_overview/overview_01_02-arch-pipelines.md`

### Procedure
- `:61`: replace `` `agent/mdq_rag_classifier.py` analyzes the query string `` with `` `agent/mode_classification.py` analyzes the query string ``; the trailing `(Explicit in code — ...)` label already names `agent/mode_classification.py` and stays.

### Method
- Edit that line only.

### Details


## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain overview`; `uv run python tools/check_docs_quality.py`.

## Completion criteria
- The page no longer cites the deleted module.

## Out of Scope
- Other pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the path | Completed | — | 20261222-175155 | Files: docs/01_overview/overview_01_02-arch-pipelines.md. Line 61 path replaced as specified. |
| 2 | Run the documentation checkers | Completed | — | 20261222-175155 | check_docs_consistency --domain overview Pass; check_docs_quality Pass. |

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
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `docs/01_overview/overview_01_02-arch-pipelines.md`
