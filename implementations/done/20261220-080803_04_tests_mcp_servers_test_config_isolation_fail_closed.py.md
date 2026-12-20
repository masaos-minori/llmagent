## Goal

Retarget this file's falsy test to expect `ConfigIsolationError` (REQ-004) and add the new test
locking the warn-and-continue outcome for the truthy-`own_config_file` state (REQ-005, the outcome
is locked but unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/mcp_servers/test_config_isolation_fail_closed.py` is modified by this document.

## Assumptions

- Rows 1-2 land first (the raise is retargeted in source).
- The new test asserts the outcome the Plan records: startup proceeds, `own_data is None`, warning
  logged, dispatcher left unconfigured; it does not change any production behavior.

## Design decisions

- New test locks the warning via `caplog` matching `event=dedup_bootstrap_missing_config` (the
  string at `scripts/mcp_servers/server.py` line 388), following the file's existing fake-run
  harness (`monkeypatch.setattr(uvicorn.Server, "run", ...)`).

## Alternatives considered

N/A: the test style follows the existing harness in this file.

## Implementation
### Target file
`tests/mcp_servers/test_config_isolation_fail_closed.py`

### Procedure
1. Change the falsy test's `pytest.raises(ConfigPermissionError, match=...)` (lines 59-60) to
   `pytest.raises(ConfigIsolationError, ...)`, adding the class to the file's
   `shared.config_errors` import.
2. Add one test (new) for the truthy state: `own_config_file` set to a real path, `ConfigLoader.load()`
   patched to raise `ConfigMissingError`, run the server startup through the existing fake-run
   harness, assert no exception, the warning `event=dedup_bootstrap_missing_config` appears in
   `caplog`, and the dispatcher is left unconfigured.

### Method
Two-line retarget plus one new test method; no existing assertions altered.

### Details

- Keep the existing dedup-table state tests untouched.

## Compatibility considerations

N/A: the new test locks existing behavior; nothing is changed in production code by this document.

## Security considerations

N/A: no trust boundary change; the fail-closed dispatch path stays asserted.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_config_isolation_fail_closed.py`; then the targeted pair
  `uv run pytest tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_config_isolation_fail_closed.py`
  and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The falsy test expects the new class and passes; the new warn-and-continue test passes against
  unchanged production code; the docs checker confirms the doc row (row 5) wording matches the
  locked outcome.

## Out of Scope

- Rows 1, 2, 3, 5, 6.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the falsy test and add the warn-and-continue test as described | Completed | — | — | Lands with rows 1-2 Falsy test retargeted; new warn-and-continue test added via the file's fake-run harness, warning locked via caplog, dispatcher left unconfigured asserted. Deviations: unused ConfigPermissionError import removed (F401); section header comment updated to ConfigIsolationError; test function name kept unchanged per procedure. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Targeted pair: 39 passed; gates pass; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20205 passed/1 skipped; diff-cover 100% (20 lines, 0 missing). Plan Gap UNK-02: the first end-of-batch run failed on two falsy pins outside the frozen table (tests/agent/test_startup.py::TestMCPServerFalsyOwnConfigFile::test_falsy_own_config_file_raises, tests/agent/test_config_permission_cross_server.py::test_falsy_own_config_file_blocks_cross_server_access); assertions and class-naming comments/docstrings retargeted to ConfigIsolationError per the recommended resolution (names unchanged, not ADR-cited); full run then passed. |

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
- **Requirement ID**: `REQ-004` (retargeted falsy test), `REQ-005` (warn-and-continue outcome locked by the new test)
- **Source issue**: issues/20261219-215125_mcpstartrev001_config-error-semantics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-002308_mcpstartrev001_config-error-semantics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080803
- **Related target files**: `tests/mcp_servers/test_config_isolation_fail_closed.py`
