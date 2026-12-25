## Goal
- REQ-001 and REQ-002: refuse a pending escape.

## Scope
**Release unit**: N/A: not part of a release unit

- The one target file below and its companion test.

## Assumptions
- The Plan's assumptions apply.

## Design decisions
- `escaped` joins the return condition.

## Alternatives considered
N/A: see the Plan Design section.

## Implementation
### Target file
`scripts/mcp_servers/github/github_service_security.py`
### Procedure
1. Add the failing test.
2. Change the return of `_is_balanced`.
### Method
One boolean condition.
### Details
Return `depth == 0 and not quoted and not escaped` and say so in the docstring.

### Companion test files
- `tests/mcp_servers/github/test_service_security.py`
  - Procedure: add the refused query to the refusal cases and a paired case.
  - Validation: the refused case fails before the change.

## Compatibility considerations
N/A: no contract, persistence, or security boundary is widened.

## Security considerations
N/A: no contract, persistence, or security boundary is widened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github/test_service_security.py` passes.

## Completion criteria
- One trailing backslash is refused; two are accepted.

## Out of Scope
- Everything outside the target file and its companion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-075212 | 20261226-075212 | implemented; affected tests and gates pass |
| 2 | Add or update tests per Validation plan | Completed | 20261226-075212 | 20261226-075212 | implemented; affected tests and gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-075212 | 20261226-075212 | implemented; affected tests and gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-075212 | 20261226-075212 | implemented; affected tests and gates pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261226-074111_srchesc001_refuse-a-search-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-074257_srchesc001_refuse-a-search-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-074639
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `tests/mcp_servers/github/test_service_security.py`
