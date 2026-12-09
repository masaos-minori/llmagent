## Goal

Correct the stale docstrings in `scripts/rag/ingestion/crawler_utils.py`: `parse_targets_file()`'s reference to a
nonexistent config file, and the two sentences that still present `host_is_public()` as part of the fetch path
(REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/rag/ingestion/crawler_utils.py`: the `parse_targets_file()` docstring (`:51` def, `:52`-`:60`, stale line
  `:55`), the last sentence of the `redirect_allowed()` docstring (`:118`-`:128`), and the `host_is_public()`
  docstring (`:221` def, `:222`-`:231`).
- No signature, body, or behavior change, and no test change.

## Assumptions
- `config/rag_pipeline.toml` does not exist in the repository; the config files are `config/rag_pipeline_mcp_server.toml`
  and the `target_urls` shape lives in `config/crawler.toml:76-77` (`# target_urls: list of [url, lang] pairs` plus
  the `target_urls = [` list). `scripts/rag/ingestion/crawler.py:194` documents the CLI flag with the same shape:
  "Path to a TOML file containing `target_urls = [[url, lang], ...]` pairs."
- `host_is_public()` (`:221`) has no consumer under `scripts/` at HEAD `70d4833ce`. The fetch path resolves through
  `resolve_and_classify()` (`:170`) and connects to `pinned_url()` (`:208`): `scripts/rag/ingestion/http_fetcher.py:132`
  and `:257`, and `scripts/rag/ingestion/robots.py:31`. Only
  `tests/rag/ingestion/test_crawler_redirects.py:27` imports `host_is_public`.
- Finding recorded by Step 3a re-verification: the stale claim is not only inside `host_is_public()`'s own
  docstring. `redirect_allowed()`'s docstring ends with "A different host is refused here and falls through to the
  non-public-address check in ``host_is_public``" (`:127-128`), but the hop flow in
  `scripts/rag/ingestion/http_fetcher.py:253-257` calls `redirect_allowed()` and then `resolve_and_classify()`, and
  never `host_is_public`. Both sentences describe the same removed role and are corrected together.
- The rest of `host_is_public()`'s docstring is accurate and stays: it resolves once with the running loop's
  asynchronous resolver, fails closed on a resolution failure or empty result, and states that the resolution is not
  pinned to the connection.
- `parse_targets_file()`'s validation behavior (`:61-82`) and its `Raises:` section are accurate and stay.

## Design decisions
- Replace the nonexistent-file citation with the format's real owner, `config/crawler.toml`, and name the shape
  inline (`target_urls = [[url, lang], ...]`): the docstring's job is to state the accepted format, and pointing at a
  file that does not exist is the drift. Naming the shape as well as the file keeps the claim checkable if the config
  comment moves.
- In `redirect_allowed()`, name the function the caller actually uses after a refused hop (`resolve_and_classify`)
  instead of deleting the sentence: the sentence carries useful information about where a cross-host redirect ends up,
  and only the function name is wrong.
