# Share one posture-gate call across MCP servers

## Priority
Low

## Summary
Ten servers carry identical posture-gate wrappers resolved by private name.

## Background
- The `_enforce_posture_gate` wrappers differ only in label, and `run_http` looks them up by name.

## Problem
Duplicated code around a security gate.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Let each server supply its label and posture and let the base call `enforce_posture_gate` once. Keep the gate-run registry and the RAG lifespan gate, so no start path loses gating.

## Target Files or Areas
- `scripts/mcp_servers/server.py`
- `scripts/mcp_servers/`

## Required Changes
- Replace the ten wrappers and the name lookup with one base call.
- Update the gate tests and server startup documents.

## Constraints
- Every start path that is gated today stays gated; the gate still fails closed.

## Acceptance Criteria
- No per-server wrapper remains.
- Posture gate start-path tests pass for every server.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/22_mcp/mcp_02_*`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Verification 2026-12-24: not recommended, no Plan. The gate rule already lives once in `enforce_posture_gate`; each wrapper is a one-line binding of the module's posture, logger, and label. A base-class replacement still needs each server to supply those three values, and it replaces the fail-closed rule for a module without a gate across a dozen test files, for no behavior or size gain worth that risk.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-235341
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/`
