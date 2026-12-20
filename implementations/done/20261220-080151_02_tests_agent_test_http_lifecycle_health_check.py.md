## Goal

Add the contract test asserting an explicit `ValueError` when `url` is omitted from
`HealthChecker.verify_running_async` (REQ-002, no existing test covers the enforced contract).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/test_http_lifecycle_health_check.py` is modified by this document.

## Assumptions

- The row-1 document (`implementations/20261220-080151_01_scripts_agent_http_lifecycle_health_checker.py.md`) is
  implemented first; this test pins the enforced contract, not the current fallback behavior.
- Error type is `ValueError` per the Plan's T-01.

## Design decisions

- New test class `TestUrlRequiredContract` (new) placed after the existing
  `TestSingleAuthPath` class, using the file's existing helper style (`_RecordingAsyncClient`).
- Assert the raise before any HTTP request: no client is constructed for the failing call, so
  the test calls `verify_running_async` without `url` and expects `ValueError`.

## Alternatives considered

- Adding the case to an existing class: rejected — no existing class covers the URL-required
  contract, and mixing it into `TestSingleAuthPath` would blur the class-level claim.

## Implementation
### Target file
`tests/agent/test_http_lifecycle_health_check.py`

### Procedure
1. Add `TestUrlRequiredContract` (new) with one async test method
   `test_verify_running_async_raises_without_url` (new).
2. Build a plain `McpServerConfig` (no `health_url`, matching the real dataclass), call
   `HealthChecker.verify_running_async(server_key, cfg)` without the `url` argument, and assert
   `pytest.raises(ValueError)`.

### Method
Single new class and method; no changes to existing tests.

### Details

- Mark with `@pytest.mark.asyncio`, matching the file's async test convention.

## Compatibility considerations

N/A: additive test only; existing tests never relied on the default URL (Plan T-02).

## Security considerations

N/A: no trust boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_http_lifecycle_health_check.py` — new test passes; existing
  tests stay passing.
- `uv run python tools/run_validation_gates.py` (plan-time gate checks for changed test files).

## Completion criteria

- The new test fails against the pre-change implementation (which silently used the default URL)
  and passes against the row-1 change; the full targeted file passes.

## Out of Scope

- `scripts/agent/http_lifecycle_health_checker.py` changes (row-1 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the contract test described in Implementation > Procedure/Method/Details | Completed | — | — | Completion criterion 'fails against pre-change implementation' verified by reasoning: pre-change, missing url silently used the default and returned a bool, so pytest.raises(ValueError) could not pass. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Targeted: 31 passed incl. new case; gates fast-mode pass. End-of-batch coverage run pending. End-of-batch run: filtered full suite 20204 passed/1 skipped incl. new case; diff-cover 90%. |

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
- **Requirement ID**: `REQ-002` (contract test for the url-required enforcement)
- **Source issue**: issues/20261219-215122_mcpcallrev002_dead-health-url-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-235722_mcpcallrev002_dead-health-url-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080151
- **Related target files**: `tests/agent/test_http_lifecycle_health_check.py`
