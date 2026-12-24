# Extract the ordered bootstrap sequence out of the 154-line run_http method

## Priority
Low

## Summary
`scripts/mcp_servers/server.py`'s `run_http` is a 154-line method that runs a 10-step ordered bootstrap (loopback check, config isolation, posture gate, dedup store, control plane, audit reconciler, audit client, retry policy, preview capabilities, uvicorn startup) with 9 lazy imports and a nested `_LoopbackVerifyingServer` class scattered through the body. Extract the bootstrap into a helper (e.g. `_bootstrap_services(...) -> BootstrapBundle`) and move the nested class to module level, keeping the step order and the fail-fast `SystemExit` propagation unchanged.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-5.
- AST scan of `scripts/mcp_servers/server.py`: `run_http` spans lines 326-479, 154 lines (`Explicit in code`).
- The method's docstring (lines 338-356) enumerates the 10 bootstrap steps in execution order, each citing its governing requirement (mcpdl003 REQ-001, ADR-004, mcpdl004, audout002 REQ-004/005, auditsql003 REQ-009, etc.) (`Explicit in code`).
- `sed -n '326,479p' scripts/mcp_servers/server.py | grep -n "import"` shows 9 lazy import statements inside the method body (uvicorn, ConfigLoader, load_dedup_section, audit_reconciler, control_api, dispatch, execution_context, mcp_call_state_contract) (`Explicit in code`).
- The `_LoopbackVerifyingServer` class is defined inside the method at line 442 (AST scan) (`Explicit in code`).
- The docstring states the fail-fast contract: gate `SystemExit` propagates uncaught before any socket is created (mcp001) (`Explicit in code`).

## Problem
One method carries the entire server startup sequence: 10 ordered steps, 9 lazy imports, and a nested class. The order is load-bearing (the posture gate must run before the dedup store opens; the loopback check must run before anything opens), but it is only visible as a linear 154-line body. Testing requires subprocess starts because the bootstrap is not separable.

## Reason for Change
Low priority / opportunistic: no behavior defect today (`N/A: no observed defect`). The extraction improves testability (the bootstrap can be unit-tested without a subprocess) and readability, per the report's recommendation to address it when the file is next touched.

## Implementation Intent
- Extract the 10-step sequence into a helper (e.g. `_bootstrap_services(own_data) -> BootstrapBundle`) that returns the built services (store handle, control config, audit client, dispatch table, etc.) as a small bundle object.
- Move `_LoopbackVerifyingServer` to module level.
- Keep the step order and the fail-fast contract exactly as documented: the loopback check and the posture gate still run before any socket or store opens, and gate `SystemExit` still propagates uncaught.
- Keep the lazy imports where they are (they defer heavy imports until startup; moving them to module level would change import cost for every consumer of `server.py`).
- `run_http` becomes an ordered call list: check host → bootstrap → start uvicorn with the verifying server.

## Target Files or Areas
- `scripts/mcp_servers/server.py`
- Tests that exercise server startup (subprocess-based today; the extraction may allow a direct unit test — add one only if it is cheap)

## Required Changes
- Add the bootstrap helper and the bundle type; move the nested class to module level.
- Reduce `run_http` to the ordered call list (loopback check, bootstrap, uvicorn startup).
- Preserve the docstring's step list and the fail-fast `SystemExit` propagation.

## Constraints
- The 10-step order MUST NOT change; each step's governing requirement citation stays in the docstring.
- Fail-fast contract preserved: a gate `SystemExit` terminates the process before any socket is created (mcp001).
- Lazy imports stay lazy (do not widen module-level import cost).
- Behavior-preserving: startup sequence, error messages, and exit codes unchanged.

## Acceptance Criteria
- `run_http` is shorter than 154 lines and contains no bootstrap logic beyond the ordered calls; `_LoopbackVerifyingServer` is at module level.
- The 10-step docstring list is preserved (steps and requirement citations unchanged).
- Existing server-startup tests pass without modification; `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- Existing tests that start servers (subprocess-based) pass without modification.
- If a direct unit test of the bootstrap helper is cheap (no socket, no store), add one covering the refusal paths (non-loopback host, missing own config, empty server key); otherwise skip.
- `uv run mypy scripts/mcp_servers/server.py`, ruff, and `uv run python tools/run_validation_gates.py` pass.

## Documentation Impact
- None required: internal refactor. The step-order docstring stays in the code.

## Out of Scope
- Changing the bootstrap step order, the posture gate, or the loopback policy.
- The auth middleware (`attach_auth_middleware`, 94 lines) — separate concern.
- Other servers' startup paths.

## Dependencies
N/A: none — sibling check on 2026-12-24 found no open issue or in-flight plan touching `scripts/mcp_servers/server.py`'s startup path.

## Unresolved Questions
- Bundle shape: a dataclass vs a NamedTuple vs a plain dict for the bootstrap result (`Needs confirmation` — pick by what the uvicorn-startup step needs).
- Whether a direct unit test of the refusal paths is worth adding now or deferred (`Needs confirmation`).

## AI Implementation Instruction
- Behavior-preserving refactor of `scripts/mcp_servers/server.py` only; do not change the step order, the gate behavior, or the loopback policy.
- Keep lazy imports lazy; do not move them to module level.
- Preserve the docstring's 10-step list and requirement citations verbatim.
- Run the existing startup tests after the change; stop and report if the extraction changes any observable startup behavior.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-141759
- **Related target files**: `scripts/mcp_servers/server.py`; server-startup tests under `tests/`