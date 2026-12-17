## Goal
- Give `RobotsCache.is_allowed()` the docstring it does not have and write once, in this module, which enforcement site loads a parser before consulting the policy and which site may answer allow-by-default (REQ-004).

## Scope
**Release unit**: N/A: this row is docstring-only and can be validated on its own, so it is not a member of the plan's release unit.

## Assumptions
- `UNK-05` recommendation taken: no documentation change. `docs/21_rag/rag_05_03-logging.md` has no robots rows at HEAD, so the issue's assumption that the two robots log names live there is unsupported, and this row adds no log.
- `UNK-04` recommendation taken: the statement names `ensure_host()` as the loading method; the `fetch_host()` alias at `scripts/rag/ingestion/robots.py:109` is a landed decision and is not renamed.
- `UNK-01` recommendation taken, as it shapes the statement: the three sites are `LinkDiscovery`, the orchestrator, and the fetcher's hop path, and all three consult `is_allowed()`, which is why the statement belongs in this module.
- The hop-site clause is written in the form crawlrev001's rule produces: that plan makes the hop path load the hop host's parser before consulting `is_allowed()`. At the current HEAD the hop path does not load, so the executor must run crawlrev001's procedure for `scripts/rag/ingestion/http_fetcher.py` first, or write the clause as the rule that plan decides and flag the file for its update — the recorded ordering dependency.
- `tools/check_docstrings.py` validates module-level docstrings only, so adding a method docstring neither creates nor removes a baseline row; `tools/check_docstrings_baseline.txt` has no row for this file, and the module's existing single-place statement is `RobotsCache`'s class docstring.
- The recorded fact that `fetch_host()` also has no docstring disconfirms the issue's "only public method without a docstring" claim; this row does not add that docstring, because `REQ-004` names `is_allowed()` only.
- Names this document introduces: none; the statement names existing symbols only.

## Design decisions
- The statement is one paragraph, not a restatement of the outcome table, and it records three facts per site: whether the site loads before consulting, and whether its answer can be allow-by-default.
- `is_allowed()`'s docstring states the allow-by-default answer through the empty-cache path at `scripts/rag/ingestion/robots.py:114` and that the method never loads a parser itself, and names the site responsible for loading first.
- Documentation keeps citing this module and does not restate the per-site detail, which is the convention the plan batch already applies to the crawler policy section.

## Alternatives considered
- Putting the per-site statement in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: rejected, that doc already records the eager start-host load and the per-host lazy load at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:56` and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:57`, and the convention is that docs cite the module rather than restate it.
- Writing the statement before crawlrev001 lands: rejected, it would state future behavior as current and leave a stale claim with no owner.

## Implementation
### Target file
`scripts/rag/ingestion/robots.py`

### Procedure
- Add a docstring to `RobotsCache.is_allowed()` at `scripts/rag/ingestion/robots.py:112` stating the allow-by-default answer for a host with no cached parser, that the method never loads a parser itself, and which site is responsible for loading first (`REQ-004`, AC-4).
- Write the three-site precondition statement once in this module, describing the enqueue site as an allow-by-default consult that never loads, the orchestrator site as the site that loads before consulting, and the hop site in the form crawlrev001's rule produces (`REQ-004`).
- Do not restate the outcome table, the fail-closed rows, the log names, or the opt-in default (`REQ-006`).

### Method
- The statement is prose in the module or class docstring area, the module's existing single-place statement location, so the module keeps one place where the policy is described.
- The three sites are named by file and function rather than by line number, so the statement does not go stale when the surrounding code moves.

### Details
- The module is 7617 B against the 32768 B gate, has no `tools/check_module_size_baseline.txt` row, and `bandit` reports 0 findings.
- `tools/generate_reference_table.py` renders symbol tables from the manifest; this row changes no manifest row and no generated block.

### Companion test files
- N/A: the plan's test row is its own target row with its own document; its outcome-table pins pass unmodified and are the regression for this row.

## Compatibility considerations
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` is read to confirm its eager-start-host and per-host lazy-load sentences still describe where the code does it; no edit, because the per-site detail lives in this module, which that doc cites.
- `docs/21_rag/rag_05_01-configuration-reference.md`'s allowlist-ownership statement at `docs/21_rag/rag_05_01-configuration-reference.md:34` is unchanged by this row.
- `docs/00_index.md` Document References by Task does not map this change to a documentation update, so no `docs/` file is written in this row.
- Overlap on this file is compatible: crawlrev010 deletes the private hop constant and resolves hops through the shared resolver, and crawlrev013 records which headers the robots request sends; both are different regions from the docstring and the statement.

## Security considerations
- N/A: no policy or trust-boundary decision. The fail-closed behavior for a privately resolved host and the empty default allowlist are unchanged, and the statement describes existing behavior.

## Rollback considerations
- N/A: revert the commit. This row is not a release-unit member and reverts independently of rows 1 through 3.

## Validation plan
- `uv run python tools/check_docstrings.py` reports no new violation for this file (AC-4, AC-8).
- `uv run pytest tests/rag/ingestion/test_robots.py -q` at the 30 passed baseline, then `uv run pytest tests/rag -q` at the 1050 baseline with `TestRobotsCache` run unmodified (AC-6).
- Read-back for `AC-4`: `is_allowed()` carries a docstring with the three facts, and the three-site statement appears exactly once in the module.
- `uv run ruff check` and `uv run ruff format --check` are green for this file.

## Completion criteria
- `RobotsCache.is_allowed()` has a docstring stating the allow-by-default answer, that it never loads a parser, and which site loads first; the module carries the three-site statement exactly once in the form crawlrev001's rule produces; the outcome-table tests pass unmodified; and the docstring checker reports no new violation (AC-4, AC-6, AC-8 for this row).

## Out of Scope
- The hop decision rule itself, which crawlrev001 owns; the hop constants and hop-URL normalization, which crawlrev010 owns; the request headers, which crawlrev013 owns; the `fetch_host()` alias; the crawl-session object (crawlrev009); and the constructor and fixture changes (rows 1 through 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `is_allowed()` docstring and the three-site statement | Pending | — | — | Document generated this cycle (row 4); not a release-unit member |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-004` (the missing docstring and the single three-site precondition statement), `REQ-006` (outcomes, log names, and the opt-in default unchanged)
- **Source issue**: issues/20261214-221008_crawlrev008_robots-cache-plumbing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-143223_crawlrev008_robots-cache-plumbing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-070522
- **Related target files**: `scripts/rag/ingestion/robots.py`
