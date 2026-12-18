## Goal
- Re-point the one assertion that compares two copies of the identity at the single definition (`REQ-006`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the `TestCrawlerWiring` assertion `cache._user_agent == WebCrawler._USER_AGENT` and its import. The `Host` pin, the mocked-client tests and the hop pins are not touched.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- Lands with document 02 (the class attribute disappears there). crawlrev003, crawlrev004, crawlrev008 and crawlrev010 touch other regions of this file; compatible.
- Finding at execution time, HEAD `1f581765a`: the module has 32 test methods, not the 30 the plan recorded at the evidence revision. The plan's cited commit for a private-attribute read of the client's headers is stale and no such read remains in this module, so this procedure changes only the cross-copy comparison and its import; the Host pin, the mocked-client tests and the hop pins stay as they are.

## Design decisions
- Assert against the shared constant, importing it from `rag.ingestion.crawler_utils`.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_robots.py`

### Procedure
1. Change the assertion. 2. Adjust the import. 3. Run the module (32 tests before and after).

### Method
- Replace `WebCrawler._USER_AGENT` by CRAWLER_USER_AGENT in that assertion; add the import from `rag.ingestion.crawler_utils` (extend the block crawlrev010's procedure also extends, sorted by `ruff`); keep `WebCrawler` imported if other tests use it.

### Details
- The test count stays 32, the count measured at execution time rather than the 30 the plan recorded at the evidence revision.

## Compatibility considerations
- N/A: test-only change.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_robots.py -q` (32 passed); `ruff`.

## Completion criteria
- The comparison reads the single definition and the module still passes with 32 tests (`REQ-006`).

## Out of Scope
- Other assertions of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the cross-copy comparison at the single definition | Completed | 20261218-100027 | 20261218-100027 | The cross-copy comparison now reads the single definition, so it can no longer be satisfied by two copies holding the same value; the import was added to the block crawlrev010's procedure extends, in ruff sort order, and WebCrawler is no longer imported for this assertion. |
| 2 | Run the module and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-100027 | 20261218-100027 | The module is 32 passed before and after, the count measured at execution time rather than the 30 recorded at the evidence revision. Landed with document 02 as commit ccb24d438; the Host pins, the mocked-client tests and the hop pins are unchanged. |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-172118_crawlrev013_user-agent-headers-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155403
- **Related target files**: `tests/rag/ingestion/test_robots.py`
