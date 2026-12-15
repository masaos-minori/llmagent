## Goal
Replace the Test Protocols line and describe the shared port (``REQ-006``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Replace the Test Protocols line and describe the shared port. Not in scope: the retained forwarders and the other documents of this Plan.

## Assumptions
- Option A (decided in the Plan): `OutputPort` is the single interface; `WriterBase` is deleted.
- Ten `CLIView` forwarders have no production caller and are deleted: `write`, `write_table`, `write_error`, `write_success`, `write_no_data`, `write_validation_error`, `write_kv`, `write_file`, `write_stderr`, `clear_progress`. The eight production-called forwarders, `write_token`, `write_progress`, `port`, readline and spinner methods stay.
- The registry gets the view's port: `CommandRegistry(self._ctx, self._view.port)` (`port` is a property); no new `CliOutputPort` is constructed.
- Deleting `WriterBase` removes three ABC-only tests and nine delegation tests of deleted forwarders (the nine are: `clear_progress`, `write_table`, `write_kv`, `write_stderr`, `write_error`, `write_success`, `write_no_data`, `write_validation_error`, `write_file`).
- The spinner's direct `print` calls are terminal control and are documented as bypassing the port; no output changes.

## Design decisions
- Delete a forwarder only when its last production caller is gone (none exist for the ten).

## Alternatives considered
Option B (keep `WriterBase`, delete `OutputPort`) was rejected: `OutputPort` is the superset and widely annotated.

## Implementation
### Target file
`docs/23_agent/agent_07_02_cli-and-commands-cliview.md`

### Procedure
1. Replace the `Test Protocols` bullet (the `Writer` base and `WriterBase`) with one stating that `OutputPort` is the single writer interface and that `CLIView` and the command registry share one `CliOutputPort` instance. 2. Keep the callback-injection paragraph. 3. Run the doc gates.

### Method
Edit the file, then run the focused tests after each step.

### Details
Line `agent_07_02...:47`; English only; edits follow `skills/python-documentation/SKILL.md`.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/test_cli_view.py tests/test_output_port.py -q`
- `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py -q`
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/cli_view.py scripts/agent/startup_component_init.py`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "WriterBase" scripts tests docs registry` returns nothing

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- The retained forwarders, library-side default ports, unused `write_progress`/`clear_progress` port methods, `ExportOutputPort`, terminal-UI behavior.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-183915 | 20261215-183915 | Step2 clean; Files: docs/23_agent/agent_07_02_cli-and-commands-cliview.md |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-183915 | 20261215-183915 |  |
| 3 | Update documentation: the `agent_07_02` and generated documents of this Plan | Completed | 20261215-183915 | 20261215-183915 |  |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-102127_replrev009_collapse-cli-view-delegation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-115154_replrev009_collapse-cli-view-delegation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-121126
- **Related target files**: `docs/23_agent/agent_07_02_cli-and-commands-cliview.md`