- In `host_is_public()`, add one sentence stating its role (a pre-request public-address classification helper, not
  the fetch path's resolver, which uses `resolve_and_classify` and `pinned_url`) rather than removing the function or
  the paragraph: the function is still tested and still classifies hosts, so the fix is to scope the claim.
- No deletion of `host_is_public()`: deleting an unused-in-production helper is a behavior change this Plan does not
  authorize, and `tests/rag/ingestion/test_crawler_redirects.py` pins its contract.

## Alternatives considered
- Cite `config/rag_pipeline_mcp_server.toml` in `parse_targets_file()` — rejected: that file has no `target_urls`
  key (its sections are the pipeline, `dedup` at `:113`, and `control` at `:123`), so replacing one wrong file name
  with another would re-introduce the same class of drift.
- Drop the `config/` citation entirely — considered: it would remove the drift, but the crawler's CLI and
  `config/crawler.toml` share the format, and the reference is what tells a reader where the shape is configured.
- Delete `host_is_public()` as dead code — rejected: REQ-001 authorizes text correction only, and the function has a
  test-owned contract (`tests/rag/ingestion/test_crawler_redirects.py:147-152`); removing it is a separate decision
  for a follow-up issue.

## Implementation
### Target file
`scripts/rag/ingestion/crawler_utils.py`
### Procedure
- Replace `parse_targets_file()`'s second docstring paragraph (`:54-55`) with:

  ```
      The file must contain a ``target_urls`` key with a list of [url, lang] 2-element
      lists, the same shape as ``target_urls = [[url, lang], ...]`` in
      ``config/crawler.toml``.
  ```
- Replace the last sentence of `redirect_allowed()`'s docstring (`:127-128`) with:

  ```
      A different host is refused here; the caller then judges the hop's own
      destination with :func:`resolve_and_classify`.
  ```
- Add one sentence to `host_is_public()`'s docstring, after the existing paragraph (`:222-230`):

  ```
      This is a pre-request classification helper: the crawl fetch path judges hosts with
      :func:`resolve_and_classify` and connects to :func:`pinned_url`, so it does not call
      this function.
  ```
- Leave every body unchanged.
### Method
Three docstring text edits; no signature, import, or behavior change.
### Details
- Keep each line inside the 88-character ruff line length and the 4-space docstring indentation the module uses.
- Keep the `:func:` cross-reference style already used in this module (`:177-180`, `:224-226`) so the three
  docstrings read as one family.
- Use double-backticked paths (``config/crawler.toml``) matching the existing style at `:54-55` and
  `http_fetcher.py:107`.

## Compatibility considerations
- Docstring-only change: `scripts/rag/ingestion/crawler.py:25` and `:206` keep calling `parse_targets_file()`
  unchanged, and `http_fetcher.py`/`robots.py` keep their `resolve_and_classify` path.
- The `redirect_allowed()` wording describes the caller's flow, so it stays true only while
  `http_fetcher.py:253-257` keeps that shape; the checker row 23 does not compare docstrings, and
  `tools/check_docs_consistency.py --check-doc-symbols` sees symbols, not sentences.
- CI steps unaffected: no annotation or import change (`.github/workflows/ci.yml:22-26`), and the file stays under
  the module-size gate.

## Security considerations
- The wording must not overstate the security property: `host_is_public()` resolves before the request and is not
  pinned, and the existing sentence about DNS rebinding stays unchanged. The added sentence narrows the claim rather
  than strengthening it.

## Rollback considerations
N/A: revert the commit. A revert re-introduces the citation of a nonexistent config file and the removed fetch-path
role.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Stale citation removed | `grep -n "rag_pipeline.toml" scripts/rag/ingestion/crawler_utils.py` | no match |
| Stale role removed | `grep -n "falls through to the non-public-address check" scripts/rag/ingestion/crawler_utils.py` | no match |
| Behavior unchanged | `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_targets_file.py` | all pass, no test edited |
| Lint | `uv run ruff check scripts/rag/ingestion/crawler_utils.py`; `uv run ruff format --check scripts/rag/ingestion/crawler_utils.py` | clean |
| Type check | `uv run mypy --no-namespace-packages scripts/rag/ingestion/crawler_utils.py` | clean |
| Security scan | `uv run bandit scripts/rag/ingestion/crawler_utils.py -c pyproject.toml` | no new finding |
| CLI still consistent | `grep -n "target_urls" scripts/rag/ingestion/crawler.py` | the `--targets-file` help text and the docstring describe the same shape |

## Completion criteria
- No text in the file cites `config/rag_pipeline.toml`, and the accepted shape is stated with `config/crawler.toml`
  (AC-001).
- Neither `host_is_public()` nor `redirect_allowed()` is described as part of the fetch path, and each names the
  function the fetch path actually uses (AC-001).
- All bodies are byte-identical, and the crawler tests pass without edits.

## Out of Scope
- Deleting `host_is_public()` or any other helper (see Alternatives considered; a follow-up issue if the owner wants
  the helper removed).
- `scripts/rag/ingestion/http_fetcher.py` and `scripts/rag/ingestion/robots.py` — read-only references for the fetch
  path.
- `config/crawler.toml` and `config/rag_pipeline_mcp_server.toml` — inputs the docstring names, never modified here.
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, which is not a frozen row of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the parse_targets_file config citation | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 2 | Correct redirect_allowed's last sentence | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 3 | Scope host_is_public's role sentence | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |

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
- **Requirement ID**: REQ-001 (`parse_targets_file()`'s nonexistent config citation and `host_is_public()`'s resolver
  docstring)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`
