# Replace the private-name getattr posture-gate contract and the six duplicated per-server wrappers

## Priority
Medium

## Summary
`McpServer._enforce_startup_posture_gate` resolves a private function named `_enforce_posture_gate` from the server's `app_module` via `getattr`, and six server modules each define a near-identical wrapper whose only job is to call the shared `enforce_posture_gate()` from `scripts/shared/security/startup_flow.py` with a label; the wrappers differ only in docstring.

## Background
`Explicit in code`: the `getattr` lookup and the fail-closed refusal for modules without a gate (`Confirmed by repository evidence`). The per-server wrappers exist only to satisfy this lookup, per `server.py`'s own comment (`Explicit in code`).

## Problem
The contract exists only as a private name by convention: renaming `_enforce_posture_gate` in any server module moves a fail-closed startup refusal to a runtime `AttributeError`-style failure only at gate resolution, and six near-duplicate definitions with drifting docstrings are maintenance noise (`Explicit in code`, Confidence High).

## Reason for Change
The getattr contract and the wrapper duplication were introduced together; consolidating them now prevents name-drift failures across six servers.

## Implementation Intent
Owner decision: introduce an explicit interface (a public gate method on the server base, a registry, or a common wrapper factory) so each server supplies only its label, or keep the convention and unify the six wrappers into identical thin definitions pointing to the shared function.

## Target Files or Areas
- `scripts/mcp_servers/server.py`
- the six `_enforce_posture_gate` definitions (`git_server.py`, `cicd_server.py`, `mdq_server.py`, `github_server.py`, `web_search_server.py`, `rag_pipeline_server.py`)
- `scripts/shared/security/startup_flow.py`

## Required Changes
- Apply the chosen contract form; preserve fail-closed behavior for a module that defines no gate.
- Keep the `__main__`/runpy single-instance resolution behavior.

## Constraints
- The gate must run before any socket is created and must still raise `SystemExit(1)` when unvalidated.
- Import-layer contract: `mcp_servers` uses `shared`, not the reverse.

## Acceptance Criteria
- One documented contract form; a module missing the gate still refuses to start.
- Docstrings of the wrappers converge or the wrappers are replaced.

## Testing Expectations
Existing posture-gate tests; add a test that a module without the gate refuses startup under the chosen form.

## Documentation Impact
The gate contract must be stated in the MCP server startup documentation.

## Out of Scope
Posture validation logic itself.

## Dependencies
None.

## Unresolved Questions
Whether the private-name convention is required by a documented decision — `Needs confirmation`.

## AI Implementation Instruction
Contract-form decision first; do not weaken the fail-closed refusal during consolidation.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215126
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/shared/security/startup_flow.py`
