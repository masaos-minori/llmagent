## Goal
- Put this module's first-party import in the canonical top block, delete its one inert `# noqa: E402` and the false circular-import comment, and remove the empty `if TYPE_CHECKING: pass` block with its unused import (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: the plan states each module edit is independently revertable and passes validation on its own

## Assumptions
- The plan orders the five modules by fan-out, so this row is the first of five and the per-module gate runs before the next module starts (plan Implementation Intent, never batching the moves).
- The top block shape is the contract from `rules/coding.md` Import order, and ruff is the arbiter of the exact shape; this module has a third-party block, so the first-party block follows it.
- Overlap on this file is compatible with `crawlrev011` with ordering: that plan deletes this module by merging it, and the dependency tool gates that plan behind this plan, so the import placement is recorded here rather than carried into the merged module.
- Measured at HEAD in this cycle: 1 `RUF100` finding here, 1 `E402` finding at the statement line `:20`, and the empty type-checking block at `:14-15`; the file is 48 lines, so the module-size gate is not in play.

## Design decisions
- The empty block is deleted rather than filled with a real import: nothing in this module annotates a type, so `TYPE_CHECKING` is imported for nothing.
- No new suppression is added after the move, so the file leaves the suppression-gate population entirely.

## Alternatives considered
- Keeping the placement and only fixing the record (the issue's Option B); rejected by the plan, because only 5 files in `scripts/` put first-party imports after the logger assignment and all five are this plan's targets, so the placement is an artifact of the generated batch, not a house style.

## Implementation
### Target file
`scripts/rag/ingestion/content_extractor.py`

### Procedure
- Move the first-party import block to the top block after the third-party block, in stdlib, third-party, first-party order.
- Delete the `# noqa: E402` pragma on the imported symbol at `scripts/rag/ingestion/content_extractor.py:20` and the rationale comment at `:19`.
- Delete the empty type-checking block at `:14` and the now-unused import at `:10`.

### Method
- The same name is bound at the same time at import time, so behavior is unchanged; the only code removal is the empty block (REQ-006).

### Details
- The coverage baseline recorded for this module is 79 percent, with the uncovered statements in `extract_code_blocks` at `scripts/rag/ingestion/content_extractor.py:39`; the moved lines are measured by `diff-cover` because this module is not in `pyproject.toml`'s coverage omit list.

## Compatibility considerations
- The module's only consumers are `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py`, and no bound name changes, so no caller is affected.
- The `TYPE_CHECKING` import is module-private; its removal has no consumer.
- `tools/check_suppression_justification.py` has no allowlist entry for this file, so deleting its pragma cannot leave a stale entry.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit; the file is independently revertable.

## Validation plan
- `uv run ruff check --select E402,I,RUF100,F401 scripts/rag/ingestion` reports no finding for this file, and `uv run pytest tests/rag/ingestion -q` is green before the next module starts.
- `uv run python tools/check_suppression_justification.py` is green with fewer items to check, not different ones.

## Completion criteria
- The import sits in the top block, the pragma and the rationale comment are gone, and the file has no empty type-checking block and no unused import (AC-1, AC-2, AC-4, AC-5).

## Out of Scope
- The other four modules (rows 2-5); the `pyproject.toml` wording (row 6); `crawlrev011`'s merge of this module; enabling `E402` repository-wide.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the import block, delete the pragma and the rationale comment, delete the empty type-checking block and its unused import | Completed | — | — | Document generated this cycle (row 1) Verification findings: all cites match HEAD, unused import :10, empty block :14 with pass at :15, comment :19, statement :20, the pragma is on the symbol line :21 while the procedure names :20 as the finding line, which is ruff statement line. File is 48 lines as recorded. Applied: first-party import placed after the bs4 third-party block in the top block, pragma and comment deleted, empty block and its unused import deleted, so no pragma remains and the file left the suppression population. Shape written as a single-line import, which is the house shape in crawler.py and passes ruff format and the I rules as the arbiter |
| 2 | Run the per-module gate before starting the next module | Completed | — | — | Gate green for this file: --select E402,I,RUF100,F401 reports nothing here, tests/rag/ingestion 530 passed, check_suppression_justification green with fewer items to check. Coverage read-back at HEAD is 78 percent against the recorded 79, the uncovered statements are extract_code_blocks at :36-40, and diff-cover measures the moved lines at 100 percent. No docs edit: docs/00_index.md has no task-scope row for this file and the plan records Documentation Impact N/A, with no docs page claiming E402 for these modules |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006`
- **Source issue**: issues/done/20261214-221005_crawlrev005_dead-e402-suppressions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-071041_crawlrev005_dead-e402-suppressions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-221455
- **Related target files**: `scripts/rag/ingestion/content_extractor.py`
