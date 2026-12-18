## Goal
- Delete the class-level copies and build the single client with the shared header mapping; state in a comment that this is where the page request's base headers come from (`REQ-001`, `REQ-002`, `REQ-004`).

## Scope
**Release unit**: N/A: no release unit

- In scope: `CrawlOrchestrator._USER_AGENT`, `_HEADERS`, the `headers=` argument of the one `httpx.AsyncClient` construction, and one comment. `follow_redirects=False` and the timeout stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- This is the only client construction in `scripts/`; the identity and `Accept-Language` reach the wire only through it (recorded experiment in the Plan).

## Design decisions
- Pass the mapping itself (`headers=CRAWLER_REQUEST_HEADERS`): httpx copies it into the client's headers.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
1. Import the shared mapping. 2. Delete the two class attributes. 3. Change `headers=`. 4. Add the comment.

### Method
- Import CRAWLER_REQUEST_HEADERS from `rag.ingestion.crawler_utils` in the existing import (extend the block that already imports from that module).
- Replace `headers=self._HEADERS` by `headers=CRAWLER_REQUEST_HEADERS`.
- Comment above the construction: the page request's base headers (identity, language preference, encoding, connection) come from this client; `HttpFetcher` adds only the conditional headers and the per-hop `Host`; httpx merges per-request headers over the client's.

### Details
- After the edit `rg -n "headers=self._HEADERS|headers=CRAWLER_REQUEST_HEADERS" scripts/rag/ingestion` reports one construction using the shared definition.
- crawlrev010's and crawlrev011's edits to this file are in other regions.
- Confirmed at execution time: the construction is the only client in the module, so the comment above it is the single statement of where the page request's base headers come from, and the import was added to the existing block that already reads from that module, in ruff sort order.
- The comment names what the merge means for a reader: a header change is made in the shared definition only, because the fetcher writes only the conditional headers and the per-hop Host.

## Compatibility considerations
- No behavior change; the same four header values are sent.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion -q` (including the page-path wire pin of document 06); `ruff`; `mypy`.

## Completion criteria
- The client is built from the shared mapping and the comment records the mechanism (`REQ-001`, `REQ-002`, `REQ-004`).

## Out of Scope
- `follow_redirects`, timeout, proxy settings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the class-level copies and pass the shared mapping to the client | Completed | 20261218-100027 | 20261218-100027 | The class-level copies are deleted and the single client construction takes the shared mapping; the import was added to the block that already reads from that module, in ruff sort order. crawlrev010 and crawlrev011 edits are in other regions of this file. |
| 2 | Add the header-origin comment and run the suite (`rules/toolchain.md`) | Completed | 20261218-100027 | 20261218-100027 | The comment above the construction states that the page request's base headers come from this client and that the fetcher writes only the conditional headers plus Host, merged by httpx. Read-back: one construction using the shared definition and no class-level header dict left in the module. Suite unchanged; the changed line is the measurable line of the batch run at 100 percent. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-172118_crawlrev013_user-agent-headers-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155403
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
