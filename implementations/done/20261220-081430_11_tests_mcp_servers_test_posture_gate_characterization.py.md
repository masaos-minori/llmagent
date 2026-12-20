## Goal

Add one test (new) that pins the fail-closed refusal for a module in the gated namespace that
defines no `_enforce_posture_gate` (REQ-003, AC-1) — the `getattr` contract path currently
unpinned.

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/mcp_servers/test_posture_gate_characterization.py` is modified by this document.
- Production code is not touched: the raise path in `scripts/mcp_servers/server.py` (lines 317-321)
  is the behavior being locked, not changed.

## Assumptions

- The gate lookup resolves the module by name in `sys.modules`; a synthetic `ModuleType` registered
  under an `mcp_servers.` name is enough to exercise the contract without importing a real server
  module (Plan T-01).
- No test in `tests/` currently references `_enforce_startup_posture_gate` (Plan Background), so
  this is a new pin, not a retarget.

## Design decisions

- New module-level test `test_module_without_gate_refuses_startup` (new), appended after the
  existing helper pins (the file ends at line 169 with `test_helper_joins_only_failed_checks`), and
  it follows the file's module-level function style rather than a class.
- A minimal `MCPServer` subclass `_NoGateServer` (new) is used, following the style of
  `tests/mcp_servers/test_config_isolation_fail_closed.py` (`_NoConfigFileServer`): class attributes
  only, `app_module` pointing at the synthetic module name, and `dispatch` overridden so the base
  `NotImplementedError` path is never reached.
- The module name uses a test-only name under the gated namespace:
  `mcp_servers.gate_characterization_no_gate` (new); registration is through
  `monkeypatch.setitem(sys.modules, ...)` so the entry is restored after the test.
- The assertion is the fail-closed `RuntimeError` with `match="defines no _enforce_posture_gate"`
  (the message at `scripts/mcp_servers/server.py` line 320). The test calls
  `_enforce_startup_posture_gate()` directly, which is the documented pre-socket step; the
  before-any-socket ordering is stated in the documentation row (row 12) and is not asserted here.

## Alternatives considered

- Calling the method through `run_http()`: rejected — `run_http()` also binds the audit client and a
  socket, so the test would need socket and config fixtures, and it would not make the contract claim
  stronger than the direct call.
- `SimpleNamespace` as the instance passed to the unbound method: rejected — it hides that the
  contract is a `MCPServer` class attribute contract (`app_module`), and it would not read as a
  server-level pin.

## Implementation
### Target file
`tests/mcp_servers/test_posture_gate_characterization.py`

### Procedure
1. Add `import sys` to the stdlib import group (after `import logging` at line 6).
2. Add `from mcp_servers.server import MCPServer` after the existing `shared` imports.
3. Add the new subclass `_NoGateServer` (new) with `server_name`, `server_version`, `http_host`,
   `http_port`, `app_module = "mcp_servers.gate_characterization_no_gate:app"`, `mcp_tools = []`, and
   an `async def dispatch` returning `DispatchResult("noop", False)`.
4. Add `test_module_without_gate_refuses_startup` (new): register a `ModuleType` under
   `mcp_servers.gate_characterization_no_gate` with `monkeypatch.setitem(sys.modules, ...)`, then
   assert `pytest.raises(RuntimeError, match="defines no _enforce_posture_gate")` around
   `_NoGateServer()._enforce_startup_posture_gate()`.

### Method
One import pair, one minimal subclass, one new test function; existing tests unchanged.

### Details

- `ModuleType` is already imported (line 7); the synthetic module has no attributes, so the
  `getattr` lookup returns `None` and the fail-closed branch is the one under test.
- The docstring of the new test states the contract it pins (fail-closed refusal for a gated module
  without a gate), matching the file's docstring-per-test convention.

## Compatibility considerations

- Existing pins are unaffected: the new test does not change `_SERVERS`, the label pins, or the
  helper pins (Plan T-02).

## Security considerations

N/A: test-only change; it strengthens the pin on a fail-closed path without changing it (REQ-004).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py` — the new test passes and
  the existing pins pass unchanged; then the group run with
  `tests/mcp_servers/shell/test_shell_health_posture.py` per the Plan (T-03).
- Diff coverage: the new test is the only measurable diff-coverage line for this Plan's change, at
  the `rules/toolchain.md` section 7 threshold of 90 when the change lands.
- Gates: `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The new test fails if the fail-closed branch is removed (mutation check at implementation time),
  and the full targeted file passes.

## Out of Scope

- Rows 1-10 (wrapper docstrings) and row 12 (documentation).
- `scripts/mcp_servers/server.py` (unchanged under the recorded decision).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the imports, subclass, and new test as described in Implementation > Procedure/Method/Details | Completed | — | — | Canonical block applied through tools/apply_gate_docstring_convergence.py (call line untouched, label read from the call); re-run reports NO-OP (idempotent). End-of-batch run: filtered full suite 20206 passed/1 skipped; diff-cover 100% (20 lines, 0 missing); gates pass (check_docstrings Pass, ruff format/check Pass, check_tool_descriptions_sync Pass). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the mutation check | Completed | — | — | Targeted group: 50 passed (test_posture_gate_characterization.py + shell/test_shell_health_posture.py). Mutation check: the fail-closed branch in scripts/mcp_servers/server.py was temporarily retargeted to an early return; only the new test failed (1 failed, 23 passed), then the file was restored from a pre-mutation copy. Import addition beyond the procedure's Step 2 (DispatchResult, needed for the subclass dispatch annotation) recorded as a minor deviation. |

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
- **Requirement ID**: `REQ-003` (new fail-closed no-gate test), AC-1
- **Source issue**: issues/20261219-215126_mcpstartrev002_gate-getattr-contract.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-003309_mcpstartrev002_gate-getattr-contract.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-081430
- **Related target files**: `tests/mcp_servers/test_posture_gate_characterization.py`
