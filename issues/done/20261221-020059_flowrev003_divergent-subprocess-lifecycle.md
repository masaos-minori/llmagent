# Narrow the subprocess lifecycle manager so only the router owns ensure-ready semantics

## Priority
Low

## Summary
`lifecycle_router.py` carries two protocol-satisfying implementations of `ensure_ready`: the router's, with shutdown suppression, cooldown, and recorded state transitions, and `_SubprocessLifecycleManager`'s direct variant that is never called from production and whose `get_transport_state` is a hardcoded `LifecycleState.UNKNOWN` stub. Narrow the subprocess manager to its collaborator role.

## Background
`_ServerLifecycleRouter.ensure_ready` runs check-then-start/restart through the public collaborator methods (`verify_running`, `start_http_subprocess`, `restart`) and adds `EnsureSuppressedError` on shutdown, `ServerCooldownError` cooldown, and `_run_lifecycle_transition` state recording. `_SubprocessLifecycleManager.ensure_ready` implements the same flow directly against `_http_mgr`, is never delegated to (`rg` for calls to its `ensure_ready` returns nothing in `scripts/` or `tests/`), and its `get_transport_state` returns `LifecycleState.UNKNOWN` unconditionally while `_http_mgr` tracks real state; the router's `get_transport_state` reads `self._states`. Production wires only the router (`services/mcp_status.py` reads via `ctx.services_required.lifecycle`). The subprocess manager also reads `self._http_mgr._records` privately despite `HttpServerLifecycleManager`'s public `iter_records` accessor (its docstring names the intent: avoid exposing the internal `_records` dictionary). Cooldown behavior was fixed only on the router (`startretry001`, `startrev003`).

## Problem
Two `LifecycleManagerProtocol` implementations of one flow invite drift: if the subprocess manager is ever wired as the lifecycle manager, cooldown, shutdown suppression, and state recording silently vanish and `mcp_status` reports UNKNOWN for every server. Only the weaker variant is reachable from tests that construct it directly.

## Reason for Change
The router is the production owner of lifecycle semantics; a parallel half-implementation beside it is maintenance surface with no function today, and the private `_records` reach-through contradicts the collaborator's own public accessor contract.

## Implementation Intent
Reduce `_SubprocessLifecycleManager` to the subprocess-collaborator role: drop or delegate `ensure_ready` (callers keep the router path), and delegate `get_transport_state` to the tracked `_http_mgr` state instead of the constant stub. Replace the private `_records.get` with the public accessor where one covers the need.

## Target Files or Areas
- `scripts/agent/lifecycle_router.py` (`_SubprocessLifecycleManager`, `_ServerLifecycleRouter`)
- `scripts/agent/http_lifecycle.py` (`iter_records`, `LifecycleRecord`)
- tests constructing `_SubprocessLifecycleManager` directly

## Required Changes
- `ensure_ready` removed from, or delegating to the router semantics of, `_SubprocessLifecycleManager`.
- `get_transport_state` returns the tracked state (or the protocol conformance is dropped if the class stops being a lifecycle manager).
- Public record access instead of `_records` reach-through, where the public accessor covers the need.

## Constraints
- The router's production behavior (cooldown, suppression, transition recording) unchanged.
- Protocol conformance: `lifecycle_protocol.py` stays the single contract definition; if the subprocess manager is no longer a protocol implementation, remove the claim from its docstring.

## Acceptance Criteria
- `rg` shows no second `ensure_ready` flow in `scripts/agent/lifecycle_router.py`.
- `get_transport_state` on the subprocess manager no longer returns a constant.
- Existing lifecycle tests pass with updated construction.

## Testing Expectations
Targeted pytest on `tests/agent/test_lifecycle.py` and lifecycle-related startup tests. No full-suite run.

## Documentation Impact
If lifecycle docs describe which component owns `ensure_ready`, confirm they name the router only. No new content.

## Out of Scope
`_http_mgr` record structure itself; the startup-path HTTP lifecycle modules (pass 1); server cooldown tuning.

## Dependencies
- `issues/done/20261031-135448_startretry001_startup-retry-blocked-cooldown.md` and the startrev003 record (landed) — router-only cooldown semantics this narrowing preserves.

## Unresolved Questions
- Whether the private `_records` read needs the live `Popen` object that `iter_records` may not expose, requiring a new public accessor instead (`Needs confirmation` at implementation).
- Whether `cleanup_server_resources`'s call into the private `_cleanup_server_resources` has an intended public equivalent (`cleanup_server_key` does not return the stderr tail).

## AI Implementation Instruction
Narrowing only: do not re-implement cooldown in the collaborator, and do not widen `_http_mgr`'s public surface before confirming the accessor gap.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-020059
- **Related target files**: `scripts/agent/lifecycle_router.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/lifecycle_protocol.py`
