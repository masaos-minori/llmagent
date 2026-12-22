## Goal
- Route the file-URL producer in `crawl_persister.py` through the shared `rag/utils.py` builder so the `file://` literal is written only in `rag/utils.py`, with byte-identical stored values (REQ-003).

## Scope
**Release unit**: N/A: no release unit (Plan Release units).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — `scripts/rag/ingestion/crawl_persister.py:103` (`url = f"file://{path.resolve()}"`) verified unchanged at revision ce4c9bee2aba.
- UNK-01 (non-blocking, the Issue's `Needs confirmation` on the producer form): proceed with the recommended shared builder per the Issue's Required Changes (literal single-owned). Caveat: an owner veto before implementation reverts only this row — the f-string form stays and the builder stays unused.
- Depends on the sibling document `implementations/20261222-200149_01_scripts_rag_utils.py.md` (defines the builder).
- 20261223 adversarial re-verification: `crawl_persister.py:103` confirmed unchanged; confirmed the module has no `rag.utils` import today, so the procedure's create-the-import-line branch applies (ruff `I` places it after the `rag.ingestion.*` group; `rag.ingestion` -> `rag.utils` is an existing contract edge, other ingestion modules already import `rag.utils`). UNK-01: proceed with the recommended shared builder per the owner instruction.

## Design decisions
- Builder call replaces the f-string verbatim: `url = local_file_url(path)` where the builder is `_LOCAL_FILE_URL_PREFIX + str(path.resolve())` — byte-identical output is a hard constraint (stored `documents.url` values are not rewritten, persisted-schema check recorded not applicable in the Plan Design).

## Alternatives considered
- Keep the f-string as the sole producer literal: rejected in the Plan against the Issue's Required Changes and the deferred acceptance criterion (literal written only in `rag/utils.py`); recorded per UNK-01's owner-veto fallback.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`

### Procedure
- Replace `url = f"file://{path.resolve()}"` at `:103` with `url = local_file_url(path)`.
- Add `local_file_url` (new) to the module's `rag.utils` import (or create the import line if the module does not yet import `rag.utils`).

### Method
- One-line substitution; `path.resolve()` moves into the builder, so the freshness/stat handling around `:103` (`path.stat()`, mtime conversion) stays untouched.

### Details
- `path` is already a `Path` at this call site (the `crawl_file` flow), matching the builder's parameter type.

## Compatibility considerations
- Stored `documents.url` values and re-crawl dedup unaffected (byte-identical output); the freshness log wording in `document_manager.py` that mentions `file://` is out of scope (not a target row, log wording not a producer site).
- The freshness lookup and persist keys for file URLs are unchanged.

## Security considerations
- N/A: literal-ownership consolidation; no behavior change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_utils.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_cli_claims.py tests/rag/test_removed_utils_names.py -q` (Plan Validation plan row 1): the existing `file://` persist pins stay green unchanged (byte-identical form).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence.

## Completion criteria
- No production site outside `scripts/rag/utils.py` writes the `file://` literal (REQ-003; verified by `rg` for the f-string/slice forms at implementation review) and existing persist pins pass unchanged.

## Out of Scope
- The dispatch site (crawler.py row); the validation site (crawler_utils.py row); stored value rewrites (forbidden).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Route the producer through the shared builder | Completed | 20261223 | 20261223 | New `from rag.utils import local_file_url` line created (module had no direct import); `rg` confirms no producer literal site outside `scripts/rag/utils.py` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223 | 20261223 | ruff Pass; persist pins 11 passed (20261223); byte-identical output proven by builder test (row 1) |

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
- **Requirement ID**: `REQ-003` (producer through shared builder, byte-identical)
- **Source issue**: `issues/done/20261221-045559_crawlrev005_file-url-predicate-residue.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200149
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/utils.py`
