## Goal
- Replace `crawler.py`'s `startswith("file://")` test and prefix slice with the shared `is_local_file_url` predicate plus the shared `local_file_url_path` (new) extractor, so dispatch refuses bare `file://` and `file://host/path` instead of attempting `crawl_file` on a bogus path, and percent-encoded paths dispatch decoded (REQ-002).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 2 wires the Phase 1 functions).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — `scripts/rag/ingestion/crawler.py:163-164` verified unchanged at revision ce4c9bee2aba (the only `startswith("file://")` hit in `scripts/`).
- Depends on the sibling document `implementations/20261222-200149_01_scripts_rag_utils.py.md` landing first (the extractor is defined there).
- UNK-01 (producer-form confirmation) does not touch this row; recorded in the rag/utils document.
- 20261223 adversarial re-verification: `crawler.py:163-164` confirmed unchanged; confirmed it is the only `startswith("file://")` hit in `scripts/` (AC-1). `Path` stays in the import block (`crawl_file` annotation `:149` and `:230` still use it). The refusal `continue` matches the existing per-target `try/except` loop shape.

## Design decisions
- Authority refusal decision sits at the dispatch site: when `is_local_file_url(url)` holds but the extractor returns None (`file://host/path` form), the dispatcher logs a refusal naming the URL and skips the target — no `crawl_file` attempt and no fall-through to `crawl_site` (AC-3; the URL is not an http(s) fetch target).
- Import direction unchanged: the crawler trio imports `rag.utils` consumers (Plan Design), no new boundary. 20261223 correction: `crawler.py` has no direct `rag.utils` import line — its `validate_url` comes from `crawler_utils` (`crawler.py:24-30`); add a new `from rag.utils import is_local_file_url, local_file_url_path` line instead of extending an existing one.

## Alternatives considered
- Fall through to `crawl_site` when the extractor returns None: rejected — an http(s) fetch of a `file://` string would add a misleading fetch-side refusal log; the crawl side owns this decision (Plan Design dependency graph names this dispatch as the extractor's consumer).

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
- In the crawl dispatch loop (`:160-167`), replace `if url.startswith("file://"):` and `self.crawl_file(Path(url[len("file://") :]), lang)` with: `if is_local_file_url(url):` then `path = local_file_url_path(url)`; when `path is None`, log `logger.warning("refused file URL target: %s (file authority must be empty or localhost)", url)` and `continue`; otherwise `self.crawl_file(path, lang)`.
- Keep the `else: await self.orchestrator.crawl_site(url, lang)` branch and the surrounding `try/except` unchanged.
- Add a `from rag.utils import is_local_file_url, local_file_url_path` import line (no direct `rag.utils` import exists in `crawler.py`; the `crawler_utils` import block stays as is).

### Method
- Decision order: predicate, then extraction; the only removal is the raw slice, which the extractor replaces with a decoding, authority-checked version (REQ-002 percent-encoding fix).

### Details
- `AC-1` contribution: this row deletes the last `startswith("file://")` occurrence in `scripts/` (verified at `scripts/rag/ingestion/crawler.py:163`).
- If `Path` becomes unused in the import block after the slice removal, drop it (ruff gate enforces anyway).

## Compatibility considerations
- `crawl_file(Path, lang)` signature unchanged; `--targets-file` CLI behavior untouched (crawlrev012 pins in `tests/rag/ingestion/test_crawler_cli_claims.py` stay green, AC-4).
- `test_crawl_dispatches_file_url_to_crawl_file` (`tests/rag/ingestion/test_crawler_targets_file.py:108`) stays green: a valid `file:///...` URL still dispatches to `crawl_file`.

## Security considerations
- Closing the `file://host/path` mishandling prevents dispatching an attacker-supplied authority string as a filesystem path (Plan Goal).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_utils.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_cli_claims.py tests/rag/test_removed_utils_names.py -q` (Plan Validation plan row 1): dispatch edge cases pass (AC-2, AC-3); CLI pins green (AC-4).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence.

## Completion criteria
- `rg 'startswith("file://")' scripts/` returns nothing after this row (AC-1); the extractor has a named production consumer here (AC-2); percent-encoded dispatch resolves decoded and `file://host/path` produces no `crawl_file` attempt (AC-3).

## Out of Scope
- `--targets-file` CLI behavior (crawlrev012, landed); persist-side form (crawl_persister row); validation-site form (crawler_utils row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the dispatch test/slice with the shared predicate + extractor | Completed | 20261223 | 20261223 | Landed after the rag/utils sibling document; new `rag.utils` import line added |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223 | 20261223 | `rg` confirms no `startswith("file://")` in `scripts/`; pins 16 passed (20261223) |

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
- **Requirement ID**: `REQ-002` (dispatch via shared predicate + extractor)
- **Source issue**: `issues/done/20261221-045559_crawlrev005_file-url-predicate-residue.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200149
- **Related target files**: `scripts/rag/ingestion/crawler.py`, `scripts/rag/utils.py`, `tests/rag/ingestion/test_crawler_targets_file.py`
