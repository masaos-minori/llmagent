## Goal
Remove the pass-through layer (REQ-001) without behavior change (REQ-002).

## Scope
**Release unit**: remove-passthrough

## Assumptions
- The Plan evidence still matches the source.

## Design decisions
- Delete or simplify only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`scripts/agent/lifecycle_router.py`
### Procedure
Build `self._http_mgr = HttpServerLifecycleManager(process_terminator=...)`; call it directly; pass the already checked `cfg` to `restart`; add `_start_subprocess` (new) with the record lookup; delete the class.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/test_lifecycle.py`
  - Procedure: Retarget patches to `_http_mgr` or `_start_subprocess` (new) and run the guard and delegation tests against the router.
  - Validation: They pass.
- `tests/agent/test_startup_mcp_starter.py`
  - Procedure: Assign the fake to `router._http_mgr`.
  - Validation: They pass.

## Compatibility considerations
N/A: confined internal change.

## Security considerations
Shutdown suppression and cooldown stay on the router.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run pytest tests/agent`.

## Completion criteria
No forwarding class remains.

## Out of Scope
`HttpServerLifecycleManager` and cooldown logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-172146 | 20261225-172146 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-172146 | 20261225-172146 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`, `REQ-002`; AC-1, AC-2
- **Source issue**: issues/20261225-164424_lcindir001_remove-subprocess-lifecycle-passthrough.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-171859_lcindir001_remove-subprocess-lifecycle-passthrough.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-171905
- **Related target files**: `scripts/agent/lifecycle_router.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py`
