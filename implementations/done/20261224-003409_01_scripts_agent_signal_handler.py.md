## Goal
- Modify: remove the event constants, `_dispatch_control_event`, both fallback methods, `_ctypes_callback`, the `NotImplementedError` catch and the constructor parameter, and update comments and docstrings while keeping the class summary line.

## Scope
**Release unit**: change
- One target file: `scripts/agent/signal_handler.py`, with its companion tests.

## Assumptions
- cli_view.py imports readline at module top; rg finds no caller of the parameter in scripts (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/signal_handler.py`
### Procedure
- Modify: remove the event constants, `_dispatch_control_event`, both fallback methods, `_ctypes_callback`, the `NotImplementedError` catch and the constructor parameter, and update comments and docstrings while keeping the class summary line.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `SignalHandler` contains no Windows console-control code and `register` lets `NotImplementedError` propagate.
- `REQ-002`: The force exit is enabled only by `shutdown_force_exit_on_second_sigint`.
- `REQ-003`: POSIX signal behavior is unchanged.

### Companion test files
- `tests/agent/test_signal_handler.py`
  - Procedure: Modify: delete the ctypes fallback and control-event tests, enable force exit through the configured flag, add a `NotImplementedError` propagation test and update the module docstring.
  - Validation: the file's tests pass, or the file is gone when deleted.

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
- `rg 'force_exit_on_second_sigint=' scripts tests` finds nothing and the configured-flag tests pass.
- The POSIX registration, interrupt and shutdown tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-011055 | 20261224-011055 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/done/20261223-234526_repl003_remove-windows-signal-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001125_repl003_remove-windows-signal-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003409
- **Related target files**: `scripts/agent/signal_handler.py`, `tests/agent/test_signal_handler.py`
