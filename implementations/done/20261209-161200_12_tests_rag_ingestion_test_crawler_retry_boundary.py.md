## Goal

Keep the crawl-boundary pins in `tests/rag/ingestion/test_crawler_retry_boundary.py` working under the fetch path this Plan changes: stub name resolution, route by path so the pins observe the pinned connection, and give every accepted response an HTML content type (REQ-003, AC-3).

## Scope
**Release unit**: network policy core and its application

- Test-only row, added as Fallout on 2026-12-09 with maintainer approval; the behavior it pins (retry, 304 skip, page budget, external-link filter, visited-set dedup) is unchanged by this Plan.
- The behavior itself is owned by the `scripts/rag/ingestion/http_fetcher.py` row; this document changes only how the pins observe it.

## Assumptions

- This row follows the same pattern recorded for the `tests/rag/ingestion/test_crawler_integration.py` row: the stub-resolver fixture defined in the file (the Plan does not list `tests/rag/ingestion/conftest.py` as a target row), path routes, and an HTML content type on accepted responses.

## Design decisions

- Routes match by path rather than by host, because the request URL carries the judged address and the original host only in the `Host` header.
- The fixture seeds one public address for `example.com`, generated from the classification convention used by the sibling test rows, so no pin touches the real network.

## Alternatives considered

- Keeping host-bound routes and letting the pins resolve for real — rejected: the suite must not depend on live DNS, and the pinned request cannot match a host route.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_retry_boundary.py`

### Procedure
- Add the stub-resolver fixture and a public test address; seed `example.com` in every test that issues a request.
- Replace the host-bound `respx.get(url)` routes with path routes; the pins that assert call counts or `called` read the route variable.
- Give the responses that assert an accepted outcome an HTML content type; 304 and error responses are unaffected because both gates run only after the status is accepted.

### Method
- Keep every assertion's meaning unchanged: retry count, 304 skip, persisted-file counts, scheduling budget, external-link filter, visited-set dedup.

### Details
- Pins that read `respx.calls` run inside the mock context, which clears the recorded calls on exit.

## Compatibility considerations

- The 5 tests that did not request a page (link-enqueue pins) are unchanged.
- `min_chunk`, `max_pages`, and `fetch_retry` config values stay as they are, so the budget assertions keep their meaning.

## Security considerations

- N/A: test-only row; it locks the policy's observable effect on the crawl path.

## Rollback considerations

- Revert the commit; the pins are meaningless without the fetch row, so they must be reverted together.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_crawler_retry_boundary.py`
- Changed-path gates per `rules/tool-gates.md`, including bandit on this file.
- Expected outcome: pass; the 6 failing pins pass after the fixture, path routes, and content types.

## Completion criteria

- All 10 pins pass without touching the real network, and the asserted counts match the same behavior as before.

## Out of Scope

- The content-type and body-size gates themselves (fetcher row); the name-resolution policy point (classification row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-161200 | 20261209-161600 | tests/rag/ingestion/test_crawler_retry_boundary.py |
| 2 | Add or update tests per Validation plan | Completed | 20261209-161200 | 20261209-161600 | this row is the test row |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-161600 | 20261209-161600 | ruff format/check pass; bandit `-ll` clean; 10 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | documentation is a separate Plan row |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The file is not in the Plan's frozen `Implementation Target Files` table, so its pins could not be modified without an amendment. | Resolved by the maintainer-approved fallout amendment of 2026-12-09 | 2026-12-09 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-003, AC-3
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-161200
- **Related target files**: `tests/rag/ingestion/test_crawler_retry_boundary.py`
