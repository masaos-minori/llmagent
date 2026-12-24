## Goal
- `retry_once_with_delay()` offers only the delayed single attempt that production uses.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `interruptible_sleep`, health checking, and startup policy.
- **Dependencies**: N/A: none

## Background
`scripts/agent/shared/retry_helper.py` serves the two startup retry paths in `startup_mcp_starter.py`.

## Problem
Both callers pass `skip_first_attempt=True`, so the immediate first call never runs; a `TypeVar` is unused.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Delete the option, the dead branch, and the `TypeVar`; keep the name and every other behavior.

## Requirements
- `REQ-001`: The helper always waits for the delay and then calls once, with the same shutdown, masking, and exception-type behavior.
- `REQ-002`: No caller or test passes `skip_first_attempt`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Modify `retry_once_with_delay()` | The first-attempt branch and `T = TypeVar` are unused | REQ-001 | `skip_first_attempt: bool = False` and `if not skip_first_attempt:` in the module (checked in Step 3) | `tests/agent/test_retry_helper.py` | Verified |
| `scripts/agent/startup_mcp_starter.py` | Modify both retry call sites | The argument no longer exists | REQ-002 | two `skip_first_attempt=True` arguments (checked in Step 3) | `tests/agent/test_startup_mcp_starter.py` | Verified |
| `tests/agent/test_retry_helper.py` | Modify tests of the removed option | They pass the removed parameter or expect an immediate first call | REQ-002 | The delayed-path cases pass `skip_first_attempt=True` (checked in Step 3) | `itself` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Retry policy statement | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'skip_first_attempt|TypeVar' scripts/agent` finds nothing and startup retry tests pass.
- `AC-2` (`REQ-002`): `rg -n 'skip_first_attempt=' scripts tests` finds nothing.

## Tests
- `REQ-001`: `tests/agent/test_retry_helper.py` covers the delay, shutdown, and masking cases without the option.
- `REQ-002`: Startup starter and lifecycle tests stay green.

## Documentation Impact
N/A: the ADR-004 and `mcp_06_03` statements name the function, whose behavior for production callers is unchanged.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/startup_mcp_starter.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/agent/test_retry_helper.py` | Modify | Low | N/A | N/A | None |

## Design
`rg -n 'retry_once_with_delay' scripts tests` lists the helper, two call sites, and two test files; `test_startup_mcp_lifecycle.py` only spies on the call and passes no option.

## Implementation steps
1. **Phase 1: Helper and callers**
   - [ ] Modify `retry_once_with_delay()` (`scripts/agent/shared/retry_helper.py`; REQ-001)
   - [ ] Modify both retry call sites (`scripts/agent/startup_mcp_starter.py`; REQ-002)
2. **Phase 2: Tests**
   - [ ] Modify tests of the removed option (`tests/agent/test_retry_helper.py`; REQ-002)
3. **Phase 3: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: retry-option | **Phases**: 1, 2 | **Reason**: callers and tests pass the removed parameter

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/agent/test_retry_helper.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A removed test was the only coverage of a shared behavior → **Mitigation**: keep each behavior test and drop only the option.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Helper and callers | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192155_01_scripts_agent_shared_retry_helper.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192155_02_scripts_agent_startup_mcp_starter.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192155_03_tests_agent_test_retry_helper.py.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191426_agentshared001_remove-unused-retry-attempt.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191731
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/agent/shared/retry_helper.py`, `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_retry_helper.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/shared/retry_helper.py` | 1 | AC-1 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/startup_mcp_starter.py` | 1 | AC-2 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_retry_helper.py` | 2 | AC-2 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192155 -->
