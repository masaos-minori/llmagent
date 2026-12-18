# Implementation procedure: scripts/rag/ingestion/document_manager.py

## Goal

Receive `DocumentStore` into `scripts/rag/ingestion/document_manager.py` as its own class and make the module docstring name both classes, so the document row lifecycle has one owning module (REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit (candidate B of the merge Plan)

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on size, anchors and one method name — the landed ingestrev007 batch `20261218-114349` (commit `f83f0cf86`) and the landed ingestrev011 batch `20261218-122911` (commit `09c92f60d`, shebang + sibling docstring) edited this file after the evidence measurement; live anchors: `DocumentManager` at `:45` (`handle_existing_document` at `:57`, `delete_existing_document` at `:126`, `check_consistency` at `:130`) with module-level `delete_document_chain` at `:26`; the module already imports `sqlite3`, `SQLiteHelper`, `Callable` and defines a module-level `logger` at `:23` — candidate B adds only the `_VALID_LANGS` frozenset constant (with its "Accepted lang values enforced by the documents.lang CHECK constraint" comment) from `document_persistence.py:16-17` (anchor re-confirmed). File is 6339 B; merged size about 9.5 KB, far under the 32768 B gate; the file is not in `tools/check_module_size_baseline.txt` (re-confirmed) and stays baselined `missing separator` in `tools/check_docstrings_baseline.txt` at `:198`.
- The class being moved (from `scripts/rag/ingestion/document_persistence.py`): `DocumentStore` at `:20` with class docstring "Manage document rows in SQLite: create, lookup, and replace." (live-confirmed), `__init__(db, doc_mgr)` at `:23`, `validate_lang` at `:32`, `decide_existing_document` at `:36` (renamed from `get_or_create` by the landed ingestrev007 batch `f83f0cf86`; four-case `(doc_id, skip, replace)` contract unchanged), `insert` at `:78`; its `from rag.ingestion.document_manager import DocumentManager` import at `:12` is dropped in the move (same module afterwards). The final shape after the landed ingestrev003 and ingestrev007 batches is at HEAD; the internal call to the `DocumentManager` decision method is `handle_existing_document` (live-confirmed).
- Landing order (plan Dependencies): satisfied — the ingestrev003 `20261218-104852`, ingestrev007 `20261218-114349` and ingestrev011 `20261218-122911` (seq 03 of that batch rewrote this module docstring to the sibling pattern; this row extends it with the second class) batches have all landed before this verification. Within this Plan, candidate B lands as one phase with seq 04, 05, 06, 09, after candidate A (seq 01, 02, 07, 08). The ingestrev004 batch `20261218-110544` edits statement-level code in this file and landed without conflict because the move relocates whole definitions (plan Assumptions).
- Em dash rule (plan Step 2 correction, re-confirmed live): this file is baselined `missing separator` in `tools/check_docstrings_baseline.txt` at `:198` (the only one of the four merged-pair modules); the merged module docstring must not gain an em dash, or the baseline entry goes stale and the gate reports it (staleness probe behavior confirmed live by the ingestrev011 batch).

## Design decisions
- Copy `DocumentStore` below `DocumentManager` unchanged in name, constructor (`db: SQLiteHelper, doc_mgr: DocumentManager`) and the `decide_existing_document` / `insert` / `validate_lang` contracts (live names after the landed ingestrev007 batch), class docstring kept verbatim (REQ-003, REQ-004). Do not merge the two classes.
- Carry the `_VALID_LANGS` constant and its comment above the class; drop the moved code's `DocumentManager` import line; the module's existing `sqlite3` and `SQLiteHelper` imports already cover everything else the moved code needs.
- Module docstring: build on the ingestrev011 sibling-pattern wording and add the second class with the persistence concern it owns (lang validation and document row insertion) — the pair wording is checkable against `validate_lang` and `insert` (REQ-006 of the plan). No em dash (REQ-005 of the plan, baseline integrity).

## Alternatives considered
- Folding `DocumentStore` into `DocumentManager` as one class: rejected (plan Scope) — no class merges; the constructor collaborator becomes same-module use, which keeps the boundary explicit.
- Keeping `_VALID_LANGS` inside the class: rejected — it is a module constant today and the docs citation (seq 11) points at `validate_lang`; keeping the constant module-level keeps the moved code identical.

## Implementation
### Target file
`scripts/rag/ingestion/document_manager.py`

### Procedure
- Add the `_VALID_LANGS` constant with its comment; append the final-shaped `DocumentStore` class (from seq 04's source file) below the existing definitions with its `DocumentManager` import line removed; extend the module docstring per Design decisions.

### Method
- Plan Phase 2, first document of candidate B: land together with seq 04 (delete), seq 05/06 (import lines) and seq 09 (test import and comment) in one commit unit, then run the Phase 2 checks.

### Details
- AC-3 read-back: `rg -n "document_persistence" scripts tests docs` reports nothing after the phase; `DocumentStore` resolves from `rag.ingestion.document_manager`.

## Compatibility considerations
- `tests/rag/ingestion/test_ingestion_freshness.py` and `tests/rag/ingestion/test_ingester.py` construct `DocumentStore` (retargeted by seq 09 and seq 07/05 in the same phase); behavior assertions are unchanged (REQ-004).
- Mutation check recorded by the plan (REQ-007, corrected at the 20261218 re-verification and re-named at this verification): breaking the moved `decide_existing_document` case discrimination (always returning `(None, True, False)`) must fail the four-case freshness tests in `tests/rag/ingestion/test_ingestion_freshness.py`; record the failing run as evidence, then restore. The `validate_lang` ValueError path has no direct test — the `lang` allowed set is enforced at the crawler `parse_targets_file` boundary — so breaking `validate_lang` alone is not a valid mutation for this Plan.
- Coverage: the moved lines are new lines in this module and are measured by `diff-cover` in Phase 4.

## Security considerations
N/A: pure relocation of existing code.

## Rollback considerations
- Reverting the candidate B commit restores the separate module; no data or state is touched.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | read-back | `rg -n "class DocumentStore" scripts/rag/ingestion/document_manager.py` | Class present below DocumentManager (AC-3) |
| Old module name gone | read-back | `rg -n "document_persistence" scripts tests docs` | No hits (AC-3) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |
| Docstring gate | baseline integrity | `uv run python tools/check_docstrings.py`; `git diff tools/check_docstrings_baseline.txt` | No new violation, no stale entry; baseline unchanged (AC-5) |
| Mutation check | evidence | temporary always-skip return in `decide_existing_document` | Freshness tests fail, then restore (REQ-007) |

## Completion criteria
- `DocumentStore` lives in this module as its own class with unchanged constructor and contracts, the import from the old module is gone, the module docstring names both classes without an em dash, and the gate, baseline and test counts are unchanged (REQ-003, REQ-004, AC-3).

## Out of Scope
- The old module's deletion (seq 04), import lines elsewhere (seq 05, 06, 09), docs (seq 10, 11), the freshness decision internals and class docstrings (ingestrev003 batch), class renames or signature changes (REQ-004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| Implement the change described in Implementation > Procedure/Method/Details (candidate B) | Completed | 20261218-233704 | 20261218-233704 | mutation check (REQ-007): decide_existing_document forced to always-skip -> 3 freshness tests failed; restored, 42 passed | mutation check (REQ-007): decide_existing_document forced to always-skip -> 3 freshness tests failed; restored, 42 passed | reconciliation finding: get_or_create is a stale anchor name (symbol_missing); the actual symbol is decide_existing_document at document_persistence.py:36 (renamed by the landed ingestrev007 batch); executed with the real name |
| 2 | N/A: pure move, no new tests; retargeted tests belong to seq 09 | N/A | — | — | |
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
- **Requirement ID**: `REQ-003` (class moved, import edge disappears); `REQ-004` (no rename, no signature change)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `scripts/rag/ingestion/document_manager.py`
