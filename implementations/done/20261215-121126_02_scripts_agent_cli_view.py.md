## Goal
Delete `WriterBase` and the ten dead forwarders; document the spinner bypass (``REQ-001`, `REQ-002`, `REQ-005``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Delete `WriterBase` and the ten dead forwarders; document the spinner bypass. Not in scope: the retained forwarders and the other documents of this Plan.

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
`scripts/agent/cli_view.py`

### Procedure
1. Complete the companion test changes first. 2. Delete `class WriterBase(ABC)` (lines 24-69) and remove `from abc import ABC`. 3. Make `class CLIView:` a plain class. 4. Delete the ten forwarder methods listed in Assumptions (`write_table` through `write_stderr` at lines 211-247, and `clear_progress` at line 159). 5. Keep `write_token`, `write_progress`, `write_compress_notice`, `write_turn_start`, `write_turn_end`, `write_llm_error`, `write_warning`, `write_fatal`, `write_turn_not_persisted`, `write_startup_banner`, `port`, `setup_readline`, `write_history`, `start_spinner`, `stop_spinner`. 6. Update the class docstring: the view owns terminal management; spinner frames and the clear sequence are terminal control and bypass the port; the remaining writers forward to the injected `OutputPort`. 7. Remove the `# --- OutputPort methods (delegated) ---` comment.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `cli_view.py:24-69,133-247`. Before deleting each forwarder run `rg -n "(_view|view)\.<name>\b" scripts` and confirm zero production hits.

### Companion test files
- `tests/test_cli_view.py`
  - Procedure: Delete `PartialWriter`, `FullWriter`, and the tests `test_partial_writer_satisfies_writer_base`, `test_full_writer_satisfies_writer_base`, `test_partial_writer_raises_on_unimplemented_method`; replace `test_cliview_inherits_writerbase` with an assertion that `view.port` satisfies the runtime-checkable `OutputPort`; remove the `WriterBase` import; repoint `test_clear_progress` to `view.port.clear_progress()`; delete the nine delegation tests listed in Assumptions. Keep every other test.
  - Validation: `uv run pytest tests/test_cli_view.py tests/test_output_port.py -q` passes.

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
| 1 | Apply the change in this file | Completed | 20261215-183915 | 20261215-183915 | Step2 clean; Files: scripts/agent/cli_view.py, tests/test_cli_view.py (54 to 42 nodes: three ABC tests and nine delegation tests of deleted forwarders removed, the inheritance test replaced; test_clear_progress repointed to view.port) |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: issues/20261214-102127_replrev009_collapse-cli-view-delegation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-115154_replrev009_collapse-cli-view-delegation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-121126
- **Related target files**: `scripts/agent/cli_view.py`, `tests/test_cli_view.py`
