# Enforce the startup posture gate exactly once per server process

## Priority
Medium

## Summary

Every `*_server.py` `__main__` block calls `_enforce_posture_gate()` and then `run_http()` resolves the identical gate from the same module copy and calls it again, so the dev path validates the posture twice per process; `rag_pipeline` additionally runs the gate in its lifespan, so its served path validates twice as well. Gate counts differ per entry point (`mdq/__main__.py` omits the direct call).

## Background

All ten `scripts/mcp_servers/*/*_server.py` `if __name__ == "__main__":` blocks call the module-level `_enforce_posture_gate()` before `server.run_http()`. `MCPServer.run_http` calls `self._enforce_startup_posture_gate()`, which resolves `_enforce_posture_gate` from `app_module`, falling back to `sys.modules.get("__main__")` under `python -m`, so the gate fires a second time against the one module copy. An instrumented run of `python -m mcp_servers.shell.shell_server` recorded `gate_calls=2 ['shell-mcp', 'shell-mcp']`. `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` also calls `_enforce_posture_gate()` inside `_lifespan` (converting `SystemExit` to a startup `RuntimeError`), so a served rag_pipeline process validates both at `run_http` and at lifespan startup — the lifespan-only `TestClient` run recorded one gate call, `run_http` alone another. `scripts/mcp_servers/mdq/__main__.py` omits the direct call and validates once. No test asserts one gate execution per process: `test_posture_gate_start_path.py` counts `run_http` calls, `test_config_isolation_import.py` counts module re-imports (the fixed mcpstartup001 bug class).

## Problem

Startup validation and posture-fingerprint computation run twice per process, and failure surfaces differ per route (`run_http` propagates `SystemExit(1)`; the rag lifespan converts it to `RuntimeError`), so operators see different boot-failure shapes for the same posture violation depending on entry point.

## Reason for Change

`_enforce_startup_posture_gate` was built to guarantee the gate runs without double module execution (mcpstartup001 fix); the remaining duplication is the gate call itself, and one-gate-per-process is the invariant the docs already imply.

## Implementation Intent

Make the gate run once per process: either remove the explicit `_enforce_posture_gate()` call from the ten `__main__` blocks (`run_http` already owns it, and gate-less-module fail-closed behavior stays), or make `MCPServer._enforce_startup_posture_gate` record that the gate already ran and turn the second call into a no-op. Decide the rag_pipeline lifespan gate's fate under the chosen route.

## Target Files or Areas

- `scripts/mcp_servers/server.py` (`_enforce_startup_posture_gate`, `run_http`)
- the ten `scripts/mcp_servers/*/*_server.py` `__main__` blocks
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (`_lifespan`)
- `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/test_posture_gate_characterization.py`

## Required Changes

- Exactly one gate execution per launch path: `python -m`, `python -m mcp_servers.mdq`, and the launcher (`<Cls>().run_http()`), each asserted by a counting test.
- Consistent failure surface for a posture refusal on each route.

## Constraints

- Fail-closed behavior for modules that define no gate stays.
- The mcpstartup001 single-module-copy mechanism (`sys.modules.setdefault`) stays.
- `SystemExit` propagation on the direct path is a landed decision (mcp001) — do not convert it.

## Acceptance Criteria

- The counting test records exactly one `enforce_posture_gate` call per launch path.
- `tests/mcp_servers/test_posture_gate_start_path.py` and the characterization tests stay green.

## Testing Expectations

Targeted pytest on the posture-gate test modules plus a new gate-count assertion. No full-suite run.

## Documentation Impact

`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` claims "The posture check runs in the common start path ... so no launch route skips it"; confirm one sentence states the once-per-process rule after the fix.

## Out of Scope

The gate's validation content and fingerprint computation; Agent-side readiness gating (`check_readiness`/`check_services`); persistent-mode product decisions (see the review record).

## Dependencies

- `issues/done/20261107-132004_mcpstartup001_python-m-double-execution.md` (landed) — this issue targets the remaining call duplication, not module re-execution.
- `plans/done/20261026-222848_mcp001_systemexit-not-caught-by-run_http.md` (landed) — the SystemExit contract to preserve.

## Unresolved Questions

- Whether the rag_pipeline lifespan gate becomes redundant under the chosen route or must stay for TestClient/direct-app launches (`Needs confirmation`, owner decision).

## AI Implementation Instruction

Prefer no-op-on-second-call inside `_enforce_startup_posture_gate` if it keeps all entry-point shapes intact; otherwise delete the `__main__` calls. Add the gate-count test for all three launch paths.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-035102
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
