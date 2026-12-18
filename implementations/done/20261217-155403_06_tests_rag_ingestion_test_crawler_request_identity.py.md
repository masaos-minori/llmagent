## Goal
- Add the wire and docs pins that make the single definition safe: the sent identity of both request types, the sent header set, the docs agreement, and the definition agreement (`REQ-006`).

## Scope
**Release unit**: N/A: no release unit

- In scope: one new module `tests/rag/ingestion/test_crawler_request_identity.py` (new). It follows the `respx` pattern of the ingestion tests and the docs-vs-code precedent `tests/agent/memory/test_memory_docs_examples.py`.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- Written and run green against today's code first; the robots pin is a characterization pin documenting the gap, and is flipped by document 05's commit.
- Finding at execution time, HEAD `1f581765a`: the two shared names do not exist in source yet, document 01 creates them, so the pins compare the observed wire values with the recorded values written as literals in this module and document 01's shared definition is what step 3 repoints them to. The Method names the constants as the end state, not as the state at writing time.
- Finding at execution time: no test module reads the request identity through a client kwarg today, and `tests/rag/ingestion/test_crawler_redirects.py` has no occurrence of that name, so this module's page pin does not overlap with a pin there. The definition pin first records that the three copies are three distinct objects, which is the duplication this plan removes, and becomes the same-object assertion after documents 01 and 02 land.
- The mutation checks are run at the end state, after documents 01 to 05, because the robots pin only fails under its mutation once it is flipped to equality.

## Design decisions
- Observe the wire through `respx` (the request object), not `client.get` kwargs.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_request_identity.py` (new)

### Procedure
1. Write the five pins. 2. Run green. 3. Run the mutation checks and record each. 4. After documents 01 to 04 repoint to the shared names; after document 05 flip the robots pin.

### Method
- Robots wire pin: `stub_dns` maps `example.com` to a public address; a header-less `httpx.AsyncClient`; a `respx` route on `/robots.txt` records the request; `RobotsCache("test-agent").ensure_host("http://example.com", client)`; before the wire change assert the recorded `user-agent` header is not `"test-agent"` (the gap; record the value), after it assert it equals `cache._user_agent`.
- Page wire pin: a one-URL crawl through `WebCrawler` under `respx` (use the `crawl_config` fixture shape of `TestCrawlRedirects` in `test_crawler_redirects.py`) asserts the sent `user-agent` equals CRAWLER_USER_AGENT and one header of CRAWLER_REQUEST_HEADERS (`accept-language`).
- Header-set pin: the sent headers contain every entry of CRAWLER_REQUEST_HEADERS.
- Docs pin: read `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, extract the quoted identity with a regex for `RAG-bot` inside backticks, and assert equality with CRAWLER_USER_AGENT.
- Definition pin: the cache built by the composition root holds the same object (`is`) as the definition.

### Details
- Before documents 01 to 04, the page, header-set and definition pins import the names from where they are today only if needed; the intended end state imports CRAWLER_USER_AGENT and CRAWLER_REQUEST_HEADERS from `rag.ingestion.crawler_utils`.
- Mutation checks to record: remove `headers=CRAWLER_REQUEST_HEADERS` from the client (page pin fails); remove the identity from the robots request (robots pin fails); remove `Accept-Language` from the mapping (header-set pin fails); edit only the docs value (docs pin fails). Editing the definition alone fails no pin, which is recorded as the limit of single-owner testing.
- Finding at execution time: the Method lists five pins, so the procedure and the completion criteria here read four and the plan recorded four pins with five mutation checks; the executable set is the five pins and four failing mutation checks plus the recorded negative control, which is not a mutation that can fail. Findings follow the Method, not the count words.
- Results recorded at the end state: the four checks fail as recorded. The third check did not fail as first written, because a pin that iterates the mapping cannot fail when an entry is removed from it, so the header-set pin was strengthened to compare the mapping against the four values recorded in this module and then failed under the removal; the recorded values are also what the pins compared before document 01 created the names.
- The docs pin reads the quoted value with a regular expression, so it stayed green across document 08's rewording, and it is the only executable check for that copy.

## Compatibility considerations
- N/A: test-only addition.

## Security considerations
- N/A: `respx` and `stub_dns` only; no network.

## Rollback considerations
- N/A: delete the new file.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_request_identity.py -q`; `uv run pytest tests/rag/ingestion -q`; `ruff`; `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- All five pins pass at the end state, each fails under its recorded mutation, and the experiment output is recorded as the gap evidence (`REQ-006`).

## Out of Scope
- Production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the pins against the current code and record the experiment output as the gap evidence | Completed | 20261218-100027 | 20261218-100027 | The five pins were written and run green against the code before any change, and the experiment output is recorded as the gap evidence: a header-less client answers python-httpx/0.28.1 while can_fetch answers for the constructed agent. The pins compared recorded literals until document 01 created the names, then read the definition. Commit e5fd1c1f6. |
| 2 | Run and record the mutation checks | Completed | 20261218-100027 | 20261218-100027 | Four mutation checks recorded at the end state: removing the shared mapping from the client fails the page pins, removing the identity entry from the robots request fails the flipped robots pin, removing Accept-Language from the mapping fails the header-set pin, editing only the docs value fails the docs pin. The third check needed the pin strengthened to compare the mapping against the recorded values because iterating the mapping cannot fail on a deletion. Editing the definition alone fails no pin, the recorded limit of single-owner testing. |
| 3 | Repoint the pins to the shared definition after the copies are deleted | Completed | 20261218-100027 | 20261218-100027 | Repointed after documents 01 and 02: the page, header-set and definition pins import the two names from the shared module, and the definition pin is the same-object assertion for the cache built by the composition root, which is what makes the deletion observable. check_mock_patch_targets and check_test_taxonomy green on this module. |
| 4 | Flip the robots pin with the wire change and run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-100027 | 20261218-100027 | The robots pin flipped with the wire change. Batch run for this plan at the close: 19915 passed, 1 skipped in 305.59s on the marker-filtered selection, diff-cover exit 0 with one measurable changed line at 100 percent. Ruff, mypy, bandit, lint-imports 10 kept contracts, check_test_taxonomy, check_module_size and the canonical checks green. |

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
- **Related target files**: `tests/rag/ingestion/test_crawler_request_identity.py`
