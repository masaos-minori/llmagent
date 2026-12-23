## Goal
- One applied gated write produces exactly one intent record and one completion record, both emitted by the tool runner.

## Priority
Medium

## Scope
- **In-Scope**: Remove the gateway's own `tool_exec` append and what becomes unused with it; update the gateway docstrings; adjust and add tests.
- **Out-of-Scope**: The audit event contract in `scripts/audit_store`; the runner's emission; how `_recorded_call()` renders a failed completion append; the context forwarding itself.
- **Dependencies**: The context-forwarding change for `RepositoryGateway.execute()` (mcpcallref001) is implemented first; both edit the same method and test module.
  - **Depends on**: plans/20261223-011849_mcpcallref001_gateway-drops-execution-context.md | phase all | same method and test module; new tests use the required `context` argument

## Background
The intent record and the completion record of one operation join on the logical call id and `args_hash`. The runner records every result it receives from the gateway, including denials.

## Problem
`RepositoryGateway._audit_write()` appends a second `tool_exec` event with no args and no idempotency key, so it cannot join the other records. It calls the synchronous `append_event()` from a coroutine. An `AuditUnavailableError` raised there leaves the gateway before the runner can classify the applied write.

## Reason for Change
Duplicate unjoinable rows distort counts, and the synchronous append blocks the event loop on every write.

## Implementation Intent
Keep the runner as the single audit emitter for tool execution. Do not carry a gateway origin marker onto the completion record: no consumer reads it, and the record's `source` field holds the transport value.

## Requirements
- `REQ-001`: `RepositoryGateway` emits no audit event: `_audit_write()`, its call, the `append_event` and `build_event` imports, and the then-unused `op` parameter of `_gate_write()` are removed.
- `REQ-002`: The module, class, and `__init__` docstrings no longer describe audit emission as a gateway step.
- `REQ-003`: A grant denial and a preflight denial through `tool_runner` each produce one completion record with `error_code` "denied".
- `REQ-004`: One applied gated write of a tool in `ALL_SIDE_EFFECTING_TOOLS` produces one intent record and one completion record.
- `REQ-005`: A completion append failure after a gated write is classified as `applied_audit_failed`, and an unavailable Writer still denies before the side effect through the intent record.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repository_gateway.py` | Delete `_audit_write()`, its call, the two imports, and the `op` parameter of `_gate_write()`, and update the three docstrings. | The gateway emits a second, unjoinable completion record. | `REQ-001`, `REQ-002` / `AC-1` | `scripts/agent/repository_gateway.py` `self._audit_write(ctx, tool_name, op, result)`, `def _audit_write`, `from agent.tool_audit import append_event, build_event`; `op` is read only by `_audit_write` (checked in Step 2) | `tests/agent/test_repository_gateway.py` | Verified |
| `tests/agent/test_repository_gateway.py` | Modify `TestAudit` to assert no gateway event and add the grant-denial and completion-append-failure cases. | `test_audit_emitted_on_write` pins the removed record. | `REQ-001`, `REQ-003`, `REQ-005` / `AC-2`, `AC-4` | `tests/agent/test_repository_gateway.py` `test_audit_emitted_on_write`, `TestDenialAuditEndToEnd` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Add one case that runs a gated write through `_execute_with_dag()` with a real gateway and counts the intent and completion records. | No test counts the records of one gated write across the runner and the gateway. | `REQ-004`, `REQ-005` / `AC-3` | `tests/agent/test_tool_runner.py` `def _state_ctx`, `class FakeRecorder`, `test_ungranted_write_denied_at_gateway` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_runner.py` | `execute_one_tool_call()` records every result and classifies a completion failure; `_commit_intent()` denies before dispatch. | `REQ-003`, `REQ-004`, `REQ-005` |
| `scripts/agent/tool_audit.py` | `audit_tool_exec()` treats a denied result as non-mandatory and a side-effecting one as mandatory. | `REQ-003`, `REQ-005` |
| `scripts/agent/tool_result_audit.py` | `record_tool_exec()` and `classify_completion_audit_failure()`. | `REQ-005` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `scripts/agent/repository_gateway.py` imports neither `append_event` nor `build_event`, has no `_audit_write`, and no docstring in it lists audit emission as a gateway step.
- `AC-2` (`REQ-003`): A grant denial and a preflight denial through the runner each leave exactly one `tool_exec` record with `error_code` "denied".
- `AC-3` (`REQ-004`): One applied gated write leaves exactly one intent record and one completion record.
- `AC-4` (`REQ-005`): With the audit Writer unavailable after the call, a gated write whose result has `dispatch_stage="response"` is recorded on the guard as `applied_audit_failed`; the existing intent-refusal tests still pass.

