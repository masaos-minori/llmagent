## Goal
- Add the dispatch-edge and validation regression cases to `tests/rag/ingestion/test_crawler_targets_file.py`: percent-encoded paths, the bare-prefix edge, the `file://host/path` form, and `file:/x` rejection, keeping the crawlrev012 CLI pins green (REQ-004, REQ-005).

## Scope
**Release unit**: N/A: no release unit (Plan Release units).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — pins verified unchanged at revision ce4c9bee2aba: `tests/rag/ingestion/test_crawler_targets_file.py:27` (`test_parse_targets_file_file_url`), `:37` (`test_parse_targets_file_invalid_scheme`), `:108` (`test_crawl_dispatches_file_url_to_crawl_file`).
- Depends on the sibling code documents landing first (extractor/builder in rag/utils.py, dispatch in crawler.py, validator in crawler_utils.py); run this file's new cases after them in the same implementation pass.
- New test names are written in plain words here; the implementing pass names them following the file's existing `test_parse_targets_file_*` / `test_crawl_*` naming style.
- 20261223 adversarial re-verification: pins confirmed unchanged at `:27` (`test_parse_targets_file_file_url`, uses `file:///path/to/file.py`, still accepted by the new validator), `:37` (`test_parse_targets_file_invalid_scheme`, `ftp://`, message match `unsupported URL scheme`), `:108` (`test_crawl_dispatches_file_url_to_crawl_file`, `file:///`-form URL, still dispatches).

## Design decisions
- Each edge gets its own case rather than parametrizing the existing dispatch test: the edges assert different outcomes (decoded dispatch vs. refusal-without-attempt vs. parse-time ValueError), matching AC-3's enumeration.
- Refusal assertions observe the absence of a `crawl_file` attempt (the file's existing spy/monkeypatch dispatch harness from `test_crawl_dispatches_file_url_to_crawl_file`, `:108`) rather than log text.

## Alternatives considered
- Extending `test_crawler_cli_claims.py` instead: rejected — that file pins crawlrev012 CLI claims that must stay unmodified (AC-4); the edges belong to this file's dispatch/validation scope.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_targets_file.py`

### Procedure
- Add cases (new, existing harness at `:108`): percent-encoded `file:///tmp/x%20y.py` dispatches to the file crawl with the decoded path; bare `file://` produces no file-crawl attempt (identical refusal shape as the shared predicate); `file://host/path` produces no file-crawl attempt.
- Add parse-time validation cases: a targets-file entry with `file:/x` raises the existing unsupported-scheme `ValueError`; a bare `file://` entry likewise raises it.
- Do not modify the existing pins at `:27`, `:37`, `:108` or the CLI claims file.

### Method
- Reuse the module's tmp_path targets-file writers and the crawl_file spy pattern; assert decoded-path equality against the tmp_path file that actually exists, so the percent-decode is proven end to end.

### Details
- `file://localhost/abs` may be covered as a positive companion of the authority rule (accepted, decoded) since the extractor's rule names it.

## Compatibility considerations
- `tests/rag/ingestion/test_crawler_cli_claims.py` and `tests/rag/test_removed_utils_names.py` run in the same validation command and stay green unmodified (AC-1/AC-4 verification pair).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_utils.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_cli_claims.py tests/rag/test_removed_utils_names.py -q` (Plan Validation plan row 1): new cases pass (AC-3, AC-4); existing pins green.
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90`.

## Completion criteria
- AC-3 fully pinned by this file (percent-encoded decoded, bare prefix refused, `file://host/path` refused) and AC-4 pins green; `file:/x` rejected at parse time (REQ-004).

## Out of Scope
- Extractor decision-table tests (companion of the rag/utils row, `tests/rag/test_rag_utils.py`); CLI claim pins (crawlrev012).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add dispatch-edge and parse-time validation cases | Completed | 20261223 | 20261223 | 6 new cases: percent-encoded decoded dispatch, `file://localhost` positive, `file://`/`file://host/path` refusal without attempt, `file:/x` and bare `file://` parse-time `ValueError`; pins `:27` `:37` `:108` unmodified |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223 | 20261223 | 14 passed for this file (88 for the Plan Validation plan row 1 set, 20261223); full suite + diff-cover run once at end of the pass |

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
- **Requirement ID**: `REQ-005` (dispatch-edge tests), `REQ-004` (parse-time rejection cases)
- **Source issue**: `issues/done/20261221-045559_crawlrev005_file-url-predicate-residue.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200149
- **Related target files**: `tests/rag/ingestion/test_crawler_targets_file.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawler_utils.py`
