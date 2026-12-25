## Goal
- Evaluate the shell security checks once per tool availability decision.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The checks themselves, the posture build at import, any caching across requests.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The availability path evaluates the checks twice.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
`_shell_prerequisites(checks, dedup_details)` drops its `cfg` parameter. No memoization. Under an unchanged host the two former observations were equal, so outcomes are identical; one observation now drives both comparisons.

## Requirements
- `REQ-001`: `_shell_prerequisites()` receives computed check results; `_shell_tool_availability()` and `health()` call `_shell_checks()` once each.
- `REQ-002`: The check set, fail-closed outcomes, reason texts and health body are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Modify `_shell_prerequisites`, `_shell_tool_availability`, `health` to pass one check list. | The availability path evaluates the checks twice. | `REQ-001`, `REQ-002` | `_shell_tool_availability` calls `_shell_checks` directly and via `_shell_prerequisites` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_health_posture.py` | Verified |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify: add the call-count test. | No test pins the evaluation count. | `REQ-001`, `AC-1` | `monkeypatch.setattr(shell_server, "_shell_checks", ...)` already used (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/shell/shell_security_checks.py` | `validate_shell_security` defines the check set; not modified. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test counts one `_shell_checks` call per `_shell_tool_availability()` call.
- `AC-2` (`REQ-002`): `tests/mcp_servers/shell/` passes with existing tests unmodified.

## Tests
`uv run pytest tests/mcp_servers/shell/ -q` (`REQ-002`).

## Documentation Impact
N/A: no document states the changed internals.

## Assumptions
- Behavior and performance are preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
`_shell_prerequisites(checks, dedup_details)` drops its `cfg` parameter. No memoization. Under an unchanged host the two former observations were equal, so outcomes are identical; one observation now drives both comparisons.

## Implementation steps
1. **Phase 1: shell_server.py**
   - [ ] Update `scripts/mcp_servers/shell/shell_server.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_shell_health_posture.py**
   - [ ] Update `tests/mcp_servers/shell/test_shell_health_posture.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Unit | `uv run pytest tests/mcp_servers/shell/ -q` | pass | Not run on host: full suite runs once at batch end; hand off to implementation |

## Risks
- **Risk**: A security check is lost or a denial becomes allowed. → **Mitigation**: The denial rule (`derivation.state`, `failing`) is not edited; existing posture and endpoint tests lock it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `shell_server.py` | Completed | — | 20261225-185819 |  |
| 2 | Update `test_shell_health_posture.py` | Completed | — | 20261225-185819 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-185522_01_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165154_shellavail001_evaluate-shell-checks-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-185434
- **Evidence revision**: 1f465d80d6fc6a86411235b5aa69c32424194d75
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1 | `tests/mcp_servers/shell/test_shell_health_posture.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-2 | `tests/mcp_servers/shell/test_shell_health_posture.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/mcp_servers/shell/test_shell_health_posture.py` | 2 | AC-1 | `tests/mcp_servers/shell/test_shell_health_posture.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-185522 -->
