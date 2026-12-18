## Goal
- Delete the class-level identity and header dict of `WebCrawler` and pass CRAWLER_USER_AGENT to the robots cache at the composition root (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: no release unit

- In scope: `WebCrawler._USER_AGENT`, `WebCrawler._HEADERS`, and the argument of the `RobotsCache(...)` construction. Nothing else in the composition root changes.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- Consumer scan: `_HEADERS` has no reader in this class; `_USER_AGENT` is read by the `RobotsCache` construction and one test assertion (document 07 repoints it).

## Design decisions
- Import CRAWLER_USER_AGENT from `rag.ingestion.crawler_utils` in the existing import block.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
1. Delete the two class attributes. 2. Change the construction argument. 3. Run the robots wiring tests.

### Method
- Remove the two class-level assignments (the User-Agent literal and the `_HEADERS` dict) and their comment if it only described them.
- Locate the robots cache construction by content (`RobotsCache(` inside the crawler's `__init__`) and pass CRAWLER_USER_AGENT in place of `self._USER_AGENT`; if crawlrev008 changed the construction shape, keep its shape and change only that argument.

### Details
- `rg -n "_HEADERS" scripts/rag/ingestion/crawler.py` returns nothing afterwards.
- The consumer scan held at execution time: the header dict had no reader in this class and the identity had exactly two readers, the cache construction and the test assertion document 07 repoints. The comment above the block described only the deleted dict, so it was removed with it.
- The construction kept crawlrev008's shape; only its argument changed. The value passed is the same string, read from the definition instead of a copy.

## Compatibility considerations
- No behavior change; the value passed is identical.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` after document 07 repoints the assertion; `ruff`; `mypy`.

## Completion criteria
- No identity literal and no header dict remain in `crawler.py`; the robots cache receives the shared constant (`REQ-001`, `REQ-002`).

## Out of Scope
- How the cache is passed around (crawlrev008); config keys.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the class-level identity and header dict | Completed | 20261218-100027 | 20261218-100027 | The class-level identity and header dict are gone; the comment above them described only the deleted dict so it went with it. The consumer scan held: the dict had no reader in this class and the identity had exactly two readers, this construction and the test assertion document 07 repoints. |
| 2 | Pass the shared constant to the robots cache and run the wiring tests (`rules/toolchain.md`) | Completed | 20261218-100027 | 20261218-100027 | The construction kept crawlrev008's shape and only its argument changed, now reading the shared definition. test_robots 32 passed, test_crawler_redirects 18, test_crawler_integration 34, network policy 24, identity pins 5. Landed with documents 03, 04 and 07 as one commit, ccb24d438. Full suite and diff-cover deferred to the batch close. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-172118_crawlrev013_user-agent-headers-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155403
- **Related target files**: `scripts/rag/ingestion/crawler.py`
