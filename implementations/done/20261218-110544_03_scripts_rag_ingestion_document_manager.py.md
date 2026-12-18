## Goal

Make the local-file branch of `handle_existing_document` in `scripts/rag/ingestion/document_manager.py` ask the shared rule (REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 at HEAD `6bf1c3e2d`: the ingestrev003 dependency landed first (commit `6bf1c3e2d`) — the injected is_file_url predicate parameter is already deleted and the branch is now gated by the inline literal `if url.startswith("file://"):` at `:74` of `handle_existing_document`; the `Callable` import (`:8`) is still used by `check_consistency` (`:125`) and `_invoke_callback` (`:148`); the file imports nothing from `rag.utils` today.
- Landing order (plan structured Dependency): satisfied — the ingestrev003 batch `20261218-104852` has landed; this row replaces its inline literal at `:74`.
- After this row `rg -n "Callable\[\[str\], bool\]" scripts/rag/ingestion` reports nothing (AC-4): already true at HEAD after the 003 batch, and this row never reintroduces a URL-predicate parameter (`UNK-03`).

## Design decisions
- Replace the single branch-gate expression with `is_local_file_url(url)` (new) imported from `rag.utils`: the new import edge `rag.ingestion` -> `rag.utils` already exists for four sibling modules, so no layer boundary or cycle is crossed (plan Design, import-graph analysis).
- The file branch's decisions (SHA-256 comparison via `_is_file_unchanged`, skip/replace outcomes) are untouched: only the recognition expression changes.

## Alternatives considered
- Keeping an injectable predicate for tests: rejected in the ingestrev003 Plan (UNK-03 there, confirmed here): a real `file://` URL string exercises the branch equally well, and `tests/rag/ingestion/test_ingestion_freshness.py` already builds such urls.

## Implementation
### Target file
`scripts/rag/ingestion/document_manager.py`

### Procedure
- Add `from rag.utils import is_local_file_url` to the `rag` import block (ruff isort order).
- Replace the branch-gate expression, the inline literal `url.startswith("file://")` at `:74` left by the landed 003 batch, with `is_local_file_url(url)` (new).
- No other statement changes (the 003-batch guard in the plan Dependency is already satisfied at HEAD `6bf1c3e2d`).

### Method
- Plan Phase 2; the local-file freshness cases in `tests/rag/ingestion/test_ingestion_freshness.py` (unchanged skip, changed replace) run unmodified as the regression net.

### Details
- After the change `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/document_manager.py` reports nothing (AC-3).

## Compatibility considerations
- The only production caller chain (`DocumentStore.get_or_create` -> `handle_existing_document`) is updated by the 003 batch; this row changes no signature, so callers need no further edits.
- `check_consistency`'s callback parameters (`Callable[[], None]`) are a different annotation shape and stay (verified: they do not match AC-4's `Callable[[str], bool]` pattern).

## Security considerations
N/A: predicate substitution.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | integration over in-memory SQLite | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; local-file cases unchanged (AC-3) |
| Readback | rg | `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/document_manager.py`; `rg -n "Callable\[\[str\], bool\]" scripts/rag/ingestion` | No hits (AC-3, AC-4) |
| Types | Static | `uv run mypy scripts`; `uv run ruff check` | Green |

## Completion criteria
- The file branch recognizes a local-file URL only through `is_local_file_url` (new); no scheme literal and no URL-predicate parameter remain in the file (AC-3, AC-4).

## Out of Scope
- The rule (seq 01); the freshness-query consolidation and parameter deletion (ingestrev003 batch); the docs sentence (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: covered by existing freshness tests | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |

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
- **Requirement ID**: `REQ-003` (uses the shared rule); `REQ-004` (no literal, no predicate parameter)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `scripts/rag/ingestion/document_manager.py`