## Tests
- `REQ-001`: Replace `TestAudit::test_audit_emitted_on_write` with a case asserting that the gateway appends no event.
- `REQ-003`: Keep the existing preflight-denial case; add a gateway grant-mismatch case through `execute_one_tool_call()`.
- `REQ-004`: New case in `tests/agent/test_tool_runner.py` through `_execute_with_dag()`. It fails before the change (two completion records).
- `REQ-005`: New case in `tests/agent/test_repository_gateway.py`; it fails before the change because the gateway raises first.

## Documentation Impact
N/A: no `docs/` file lists the gateway as an audit emitter; docstrings only (`REQ-002`).

## Assumptions
- The overlap with the mcpcallref001 Plan on `scripts/agent/repository_gateway.py` and the two test modules is a sequencing dependency, not a conflict: that Plan changes call arguments, this one removes the audit method.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The mcpcallref001 Plan is not implemented yet. It orders the work but decides no target row or contract of this Plan. | Its Execution Status rows are Pending | Implement it first (`Depends on` bullet) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repository_gateway.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_repository_gateway.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: three files; only a private method signature changes.
- Every denial path still records: the runner's own grant denial, the gateway grant denial, and the preflight denial all return a `ToolCallResult` that `execute_one_tool_call()` passes to `record_tool_exec()`.
- `ctx` stays a parameter of `_gate_write()`: `check_preflight()` reads it. `OperationType` stays imported: `execute()` compares with it.
- No reader filters on `source="gateway"` (`rg` over `scripts/`, `tests/`, `docs/`).

## Implementation steps
1. **Phase 1: Remove the gateway emission**
   - [ ] Remove the method, the call, the imports, and the unused parameter, and update the docstrings (`REQ-001`, `REQ-002`; `scripts/agent/repository_gateway.py`).
2. **Phase 2: Tests**
   - [ ] Replace the gateway-audit case and add the grant-denial and append-failure cases (`REQ-001`, `REQ-003`, `REQ-005`; `tests/agent/test_repository_gateway.py`).
   - [ ] Add the record-count case (`REQ-004`, `REQ-005`; `tests/agent/test_tool_runner.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-001`; `scripts/agent/repository_gateway.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/repository_gateway.py`).

### Release units
**Unit**: gateway-audit | **Phases**: 1, 2 | **Reason**: removing the record breaks `test_audit_emitted_on_write` until it is replaced.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Two agent test modules | Unit / seam | `uv run pytest tests/agent/test_repository_gateway.py tests/agent/test_tool_runner.py` | All pass | Pass (part of 232 passed with the preflight module) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master; repository_gateway.py 98% |
| Repository | Gates | `uv run python tools/run_validation_gates.py` | All applicable gates pass | Pass |

## Risks
- **Risk**: A denial path loses its only record. → **Mitigation**: `AC-2` covers both gateway denials through the runner before the removal is accepted; stop and report if one is lost.
- **Risk**: The fail-closed behavior for side-effecting calls weakens. → **Mitigation**: The intent record and the runner's mandatory completion append are unchanged; `AC-4` and the existing intent-refusal tests check them.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the gateway emission | Completed | — | 20261223-131927 |  |
| 2 | Tests | Completed | — | 20261223-131927 |  |
| 3 | Verification and deployment hand-off | Completed | — | 20261223-131927 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094257_01_scripts_agent_repository_gateway.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-094257_03_tests_agent_test_tool_runner.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003810_mcpcallref002_gateway-duplicate-audit-record.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-012232
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/repository_gateway.py`, `tests/agent/test_repository_gateway.py`, `tests/agent/test_tool_runner.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Acceptance Criteria | `scripts/agent/repository_gateway.py` | 1, 3 | AC-1 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-002 | Required Changes (docstrings) | `scripts/agent/repository_gateway.py` | 1, 3 | AC-1 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-001 | Required Changes; Acceptance Criteria | `tests/agent/test_repository_gateway.py` | 2 | AC-2, AC-4 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-003 | Required Changes (denial records) | `tests/agent/test_repository_gateway.py` | 2 | AC-2, AC-4 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-005 | Acceptance Criteria; Constraints | `tests/agent/test_repository_gateway.py` | 2 | AC-2, AC-4 | `tests/agent/test_repository_gateway.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_tool_runner.py` | 2 | AC-3 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-005 | Acceptance Criteria; Constraints | `tests/agent/test_tool_runner.py` | 2 | AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094257 -->
