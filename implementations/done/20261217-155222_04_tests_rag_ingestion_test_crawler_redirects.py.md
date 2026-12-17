## Goal
- Delete the seven tests that call `host_is_public`, trim the import, and keep `test_hop_without_host_refused_without_dns` (`REQ-005`).

## Scope
**Release unit**: N/A: no release unit

- In scope: seven methods of `TestHostIsPublicPolicy` and the import line `from rag.ingestion.crawler_utils import host_is_public, redirect_allowed`. The class docstring is updated to describe what remains (the hop without a host).

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 03 first (pins written and run green against the current code), then 01 (prose), then 02 (guard deletion, then the shape-helper merge, then `host_is_public` deletion), with 04 and 05 in the same commit as the `host_is_public` deletion, then 06 and 07 (docs). The Plan was re-verified at HEAD `5e8a0d425` (crawlrev001-004 landed): `crawler.py` already derives `choices` from the hint-language constant, `test_crawler_redirects.py` has 25 tests (not 23), so the deletion delta is 25 to 18. Locate sites by content, not by line number.
- Lands in the same commit as the `host_is_public` deletion (document 02). crawlrev001 and crawlrev003 touch other regions of this file; compatible in either order.

## Design decisions
- Keep the one test of the class that asserts `HttpFetcher._hop_policy` through the live address policy; rename nothing.

## Alternatives considered
- N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_redirects.py`

### Procedure
1. Delete the seven tests. 2. Trim the import. 3. Re-run the file and record the count.

### Method
- Delete `test_public_literal_ip`, `test_loopback_refused`, `test_link_local_refused`, `test_private_range_refused`, `test_named_host_public_when_stubbed_public`, `test_named_host_refused_when_stubbed_loopback`, `test_unknown_host_fails_closed`; keep `test_hop_without_host_refused_without_dns`.
- Import becomes `from rag.ingestion.crawler_utils import redirect_allowed`; confirm with `ruff` that `asyncio`, `pytest` and `HttpFetcher` imports are still used by the kept test and by other tests.
- Class docstring: `Unit tests for the hop without a host (the address policy decides it).`

### Details
- Record the count delta in the commit message: 25 passed before, 18 after.

## Compatibility considerations
- Coverage of `_ip_is_public` stays through `resolve_and_classify` tests in `test_crawler_network_policy.py`.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` (expect 18 passed); `ruff`; `rg -n "host_is_public" tests` is empty.

## Completion criteria
- The seven tests and the import are gone; the kept test passes; the delta 25 to 18 is recorded (`REQ-005`).

## Out of Scope
- Other test files; the `redirect_allowed` pins.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the seven `host_is_public` tests and trim the import | Completed | 2026-12-18 | 2026-12-18 | Commit 746bd4dab. Seven methods deleted, import trimmed to redirect_allowed, class docstring now describes the kept hop test. asyncio, pytest, respx, ipaddress and HttpFetcher imports stay used by the kept tests (the module-level public-IP constant still has uses), confirmed by ruff. |
| 2 | Run the file, record the 25 to 18 delta, and run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-075532 | 20261218-075532 | Count delta recorded in the commit message: 25 passed before, 18 after. Kept test passes. stub_dns fixture test 4 passed, network-policy tests 24 passed. Read-back: the module docstring still describes both policy classes as testing pure helpers in crawler_utils, which is now imprecise for the kept hop test that drives the fetcher; left unchanged as it is out of this procedure's scope. End-of-batch run for this plan batch: full suite with coverage 20051 passed, 10 skipped in 346.60s, and the seven deleted tests are the only suite movement in this file. |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-163810_crawlrev012_crawler-docstring-cli-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-155222
- **Related target files**: `tests/rag/ingestion/test_crawler_redirects.py`
