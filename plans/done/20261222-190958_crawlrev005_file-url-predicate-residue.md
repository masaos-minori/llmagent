# crawlrev005: Land the deferred crawler-side file URL predicate consolidation

## Goal
- Complete the ingestionrev004 deferral: the crawler side dispatches, persists, and validates file URLs through the shared `rag.utils` predicate plus the deferred path extractor, so one owner decides the file/http rule everywhere in production.

## Priority
Medium

## Scope
- **In-Scope**: `crawler.py`'s dispatch test and prefix slice; `crawl_persister.py`'s producer form decided against the extractor; `crawler_utils.py` `_validate_target_url`'s scheme-set variant; the extractor (and producer builder) added to `rag/utils.py`; tests for dispatch, percent-encoded paths, and the bare-prefix edge; the two doc sections naming the predicate and extractor.
- **Out-of-Scope**: `validate_url`'s behavior (settled by ingestrev004); `--targets-file` CLI behavior (crawlrev012 landed, pinned by `test_crawler_cli_claims.py`); stored `documents.url` values (not rewritten); other schemes (`file:` without slashes, Windows paths, `s3://` — deferred by the ingestrev004 plan).
- **Dependencies**: ingestrev004 (landed, crawler half deferred) — the deferral this Plan claims; crawlrev012 (landed) — the CLI behavior to leave unchanged.
  - **Depends on**: none — no open Plan or Issue changes a file or contract this Plan's target rows depend on.

## Background
Verified at current source (`ce4c9bee2`):
- `scripts/rag/ingestion/crawler.py` `WebCrawler.crawl` dispatches with `url.startswith("file://")` and slices `Path(url[len("file://") :])` (`:163-164`), so a bare `file://` produces a `crawl_file(Path(""))` attempt caught as an `OSError` log — while `is_local_file_url` rejects the bare prefix (`rag/utils.py:194-201`) (checked in Step 2).
- `scripts/rag/ingestion/crawl_persister.py` writes `url = f"file://{path.resolve()}"` (`:103`); `scripts/rag/ingestion/crawler_utils.py` `_validate_target_url` accepts the `{"http", "https", "file"}` scheme set (`:64-73`, used at `:105`), so a bare `file://` and a `file:/x` pass `--targets-file` validation today and fail only downstream (checked in Step 2).
- The ingestrev004 Plan records the deferral verbatim: the three crawler-side sites "belong to the crawler review batch"; "the path extractor of the Issue's Option A ... has no production consumer ... it lands with the crawler-side change" (`plans/done/20261217-175949_ingestrev004_file-url-predicate-sites.md:12`, `:29`); its acceptance criterion was scoped "outside `crawler.py`, `crawl_persister.py` and `crawler_utils.py`" (`:30`, `:52`). `implementations/` (open procedures) contains no crawler file-url procedure (directory listing checked in Step 2).
- Option A's deferred half is defined in the source Issue as "a pair of small functions: one predicate and one that returns the local path (or `None`)" (`issues/done/20261214-215048_ingestrev004_file-url-predicate-sites.md:66-68`) (checked in Step 2).
- Harnesses: `tests/rag/ingestion/test_crawler_targets_file.py` has `test_parse_targets_file_file_url` (`:27`), `test_parse_targets_file_invalid_scheme` (`:37`), and the dispatch pin `test_crawl_dispatches_file_url_to_crawl_file` (`:108`); `tests/rag/test_rag_utils.py` has the `TestIsLocalFileUrl` decision-table class (`:160-175`) (checked in Step 3).
- Docs today: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:51` describes the predicate with no extractor; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:105` states the producer form "stored as `file://{absolute_path}`" (checked in Step 3).

## Problem
Two divergent owners of the same file/http dispatch rule: the crawler trio keeps its own copies while the shared predicate landed everywhere else, the prefix slice mishandles percent-encoded paths and `file://host/path` forms, and the deferred acceptance criterion ("the scheme literal occurs exactly once in the production tree") still cannot hold unscoped.

## Reason for Change
The predicate landed as the precondition for exactly this step; completing the recorded deferral closes claimed work rather than opening new design.

