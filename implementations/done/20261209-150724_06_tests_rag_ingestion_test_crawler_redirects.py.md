## Goal

Update the hop pins in `tests/rag/ingestion/test_crawler_redirects.py` so a same-host hop is expected to run the address check, and keep the DNS-stub pins consistent with the pinned connection (REQ-001, REQ-006, AC-1, AC-4).

## Scope
**Release unit**: network policy core and its application

- Existing test file only; the new policy cases belong to the new test row.

## Assumptions

- The scheme rule in `redirect_allowed` is unchanged, so the pure scheme pins stay as they are; what changes is that the hop policy applies the address check even when the hop host equals the origin host.
- The stub-resolver fixture already in this file stays local to it; this row does not move it to `conftest.py`.

## Design decisions

- Keep pins that express a contract, not an implementation detail: the same-host pins assert the policy outcome for a host whose stubbed resolution is public, and add one case where the same host resolves to a private address and the hop is refused.
- The DNS-stub pins must observe the pinned connection, so the assertion is on the address the request targets, not only on the policy result.

## Alternatives considered

- Leaving the same-host pins untouched — rejected, they pin the exact shape this Plan changes (same-host hop allowed by the scheme rule alone).

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_redirects.py`

### Procedure
- In the same-hop pins, make the address check part of the expected path: the allowed case supplies a stubbed public resolution, and a new case asserts refusal when the same host resolves to a private address.
- In the stub-resolution pins, add the assertion that the connection is made to the validated address while the `Host` header keeps the original host.
- Keep the existing scheme-rule pins and the classification pins green; do not renumber or reorganize classes.

### Method
- Use the file's existing `stub_dns` fixture and the async test style already used here.
- Generate the private-range address from the classification range, consistent with the Plan's convention.

### Details

- The pins here cover REQ-001's same-hop coverage and the rebinding boundary at the policy level; the content-type and body-size cases are in the new test row.
- ULA coverage is in the new test row, so this file does not duplicate it.

## Compatibility considerations

- `scripts/rag/ingestion/http_fetcher.py` imports `host_is_public` and `redirect_allowed` from `scripts/rag/ingestion/crawler_utils.py`; the wrapper contract is preserved by the classification row, so the existing classification pins need no change.

## Security considerations

- This file is where the same-host bypass is pinned as closed; without the new case the change is not enforceable.

## Rollback considerations

- Revert the commit with the code row it depends on; these pins fail against the pre-change implementation.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py`
- Whole-suite run plus `rules/toolchain.md` gates.
- Expected outcome: pass.

## Completion criteria

- A same-host hop with a public resolution is allowed, and a same-host hop with a private resolution is refused, both pinned in this file.
- The stub pins show the connection targeting the validated address with the original `Host` header preserved.

## Out of Scope

- The new policy test file and the robots and config pins — separate Plan rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the pins described in Implementation > Procedure/Method/Details | Completed | 20261209-171923 | 20261209-171923 | depends on the classification and fetcher rows landing |
| 2 | Run the validation sequence (`rules/toolchain.md`) for the changed paths | Completed | 20261209-171923 | 20261209-171923 |  |
| 3 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261209-171923 | 20261209-171923 | N/A: documentation is a separate Plan row |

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
- **Requirement ID**: REQ-001 (same-host hop validation), REQ-006 (test coverage); AC-1, AC-4
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-150724
- **Related target files**: `tests/rag/ingestion/test_crawler_redirects.py`
