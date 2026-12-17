## Goal
- Re-pin the existing cross-host hop assertion that contradicts the chosen rule (REQ-001, tests the single decision point): the test must state `skip_external = false` explicitly, and the direct `_hop_policy` call sites must pass the client the hop-host parser load needs.

## Scope
**Release unit**: cross-origin hop policy pin

## Assumptions
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 adds two keys to the shared `fetch_config` fixture and crawlrev006 changes two call sites; this document changes the flag assertion and adds a client argument, which does not contradict them; recorded line numbers shift once those Plans land, so regions are re-located by content.
- `test_cross_host_hop_refused_when_private` (`tests/rag/ingestion/test_crawler_network_policy.py:223-243`) stays green because private resolution refuses independently of the origin rule.

## Design decisions
- Keep the test on the address-policy path by stating the flag in the test itself, rather than deleting the assertion, so the flag's effect stays visible (Plan Risk mitigation).

## Alternatives considered
- Move the rebinding guard test to a private-resolving hop; rejected: it does not pin the origin rule the Plan changed, and the Plan keeps the rebinding tests unchanged.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_network_policy.py`

### Procedure
- In `test_hop_records_the_judged_address_for_the_request` (`tests/rag/ingestion/test_crawler_network_policy.py:398-423`), set `skip_external = false` in the config used to construct `HttpFetcher`, so the asserted `(True, "")` keeps testing the address-policy path under the chosen rule.
- Pass the `client` argument to the direct `_hop_policy` call sites at `tests/rag/ingestion/test_crawler_network_policy.py:176`, `tests/rag/ingestion/test_crawler_network_policy.py:182`, `tests/rag/ingestion/test_crawler_network_policy.py:411`, `tests/rag/ingestion/test_crawler_network_policy.py:418`; the signature gains the client in row 3 for the hop-host `ensure_host` load.

### Method
- The fixture `fetch_config` (`tests/rag/ingestion/test_crawler_network_policy.py:43-51`) currently has no `skip_external` key, so the default `True` applies; set the flag explicitly in this test rather than in the shared fixture, to keep the other tests on the default path.

### Details
- The assertions on `judged` (`tests/rag/ingestion/test_crawler_network_policy.py:415` and `tests/rag/ingestion/test_crawler_network_policy.py:422`) stay as they are; only the flag and the call signature change.
- Do not change the rebinding-guard behavior asserted at `tests/rag/ingestion/test_crawler_network_policy.py:417-422`.

## Compatibility considerations
- The four direct call sites in this file (`:176`, `:182`, `:411`, `:418`) are all affected by the `_hop_policy` signature change; the Plan's fifth call site (`tests/rag/ingestion/test_crawler_redirects.py:163`) stays valid because the new `client` parameter is optional. No production caller passes through `fetch_html`, which already holds the client.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q`: re-pinned assertion and the rebinding-guard tests pass with the flag stated explicitly, after row 3 lands.

## Completion criteria
- The cross-host assertion states `skip_external = false`, every direct `_hop_policy` call site passes the client, and the file passes after row 3 lands.

## Out of Scope
- The signature change itself (row 3); the fixture key additions owned by crawlrev003; any other test in the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-pin the cross-host assertion and update the direct call sites | Completed | 20261217-103150 | 20261217-104500 | Files: tests/rag/ingestion/test_crawler_network_policy.py; Step 2 checks clean, freshness unchanged; 3b correction: four call sites in this file, fifth at test_crawler_redirects.py:163 stays valid (optional param) |
| 2 | Run the targeted test file after row 3 lands | Completed | 20261217-104500 | 20261217-111000 | red confirmed 20261217: both re-pinned tests fail with TypeError client kwarg — attributable to row 3 signature change (allowed red state); green pending row 3 then end-of-unit run green after row 3 landed: targeted rerun 49 passed, red case flipped |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-104500 | 20261217-104500 | ruff format/check pass; fast gates pass; filtered full suite 4 failed 19838 passed — all failures are recorded red-first cases of this release unit |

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
- **Requirement ID**: `REQ-001` (single decision point), `REQ-004` (non-vacuous robots gate)
- **Source issue**: issues/done/20261214-221001_crawlrev001_cross-host-hop-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-231242_crawlrev001_cross-host-hop-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-210053
- **Related target files**: `tests/rag/ingestion/test_crawler_network_policy.py`
