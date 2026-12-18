## Goal

Bring `scripts/rag/ingestion/document_manager.py` into the package's conventions: add the shebang and replace the one-line docstring with the sibling pattern naming the concern the module owns (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `9eb36c169`: superseded — the ingestrev003 batch `6bf1c3e2d` edited this file's body after the evidence revision `632771286`; the line-1 anchor still holds, re-measured live: line 1 is the docstring opener `"""scripts/rag/ingestion/document_manager.py` with no shebang, and the body is the single generic line "Document management for RagIngester." Methods the concern sentence must match, re-measured: `handle_existing_document` at `:52` (the existing-document skip/replace decision), `delete_existing_document` at `:121` (document deletion) with the module-level `delete_document_chain` at `:21`, and `check_consistency` at `:125` (the post-ingestion consistency report). Freshness internals (`_is_file_unchanged` at `:110`) are not restated here (owned by the ingestrev003 batch `20261218-104852` via the class docstring). File is 6129 B.
- Sibling pattern anchor: `scripts/rag/ingestion/document_persistence.py` opens `#!/usr/bin/env python3`, then the path line, then "Isolate document CRUD operations from ingester.py into DocumentStore class." (plan Reference Files row, re-confirmed).
- Em dash rule (plan Background, re-confirmed): this file is baselined `missing separator`; the new docstring must contain no em dash so the baseline entry stays valid and `tools/check_docstrings_baseline.txt` is unchanged. `rag/ingestion/etag_manager.py` gets its shebang in seq 04; both are the package's only shebang-less modules (re-confirmed with a `head -1` sweep).

## Design decisions
- First line `#!/usr/bin/env python3`, then the existing path line and blank line, then the sibling-pattern sentence: "Isolate existing-document handling from ingester.py into DocumentManager class." followed by the one concern it owns: the skip/replace decision for an already-ingested document, document deletion, and the post-ingestion consistency report (REQ-003; each clause is checkable against `handle_existing_document`, `delete_existing_document` / `delete_document_chain` and `check_consistency` — REQ-006).
- No freshness or ETag wording and no restatement of the decision rules — the ingestrev003 batch owns the class docstring where decision details live (REQ-003). No em dash (REQ-005).

## Alternatives considered
- Adopting the em-dash standard for this module while rewriting it: rejected (UNK-01) — it would stale the baseline entry; the plan keeps the package style.
- Extending the docstring with per-method descriptions: rejected — the concern sentence plus the class docstring is the package's convention; per-method prose would duplicate the docstrings the ingestrev002/003 batches own.

## Implementation
### Target file
`scripts/rag/ingestion/document_manager.py`

### Procedure
- Add the shebang as line 1 and replace the docstring body per Design decisions; touch no executable line and the class docstring.

### Method
- Plan Phase 1; run the AC-3 shebang sweep and the docstring gate in Phase 2.

### Details
- Mutation probe recorded by the plan (Tests section): temporarily add an em dash to the new docstring, confirm the gate reports a stale baseline entry, remove it — this evidences REQ-005.

## Compatibility considerations
- `tests/rag/ingestion/test_ingestion_freshness.py` passes unmodified — no behavior change (plan Target Files row).
- Shebang on a non-executable module is convention only, no runtime effect (plan Assumptions).

## Security considerations
N/A: docstring and shebang only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | shebang read-back | `head -1 scripts/rag/ingestion/*.py | sort | uniq -c` | One shebang line for every module (AC-3) |
| Docstring gate | baseline integrity | `uv run python tools/check_docstrings.py`; `git diff tools/check_docstrings_baseline.txt` | No new violation, no stale entry; baseline unchanged (AC-4) |
| Diff purity | docstring/shebang only | `git diff scripts/rag/ingestion/document_manager.py` | Shebang and docstring lines only (AC-4) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |

## Completion criteria
- The module starts with the shebang, its docstring follows the sibling pattern and names the three-owned concern checkably, contains no em dash, and the gate and baseline are unchanged (REQ-003, AC-3, AC-4).

## Out of Scope
- The `DocumentManager` class docstring (ingestrev003 batch); freshness decision details; the em-dash standard and baseline (UNK-01); `etag_manager.py` (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | N/A: docstring-only row, no tests added by this Plan | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs read back only; no doc row |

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
- **Requirement ID**: `REQ-003` (shebang and sibling-pattern docstring); `REQ-005` (em dash rule, baseline unchanged); `REQ-006` (checkable concern sentence)
- **Source issue**: issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181129_ingestrev011_module-docstring-class-miscount.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122911
- **Related target files**: `scripts/rag/ingestion/document_manager.py`
