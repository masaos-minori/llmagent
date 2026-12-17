## Goal
- Move this module's first-party import block to the top block and delete its inert `# noqa: E402` and the false rationale comment, while keeping the type-checking block that holds real type-only imports (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: the plan states each module edit is independently revertable and passes validation on its own

## Assumptions
- This file's pragma sits on the statement line at `scripts/rag/ingestion/link_discovery.py:23`, which is why `ruff check --select E402` reports no finding for this file at HEAD even though the pragma is inert; the `RUF100` count for it is 1 (re-confirmed in this cycle).
- The type-checking block at `:15` holds `asyncio.Queue` and the `RobotsCache` annotation, so it stays; it is one of the three real blocks in the plan's set.
- Overlap on this file is compatible with `crawlrev010`, which calls the shared origin vocabulary inside `should_enqueue_link` at `scripts/rag/ingestion/link_discovery.py:63`; that is a different region from the import block at `:23` and the comment at `:22`. Recorded line numbers shift once that plan lands, so the region is re-located by content.
- The file is 82 lines, so the module-size gate is not in play; recorded coverage is 95 percent.

## Design decisions
- Only the import moves; the type-only import stays inside the type-checking block, which is the shape `rules/coding.md`'s Import order contract describes for files that annotate types.

## Alternatives considered
- Moving the type-only import into the top block as well; rejected, that would make `rag.ingestion.robots` a runtime edge in a module that only needs the annotation, and `crawlrev008` owns the robots plumbing shape.

## Implementation
### Target file
`scripts/rag/ingestion/link_discovery.py`

### Procedure
- Move the first-party block at `scripts/rag/ingestion/link_discovery.py:23` into the top block after the third-party block.
- Delete its pragma and the rationale comment at `:22`.
- Keep the type-checking block at `:15` unchanged.

### Method
- The same name is bound at import time, so behavior is unchanged (REQ-006).

### Details
- The logger assignment at `:20` is the line the block currently follows; after the move the block precedes it.

## Compatibility considerations
- `crawlrev004` names this file the owner of the depth bound and calls its predicate from two paths; that row changes the guard region, not the import block, so the two rows do not overlap.
- No bound name changes, so `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, and `tests/rag/ingestion/test_robots.py` need no change for this row.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit; the file is independently revertable.

## Validation plan
- `uv run ruff check --select E402,I,RUF100,F401 scripts/rag/ingestion` reports no finding for this file, and `uv run pytest tests/rag/ingestion -q` is green before the next module starts.
- `uv run python tools/check_suppression_justification.py` is green.

## Completion criteria
- The import sits in the top block, the pragma and the rationale comment are gone, the real type-checking block stays, and the gate is green (AC-1, AC-2, AC-5).

## Out of Scope
- `crawlrev010`'s origin-vocabulary call inside `should_enqueue_link`; `crawlrev004`'s predicate and required argument; `crawlrev008`'s robots plumbing.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the import block, delete its pragma and the rationale comment, keep the real type-checking block | Pending | — | — | Document generated this cycle (row 4) |
| 2 | Run the per-module gate before starting the next module | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/done/20261214-221005_crawlrev005_dead-e402-suppressions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-071041_crawlrev005_dead-e402-suppressions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-221455
- **Related target files**: `scripts/rag/ingestion/link_discovery.py`
