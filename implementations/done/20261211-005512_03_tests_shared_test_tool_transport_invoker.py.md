## Goal
- Pin the unpinned concurrency-admission and half-open cases in `tests/shared/test_tool_transport_invoker.py`: the negative-value unlimited mode, the construction-time refusal of a non-`int` value, the unknown-key warning, `DEGRADED` dispatch admission, cancellation of the trial owner, and two truly concurrent calls through the half-open window.

## Scope
**Release unit**: admission contract and its pins

- The new pins for `REQ-002`, `REQ-006`, `REQ-009` (`AC-01`, `AC-06`, `AC-07`).

## Assumptions
- The existing harness helpers keep working for the new cases: `_make_invoker` (`:36-51`) builds the invoker with a mocked `httpx.AsyncClient`, a default single-server config and an injectable `McpServerHealthRegistry`, and the `TestHalfOpenSingleTrialGate` pattern (`:274-388`) replaces the entry in `_transports` with a recording fake transport.
- `caplog` scoped to the logger `shared.tool_transport_invoker` is the established warning-assertion pattern (`:436`).
- The construction-time refusal raised by `scripts/shared/tool_transport_invoker.py` is a `ValueError` subclass, so pins assert `ValueError` rather than the concrete class.

## Design decisions
- Each unpinned case gets its own test class so the pin set stays readable and a failing case names itself, matching the file's existing one-concern-per-class structure.
- Cancellation is pinned behaviorally through the slot, not through internals: after the cancelled trial, a second call must be admitted as the new trial, and the cancelled call must produce no error result and no health failure. This asserts the `finally` release (`scripts/shared/tool_transport_invoker.py:378-384`) and the fact that `CancelledError` records nothing (Plan Design D6), without reading private counters.
- The concurrent-window pin dispatches both calls as `asyncio` tasks against one registry with `half_open_cooldown_sec` 0.0, the same construction the single-shot pins use (`:280-283`), so the second call meets a trial already in flight and takes the half-open-busy rejection (`scripts/shared/tool_transport_invoker.py:189-211`).

## Alternatives considered
- Extend `TestHalfOpenSingleTrialGate` with the new cases: rejected because that class pins the registry-side single-shot flag, while the new pins exercise the invoker gate chain and the cancellation path; mixing them would hide which layer a regression touches.
- Add the class names to the existing `TestConcurrencyLimitZeroSemantics` class: rejected because the refusal happens at construction, before any semaphore exists, which is a different lifecycle point than the zero-semantics pins.
- Pin the exception class `ConfigFieldTypeError` directly: rejected because the test file would then depend on a `shared.config_field_types` import for an invoker contract; the contract a caller sees is `ValueError` with a message naming the key and the type.

## Implementation
### Target file
`tests/shared/test_tool_transport_invoker.py`

