## Goal

Add the three-call regression case (success → failure → within-window call) to
`TestHealthAndRestartTrackingCharacterization` proving the within-window call returns the cached
failure result (REQ-002, the behavior change is implemented by the row-1 document).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/test_http_lifecycle.py` is modified by this document.

## Assumptions

- The row-1 document (`implementations/20261220-075720_01_scripts_agent_http_lifecycle.py.md`) is
  implemented first; this test pins the new cached-result window semantics, not the current
  unconditional-`True` behavior.
- The existing characterization case `test_verify_running_async_stamps_time_on_http_error` stays
  passing unchanged (Plan T-01).

## Design decisions

- New test case inside the existing characterization class, matching its fixture style
  (`mgr: HttpServerLifecycleManager`, `_make_cfg()`, `_make_record(...)`, patched
  `hl_module.HealthChecker.verify_running_async`).
- Drive the three calls with a patched `AsyncMock` whose `side_effect` is `[True,
  httpx.ConnectError("boom")]`; the third call must hit the window branch, so the mock must not
  be called again — assert the observation was not repeated.

## Alternatives considered

N/A: no alternative design; the Plan names this file and the sequence.

## Implementation
### Target file
`tests/agent/test_http_lifecycle.py`

### Procedure
1. Add `test_verify_running_async_returns_cached_failure_within_window` (new) to
   `TestHealthAndRestartTrackingCharacterization`, `@pytest.mark.asyncio` and
   `@pytest.mark.characterization`.
2. Call sequence:
   - call 1: observation succeeds → assert `True` (result cached);
   - call 2: force the window to pass by rewinding `mgr._last_health_check` (e.g. set it to
     `time.monotonic() - hl_module.HEALTH_RECHECK_INTERVAL_SEC - 1`), observation raises
     `httpx.ConnectError` → assert `False` and that the window is active again;
   - call 3: within the window → assert `False` (cached value) and that the patched
     `HealthChecker.verify_running_async` call count is still 2 (no new request).

### Method
Single new test method; no changes to existing tests or helpers.

### Details

- Use the module-level `HEALTH_RECHECK_INTERVAL_SEC` through the existing module alias already
  used in the file, not a hardcoded interval.

## Compatibility considerations

N/A: additive test only.

## Security considerations

N/A: no trust boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_http_lifecycle.py` — the new case passes; existing cases,
  including `test_verify_running_async_stamps_time_on_http_error`, stay passing.
- `uv run python tools/run_validation_gates.py` (plan-time gate checks for changed test files).

## Completion criteria

- The new case fails against the pre-change implementation and passes against the row-1 change;
  the full targeted file passes.

## Out of Scope

- `scripts/agent/http_lifecycle.py` changes (row-1 document).
- `tests/agent/test_lifecycle.py` (verification only, Plan T-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new test case described in Implementation > Procedure/Method/Details | Completed | — | — | Added import time (needed for window rewind in the new case; procedure's call-sequence step uses time.monotonic()). Targeted run: 22 passed incl. new case. Completion criterion 'fails against pre-change implementation' verified by reasoning: old window branch returns unconditional True, so call 3 assertion could not pass pre-change. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Targeted: 22 passed; gates fast-mode pass; Step 5/6 N/A: no task-scope mapping for tests/agent/test_http_lifecycle.py. End-of-batch coverage run + diff-cover pending. End-of-batch run: filtered full suite 20203 passed/1 skipped incl. new case; diff-cover 100%. |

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
- **Requirement ID**: `REQ-002` (regression test for the within-window cached result)
- **Source issue**: issues/20261219-215121_mcpcallrev001_stale-health-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-235216_mcpcallrev001_stale-health-cache.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-075720
- **Related target files**: `tests/agent/test_http_lifecycle.py`
