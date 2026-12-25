## Goal
- Modify `_reject_prohibited_ip_literal`.

## Scope
**Release unit**: N/A: not part of a release unit
- Only `scripts/mcp_servers/web_search/search_provider.py`.

## Assumptions
- No deployment crawls a 100.64/10 host without listing it in `allowed_private_hosts` (Issue recommendation).

## Design decisions
- Replace the condition with `not is_public_address(host)`; on Python 3.14 the raw checks delegate to the mapped IPv4 address, so it refuses everything refused before.

## Alternatives considered
N/A: small change

## Implementation
### Target file
`scripts/mcp_servers/web_search/search_provider.py`
### Procedure
Replace the condition with `not is_public_address(host)`; on Python 3.14 the raw checks delegate to the mapped IPv4 address, so it refuses everything refused before.
### Method
Edit in place.
### Details
Same gap.

## Compatibility considerations
N/A: only the refusals the Plan states

## Security considerations
N/A: covered by the Plan's requirements

## Rollback considerations
N/A: revert the commit

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Tests or gates | `uv run pytest tests/rag/ingestion tests/mcp_servers/web_search tests/mcp_servers/test_address_policy.py tests/mcp_servers/test_bounded_fetch.py -q` | Pass |

## Completion criteria
- `rg 'is_global' scripts` finds one definition.

## Out of Scope
- `allowed_private_hosts` behaviour; other fetch logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-212700 | 20261225-212700 | Implemented; crawler, web_search, address policy, deploy tests: 1230 passed |
| 2 | Add or update tests per Validation plan | Completed | 20261225-212700 | 20261225-212700 | Implemented; crawler, web_search, address policy, deploy tests: 1230 passed |
| 3 | Run the validation sequence | Completed | 20261225-212700 | 20261225-212700 | Implemented; crawler, web_search, address policy, deploy tests: 1230 passed |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261225-211413_ssrfcgnat001_refuse-non-global-crawler.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-212434_ssrfcgnat001_refuse-non-global-crawler.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-212446
- **Related target files**: `scripts/mcp_servers/web_search/search_provider.py`
