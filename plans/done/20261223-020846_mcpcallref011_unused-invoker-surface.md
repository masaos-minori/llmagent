## Goal
- `ToolExecutor` has no forwarding-only override and `set_session_id()` has no redundant type check.

## Priority
Low

## Scope
- **In-Scope**: Delete `ToolExecutor.get_error_counters()` and the `isinstance` check in `ToolTransportInvoker.set_session_id()`.
- **Out-of-Scope**: `invoke()` and the inherited `get_error_counters()`; counters, health recording, retry and gate order.
- **Dependencies**: N/A: none

## Background
`invoke()` is a documented surface (ADR-007, `mcp_03_01`) and `get_error_counters()` is documented in `mcp_06_06`, so both stay (resolved in the issue).

## Problem
`ToolExecutor.get_error_counters()` only returns `super().get_error_counters()`, and `set_session_id()` checks `isinstance(transport, HttpTransport)` on a dict typed `dict[str, HttpTransport]` that only receives that class.

## Reason for Change
A redundant override and check widen what tests and mocks follow.

## Implementation Intent
Delete both; keep behavior.

## Requirements
- `REQ-001`: `ToolExecutor.get_error_counters()` is removed and the method remains callable through inheritance.
- `REQ-002`: `set_session_id()` calls `transport.set_session_id()` on every entry without a type check.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_executor.py` | Modify: delete the `get_error_counters()` override. | It only forwards. | REQ-001 / AC-1 | Body is `return super().get_error_counters()` at line 123 (checked in Step 2) | `tests/shared/test_tool_executor_routing.py` | Verified |
| `scripts/shared/tool_transport_invoker.py` | Modify: delete the `isinstance` check in `set_session_id()`. | Redundant for the declared type. | REQ-002 / AC-2 | `_transports: dict[str, HttpTransport]` filled only at line 94 (checked in Step 2) | `tests/shared/test_tool_executor_routing.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Names `ToolExecutor.get_error_counters()`, which stays callable. | REQ-001 |
| `tests/shared/test_tool_executor.py` | Injects mock transports but never calls `set_session_id()`. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `ToolExecutor` defines no method that only forwards to `super()`, and `ToolExecutor.get_error_counters` still resolves.
- `AC-2` (REQ-002): The session-id header cases pass unchanged.

## Tests
- `REQ-001`, `REQ-002`: the existing executor and invoker modules; no new case, since behavior is unchanged.

## Documentation Impact
N/A: the documented method keeps its name and behavior, and the generated references do not list the override.

## Assumptions
- No code outside this repository assigns a non-`HttpTransport` object to `_transports`.
- Owner decision (issue "Unresolved Questions"): options were (a) keep `invoke()` and the inherited `get_error_counters()`, (b) remove them. (a) is adopted as the recommended option, because both are documented surfaces (ADR-007, `mcp_03_01`, `mcp_06_06`). Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not as an individually given approval.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_executor.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/shared/tool_transport_invoker.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Both edits are deletions; the inherited method returns the same structure.
- Consumer scan: `rg` finds no production caller or test patch of the override.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Delete the override (REQ-001; `scripts/shared/tool_executor.py`)
   - [ ] Delete the check (REQ-002; `scripts/shared/tool_transport_invoker.py`)
2. **Phase 2: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001, REQ-002)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Executor and invoker modules | Unit | `uv run pytest tests/shared/test_tool_executor*.py tests/shared/test_tool_transport_invoker.py` | All pass | 159 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A test transport without `set_session_id` reaches the loop → **Mitigation**: the listed modules run it; give the double the method

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two redundancies | Completed | — | 20261223-202304 |  |
| 2 | Verify and hand off deployment | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-095406_01_scripts_shared_tool_executor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-095406_02_scripts_shared_tool_transport_invoker.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003819_mcpcallref011_unused-invoker-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020846
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/shared/tool_executor.py`, `scripts/shared/tool_transport_invoker.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: remove override | `scripts/shared/tool_executor.py` | 1 | AC-1 | `tests/shared/test_tool_executor_routing.py` | Explicit in issue |
| REQ-002 | Required Changes: remove check | `scripts/shared/tool_transport_invoker.py` | 1 | AC-2 | `tests/shared/test_tool_executor_routing.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-095406 -->
