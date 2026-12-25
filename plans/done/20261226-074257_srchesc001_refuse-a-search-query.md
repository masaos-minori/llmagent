## Goal
- Refuse a scoped search query whose text ends with a pending backslash escape.

## Priority
Low

## Scope
- **In-Scope**: `_is_balanced()` and its tests.
- **Out-of-Scope**: `allow_global_search=true` behavior.
- **Dependencies**: N/A: none

## Background
Commit `21a0cd18b` refuses unbalanced parentheses and quotes and checks both readings of a backslash.

## Problem
`_is_balanced("a \\", backslash_escapes=True)` returns True although the escape is still pending. `secret OR password \` becomes `(secret OR password \) repo:o/r`; under the escape reading the group is never closed, which is the regrouping the check is meant to refuse. Whether the GitHub search API then applies `repo:` to only part of the query is not confirmed.

## Reason for Change
The check states that both readings must be safe, and one of them is not.

## Implementation Intent
Make the balance check fail when an escape is still pending at the end of the text.

## Requirements
- `REQ-001`: a query ending in an unpaired backslash is refused when `allow_global_search=false`.
- `REQ-002`: a query ending in paired backslashes is still accepted.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Modify the return of `_is_balanced` to require no pending escape. | The escape reading is accepted unsafely. | REQ-001, REQ-002 | `_is_balanced` returns `depth == 0 and not quoted` (checked in Step 3) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `tests/mcp_servers/github/test_service_security.py` | Add the refused and accepted queries. | No test covers a trailing backslash. | REQ-001, REQ-002 | `_resolve_search_query` tests (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/github/github_models_config.py` | Defines the authorization error configuration. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): one trailing backslash raises `GitHubAuthorizationError`.
- `AC-2` (`REQ-002`): two trailing backslashes are scoped as before.

## Tests
Unit tests for `REQ-001` and `REQ-002`.

## Documentation Impact
N/A: the Issue states no documentation change.

## Assumptions
- Refusing is correct under either reading of a backslash by the search API.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How the search API parses an escaped parenthesis | External behavior | Not needed: the query is refused | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Modify | Low | N/A | N/A | copied by deploy.sh; restart the service |
| `tests/mcp_servers/github/test_service_security.py` | Modify | Low | N/A | N/A | none |

## Design
Both readings must be safe, so the escape reading returns False while `escaped` is set; the literal reading never sets it.

## Implementation steps
1. **Phase 1: Core logic**
   - [ ] Update `_is_balanced` (REQ-001, REQ-002; `scripts/mcp_servers/github/github_service_security.py`).
2. **Phase 2: Tests**
   - [ ] Add the two cases and run them (REQ-001, REQ-002; `tests/mcp_servers/github/test_service_security.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Unit | `uv run pytest tests/mcp_servers/github/test_service_security.py` | pass | 1196 passed (`tests/agent/test_tool_policy.py`, github security, mdq) at plan time |

## Risks
- **Risk**: a legitimate query ending in one backslash is refused → **Mitigation**: the caller doubles or drops it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic | Completed | — | — |  |
| 2 | Tests | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-074639_01_scripts_mcp_servers_github_github_service_security.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074111_srchesc001_refuse-a-search-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-074257
- **Evidence revision**: b2408629236243c1e64d928e33ebfe58dc703cdf
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `tests/mcp_servers/github/test_service_security.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Acceptance Criteria | `scripts/mcp_servers/github/github_service_security.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/mcp_servers/github/github_service_security.py` | 1 | AC-2 | `tests/mcp_servers/github/test_service_security.py` | Explicit in issue |
| REQ-001 | Acceptance Criteria | `tests/mcp_servers/github/test_service_security.py` | 2 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Explicit in issue |
| REQ-002 | Constraints | `tests/mcp_servers/github/test_service_security.py` | 2 | AC-2 | `tests/mcp_servers/github/test_service_security.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-074639 -->
