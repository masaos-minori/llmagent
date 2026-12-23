## Goal
- Modify the `_raise_startup_failure_unconfirmed` docstring to say the manager keeps the stderr handle.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/http_lifecycle.py`.

## Assumptions
- The overlap with the rotation Plan on the launcher, manager, document, and lifecycle test is sequential, not contradictory.

## Design decisions
- Path B: more than three files.
- Option chosen: the dict stays owner. The alternative (record owns after a launcher-local pre-record window) moves closing into several paths for no gain.
- Consumer scan (`rg`): no reader of `record.stderr_log` or `record.confirmed` in `scripts/` or `tests/`; six test modules construct the record (the Issue names five; `test_startup_mcp_lifecycle.py` is the sixth).
- Predictable fallout check: files shrink; the generated `agent_api` entry keeps its summary.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/http_lifecycle.py`
### Procedure
- Correct the docstring (`REQ-002`; `scripts/agent/http_lifecycle.py`).
### Method
- It lists the handle as a record member.
### Details
- It lists the handle as a record member.
- `REQ-002`: `ManagedProcessRecord.confirmed` is removed and the docstrings describe the remaining members.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_http_lifecycle*.py tests/agent/test_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-3` (`REQ-001`, `REQ-005`): Both documents name the manager as the owner; documentation gates pass.

## Out of Scope
- Stderr rotation; `TerminationOutcome.confirmed`; `ProcessInfoSnapshot.stderr_log`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-002426_startref006_process-record-duplicate-tracking.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013601_startref006_process-record-duplicate-tracking.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124043
- **Related target files**: `scripts/agent/http_lifecycle.py`
