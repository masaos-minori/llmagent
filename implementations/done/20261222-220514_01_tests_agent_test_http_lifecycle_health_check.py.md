## Goal
Implement `REQ-001` to `REQ-003`: make the health-poll timeout tests independent of client construction time.

## Scope
**Release unit**: N/A: not part of a release unit

- The five `time.monotonic() + 0.05` sites in one test module. No production change.

## Assumptions
- `HealthChecker` reads time only through its module-level `time.monotonic` and sleeps only through `interruptible_sleep`.
- The unloaded stress loop on this host was not run during planning. The injected delay is the primary detector.

## Design decisions
- One shared context manager replaces real time with `_FakeClock`; deadlines stay 0.05 s on the fake clock.
- Each timeout test asserts `route.called`, so a loop that never runs fails the test.

## Alternatives considered
- A 1 s real deadline: rejected, it adds real time to every timeout test.

## Implementation
### Target file
`tests/agent/test_http_lifecycle_health_check.py`

### Procedure
1. Before editing, record the failure count with the delay plugin (Validation plan).
2. Add a module-level context manager next to `_FakeClock`.
3. Apply it in `_timeout_reason`, `_connect_error_reason`, `test_liveness_only_503_does_not_end_the_poll`, `test_permanent_non_object_503_ends_in_timeout`, and `test_default_window_is_used_when_the_call_carries_no_budget`.

### Method
- The context manager creates a `_FakeClock`, patches `hc_module.time` with `SimpleNamespace(monotonic=clock.monotonic)`, patches `hc_module.interruptible_sleep` with a coroutine that advances the clock and returns `False`, and yields the clock. `test_request_timeout_is_capped_by_the_remaining_deadline` shows the same patching.
- Each site passes `deadline=clock.now + 0.05` and drops its unused local `import time`.

### Details
- Capture the `respx` route returned by `router.get(...)` and assert `route.called` after the `with` block that expects `HttpStartupError`.
- `test_default_window_is_used_when_the_call_carries_no_budget` has no route and sends a real request to `localhost:8080`. Add a `respx.mock` route that returns `_json_response(503, {"liveness": True})`.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_http_lifecycle_health_check.py -q`: all pass, run time within 2 s of the baseline.
- Delay detector: put a plugin in a temporary directory outside the repository that wraps `httpx.AsyncClient.__init__` with `time.sleep(0.1)`; run with `PYTHONPATH` set to that directory and `-p` plus the plugin name. Before the change 2 tests fail; after it 0 fail.
- Stress loop: 30 random-order runs of the module with every CPU core busy, before and after; 0 failures after. Do not run it while another session uses the machine.
- `uv run ruff format --check tests/agent/test_http_lifecycle_health_check.py`, `uv run ruff check tests/agent/test_http_lifecycle_health_check.py`, `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The delay detector and the stress loop report 0 failures.
- Each of the five sites uses the fake clock and asserts a request was issued.

## Out of Scope
- `HealthChecker` behavior.
- `test_poll_fails_when_token_differs` (real 0.3 s deadline).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change in Implementation > Procedure | Completed | 2026-12-22 | 2026-12-22 | Files: tests/agent/test_http_lifecycle_health_check.py |
| 2 | Run the detectors in Validation plan | Completed | 2026-12-22 | 2026-12-22 | Delay detector: 2 failed before, 0 after. Stress loop (30 runs, all cores busy): 0 failed before and after, so it did not reproduce on this host |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | ruff and gates passed |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261222-191705_testflaky003_health-poll-test-deadline.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-214627_testflaky003_health-poll-test-deadline.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-220514
- **Related target files**: `tests/agent/test_http_lifecycle_health_check.py`
