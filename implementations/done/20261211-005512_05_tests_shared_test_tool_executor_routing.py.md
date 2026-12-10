## Goal
- Pin the error taxonomy through `ToolExecutor` in `tests/shared/test_tool_executor_routing.py`: every error class — routing, pre-dispatch gate, lifecycle, transport and tool outcome — asserted for `error_type`, `dispatch_stage`, health effect and the presence or absence of the advisory availability hint.

## Scope
**Release unit**: admission contract and its pins

- The error-class matrix for `REQ-007`, `REQ-008`, `REQ-009` (`AC-08`).

## Assumptions
- The file's existing harness keeps working: `_make_executor` (`:81-104`) builds a `ToolExecutor` with fake configs and a runtime registry, `_runtime_registry_for` (`:44-79`) maps tool names to server keys, and the fake-transport and health-registry patterns already used by `TestToolExecutorHealthGate` (`:665`) and `TestHttpTransportErrors` (`:322`) are reused rather than reinvented.
- The `routing` class is already pinned at `:1018`, `:1026`, `:1035`, `:1044`, `:1063`; this document extends the shape assertions, it does not re-pin routing alone.

## Design decisions
- One matrix class, one test per class-of-failure: each test drives exactly one gate or failure layer and asserts the full four-part shape (`error_type`, `dispatch_stage`, health effect, hint presence) so a drift in any column names itself in the failing test name.
- Health effect is asserted through the registry's observable state (state value and whether a failure was recorded by the state transition), not through private counters, matching the file's existing health pins.
- Hint absence is asserted explicitly (`availability_hint is None`) on the paths that carry no hint, so the advisory hint stays a positive marker on exactly the two health-gate cases (`REQ-008`).

## Alternatives considered
- Parametrize the matrix as one table-driven test: rejected because the fixture setup differs per layer (registry state, lifecycle stub, transport error injection) and a parametrized case would hide which fixture broke.
- Assert only `error_type`: rejected because `AC-08` requires the stage, health effect and hint shape, and the plan states the taxonomy as the four-column contract.
- Move the matrix into `tests/shared/test_tool_transport_invoker.py`: rejected because the Plan row assigns the through-`ToolExecutor` matrix to this file, which is already the pinned owner of the `routing` class.

## Implementation
### Target file
`tests/shared/test_tool_executor_routing.py`

### Procedure
- Add `TestErrorClassTaxonomy` (new) with one test per failure class, each asserting the four-part shape:
  - Routing failure: an unknown tool name returns `error_type` equal to `routing`, `dispatch_stage` empty, no health record (state unchanged), `availability_hint` is `None`.
  - Health-gate rejection: a registry driven to `UNAVAILABLE` returns `error_type` equal to `tool`, empty `dispatch_stage`, `availability_hint.reason` equal to `HEALTH_REASON_SERVER_UNAVAILABLE` with `circuit_state` `UNAVAILABLE`, and no additional failure recorded by the gate itself.
  - Half-open-busy rejection: with a trial already in flight, the call returns `error_type` equal to `tool`, empty `dispatch_stage`, `availability_hint.reason` equal to `HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS` with `circuit_state` `HALF_OPEN`.
  - Disabled-server rejection: a server config with `startup_mode` `StartupMode.NONE` returns `error_type` equal to `tool`, empty `dispatch_stage`, no health record, `availability_hint` is `None`.
  - Missing-transport rejection: a configured-but-unreachable server key with no transport entry returns `error_type` equal to `tool`, empty `dispatch_stage`, no health record, `availability_hint` is `None`.
  - Lifecycle failure: a lifecycle stub whose readiness step raises the same permitted exception shape used by `TestRawExecuteWithLifecycle` returns `error_type` equal to `transport`, empty `dispatch_stage`, and a recorded health failure (state moves toward `DEGRADED` or `UNAVAILABLE` per the threshold).
  - Transport failure: a transport that raises the connection-failure shape used by `TestHttpTransportErrors` returns `error_type` equal to `transport`, `dispatch_stage` equal to the stage the transport reported (`sent` or `response`), a recorded health failure, `availability_hint` is `None`.
  - Tool outcome: a transport returning an error result payload returns the server-reported class (`tool`), empty `dispatch_stage`, a health record of success (state `HEALTHY`), `availability_hint` is `None`, and the transport error counters stay empty.
- Do not modify any existing class, helper or pin in the file.

### Method
- Additive test class only, reusing `_make_executor`, `_runtime_registry_for`, `_http_cfg` (`:26-33`) and the existing fake-transport and registry fixtures.

### Details
- The routing row of the matrix extends the existing pins by asserting `dispatch_stage == ""`, unchanged health state and absent hint around the already-pinned `error_type` values (`:1063-1064` already pin the empty stage for one routing case).
- The lifecycle row asserts the normalization the invoker performs (`scripts/shared/tool_transport_invoker.py:275-287`): the class becomes `transport` and a health failure is recorded — the fact the owned documentation page currently omits.

## Compatibility considerations
- The existing class pins — `TestExecuteRoutingResults` (`:954`), `TestNoContextRefusalAtRoutingLayer` (`:1048`), `TestCircuitOpenKeepsLlmVisibility` (`:1095`), `TestToolExecutorHealthGate` (`:665`), `TestToolExecutorStartupModeGate` (`:610`) — must keep passing unchanged.
- `tests/shared/test_tool_executor.py` contains executor pins that must keep passing (`REQ-009`).

## Security considerations
- No new surface: the pins exercise refusal paths, which must produce no side effects on health state or counters beyond the stated taxonomy.

## Rollback considerations
- The new class is self-contained; deleting it restores the file exactly.

## Validation plan
- `uv run pytest tests/shared/test_tool_executor_routing.py` — passes; every error class asserted.
- `uv run pytest tests/shared/test_tool_executor.py` — no regression.
- `uv run ruff format && uv run ruff check && uv run mypy` — clean.

## Completion criteria
- AC-08: every error class has a passing test asserting `error_type`, `dispatch_stage`, health effect and hint presence or absence.
- AC-07: the previously unpinned lifecycle, disabled-server, missing-transport and tool-outcome classes each have a new pin.

## Out of Scope
- The admission and half-open pins through the invoker (owned by `tests/shared/test_tool_transport_invoker.py`).
- Any change to `scripts/shared/tool_executor.py` or `scripts/shared/tool_executor_helpers.py` (Plan Assumptions: no change).
- Any new error class or change to the closed code vocabulary (`REQ-008`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-034035 | 20261211-034035 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-034035 | 20261211-034035 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-034035 | 20261211-034035 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-034035 | 20261211-034035 |  |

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
- **Requirement ID**: `REQ-007`, `REQ-008`, `REQ-009`
- **Source issue**: `issues/done/20261204-102137_shared003_concurrency-health-error-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-005512
- **Related target files**: `tests/shared/test_tool_executor_routing.py`
