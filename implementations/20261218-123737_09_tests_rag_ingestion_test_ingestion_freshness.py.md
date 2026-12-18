# Implementation procedure: tests/rag/ingestion/test_ingestion_freshness.py

## Goal

Point the `DocumentStore` import in `tests/rag/ingestion/test_ingestion_freshness.py` at `rag.ingestion.document_manager` and rewrite the section comment that names the deleted module (REQ-003, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: `from rag.ingestion.document_persistence import DocumentStore` at `:18` next to `from rag.ingestion.document_manager import DocumentManager` at `:17`; the five-test `get_or_create` freshness group at `:166-259` (skip / replace / reuse / not-registered cases) is the direct consumer of the moved class; the section comment at `:125-131` reads "it was extracted into DocumentStore (document_persistence.py) as part of isolating document CRUD concerns out of ingester.py".
- Cross-batch: the ingestrev003 batch `20261218-104852` and the ingestrev007 batch `20261218-114349` land before this Plan (plan Dependencies); the comment names the `DocumentManager` decision method with whatever name the 007 batch leaves — this row rewrites only the module-name wording inside the comment.
- Landing order: candidate B phase (with seq 03, 04, 06).

## Design decisions
- Merge `DocumentStore` into the existing `document_manager` import line: `from rag.ingestion.document_manager import DocumentManager, DocumentStore`.
- Rewrite the comment's "(document_persistence.py)" wording so the history sentence names `document_manager.py` as the surviving module; the four-case contract description and all test bodies stay unchanged (REQ-004).

## Alternatives considered
- Deleting the comment instead of rewriting it: rejected — the comment records where `get_or_create` came from, which is exactly the history the Plan's sweep (seq 10) wants preserved at intent level.

## Implementation
### Target file
`tests/rag/ingestion/test_ingestion_freshness.py`

### Procedure
- Change the import line and the comment wording per Design decisions; touch no test body.

### Method
- Plan Phase 2, landed before the seq 04 deletion so the suite goes green with the moved class first.

### Details
- After the change `rg -n "document_persistence" tests` is empty (AC-3); the five freshness tests keep their assertions (they are also the mutation-check witness recorded in seq 03).

## Compatibility considerations
- Behavior assertions unchanged; the file's `TransactionManager` and `ETagManager` imports are untouched.

## Security considerations
N/A: import and comment wording.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingestion_freshness.py` | import read-back | `rg -n "from rag.ingestion.document_manager import DocumentManager, DocumentStore" tests/rag/ingestion/test_ingestion_freshness.py` | Line present (AC-3) |
| Behavior | regression | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green, count unchanged |
| Old name gone | read-back | `rg -n "document_persistence" tests` | No hits (AC-3) |

## Completion criteria
- `DocumentStore` resolves from `rag.ingestion.document_manager`, the comment names the surviving module, and no test body changed (REQ-003, REQ-005, AC-3).

## Out of Scope
- The class move (seq 03), the module deletion (seq 04), other import retargets (seq 05, 06, 07, 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | N/A: import/comment-only row, no tests added | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs handled by seq 10, 11 |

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
- **Requirement ID**: `REQ-003` (import retargeted); `REQ-005` (comment no longer names the deleted module)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `tests/rag/ingestion/test_ingestion_freshness.py`
