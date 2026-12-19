# `run_http()` raises a misleading `ConfigPermissionError` for a falsy config path and treats two no-config states inconsistently

## Priority
Medium

## Summary
`McpServer.run_http()` raises `ConfigPermissionError` when `own_config_file` is falsy, although the condition is a missing configuration, not a permission failure. A present-but-absent config file path (`ConfigMissingError`) is handled the opposite way: it proceeds with a warning and leaves the dispatcher unconfigured for test-fixture servers.

## Background
`Explicit in code`: the falsy branch raises `ConfigPermissionError`; the load branch catches `ConfigMissingError` and continues with `own_data = None`, and the comment records that an unconfigured dispatcher fails side-effecting calls closed at dispatch (mcpdl003) (`Confirmed by repository evidence`).

## Problem
Two different exception semantics for the same conceptual state (no own config): one refuses startup, the other warns and continues with fail-closed dispatch. The exception type also mislabels the condition (`Explicit in code`, Confidence High).

## Reason for Change
Error-semantics drift confuses operators diagnosing startup failures; decide one policy before more servers inherit the mismatch.

## Implementation Intent
Owner decision: choose a single exception type or condition model for the falsy case (e.g. `ConfigMissingError` or a dedicated startup error), and document why the fixture-server continue-path is intentional.

## Target Files or Areas
- `scripts/mcp_servers/server.py`
- `scripts/shared/config_errors.py` (reference only)

## Required Changes
- Align the exception type with the condition for the falsy `own_config_file` case.
- Document the intentional asymmetry (refuse vs warn-and-continue) or unify it.

## Constraints
- Both paths must keep failing before any socket is created.
- The fail-closed dispatch behavior for fixture servers must not change.

## Acceptance Criteria
- The raised error for a falsy config path names its actual condition.
- The asymmetry is either unified or documented.

## Testing Expectations
Existing server-startup tests; one test per chosen semantic.

## Documentation Impact
Config-isolation documentation must state the two no-config states and their outcomes.

## Out of Scope
Dedup bootstrap behavior; control-plane token resolution.

## Dependencies
None.

## Unresolved Questions
Whether `ConfigPermissionError` was chosen deliberately as the startup-refusal class — `Needs confirmation`.

## AI Implementation Instruction
Error-type/semantics decision only; do not restructure the bootstrap sequence.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215125
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/shared/config_errors.py`
