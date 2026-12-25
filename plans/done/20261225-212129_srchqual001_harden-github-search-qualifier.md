## Goal
- Upper-case qualifiers and unbalanced grouping cannot step around the search scope.

## Priority
Medium

## Scope
- **In-Scope**: `_resolve_search_query` refusals, tests, doc.
- **Out-of-Scope**: Post-filtering results; `allow_global_search=true`.
- **Dependencies**: N/A: none

## Background
`_resolve_search_query` (`github_service_security.py`) refuses caller `repo:`/`org:`/`user:` values outside the allowlist, then appends one `repo:` qualifier per allowed entry.

## Problem
`_REPO_QUALIFIER_RE` and `_OWNER_QUALIFIER_RE` are case-sensitive, so `REPO:other/x` is not inspected. The caller text is wrapped as `({text}) repo:...` without a balance check, so `a) OR (b` changes the grouping. Whether GitHub honours either form is Needs confirmation; no request was sent.

## Reason for Change
If GitHub treats qualifiers case-insensitively or evaluates the grouping, results can come from repositories outside `allowed_repos`.

## Implementation Intent
Match qualifiers case-insensitively and refuse a query whose parentheses or quotes are unbalanced.

## Requirements
- `REQ-001`: `repo:`/`org:`/`user:` are inspected in any letter case.
- `REQ-002`: Unbalanced parentheses outside quotes, or an unterminated quote, are refused.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Modify the two patterns and add a balance check. | Both forms pass today. | REQ-001 / AC-1 | `github_service_security.py` `_REPO_QUALIFIER_RE` has no flag (checked in Step 3) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `tests/mcp_servers/github/test_service_security.py` | Modify: add refusal and acceptance tests. | No test covers them. | REQ-002 / AC-1 | `tests/mcp_servers/github/test_service_security.py` holds guard tests (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Modify the search scoping bullet. | It lists the refusals. | REQ-002 / AC-1 | `mcp_05_01_access-control-and-allowlists.md` `_resolve_search_query()` bullet (checked in Step 3) | none | Verified |

### Direct route details
- `scripts/mcp_servers/github/github_service_security.py`: location: `_resolve_search_query`; method: add `re.IGNORECASE`; add `_is_balanced`, applied both honouring and ignoring backslash escapes; validation: uv run pytest tests/mcp_servers/github -q
- `tests/mcp_servers/github/test_service_security.py`: location: new tests; method: refused and accepted examples; validation: uv run pytest tests/mcp_servers/github -q
- `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`: location: search bullet; method: state the refusals; validation: uv run python tools/run_validation_gates.py --base HEAD

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/github/github_service_repository.py` | Caller of the resolver | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `REPO:evil/x`, `Org:evil`, `a) OR (b` are refused.
- `AC-2` (`REQ-002`): Allowed qualifiers in any case and balanced or quoted parentheses pass.

## Tests
- Parametrized refusal and acceptance tests (REQ-001, REQ-002).

## Documentation Impact
`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` (REQ-002).

## Assumptions
- GitHub's handling of case and parentheses is unconfirmed; refusing more is safe.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | N/A | N/A: none open | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/github/test_service_security.py` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Modify | Low | N/A | N/A | None |

## Design
- A query is accepted only if balanced under both readings of a backslash, so neither reading can regroup the appended scope.

## Implementation steps
1. **Phase 1: Tests and fix**
   - [ ] Add the failing tests to `tests/mcp_servers/github/test_service_security.py` (REQ-001, REQ-002).
   - [ ] Update `scripts/mcp_servers/github/github_service_security.py` (REQ-001, REQ-002).
   - [ ] Update `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` (REQ-002).
   - [ ] Run the validation gates.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/github/test_service_security.py` | Unit | `uv run pytest tests/mcp_servers/github -q` | Pass | N/A: baseline not run at plan time |

## Risks
- **Risk**: A code search for one unmatched parenthesis or quote is now refused under a restricted allowlist. → **Mitigation**: Quote the term; the error says so.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests and fix | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210915_srchqual001_harden-github-search-qualifier.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-212129
- **Evidence revision**: a24402ff86df8229bf0fcb6d113a9ca19a8f6256
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `tests/mcp_servers/github/test_service_security.py`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_security.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/github/test_service_security.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
