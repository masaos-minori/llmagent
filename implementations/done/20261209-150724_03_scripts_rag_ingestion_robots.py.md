## Goal

Make `scripts/rag/ingestion/robots.py` fetch `robots.txt` through the same guarded policy path as the page fetch, without automatic redirects, and fail closed on a malformed body (REQ-001, REQ-004, AC-2).

## Scope
**Release unit**: network policy core and its application

- Owns the robots fetch path only; the outcome-table semantics for status codes stay as they are.
- Its pins in `tests/rag/ingestion/test_robots.py` are covered as this document's companion.

## Assumptions

- The classification row provides the single policy point (`resolve_and_classify()` (new)) and the pinned-request helper in `scripts/rag/ingestion/crawler_utils.py`; this row consumes them.
- `scripts/rag/ingestion/http_fetcher.py` imports `RobotsCache` only under `TYPE_CHECKING`, so importing the shared helper here introduces no cycle; this row does not import the fetcher.

## Design decisions

- D1: the policy decision is made in the shared helper, so a robots request can no longer bypass it.
- No automatic redirects on the robots request: each hop is re-checked by the policy point before it is followed, so a cross-host redirect is subject to the same rule (AC-2).
- Malformed body becomes fail-closed disallow-all, matching the documented unavailable-host policy (owner decision, D5).

## Alternatives considered

- Keeping `follow_redirects=True` and classifying only the first host — rejected, that is the gap this row closes.
- Keeping the allow-all fallback for a malformed body — rejected by the owner decision; the documented policy for an unusable `robots.txt` is fail-closed.

## Implementation
### Target file
`scripts/rag/ingestion/robots.py`

### Procedure
- Add the import of the shared policy helpers from `scripts/rag/ingestion/crawler_utils.py` (`host_is_public` (new import in this module), `resolve_and_classify()` (new)).
- Receive the allowlist as an optional keyword argument (new), default `None`, so the existing one-argument construction at `scripts/rag/ingestion/crawler.py:102` and every consumer call site stays unchanged; the policy point takes the allowlist as a parameter (row 1 contract), this row only passes it through.
- Request `robots.txt` without `follow_redirects=True`, through the pinned request built from the validated address, keeping the original host as the `Host` header and TLS server name.
- When the response is a redirect, run the policy point on the hop target before following it; refuse the hop instead of following it when the policy does not allow it, and record the outcome through the existing status-code table.
- Change the `ValueError` branch to store a disallow-all parser instead of the allow-all fallback, and update the module docstring outcome table to state the malformed row and the no-automatic-redirect behavior.

### Method
- Keep `ensure_host()`'s idempotence (one fetch per host) and the existing `fetch_host()` delegation and `is_allowed()` contract, so `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, and `scripts/rag/ingestion/link_discovery.py` need no call-site change.
- Keep the existing per-request timeout behavior: the caller-supplied client carries it, no new timeout is added.
- Keep the warning log shape for a failed fetch, and change the parse-failure log wording to record the disallow decision.

### Details
- Refusing a robots hop must not raise; it stores the outcome the existing table prescribes for a refused request, so the caller's `can_fetch` answer stays deterministic.
- `_disallow_all_parser()` is the existing helper reused for the malformed branch.

### Companion test files
- `tests/rag/ingestion/test_robots.py`
  - Procedure: flip the malformed-body pin from the allow-all fallback to disallow-all, and replace the `follow_redirects=True` kwarg pin with the guarded-policy behavior (no automatic redirects, policy applied to the hop).
  - Validation: `uv run pytest tests/rag/ingestion/test_robots.py`

## Compatibility considerations

- The pins that assert the current outcome table (allow-all for other 4xx, fail-closed for 401/403/5xx and transport errors) stay green; only the malformed pin and the redirect pin change.
- The cache interface is preserved, so no consumer changes are needed.

## Security considerations

- Fail closed for a malformed body: a `robots.txt` that cannot be parsed no longer grants permission by default.
- Routing the robots request through the same policy point removes the bypass where a page request was checked and the robots request was not.

## Rollback considerations

- Revert the commit; the companion pin flip must be reverted with it, otherwise the suite fails.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_robots.py`
- `uv run radon cc -s scripts/rag/ingestion/robots.py` — no function passes the `rules/toolchain.md` complexity threshold.
- Bandit on the changed path per `rules/tool-gates.md`.
- Expected outcome: pass; the malformed-fail-closed and no-automatic-redirect behaviors are the two changed pins.

## Completion criteria

- A robots request to a host that the policy refuses is not sent, and a cross-host robots hop is refused unless the policy allows it.
- A malformed `robots.txt` yields a disallow-all parser for that host, and the module docstring states it.
- The flipped pins pass and the documentation row's outcome-table claim matches this behavior.

## Out of Scope

- The policy decision and the pinned-request builder (classification row); the page-fetch content-type and body-size gates (fetcher row); the documentation update for the outcome table (documentation row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-171923 | 20261209-171923 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261209-171923 | 20261209-171923 | companion pins in `tests/rag/ingestion/test_robots.py` |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-171923 | 20261209-171923 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-001 (route `robots.txt` through the guarded policy), REQ-004 (malformed robots fails closed); AC-2
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-150724
- **Related target files**: `scripts/rag/ingestion/robots.py`, `tests/rag/ingestion/test_robots.py`
