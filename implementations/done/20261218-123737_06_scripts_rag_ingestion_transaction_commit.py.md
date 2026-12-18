# Implementation procedure: scripts/rag/ingestion/transaction_commit.py

## Goal

Point the `DocumentStore` import in `scripts/rag/ingestion/transaction_commit.py` at `rag.ingestion.document_manager` after candidate B (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on size — the landed ingestrev007 batch `20261218-114349` (commit `f83f0cf86`) edited this file after the evidence revision `632771286`; the anchor holds, re-measured live: `from rag.ingestion.document_persistence import DocumentStore` at `:18`. File is 6017 B. The candidate B merge retargets this line to `rag.ingestion.document_manager`.
- Cross-batch: the ingestrev004 batch `20261218-110544` and the ingestrev007 batch `20261218-114349` edit this file's statements (commit result type, `DocumentStore` usage); this row changes one import line: compatible in any landing order, and the whole Plan lands after those batches (plan Dependencies).
- Landing order: lands with the candidate B phase (seq 03, 04, 09), after candidate A.

## Design decisions
- Replace the import line with `from rag.ingestion.document_manager import DocumentStore`; keep the isort position (the file's first-party block order is unchanged since the name sort position of `rag.ingestion.document_manager` is the same slot).

## Alternatives considered
N/A: single obvious import retarget.

## Implementation
### Target file
`scripts/rag/ingestion/transaction_commit.py`

### Procedure
- Change the one import line per Design decisions; touch nothing else.

### Method
- Plan Phase 2, landed before the seq 04 deletion so the suite goes green with the moved class first.

### Details
- After the change `rg -n "document_persistence" scripts` is empty (AC-3).

## Compatibility considerations
- `tests/rag/ingestion/test_ingester.py` exercises the commit path (plan Target Files row); the `TransactionManager(db, doc_mgr, doc_store)` wiring in `ingester.py` is unchanged.

## Security considerations
N/A: one import line.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | import read-back | `rg -n "from rag.ingestion.document_manager import DocumentStore" scripts/rag/ingestion/transaction_commit.py` | Line present |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |
| Imports | static gate | `PYTHONPATH=scripts uv run lint-imports`; `uv run ruff check` | Clean (AC-5) |

## Completion criteria
- `DocumentStore` resolves from `rag.ingestion.document_manager` in this file and no other line changed (REQ-003, AC-3).

## Out of Scope
- The class move (seq 03), the module deletion (seq 04), commit-path statements (ingestrev004/007 batches).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | N/A: import-only row, no tests added | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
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
- **Requirement ID**: `REQ-003` (import retargeted to the surviving module)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `scripts/rag/ingestion/transaction_commit.py`
