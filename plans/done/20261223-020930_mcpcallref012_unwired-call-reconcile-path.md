## Goal
- The Agent no longer carries an unreachable reconcile request, and the endpoint document states who can call the reconcile path.

## Priority
Low

## Scope
- **In-Scope**: Remove `McpCallRecoveryService.reconcile()` and the request selector in `_read()`; delete the tests of it; correct the endpoint table.
- **Out-of-Scope**: The server endpoint and reconcilers; `ControlClient`; the automatic state read; an operator trigger (a separate feature).
- **Dependencies**: N/A: none

## Background
The server endpoint `POST /v1/call_state/{key}/reconcile` is documented as called by the Agent. Plan `mcpdl004` requires the endpoints and an Agent recovery service used during `classify_stale_pending`, not an Agent-side reconcile trigger.

## Problem
`reconcile()` has no production caller, and it cannot succeed against a real server: `_validated_resolution()` requires `lease_live`, which `ReconcileResponse` (`extra="forbid"`) does not define. The unit tests pass only because their mocked payload adds the field.

## Reason for Change
An operator path that cannot be operated misleads readers of the design.

## Implementation Intent
Remove the method, keep `ControlClient.request_reconcile()` as the client of the endpoint, and correct the document.

## Requirements
- `REQ-001`: `McpCallRecoveryService.reconcile()` and the `request` parameter of `_read()` are removed, and the docstrings no longer describe a reconcile answer.
- `REQ-002`: Tests of `reconcile()` are removed; the assertions on `request_reconcile()` and `resolve_state()` stay.
- `REQ-003`: `mcp_02_01` states that the reconcile path is called with the control Bearer token and that the Agent has no built-in trigger for it.
- `REQ-004`: The server endpoint and the automatic state read do not change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/mcp_call_recovery.py` | Modify: delete `reconcile()`, make `_read()` always call `get_call_state()` and fix the `RecoveryResolution` docstring. | It owns the unreachable method. | REQ-001, REQ-004 / AC-1, AC-4 | `def reconcile` and `_read(row, request)`; `lease_live` check in `_validated_resolution` (checked in Step 2) | `tests/agent/test_mcp_call_recovery.py` | Verified |
| `tests/agent/test_mcp_call_recovery.py` | Modify: delete `test_reconcile_is_called_only_when_asked` and `test_git_remote_update_evidence_reuse_does_not_push_again`, and the `/reconcile` suffix handling in the fake plane. | Both call `reconcile()` with a payload no server sends. | REQ-002 / AC-1 | Calls at lines 330 and 520 (checked in Step 3) | itself | Verified |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify: delete the `reconcile()` assertion and its part of the comment. | It calls the removed method. | REQ-002 / AC-1, AC-2 | `assert _recovery(proc).reconcile(_state_row(key)) is None` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify the Caller cell of the reconcile row and add one sentence on the missing Agent trigger; adjust "evidence paths for the Agent" so it covers the state read. | It names the Agent as caller. | REQ-003 / AC-3 | Row `/v1/call_state/{key}/reconcile` with caller "the Agent" (checked in Step 3) | `tools/run_validation_gates.py` (gate) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/http_transport.py` | `ControlClient.request_reconcile()` stays. | REQ-004 |
| `scripts/mcp_servers/models.py` | `ReconcileResponse` has no `lease_live`. | REQ-001 |
| `docs/23_agent/agent_13_reference-api-generated.md` | Lists the class only; no method row changes. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg` finds no `reconcile(` call on `McpCallRecoveryService` in `scripts/` or `tests/`.
- `AC-2` (REQ-002): The integration cases that POST to the reconcile endpoint still pass.
- `AC-3` (REQ-003): `mcp_02_01` no longer says the Agent calls the reconcile path.
- `AC-4` (REQ-004): The state-read cases pass unchanged.

## Tests
- `REQ-002`, `REQ-004`: remaining unit and integration cases, including the two `request_reconcile()` uses.

## Documentation Impact
Required: `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`.

## Assumptions
- Owner decision (issue "Unresolved Questions"): options were (a) remove the method, (b) wire it with a new command and fix the response validation. (a) is adopted as the recommended option: the method is unreachable and cannot succeed, and (b) is a feature to request on its own. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not as an individually given approval.
- With no Agent trigger, server-side reconcilers run only for a caller outside this repository that holds the control token; this is today's behavior too.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/mcp_call_recovery.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_mcp_call_recovery.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_call_state_crash_injection_across_processes.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- `_read(row)` keeps the unknown-server, unconfigured and lookup-bound checks and calls `client.get_call_state()`.
- The deleted unit scenario on remote-update evidence reuse asserted only that the Agent ran no tool; the server-side integration cases keep the effect-count assertion.
- Consumer scan: `rg` over `scripts/`, `tests/` finds no other caller; no document cites the deleted test names.
- Plan `wfref003` mentions `mcp_call_recovery` but does not target these files.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Delete it and the selector (REQ-001, REQ-004; `scripts/agent/mcp_call_recovery.py`)
2. **Phase 2: Tests**
   - [ ] Delete the two cases and the assertion (REQ-002; `tests/agent/test_mcp_call_recovery.py`, `tests/integration/test_call_state_crash_injection_across_processes.py`)
3. **Phase 3: Documentation**
   - [ ] Edit the row and add the sentence (REQ-003; `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-004)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
**Unit**: remove reconcile request | **Phases**: 1, 2 | **Reason**: the tests call the removed method.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Recovery unit and integration modules | Unit / integration | `uv run pytest tests/agent/test_mcp_call_recovery.py tests/integration/test_call_state_crash_injection_across_processes.py` | All pass | 37 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: An operator script outside the repository imports the method → **Mitigation**: it could not succeed, so nothing that works is lost

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the method | Completed | — | 20261223-202854 |  |
| 2 | Remove its tests | Completed | — | 20261223-202854 |  |
| 3 | Correct the endpoint table | Completed | — | 20261223-202854 |  |
| 4 | Verify and hand off deployment | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-095454_01_scripts_agent_mcp_call_recovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-095454_03_tests_integration_test_call_state_crash_injection_across_processes.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-095454_04_docs_22_mcp_mcp_02_01_endpoints-and-transport.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003820_mcpcallref012_unwired-call-reconcile-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020930
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/mcp_call_recovery.py`, `tests/agent/test_mcp_call_recovery.py`, `tests/integration/test_call_state_crash_injection_across_processes.py`, `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: delete reconcile() | `scripts/agent/mcp_call_recovery.py` | 1 | AC-1, AC-4 | `tests/agent/test_mcp_call_recovery.py` | Explicit in issue |
| REQ-004 | Constraints | `scripts/agent/mcp_call_recovery.py` | 1 | AC-1, AC-4 | `tests/agent/test_mcp_call_recovery.py` | Explicit in issue |
| REQ-002 | Required Changes: delete tests | `tests/agent/test_mcp_call_recovery.py` | 2 | AC-1 | `tests/agent/test_mcp_call_recovery.py` | Explicit in issue |
| REQ-002 | Required Changes: delete tests | `tests/integration/test_call_state_crash_injection_across_processes.py` | 2 | AC-1, AC-2 | `tests/integration/test_call_state_crash_injection_across_processes.py` | Explicit in issue |
| REQ-003 | Required Changes: mcp_02_01 | `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | 3 | AC-3 | Gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-095454 -->
