## Goal
- Move this module's first-party import block to the top block, delete its 2 inert `# noqa: E402` comments, and delete both false rationale comment lines while leaving the function-level import itself untouched (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: the plan states each module edit is independently revertable and passes validation on its own

## Assumptions
- The function-level import is not moved: it is guarded by the `PLC0415` deferral, not by `E402`, and the function-level import decision belongs to `crawlrev007` (plan Out-of-Scope).
- Only the rationale comment line inside `CrawlPersister.__init__` at `scripts/rag/ingestion/crawl_persister.py:52` is deleted, not the import at `:53` and not the import's own note at `:31`.
- The module's real type-checking block at `:17` stays; it is one of the three blocks that hold real type-only imports.
- Overlap on this file is compatible with `crawlrev007` and `crawlrev011` with ordering: `crawlrev007`'s row also deletes the two rationale comment lines here, so whichever plan lands second finds them already gone, and the dependency tool places this plan first; `crawlrev011` redirects the `auto` branch, which is a different region.
- Measured at HEAD in this cycle: 2 `RUF100` findings here, `E402` reported at the statement line `:23`; the file is 177 lines.

## Design decisions
- Comment deletion is scoped to six lines across the plan, not to the two files the issue names, because AC-2 requires zero matches for the phrase; this row carries the module-level and the function-level line.
- The moved block keeps `rag.ingestion.crawler_utils` as a first-party block, since this module's third-party block holds `orjson` and it imports no `shared` module.

## Alternatives considered
- Deleting the function-level import as well; rejected, it is a code-shape decision owned by `crawlrev007` and it is not an inert suppression.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`

### Procedure
- Move the first-party block at `scripts/rag/ingestion/crawl_persister.py:23` into the top block after the third-party block.
- Delete the 2 pragmas on the imported symbols at `:24` and `:25`, the module-level rationale comment at `:22`, and the function-level rationale comment line at `:52`.
- Keep the real type-checking block at `:17` and the function-level import at `:53`.

### Method
- The same names are bound at import time for the moved block; the function-level binding is unchanged, so behavior is preserved (REQ-006).

### Details
- The recorded coverage for this module is 92 percent, with the uncovered statements in `save()`; the moved lines are measured by `diff-cover`.

## Compatibility considerations
- `tests/rag/ingestion/test_crawl_persister_lang.py` is the test row for this module; `tests/rag/ingestion/test_crawler_integration.py` covers the orchestrator path. No assertion changes.
- Deleting a comment cannot break a caller; the only risk is a rationale comment that a later plan cites, and `tools/check_contract_drift.py` finds no generated citation of these comment lines.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit; the file is independently revertable.

## Validation plan
- `uv run ruff check --select E402,I,RUF100,F401 scripts/rag/ingestion` reports no finding for this file, `uv run pytest tests/rag/ingestion -q` is green, and `rg -n "avoid circular" scripts/rag/ingestion` is empty for this file (AC-2).
- `uv run python tools/check_suppression_justification.py` is green.

## Completion criteria
- The import sits in the top block, both pragmas and both rationale comment lines are gone, the real type-checking block and the function-level import stay, and the per-module gate is green (AC-1, AC-2, AC-5).

## Out of Scope
- `crawlrev007`'s envelope constants, `self.CrawlJsonPayload` removal, and `_crawl_envelope` fold; `crawlrev011`'s redirected `auto` branch; the function-level import's placement.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the import block, delete 2 pragmas and the two rationale comment lines | Completed | — | — | Document generated this cycle (row 3) Verification findings: comment :22, statement :23, TYPE_CHECKING block :17 and the function-level import all match HEAD, but the pragma count is 3, not 2, because url_to_slug gained one at :26 after the procedure was written, so this file contributes 3 of the 18 package findings against the recorded 16. The function-level comment line is :53 at HEAD, not :52, and the file is 178 lines, not 177. Applied: the block moved after the orjson third-party block, the three pragmas, the module-level comment and the function-level comment line deleted, the real type-checking block and the function-level import kept, the import own note at :32 kept |
| 2 | Run the per-module gate, including the `rg -n "avoid circular"` read-back for this file | Completed | — | — | Gate green for this file, rg for the phrase is empty, ruff clean, tests/rag/ingestion 530 passed, check_suppression_justification green. Coverage read-back 92 percent, matching the recorded number, with the uncovered statements in save at :60-61 and :64-66, and diff-cover measures the moved lines at 100 percent. No test assertion changed, check_mock_patch_targets and check_test_taxonomy report no findings |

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
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`
