## Goal

Create the network-policy unit tests for the crawler: stub-resolver and stub-transport cases for IPv4, IPv6, same-host and cross-host redirects, DNS rebinding, content types, and body-size limits (REQ-003, REQ-006, AC-1, AC-3, AC-4).

## Scope
**Release unit**: network policy core and its application

- One new test file; the existing pins in `tests/rag/ingestion/test_crawler_redirects.py` are a separate Plan row, so this document does not change them.

## Assumptions

- The code rows land first: this file tests the classification helper and the fetcher gates, so it is written against the contracts the Plan defines, not against symbols that exist today.
- `tests/rag/ingestion/conftest.py` is not a target row of this Plan, so the stub fixtures are defined inside this file, following the stub-resolver pattern already used in `tests/rag/ingestion/test_crawler_redirects.py`.

## Design decisions

- Test IPs are generated from the classification ranges rather than pasted as literals, per this Plan's convention, so a range change cannot silently make a pin pass for the wrong reason.
- The stub resolver and the stub transport are separate fixtures so a rebinding case can make the resolver return a different answer than the one the connection used.

## Alternatives considered

- Extending `tests/rag/ingestion/test_crawler_redirects.py` with the new cases — rejected by this Plan's target table, which names a new file for the policy tests and keeps the existing file for the pins it already holds.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_network_policy.py` (new)

### Procedure
- Add a stub-resolver fixture that replaces name resolution with a per-host address list, and a stub-transport fixture that records the address the connection actually targeted.
- Cover classification: public IPv4, public IPv6, IPv6 ULA (generated from `fc00::/7`), loopback, RFC1918, link-local/metadata, and the allowlisted private host.
- Cover hop coverage: same-host hop, cross-host hop, and the initial URL, each refused when the resolved address is not public.
- Cover rebinding: the resolver returns a public address for the policy check and a private address on the connection, and the test asserts the request is not sent to the private address.
- Cover the response gates: a non-HTML content type is refused before parsing, and a body larger than `max_body_bytes` (new) is refused before parsing.
- Cover the required configuration keys through the documented defaults: an empty allowlist stays fail-closed.

### Method
- Assert behavior at the policy boundary (refused outcome, pinned address, `Host` header, TLS server name), not internal helper details.
- Use `pytest.mark.asyncio` consistently with the existing ingestion tests.

### Details

- Test IPs are built from the range prefixes the classification uses, so the pins document the range rather than one arbitrary address.
- The rebinding test must not depend on real DNS; the stub resolver is the only source of answers.
- Refusal assertions use the same result vocabulary the fetcher returns (`FetchFailed`), so the tests stay stable against logging changes.

## Compatibility considerations

- `tools/check_workitem_structure.py` and the workitem gates apply to this file as a test row; the test-file naming convention (`tests/rag/ingestion/test_*.py`) is kept.
- No existing fixture or shared helper is modified.

## Security considerations

- The tests are the enforcement record for AC-1 and AC-3, so each refused class the Plan names must have at least one case.

## Rollback considerations

- Revert the commit; the file is self-contained.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py`
- Whole-suite run plus `rules/toolchain.md` gates, with diff-cover at or above the 90% threshold on changed lines.
- Bandit on this file per `rules/tool-gates.md`.
- Expected outcome: pass; the coverage baseline for this Plan records `scripts/rag/ingestion/crawler_utils.py` through its unit tests because it is in the pyproject coverage omit list.

## Completion criteria

- Every class the Plan names has a passing case, and the rebinding case fails if the connection is not pinned to the address that was judged.
- The changed lines of the code rows reach the coverage threshold through these tests.

## Out of Scope

- The pins that already exist in `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_robots.py`, and `tests/rag/ingestion/test_crawler_config_validation.py` — each is its own Plan row.
- Any change to the tested implementation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test file with the fixtures and cases listed in Implementation > Procedure | Completed | 20261209-171923 | 20261209-171923 | depends on the code rows landing |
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
- **Requirement ID**: REQ-003 (content types and body size), REQ-006 (test coverage shape); AC-1, AC-3, AC-4
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-150724
- **Related target files**: `tests/rag/ingestion/test_crawler_network_policy.py`
