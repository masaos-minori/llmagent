## Goal
- Delete the unused class-level User-Agent of `HttpFetcher` and state that its request carries the conditional headers plus the per-hop `Host` and inherits the base set from the caller's client (`REQ-001`, `REQ-004`).

## Scope
**Release unit**: N/A: no release unit

- In scope: the class attribute `_USER_AGENT` and one comment or docstring sentence near `_request_headers`. The `sni_hostname` extension and its docstring stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 06 first (pins written and run green against the current code), then 01 (single definition), 02, 03, 04, 07 (delete the copies and repoint; one commit), then 05 (the wire change, its own commit, flipping the robots pin), then 08 (docs). Execution preconditions: crawlrev010's hop vocabulary is in place in the same module, and crawlrev008 has landed (it owns the composition-root construction site of the robots cache); locate that site by content and stop and report if either is missing. The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed); locate sites by content, not by line number.
- crawlrev010's procedure edits the redirect loop of this file; compatible (different region).

## Design decisions
- Delete outright; nothing reads it (consumer scan in the Plan).

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
1. Delete the attribute. 2. Add the sentence. 3. Run the redirect tests.

### Method
- Remove the class-level assignment of the User-Agent literal (and its comment if it only described it).
- In the docstring of the method that builds the request headers add one sentence: the request sends the conditional headers it was given plus the per-hop `Host`; the base identity headers come from the client the orchestrator builds and are merged by httpx.

### Details
- After the edit `rg -n "_USER_AGENT" scripts/rag/ingestion/http_fetcher.py` returns nothing.
- Confirmed at execution time: the attribute had no reader in this class, so deleting it changes no request; the sentence was added to the docstring of the method that builds the request headers, which is the place a reader looks for the header origin.
- The sentence states the inheritance direction so the asymmetry stays visible: this method writes the conditional headers plus Host, and the identity set arrives from the caller's client.

## Compatibility considerations
- No behavior change.

## Security considerations
- N/A: no trust boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_integration.py -q` (unmodified); `ruff`; `mypy`.

## Completion criteria
- No identity literal remains in `http_fetcher.py` and the header origin is stated (`REQ-001`, `REQ-004`).

## Out of Scope
- Conditional-header logic; the `Host` handling.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the unused class-level identity and add the header-origin sentence | Completed | 20261218-100027 | 20261218-100027 | The unused class-level identity is deleted, confirmed by the read-back grep returning nothing, and the docstring of the method that builds the request headers now records that the request sends the conditional headers it was given plus the per-hop Host and inherits the base set from the caller's client. The sni_hostname extension and its docstring are untouched. |
| 2 | Run the redirect and integration tests (`rules/toolchain.md`) | Completed | 20261218-100027 | 20261218-100027 | test_crawler_redirects 18 passed and test_crawler_integration 34 passed, unchanged by the deletion. The module's coverage stayed 99 percent with the same two uncovered lines as before. Landed in commit ccb24d438. |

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-172118_crawlrev013_user-agent-headers-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155403
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
