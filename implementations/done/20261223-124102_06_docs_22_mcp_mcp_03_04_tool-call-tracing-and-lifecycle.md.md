## Goal
- Modify the shutdown-guard paragraph so the blocked-restart state follows the outcome.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`.

## Assumptions
- Overlaps with the rotation (startref002) and record-ownership (startref006) Plans on the manager, the document, and the tests are compatible: they edit other statements.

## Design decisions
- Path B: adds an attribute to a public exception and touches six files.
- `RestartBlockedError` is raised only in `HttpServerLifecycleManager.restart()` (`rg`), so the optional argument breaks no caller.
- An error without an outcome maps to `EXIT_UNCONFIRMED`, the current behavior.
- The re-termination path keeps the router state `FAILED`; only the record outcome is wrong there.
- Predictable fallout check: `http_lifecycle.py` stays under the module size gate.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
### Procedure
- Correct the sentence (`REQ-005`; `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`).
### Method
- It says the router maps it to `EXIT_UNCONFIRMED`.
### Details
- It says the router maps it to `EXIT_UNCONFIRMED`.
- `REQ-005`: The lifecycle document states the mapping.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (`REQ-005`): The document states the mapping and documentation gates pass.

## Out of Scope
- Teardown consolidation (startref004); cooldown behavior; record retention rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261223-002423_startref003_lifecycle-outcome-state-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013645_startref003_lifecycle-outcome-state-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124102
- **Related target files**: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
