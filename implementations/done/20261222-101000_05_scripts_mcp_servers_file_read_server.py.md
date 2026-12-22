## Goal

Remove this module's duplicate direct posture-gate call so the launch path gates the process exactly once through `run_http` (REQ-001, exactly one gate execution per process).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The gate now runs only via `_enforce_startup_posture_gate` in `scripts/mcp_servers/server.py:293-323`, whose record check/mark pair makes any further in-process gate call a no-op (document 02 of this Plan).
- Overlap with plans 002/003 of this batch is compatible: memo sequence 001 → 002 → 003; this deletion touches only the `if __name__ == "__main__":` block, while plan 003 later moves the call site inside `run_http`.

## Design decisions

- Delete the call instead of guarding it: entry-point shapes and the module-level wrapper stay, and the record lives in the launch-path consumers (Plan Implementation Intent).

## Alternatives considered
N/A: the record-aware wrapper alternative is rejected in the Plan (it breaks the same-process repeated direct-call pins listed in the Plan Background).

## Implementation
### Target file
`scripts/mcp_servers/file/read_server.py`

### Procedure
Delete the single `_enforce_posture_gate()` call line from the `if __name__ == "__main__":` block; the remaining block lines (server construction and `run_http`) stay unchanged.

### Method
- Remove the direct `_enforce_posture_gate()` call; leave the module-level wrapper definition intact.

### Details
- `run_http` then runs the gate once for this module through `_enforce_startup_posture_gate`; the wrapper keeps its definition because the per-server health-posture pins call it directly (REQ-002).

## Compatibility considerations
- Module import surface unchanged; `if __name__ == "__main__":` keeps its shape apart from the deleted line.

## Security considerations
N/A: gate content and posture semantics are untouched (REQ-002).

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` (fast mode) for the changed file.
- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_posture_gate_characterization.py` stay green.

## Completion criteria

- In `scripts/mcp_servers/file/read_server.py`, `_enforce_posture_gate` is still defined but is not called inside `if __name__ == "__main__":`, and the start-path tests pass.

## Out of Scope

- The wrapper definition, `run_http`, and the record mechanism — other documents of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-115941 | 20261222-120012 | Files: scripts/mcp_servers/file/read_server.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-121857 | 20261222-121857 | No test-file change in this document Targeted: start_path+characterization 53 passed (random order); ruff/mypy/bandit/gates pass; skipped: lint-imports — passed earlier, unaffected (no import change). Full suite deferred to batch end. |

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
- **Requirement ID**: REQ-001
- **Source issue**: `issues/done/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101000
- **Related target files**: `scripts/mcp_servers/file/read_server.py`