### Procedure
- Add `TestConcurrencyLimitValueRefusal` (new): `_make_invoker` with `concurrency_limits` `{"srv": True}`, `{"srv": 1.5}` and `{"srv": "4"}` each raises `ValueError` at construction, before `_ensure_semaphores` or any invoke; the message names the server key, the label `int` and the received type name (`bool`, `float`, `str`), and each message omits the value itself.
- Add `TestNegativeLimitUnlimited` (new): `{"srv": -1}` constructs without error; `_ensure_semaphores` logs exactly one warning naming the key and the unlimited meaning, creates no semaphore entry for `srv`, and the existing zero-mode pins (`:433`, `:514`) keep passing unchanged.
- Add `TestUnknownKeyWarning` (new): `{"ghost": 2}` with the default one-server config logs exactly one construction-time warning naming the ghost key (the block at `scripts/shared/tool_transport_invoker.py:65-72`), `_ensure_semaphores` creates no entry for the ghost key, and the known `srv` semaphore stays capped as configured.
- Add `TestDegradedDispatchAdmission` (new): a registry with `failure_threshold` 2 takes one `record_failure` (state `DEGRADED`); an invoke through the recording fake transport dispatches and succeeds, pinning that `DEGRADED` admits dispatch (Plan Risk mitigation).
- Add `TestCancellationReleasesTrial` (new): registry pattern `_unavailable_registry` (`:280-283`); the fake transport awaits an `asyncio.Event` that never resolves; `asyncio.create_task` runs `invoke`; the task is cancelled and `CancelledError` propagates; then `trial_in_flight` for the key is `False` and a second invoke is admitted as the new trial and dispatches, while `stat_transport_errors` and `stat_tool_errors` gain nothing for the key and the state is not `UNAVAILABLE` — no health failure was recorded for the cancelled call.
- Add `TestConcurrentHalfOpenWindow` (new): registry with `half_open_cooldown_sec` 0.0 driven to `UNAVAILABLE` by one `record_failure`; two `invoke` calls run as gathered `asyncio` tasks while the fake transport awaits an event for the first arrival; exactly one dispatch reaches the transport (recording list length 1), and the refused call returns `error_type` equal to `tool` with `availability_hint.reason` equal to `HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS` and `availability_hint.circuit_state` equal to `McpServerHealthState.HALF_OPEN` and an empty `dispatch_stage`.
- Do not modify any existing class, helper or pin in the file.

### Method
- Additive test classes only, reusing the module-level helpers `_make_invoker` and `_http_cfg` (`:24-33`) and the fake-transport pattern of `TestHalfOpenSingleTrialGate`.

### Details
- The refusal pins call `_make_invoker` directly — construction is where the refusal must land — and use `pytest.raises(ValueError)` with a message assertion on the key, the label and the type name, and a negative assertion that the value text is absent.
- The warning pins assert `len` of matching `caplog.records` is exactly 1 per key so "one warning per key" is pinned, not observed once.
- The cancellation pin must cancel after the transport call started (event awaited), so the release is proven from inside the gate chain, exercising the `finally` backstop rather than an early return.

## Compatibility considerations
- All existing pins in the file must keep passing unchanged (`REQ-009`), including the half-open single-shot pins (`:283-368`) and the concurrency-limit pins (`:433`, `:502`, `:509`, `:514`).
- The new pins cover the new refusal branch in `scripts/shared/tool_transport_invoker.py`, keeping the file above the diff-coverage gate (baseline 0.9779).

## Security considerations
- The refusal pins assert that the value text never appears in the raised message, enforcing the no-echo rule on the test side.

## Rollback considerations
- New test classes are self-contained; deleting them restores the file exactly. They depend on the invoker refusal branch existing, so rollback pairs with the companion row's code change.

## Validation plan
- `uv run pytest tests/shared/test_tool_transport_invoker.py` — passes; the six new pins and every existing pin green.
- `uv run pytest tests/agent/ tests/mcp_servers/` — no regression in the consumer set.
- `uv run ruff format && uv run ruff check && uv run mypy` — clean.
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — the new refusal branch is covered.

## Completion criteria
- AC-01: negative and zero unlimited modes and the unknown-key warning have passing pins.
- AC-02: the construction-time refusal for `bool`, `float` and `str` has a passing pin asserting key, type and no value echo.
- AC-06: half-open admits at most one trial under true concurrency, and cancellation releases the slot with no health failure, each pinned.
- AC-07: the unpinned cases listed in the Plan each have a new test.

## Out of Scope
- Any change to the invoker or health-registry implementation (owned by their own rows).
- The error-class matrix through `ToolExecutor` (owned by `tests/shared/test_tool_executor_routing.py`).
- The config-layer value-validation test, which belongs to `tests/agent/services/test_typed_validators.py` and its owner (`REQ-010`).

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
- **Requirement ID**: `REQ-002`, `REQ-006`, `REQ-009`
- **Source issue**: `issues/done/20261204-102137_shared003_concurrency-health-error-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-005512
- **Related target files**: `tests/shared/test_tool_transport_invoker.py`
