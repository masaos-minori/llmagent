## Goal
Evaluate the shell security checks once per tool availability decision.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify `_shell_prerequisites`, `_shell_tool_availability`, `health` to pass one check list.

## Assumptions
N/A: none

## Design decisions
- `_shell_prerequisites(checks, dedup_details)` drops its `cfg` parameter. No memoization. Under an unchanged host the two former observations were equal, so outcomes are identical; one observation now drives both comparisons.

## Alternatives considered
N/A: single function-level refactor without contract impact.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
Modify `_shell_prerequisites`, `_shell_tool_availability`, `health` to pass one check list.
### Method
Edit in place; no behavior change.
### Details
`_shell_prerequisites(checks, dedup_details)` drops its `cfg` parameter. No memoization. Under an unchanged host the two former observations were equal, so outcomes are identical; one observation now drives both comparisons.

### Companion test files
- `tests/mcp_servers/shell/test_shell_health_posture.py`
  - Procedure: Modify: add the call-count test.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
The denial rule (`derivation.state`, `failing`) is not edited; existing posture and endpoint tests lock it.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/mcp_servers/shell/ -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
A test counts one `_shell_checks` call per `_shell_tool_availability()` call. `tests/mcp_servers/shell/` passes with existing tests unmodified.

## Out of Scope
The checks themselves, the posture build at import, any caching across requests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | — | — | |
| 2 | Add or update tests per Validation plan | Completed | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | |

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
- **Source issue**: issues/20261225-165154_shellavail001_evaluate-shell-checks-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-185434_shellavail001_evaluate-shell-checks-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-185522
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`
