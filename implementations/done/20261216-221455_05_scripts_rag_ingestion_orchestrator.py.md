## Goal
- Move this module's seven first-party import blocks to the top block and delete its 10 inert `# noqa: E402` comments and the false rationale comment, keeping the type-checking block that holds the deferred database helper annotation (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: the plan states each module edit is independently revertable and passes validation on its own

## Assumptions
- Seven first-party blocks were re-counted at HEAD in this cycle at `scripts/rag/ingestion/orchestrator.py:24`, `:27`, `:30`, `:33`, `:39`, `:42`, `:45`; the plan's `Execution Status` row 5 read "six blocks" and was corrected to seven, which matches the target row.
- `ruff check --select E402` reports 6 findings here because the pragmas sit on the inner symbol lines and do not cover the statement lines; the `RUF100` count for this file is 10 (re-confirmed in this cycle).
- The function-level deferred database helper import stays untouched; its purpose is `crawlrev006`'s question, and the type-checking block at `:18` that holds the annotation is one of the three real blocks.
- Overlap on this file is compatible with the six sibling plans the tool reports: `crawlrev006` moves one deferred import and passes a connection at the call site, `crawlrev008` adds a cache constructor argument, `crawlrev009` reduces helper signatures, `crawlrev010` calls the shared origin vocabulary, `crawlrev011` repoints the import blocks this row creates, `crawlrev013` deletes class-level copies. `crawlrev011` is gated behind this plan, so the blocks it repoints are the ones written here. Recorded line numbers shift once those plans land, so the region is re-located by content.
- The file is 352 lines, so the module-size gate is not in play; recorded coverage is 99 percent.

## Design decisions
- The seven blocks collapse into one first-party block in the top block, since none of the five targets imports `shared`, so ruff keeps the first-party grouping intact.
- The type-checking block stays as the only place that holds the annotation, and the function-level import stays, so the deferred-import contract that `crawlrev006` is asking about is not decided by this row.

## Alternatives considered
- N/A: no decision of its own; the row applies the probed shape, with `ruff check --select I` as the arbiter after the move.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- Move the seven first-party blocks at `scripts/rag/ingestion/orchestrator.py:24`, `:27`, `:30`, `:33`, `:39`, `:42`, `:45` into the top block after the third-party block.
- Delete the 10 pragmas on the inner symbol lines and the rationale comment at `:23`.
- Keep the type-checking block at `:18` and the function-level deferred import untouched.

### Method
- The same names are bound at import time, so behavior is unchanged (REQ-006); the largest fan-out in the plan is this file, so the per-module gate is run before the row is closed.

### Details
- The graph line recorded at HEAD is one importer, `scripts/rag/ingestion/crawler.py`, and eight outgoing edges, which is the shape `crawlrev011` repoints later.

## Compatibility considerations
- `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, and `tests/rag/ingestion/test_robots.py` reach this module through `CrawlOrchestrator`; no assertion style changes here.
- `patch` targets do not move, since the import names stay the same, so `tools/check_test_taxonomy.py` sees no change from this row.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit; the file is independently revertable.

## Validation plan
- `uv run ruff check --select E402,I,RUF100,F401 scripts/rag/ingestion` reports no finding for this file, and `uv run pytest tests/rag/ingestion -q` is green.
- `uv run mypy scripts` stays green at 512 source files, and `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept.

## Completion criteria
- The seven blocks sit in the top block, all 10 pragmas and the rationale comment are gone, the real type-checking block and the function-level import stay, and the gate is green (AC-1, AC-2, AC-5, AC-6).

## Out of Scope
- `crawlrev006`'s deferred import and call-site connection, `crawlrev008`'s cache argument, `crawlrev009`'s helper signatures, `crawlrev010`'s origin vocabulary, `crawlrev011`'s repointed blocks, `crawlrev013`'s class-level copies, and `crawlrev004`'s predicate call at the refetch guard.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the seven first-party blocks to the top block, delete 10 pragmas and the rationale comment, keep the real type-checking block | Completed | — | — | Document generated this cycle (row 5) Verification findings: seven blocks re-counted at HEAD as :24 :27 :30 :34 :40 :43 :46, the four later cites drifted by one from the recorded :33 :39 :42 :45, the comment :23 and the type-checking block :18 match. RUF100 for this file is 11, not the recorded 10, and the package count is 18, not 16, so AC-3 read-back is 204 against 222 at HEAD, not 205 against 221. The file is 357 lines, not 352, moved by crawlrev004. Applied: the seven blocks collapse into one first-party block after httpx and before the kept type-checking block, 11 pragmas and the comment deleted, the function-level deferred import untouched |
| 2 | Run the per-module gate before the plan's validation phase | Completed | — | — | Gate green for the whole package after all five rows: ruff clean, tests/rag/ingestion 530 passed, tests/rag 1112 against the recorded 1050 baseline, mypy 509 source files against the recorded 512, lint-imports 10 contracts kept, scan_import_graph prints the same fan-in and fan-out lines and cycles touching the named modules none. Coverage read-back 99 percent, the uncovered statement is the crawl_site one at :162, diff-cover 100 percent. Patch targets unchanged |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-006`
- **Source issue**: issues/done/20261214-221005_crawlrev005_dead-e402-suppressions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-071041_crawlrev005_dead-e402-suppressions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-221455
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
