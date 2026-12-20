# List the full run_http bootstrap in the MCPServer docstrings

## Priority
Low

## Summary

The `MCPServer` class docstring describes `run_http()` as starting uvicorn and binding the audit client "once before any socket is created", but `run_http` also performs config isolation, dedup and control configuration, reconciliation-policy registration, audit reconciler registration, retry and preview policy configuration, and the startup posture gate. The real bootstrap contract exists only in inline per-block comments.

## Background

`scripts/mcp_servers/server.py` `MCPServer` docstring: "run_http() starts the HTTP server via uvicorn and binds the process audit client once before any socket is created". The method body performs, in order: config isolation, `configure_dedup`, `configure_control`, `configure_reconciliation_policies` / `register_audit_reconcilers`, `build_audit_client`, retry and preview policy configuration, `_enforce_startup_posture_gate()`, then uvicorn. The per-step rationale lives in inline comments referencing mcpdl003, mcpdl004, audout002, auditsql003.

## Problem

Readers of the base class cannot see the full bootstrap order and its owners — the exact order that the open store-handle and gate-ordering issues depend on.

## Reason for Change

A base-class contract that ten subclasses inherit should be stated in the class/method docstring, not scattered in comments.

## Implementation Intent

Extend the `run_http` docstring with the ordered bootstrap list (step names only, one line each, citing the landed decisions by id), without duplicating the inline rationale comments.

## Target Files or Areas

- `scripts/mcp_servers/server.py` (`MCPServer` class docstring, `run_http` docstring)

## Required Changes

- The docstring enumerates the bootstrap steps in execution order.

## Constraints

- No behavior change; docstrings only.
- If `issues/20261221-035104_mcpstartrev003_store-init-before-gate.md` reorders the bootstrap, this docstring update must reflect the final order; sequence accordingly.

## Acceptance Criteria

- The `run_http` docstring matches the method body's step sequence.

## Testing Expectations

None (docstring-only).

## Documentation Impact

The docstrings themselves. No docs page change expected.

## Out of Scope

The bootstrap content itself (owned by `issues/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md` and `issues/20261221-035104_mcpstartrev003_store-init-before-gate.md`).

## Dependencies

- `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md` (landed), `plans/done/20261212-142431_audout002_audit-backed-reconciler.md` (landed) — the decisions to cite.

## Unresolved Questions

- None.

## AI Implementation Instruction

Docstring-only edit; keep each step to one line.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-035105
- **Related target files**: `scripts/mcp_servers/server.py`
