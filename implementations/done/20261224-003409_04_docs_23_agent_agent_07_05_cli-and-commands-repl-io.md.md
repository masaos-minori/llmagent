## Goal
- Modify: remove the Windows close, logoff and shutdown events and the console-close wording from the shutdown bullets.

## Scope
**Release unit**: change
- One target file: `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`.

## Assumptions
- the Ctrl-D/exit/SIGTERM bullet and the Ctrl-C bullet (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`
### Procedure
- Modify: remove the Windows close, logoff and shutdown events and the console-close wording from the shutdown bullets.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `SignalHandler` contains no Windows console-control code and `register` lets `NotImplementedError` propagate.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg -i -e 'windows' -e 'win32' -e 'ctypes' -e 'CTRL_' -e '_dispatch_control_event' scripts/agent/signal_handler.py` finds nothing and a test asserts that `register` raises `NotImplementedError`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-234526_repl003_remove-windows-signal-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001125_repl003_remove-windows-signal-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003409
- **Related target files**: `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`
