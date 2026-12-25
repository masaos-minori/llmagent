## Goal
- The crawler and the web-search IP-literal check refuse addresses that are not globally reachable, such as 100.64.0.0/10.

## Priority
High

## Scope
- **In-Scope**: One shared public-address predicate, both gaps, tests, doc.
- **Out-of-Scope**: `allowed_private_hosts` behaviour; other fetch logic.
- **Dependencies**: N/A: none

## Background
`crawler_utils.resolve_and_classify` is the SSRF policy point for page and robots.txt requests. `mcp_servers/address_policy.is_public_address` already requires `is_global`.

## Problem
- `crawler_utils._ip_is_public` only excludes private, loopback, link-local, reserved, multicast and unspecified. Python reports `100.64.0.1.is_private == False` and `is_global == False`.
- Reproduced: `_ip_is_public` returns True for `100.64.0.1`, `100.100.100.200` (a cloud metadata address) and `::ffff:100.64.0.1`.

## Reason for Change
A crawled link or redirect can reach carrier-grade NAT, VPN or metadata addresses that the fail-closed policy is meant to refuse.

## Implementation Intent
Move `is_public_address` to `shared`, use it in the crawler, and add it to the web-search literal conditions.

## Requirements
- `REQ-001`: One predicate in `shared` serves `address_policy` and the crawler.
- `REQ-002`: The crawler refuses every non-global answer; the allowlist is unchanged.
- `REQ-003`: The web-search IP-literal check also refuses non-global literals and stays at least as strict as before (`::ffff:` public literals were and are not refused).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/public_address.py` | Create the module with `is_public_address`. | `rag` cannot import `mcp_servers`. | REQ-001 / AC-1 | `address_policy.py` `is_public_address`; `.importlinter` layers (checked in Step 3) | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `scripts/mcp_servers/address_policy.py` | Modify to import the predicate from `shared`. | Single definition. | REQ-001 / AC-1 | `address_policy.py` defines `is_public_address` (checked in Step 3) | `tests/mcp_servers/test_address_policy.py` | Verified |
| `scripts/rag/ingestion/crawler_utils.py` | Modify: replace `_ip_is_public`. | It accepts 100.64/10. | REQ-002 / AC-2 | `crawler_utils.py` `_ip_is_public` omits `is_global` (checked in Step 3) | `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `scripts/mcp_servers/web_search/search_provider.py` | Modify `_reject_prohibited_ip_literal`. | Same gap. | REQ-003 / AC-3 | `search_provider.py` `_reject_prohibited_ip_literal` omits `is_global` (checked in Step 3) | `tests/mcp_servers/web_search/test_web_search_provider.py` | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify: add carrier-grade NAT cases. | None exist. | REQ-002 / AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` `TestClassificationPolicy` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/web_search/test_web_search_provider.py` | Modify: add literal cases. | None exist. | REQ-003 / AC-3 | `tests/mcp_servers/web_search/test_web_search_provider.py` `_check_domain` tests (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify the IP-literal bullet. | It lists the refused ranges. | REQ-003 / AC-3 | `mcp_04_01_web-search-file-read-github.md` IP literal bullet (checked in Step 3) | none | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/test_address_policy.py` | Pins the predicate | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'is_global' scripts` finds one definition.
- `AC-2` (`REQ-002`): Hosts resolving to 100.64.0.1, 100.100.100.200, ::ffff:100.64.0.1 give None; allowlisted hosts are accepted.
- `AC-3` (`REQ-003`): The same literals raise `BrowserAuthorizationError`.

## Tests
- Resolver-answer cases and allowlist case (REQ-001, REQ-002).
- Literal cases (REQ-003).

## Documentation Impact
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (REQ-003).

## Assumptions
- No deployment crawls a 100.64/10 host without listing it in `allowed_private_hosts` (Issue recommendation).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | N/A | N/A: none open | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/public_address.py` | Create | Low | N/A | N/A | None |
| `scripts/mcp_servers/address_policy.py` | Modify | Low | N/A | N/A | None |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Low | N/A | N/A | None |
| `scripts/mcp_servers/web_search/search_provider.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/web_search/test_web_search_provider.py` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low | N/A | N/A | None |

## Design
- Replace the condition with `not is_public_address(host)`; on Python 3.14 the raw checks delegate to the mapped IPv4 address, so it refuses everything refused before.

## Implementation steps
1. **Phase 1: Tests and fix**
   - [ ] Add failing tests to `tests/rag/ingestion/test_crawler_network_policy.py` and `tests/mcp_servers/web_search/test_web_search_provider.py` (REQ-002, REQ-003).
   - [ ] Create `scripts/shared/public_address.py` (REQ-001).
   - [ ] Update `scripts/mcp_servers/address_policy.py` (REQ-001).
   - [ ] Update `scripts/rag/ingestion/crawler_utils.py` (REQ-002).
   - [ ] Update `scripts/mcp_servers/web_search/search_provider.py` (REQ-003).
2. **Phase 2: Docs**
   - [ ] Update `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (REQ-003).
   - [ ] Run the validation gates.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/rag/ingestion/test_crawler_network_policy.py` | Unit | `uv run pytest tests/rag/ingestion tests/mcp_servers/web_search tests/mcp_servers/test_address_policy.py tests/mcp_servers/test_bounded_fetch.py -q` | Pass | N/A: baseline not run at plan time |

## Risks
- **Risk**: Deploy must ship the new module. → **Mitigation**: `deploy.sh` syncs `scripts/` as a tree; no list to update.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests and fix | Completed | — | 20261225-212700 |  |
| 2 | Docs | Completed | — | 20261225-212700 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-212446_01_scripts_shared_public_address.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212446_02_scripts_mcp_servers_address_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212446_03_scripts_rag_ingestion_crawler_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212446_04_scripts_mcp_servers_web_search_search_provider.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212446_05_tests_rag_ingestion_test_crawler_network_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212446_06_tests_mcp_servers_web_search_test_web_search_provider.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-212446_07_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211413_ssrfcgnat001_refuse-non-global-crawler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-212434
- **Evidence revision**: 3a7d2835e4494dbfe9c003c838b0cd4289db1b4e
- **Related target files**: `scripts/shared/public_address.py`, `scripts/mcp_servers/address_policy.py`, `scripts/rag/ingestion/crawler_utils.py`, `scripts/mcp_servers/web_search/search_provider.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `tests/mcp_servers/web_search/test_web_search_provider.py`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/public_address.py` | 1 | AC-1 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/address_policy.py` | 1 | AC-1 | `tests/mcp_servers/test_address_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/rag/ingestion/crawler_utils.py` | 1 | AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/mcp_servers/web_search/search_provider.py` | 1 | AC-3 | `tests/mcp_servers/web_search/test_web_search_provider.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/ingestion/test_crawler_network_policy.py` | 1 | AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/mcp_servers/web_search/test_web_search_provider.py` | 1 | AC-3 | `tests/mcp_servers/web_search/test_web_search_provider.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-212446 -->