## Implementation Intent
Land exactly the plan's deferred crawler half (Issue instruction): replace `crawler.py`'s test and slice with `is_local_file_url` plus the deferred extractor added to `rag/utils.py`, decide `crawl_persister.py`'s producer form against the extractor's output (recommended: a shared builder), and align `_validate_target_url`'s scheme-set variant in the same pass.

## Requirements
- `REQ-001`: `scripts/rag/utils.py` gains the deferred path extractor next to the predicate (Option A pair): it returns the decoded local `Path` for a `file://` URL whose authority is empty or `localhost`, and None otherwise (bare prefix, non-localhost authority, non-file URLs).
- `REQ-002`: `crawler.py`'s dispatch tests with `is_local_file_url` and extracts with the shared extractor; a bare `file://` is rejected identically to the shared predicate (no `crawl_file(Path(""))` attempt) and a percent-encoded path resolves to the decoded path.
- `REQ-003`: `crawl_persister.py` produces the file URL through a `rag/utils.py` builder whose output is byte-identical to today's `f"file://{path.resolve()}"`, so stored `documents.url` values are not rewritten; after this Plan no production site outside `rag/utils.py` writes the `file://` literal and no production file contains `startswith("file://")`.
- `REQ-004`: `crawler_utils.py` `_validate_target_url` accepts a URL only when `validate_url(url)` or `is_local_file_url(url)` holds; bare `file://` and `file:/x` are then rejected at `--targets-file` parsing, and the `--targets-file` CLI behavior otherwise stays as pinned by crawlrev012.
- `REQ-005`: Tests pin dispatch behavior for percent-encoded paths, the bare-prefix edge, the `file://host/path` form, and the extractor decision table; existing `test_crawler_targets_file.py` pins stay green.
- `REQ-006`: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (Local File Injection) and `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` describe the single predicate and the extractor.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/utils.py` | Modify | Add the deferred path extractor and the producer builder next to `is_local_file_url` | REQ-001, REQ-003 | `is_local_file_url` and `_LOCAL_FILE_URL_PREFIX` at `:191-201`; deferral recorded at `plans/done/20261217-175949_...md:12` `:29` (checked in Step 2) | `tests/rag/test_rag_utils.py` | Verified |
| `scripts/rag/ingestion/crawler.py` | Modify | Replace the `startswith` test and prefix slice with `is_local_file_url` + the shared extractor | REQ-002 | `crawler.py:163-164` (checked in Step 2) | `tests/rag/ingestion/test_crawler_targets_file.py` | Verified |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Route the producer through the shared builder, output byte-identical | REQ-003 | `crawl_persister.py:103` (checked in Step 2) | `tests/rag/ingestion/test_crawler_targets_file.py` | Verified |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Re-express `_validate_target_url` as `validate_url` or `is_local_file_url` | REQ-004 | `crawler_utils.py:64-73`, used at `:105` (checked in Step 2) | `tests/rag/ingestion/test_crawler_targets_file.py` | Verified |
| `tests/rag/ingestion/test_crawler_targets_file.py` | Modify | Add dispatch-edge cases: percent-encoded path, bare prefix, `file://host/path` | REQ-005 | pins at `:27`, `:37`, `:108` (checked in Step 3) | itself | Verified |
| `tests/rag/test_rag_utils.py` | Modify | Add the extractor decision table beside `TestIsLocalFileUrl` | REQ-001, REQ-005 | `TestIsLocalFileUrl` at `:160-175` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | State the shared predicate/extractor/builder at the Local File Injection section | REQ-006 | producer wording at `:105` (checked in Step 3) | N/A: doc row checked by the docs-consistency gate | Verified |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Extend the predicate bullet to name the extractor and builder | REQ-006 | predicate bullet at `:51` with no extractor (checked in Step 3) | N/A: doc row checked by the docs-consistency gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261217-175949_ingestrev004_file-url-predicate-sites.md` | The deferral text, the Option A extractor definition, and the scoped acceptance criterion this Plan completes unscoped | `scripts/rag/utils.py` / REQ-001 |
| `issues/done/20261214-215048_ingestrev004_file-url-predicate-sites.md` | Option A's shape: "one predicate and one that returns the local path (or `None`)" (`:66-68`) | `scripts/rag/utils.py` / REQ-001 |
| `tests/rag/ingestion/test_crawler_cli_claims.py` | crawlrev012 CLI pins that must stay green unmodified | `scripts/rag/ingestion/crawler_utils.py` / REQ-004 |
| `tests/rag/test_removed_utils_names.py` | Kept-name/removed-name checks that must stay green when new public names are added (`test_rag_utils.py` precedent at `:31`-`:52` per the ingestrev004 Plan) | `scripts/rag/utils.py` / REQ-001 |
| `scripts/rag/ingestion/document_manager.py`, `chunk_grouping.py`, `transaction_commit.py`, `ingester.py` | Already-migrated sites the Issue instruction forbids re-litigating; they stay green unmodified | `scripts/rag/utils.py` / REQ-001 |

## Acceptance Criteria
- `AC-1`: `rg 'startswith("file://")' scripts/` returns nothing (REQ-002, REQ-003).
- `AC-2`: The extractor has a named production consumer: `crawler.py`'s dispatch calls it (REQ-002).
- `AC-3`: Tests pin the dispatch edges: a percent-encoded path resolves decoded, bare `file://` is rejected without a `crawl_file(Path(""))` attempt identically to the shared predicate, `file://host/path` yields no `crawl_file` attempt, and the extractor decision table passes (REQ-001, REQ-005).
- `AC-4`: The `--targets-file` pins (`test_parse_targets_file_http`, `test_parse_targets_file_file_url`, `test_parse_targets_file_invalid_scheme`, `test_parse_targets_file_invalid_lang`, `test_main_url_and_targets_file_conflict`, `test_crawler_cli_claims.py`) stay green (REQ-004).
- `AC-5`: The named docs describe the single predicate and extractor in their sections (REQ-006).

