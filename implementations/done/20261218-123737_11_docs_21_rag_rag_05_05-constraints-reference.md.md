# Implementation procedure: docs/21_rag/rag_05_05-constraints-reference.md

## Goal

Point the `lang` allowed-set row's code citation in `docs/21_rag/rag_05_05-constraints-reference.md` at the surviving module after candidate B (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on the sweep claim only — the anchor holds, re-measured live: the `lang` allowed-set row at `:38` reads "Explicit in code (`scripts/rag/ingestion/document_persistence.py` `DocumentStore.validate_lang()`, `scripts/db/schema_sql.py` `documents.lang` CHECK)." (plan Step 2 correction: the Issue omitted this second citing doc; re-confirmed).
- Verification finding 20261218 (repo-wide docs sweep at HEAD): two more docs cite the deleted document-persistence module — `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md:32` (`DocumentStore.decide_existing_document()` (`document_persistence.py`) wording) and `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md:82` (path citation) — added by later-landed dependency batches after the plan's sweep. The plan's AC-3 read-back (`rg -n "document_persistence" scripts tests docs` empty) requires retargeting both to `document_manager.py`; they are fixed in the candidate B docs step together with this row and recorded here.
- Landing order: candidate B phase 3 (docs), after seq 03/04 make `DocumentStore` live in `document_manager.py` — satisfied: seq 03/04 land in the same commit as this row.

## Design decisions
- Replace only the module path in the citation with `scripts/rag/ingestion/document_manager.py`; the constraint wording (`ja`/`en` allowed set, `DocumentStore.validate_lang()`, the schema CHECK) is unchanged — `validate_lang` moves with the class and keeps its name (REQ-004).

## Alternatives considered
N/A: single obvious citation retarget.

## Implementation
### Target file
`docs/21_rag/rag_05_05-constraints-reference.md`

### Procedure
- Change the one citation path per Design decisions; touch no other row.

### Method
- Plan Phase 3, together with seq 10; run the docs gates.

### Details
- `check_docs_consistency.py` resolves every cited path against the tree; after seq 04 the old path no longer exists, so this row must land in the same phase as the deletion.

## Compatibility considerations
- No other doc cites the deleted modules (plan Documentation Impact; `rag_02_01` and `rag_05_04` are read back only).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_05_05-constraints-reference.md` | read-back | `rg -n "lang. allowed set" docs/21_rag/rag_05_05-constraints-reference.md` | Row cites document_manager.py (AC-5) |
| Old name gone | read-back | `rg -n "document_persistence" docs` | No hits (AC-3) |
| Docs gates | static | `uv run python tools/check_docs_consistency.py` | Clean (AC-5) |

## Completion criteria
- The `lang` row cites `document_manager.py`, the constraint wording is otherwise unchanged, and the docs gates are clean (REQ-006, AC-5).

## Out of Scope
- The class move and deletion (seq 03, 04), the sweep record (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | N/A: doc-only row, no tests added | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the documentation update |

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
- **Requirement ID**: `REQ-006` (surviving citation in the second citing doc)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `docs/21_rag/rag_05_05-constraints-reference.md`
