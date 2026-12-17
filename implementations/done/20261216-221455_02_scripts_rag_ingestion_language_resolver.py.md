## Goal
- Move this module's two first-party import blocks to the top block and delete their 2 inert `# noqa: E402` comments and the false rationale comment (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: the plan states each module edit is independently revertable and passes validation on its own

## Assumptions
- This module has no third-party import and no type-checking block, so its shape is stdlib, first-party, then the logger assignment: the target shape is shorter here than in the other modules.
- Overlap on this file is compatible with `crawlrev011` with ordering: that plan deletes this module by merging it, and is gated behind this plan by the dependency tool, so the placement is recorded before the merge.
- Measured at HEAD in this cycle: 2 `RUF100` findings and 2 `E402` findings, at `scripts/rag/ingestion/language_resolver.py:14` and `:17`; the rationale comment is at `:13`, the logger assignment at `:11`; the file is 32 lines.

## Design decisions
- Both blocks move as one first-party block, because ruff classifies `rag.*` as first-party for files inside the package and this module imports no `shared` module, so no block merge is needed.

## Alternatives considered
- N/A: no decision of its own; the row applies the shape the plan verified with a probe file placed inside `scripts/rag/ingestion/`.

## Implementation
### Target file
`scripts/rag/ingestion/language_resolver.py`

### Procedure
- Move the two first-party blocks at `scripts/rag/ingestion/language_resolver.py:14` and `:17` into the top block, above the logger assignment at `:11`.
- Delete the 2 pragmas on the imported symbols and the rationale comment at `:13`.

### Method
- The same names are bound at import time, so behavior is unchanged (REQ-006).

### Details
- The recorded coverage for this module is 69 percent, with the uncovered statements in `resolve_lang`; the moved lines are measured by `diff-cover`.

## Compatibility considerations
- The module's consumers are `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py`; no bound name changes, so no caller is affected.
- `ruff check --select I` passes on the current files only because the block sits after a non-import statement; after the move the shape must be re-checked with `--select I`.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit; the file is independently revertable.

## Validation plan
- `uv run ruff check --select E402,I,RUF100,F401 scripts/rag/ingestion` reports no finding for this file, and `uv run pytest tests/rag/ingestion -q` is green before the next module starts.

## Completion criteria
- Both imports sit in the top block and the 2 pragmas plus the rationale comment are gone (AC-1, AC-2, AC-5).

## Out of Scope
- The shared language-fallback decision crawlrev011 makes in the merged module; the module's deletion by that plan; `E402` remaining in `ignore`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move both first-party blocks to the top block, delete 2 pragmas and the rationale comment | Completed | — | — | Document generated this cycle (row 2) Verification findings: cites match HEAD, comment :13, first block :14, second block :17, logger :11, file 32 lines. The pragmas sit on the symbol lines :15 and :18, so ruff reports the two E402 findings at the statement lines the procedure names. No third-party import, so the shape is stdlib, first-party, logger as the procedure states. Applied: both blocks moved into the top block above the logger assignment, 2 pragmas and the comment deleted |
| 2 | Run the per-module gate before starting the next module | Completed | — | — | Gate green for this file: --select I re-checked after the move and reports nothing here, --select E402,I,RUF100,F401 clean, tests/rag/ingestion 530 passed. Coverage read-back 69 percent, matching the recorded number, with the uncovered statements in resolve_lang at :24-27 after the move, and diff-cover measures the moved lines at 100 percent. Import graph unchanged after the move, cycles touching the named modules none |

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
- **Related target files**: `scripts/rag/ingestion/language_resolver.py`