## Tests
- `REQ-001`/`REQ-005`: targeted pytest on `tests/rag/ingestion/test_crawler_targets_file.py` and `tests/rag/test_rag_utils.py`; no full-suite run beyond the validation gates' coverage pass. New cases: extractor decision table (bare prefix, `file:///a%20b.md` → `/a b`, `file://host/path` → None, non-file URL → None); dispatch pins driving `WebCrawler.crawl` with a percent-encoded target persisting the decoded file, a bare `file://` target taking no `crawl_file` attempt, and a `file://host/path` target taking no `crawl_file` attempt; `_validate_target_url` cases asserting bare `file://` and `file:/x` are rejected at parse.
- Regression pins: the five `test_parse_targets_file_*` cases, `test_crawl_dispatches_file_url_to_crawl_file`, `TestIsLocalFileUrl`, `tests/rag/ingestion/test_crawler_cli_claims.py`, and `tests/rag/test_removed_utils_names.py` keep their current assertions.

## Documentation Impact
Required: the Local File Injection section of `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (`:105`) and the predicate bullet in `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` (`:51`) are updated to describe the single predicate and the extractor (and the builder that owns the literal) (driven by REQ-006). Target docs named via `docs/00_index.md`'s "Document References by Task" mapping (RAG ingestion-crawler and shared-utilities rows).

## Assumptions
- The Step 8b overlap report flags `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` as shared with the crawlrev001 and crawlrev002 Plans; judged compatible: those Plans edit the Redirect Handling bullet (`:99`) and its freshness sentence, this Plan edits the Local File Injection section (`:105`-`:121`) — different sections, no shared sentence.
- The Issue's `Needs confirmation` on `crawl_persister.py`'s producer form was decided in planning with the recommended proposal: the producer routes through the shared builder, because the Issue's Required Changes demand the literal be written only in `rag/utils.py` and the builder's output (`_LOCAL_FILE_URL_PREFIX + str(path.resolve())`) is byte-identical to today's f-string, so stored and future `documents.url` values are unchanged. Recorded in Design.
- The extractor is percent-decoding per URL semantics (Option A's deferred half; the Issue names percent-encoded paths as the slice mishandling it must fix). Known accepted edge: a `file://` URL carrying a raw, unescaped `%` in the path decodes differently than today's raw slice; raw `%` is invalid per URL syntax and the Issue pins percent-encoded behavior instead. Recorded as Risk.
- `is_local_file_url` itself is not modified: its documented rule (prefix with a non-empty remainder) stays the necessary-condition predicate; the extractor adds the authority and decoding rules and is the full dispatch path rule.
- A `file://` URL rejected by dispatch falls through to the fetch path or the parse-time rejection rather than a new refusal log line, reusing the existing "non-public destination" and parse-error behaviors instead of adding wording.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner confirms the shared-builder producer form over leaving `crawl_persister.py`'s f-string as the sole literal (the Issue's `Needs confirmation`) | No recorded owner decision; the ingestrev004 Plan left the producer shape to this pass | Proceed with the recommended builder (byte-identical output, literal single-owned per the Issue's Required Changes); an owner veto before implementation reverts only the producer row | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/utils.py` | Modify | Medium: new public functions consumed by four crawler-side sites; existing exports unchanged | 6 | High (84% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Low: dispatch test/slice replaced; signatures and CLI unchanged | 9 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Low: one producer expression replaced with an identical-output call | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Low: `_validate_target_url` body only; callers unchanged | 9 | High (89% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_targets_file.py` | Modify | Low: added cases only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_utils.py` | Modify | Low: added decision-table class only | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low: citation, sentence, row or test cases only | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Low: citation, sentence, row or test cases only | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification (8 target files; consolidation across the ingestion layer and shared utility module). Path B analyses completed in Step 5:
- Architecture: import direction unchanged — the crawler trio already imports `rag.utils` (`crawler_utils.py:25` imports `validate_url`), so the predicate, extractor, and builder cross no new boundary; `uv run lint-imports` at Step 5 of crawlrev002 (`ce4c9bee2`, 10 kept / 0 broken) is unaffected (no new cross-layer import). Dependency graph: the extractor's production consumers are exactly `crawler.py`'s dispatch (the named consumer the ingestrev004 Plan lacked, `:29` vulture-finding note closed); the builder's only consumer is `crawl_persister.py`.
- Historical analysis: `plans/done/20261217-175949_ingestrev004_file-url-predicate-sites.md` records the deferral (`:12`), the scoped acceptance criterion (`:30`), the extractor-without-consumer decision (`:29`), and the follow-up instruction "replace `crawler.py`'s test and slice with the shared predicate plus an extractor added then" (`:108`). This Plan lands that recorded follow-up without re-litigating the migrated ingestion sites (Issue instruction).
- Route decision on the extractor (Option A's deferred half, Issue's `Implementation Intent`): `local_file_url_path(url) -> Path | None` — None unless `is_local_file_url(url)`; then `urlparse` authority must be empty or `localhost`; the returned path is `unquote(parsed.path)`. Alternatives — keep the raw slice in `crawler.py` (rejected: it is the named defect: percent-encoded paths and `file://host/path` forms) and percent-encode in the builder (rejected: it would rewrite the stored `documents.url` key form for future runs against existing rows, violating the Issue constraint "stored `documents.url` values are not rewritten" and re-crawl dedup).
- Producer decision (Issue's `Needs confirmation`, proceeded with the recommended proposal): shared builder `local_file_url(path) -> str` = `_LOCAL_FILE_URL_PREFIX + str(path.resolve())`, byte-identical to `crawl_persister.py:103`; alternative — keep the f-string literal — rejected against the Issue's Required Changes (literal written only in `rag/utils.py`) and the unscoped deferred acceptance criterion.
- Persisted schema check: not applicable — no DDL and no stored-value rewrite; recorded because `documents.url` values are pinned unchanged (Issue constraint).
- Predictable fallout check (Step 3): `rag/utils.py` is small with headroom (module 8501 B at the ingestrev004 Plan re-verification, `:110`; live size in `rules/toolchain.md` gate terms below the 32768 B gate); `tests/rag/test_removed_utils_names.py` kept-name checks tolerate new public names (ingestrev004 Plan precedent `:110`); no `registry/manifests/*.yaml` row names `is_local_file_url` or file-URL rules (`rg` over `registry/manifests/` reports none) — not affected; tool inventory and generated blocks not affected.
- Validation quality baseline (recorded at `ce4c9bee2` with the crawlrev001 cycle): full parallel suite with the section 7 marker filter and `--cov=scripts` — 20326 passed, 1 skipped; coverage TOTAL 97%; `diff-cover coverage.xml --compare-branch=master` reports no changed lines on the clean tree. The `--fail-under=90` gate applies to the implementation diff.

## Implementation steps
1. **Phase 1: Shared utilities**
   - [ ] Add `local_file_url_path` (extractor) and `local_file_url` (builder) to `scripts/rag/utils.py` beside `is_local_file_url`, with the decision-table tests in `tests/rag/test_rag_utils.py` (REQ-001, REQ-003; `scripts/rag/utils.py`, `tests/rag/test_rag_utils.py`)
2. **Phase 2: Crawler-side replacement**
   - [ ] Replace the dispatch test/slice in `scripts/rag/ingestion/crawler.py` with `is_local_file_url` + `local_file_url_path`, route `crawl_persister.py`'s producer through `local_file_url`, and re-express `_validate_target_url` as `validate_url` or `is_local_file_url` (REQ-002, REQ-003, REQ-004; `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/crawler_utils.py`)
3. **Phase 3: Regression Tests**
   - [ ] Add the dispatch-edge and validation cases to `tests/rag/ingestion/test_crawler_targets_file.py` (percent-encoded, bare prefix, `file://host/path`, `file:/x`) keeping the crawlrev012 CLI pins green (REQ-004, REQ-005; `tests/rag/ingestion/test_crawler_targets_file.py`)
4. **Phase 4: Documentation & Verification**
   - [ ] Update the Local File Injection section in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and the predicate bullet in `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` (REQ-006; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`)
   - [ ] Run the targeted pytest pair plus `tests/rag/ingestion/test_crawler_cli_claims.py` and `tests/rag/test_removed_utils_names.py`, `rg 'startswith("file://")' scripts/` (AC-1), then `uv run python tools/run_validation_gates.py` and the `rules/toolchain.md` section 7 diff-cover sequence; deploy check: no `deploy.sh` change needed (all changed `scripts/` files are rsynced) (REQ-001-REQ-006; all target files)

### Release units
N/A: no release unit — Phase 1 lands inert (new functions without consumers until Phase 2 wires them) and every phase passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/utils.py`, `scripts/rag/ingestion/crawler.py`, `crawl_persister.py`, `crawler_utils.py` | Unit decision tables plus dispatch integration through `WebCrawler.crawl` with tmp_path files | `uv run pytest tests/rag/test_rag_utils.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_cli_claims.py tests/rag/test_removed_utils_names.py -q` | New extractor/dispatch/validation cases pass (AC-2, AC-3, AC-4); existing pins green |
| All changed files | Literal-ownership check, static gates, diff coverage | `rg -n 'startswith("file://")' scripts/` (no hits), `uv run python tools/run_validation_gates.py`, then `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ruff/mypy clean; docs consistency clean for the RAG domain; diff-cover at least 90% on changed `scripts/` lines (baseline 97% TOTAL recorded in Design) |

## Risks
- **Risk**: a `file://` target with a raw unescaped `%` in the path now decodes differently than the raw slice (rare malformed URL) → **Mitigation**: raw `%` is invalid per URL syntax; the change is the Issue's named fix direction (percent-encoded tests pinned); documented in the extractor docstring so the behavior is named, not accidental.
- **Risk**: dispatch fall-through changes the failure log for rejected file URLs (from `OSError` crawl-failed log to parse-rejection or "non-public destination") → **Mitigation**: both are refusal logs with distinct existing reasons; no stored state changes; the new tests assert no `crawl_file` attempt rather than log wording, and log-wording pins in the named test modules stay green.
- **Risk**: the two crawler docs shared with crawlrev001/crawlrev002 Plans (`rag_02_02`) invite textual conflicts → **Mitigation**: this Plan edits only the Local File Injection section (`:105`-`:121`), those Plans edit the Redirect Handling bullet (`:99`); symbol-anchored procedure steps.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: utils extractor + builder and their tests | Completed | — | 20261223-072401 |  |
| 2 | Phase 2: crawler-side replacement | Completed | — | 20261223-072401 |  |
| 3 | Phase 3: dispatch/validation tests | Completed | — | 20261223-072401 |  |
| 4 | Phase 4: docs and verification | Completed | — | 20261223-072401 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-200149_01_scripts_rag_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-200149_02_scripts_rag_ingestion_crawler.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-200149_03_scripts_rag_ingestion_crawl_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-200149_04_scripts_rag_ingestion_crawler_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-200149_05_tests_rag_ingestion_test_crawler_targets_file.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-200149_07_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-200149_08_docs_21_rag_rag_02_09_ingestion_pipeline-shared-utilities.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-045559_crawlrev005_file-url-predicate-residue.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-190958
- **Evidence revision**: ce4c9bee2aba9ebf9eef5b2d75835f809f6ff2b7
- **Related target files**: `scripts/rag/utils.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/crawler_utils.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/test_rag_utils.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent + Background; Option A pair defined at `issues/done/20261214-215048_ingestrev004_file-url-predicate-sites.md:66-68` and deferred at `plans/done/20261217-175949_ingestrev004_file-url-predicate-sites.md:12` `:29` (checked in Step 2) | `scripts/rag/utils.py` | 1 | AC-3 | `tests/rag/test_rag_utils.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes + Constraints; producer verified at `scripts/rag/ingestion/crawl_persister.py:103` (checked in Step 2) | `scripts/rag/utils.py` | 1 | AC-1 | `tests/rag/test_rag_utils.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes + Target Files; dispatch test and slice verified at `scripts/rag/ingestion/crawler.py:163-164` (checked in Step 2) | `scripts/rag/ingestion/crawler.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_crawler_targets_file.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes + Constraints; producer verified at `scripts/rag/ingestion/crawl_persister.py:103` (checked in Step 2) | `scripts/rag/ingestion/crawl_persister.py` | 2 | AC-1 | `tests/rag/ingestion/test_crawler_targets_file.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent + Constraints; scheme-set variant verified at `scripts/rag/ingestion/crawler_utils.py:64-73` used at `:105` (checked in Step 2) | `scripts/rag/ingestion/crawler_utils.py` | 2 | AC-4 | `tests/rag/ingestion/test_crawler_targets_file.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes + Acceptance Criteria; harness pins verified at `tests/rag/ingestion/test_crawler_targets_file.py:27` `:37` `:108` (checked in Step 3) | `tests/rag/ingestion/test_crawler_targets_file.py` | 3 | AC-3 | `tests/rag/ingestion/test_crawler_targets_file.py` | Explicit in issue |
| REQ-001 | Implementation Intent + Background; Option A pair defined at `issues/done/20261214-215048_ingestrev004_file-url-predicate-sites.md:66-68` and deferred at `plans/done/20261217-175949_ingestrev004_file-url-predicate-sites.md:12` `:29` (checked in Step 2) | `tests/rag/test_rag_utils.py` | 1 | AC-3 | `tests/rag/test_rag_utils.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes + Acceptance Criteria; harness pins verified at `tests/rag/ingestion/test_crawler_targets_file.py:27` `:37` `:108` (checked in Step 3) | `tests/rag/test_rag_utils.py` | 1 | AC-3 | `tests/rag/test_rag_utils.py` | Explicit in issue |
| REQ-006 | Documentation Impact; current wording verified at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:105` and `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:51` (checked in Step 3) | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 4 | AC-5 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; current wording verified at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:105` and `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:51` (checked in Step 3) | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | 4 | AC-5 | Validation plan row 2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-200149 -->
