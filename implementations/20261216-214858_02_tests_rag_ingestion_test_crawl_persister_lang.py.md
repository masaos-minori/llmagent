## Goal
- Move the five constructions of the persister to the new constructor form with identical values, so behavior coverage does not shift with the signature change (REQ-006, test call sites unchanged in value).

## Scope
**Release unit**: N/A: the plan's unit lists phases 2, 3, 4; this row's step is phase 1

## Assumptions
- Companion row of row 1 in the plan's classification; it has its own procedure content here because each of the five sites changes shape, so this document was generated per row, matching the earlier cycles of this batch.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev002 appends two tests and crawlrev007 adds characterization tests; this row changes no assertion and no test function body beyond the construction call. Recorded line numbers shift once those plans land, so sites are re-located by content.

## Design decisions
- Supply the value as a keyword argument at each site, the same spelling row 1's constructor defines; no fixture is introduced, because the file's existing values are per-test directories.

## Alternatives considered
- N/A: no design decision of its own; the row is the call-shape half of row 1.

## Implementation
### Target file
`tests/rag/ingestion/test_crawl_persister_lang.py`

### Procedure
- Rewrite the five `CrawlPersister(...)` constructions at `tests/rag/ingestion/test_crawl_persister_lang.py:98`, `:111`, `:131`, `:212`, `:243` to pass the same directory value as the named argument.

### Method
- No assertion changes: the file's fixtures already supply `rag_src_dir`, so the values are identical before and after.

### Details
- Two of the five sites are helper fixtures that return the persister; the value they return is the same `tmp_path` based directory.

## Compatibility considerations
- The recorded baseline for the file (15 passed at HEAD) is unchanged; the collected count does not move.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` after row 1 lands: green at the recorded baseline.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- All five sites use the new form, the supplied values are identical, and the file passes at its recorded baseline.

## Out of Scope
- The constructor change (row 1); any assertion change; the tests other plans add to this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the five construction sites to the named-argument form | Pending | — | — | |
| 2 | Run the file's tests and the test gate (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-006` (test call sites move to the new form with identical values)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `tests/rag/ingestion/test_crawl_persister_lang.py`
