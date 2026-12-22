## Goal
Delete the `OutputPort` protocol members `write_progress` and `clear_progress` and the `CliOutputPort` implementations (`REQ-001`; `REQ-002`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Depends on seq 06 (the forwarder is gone).
- Sequencing with replrev001: if its output-port procedure has been executed, PROGRESS_CLEAR_WIDTH already exists here; keep it, because `CLIView.stop_spinner` still reads it, and reword its comment to name that reader instead of the port. If replrev001 has not been executed, skip its `clear_progress` edit and its strengthened test (this procedure deletes both) and let the cli-view procedure of replrev001 define the constant where `stop_spinner` can read it.
- Protocol-shape contract: the parametrized shape test lists the protocol members, so the companion test is updated in the same step.

## Design decisions
- Delete the members from the protocol and from `CliOutputPort`; no replacement.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/output_port.py`

### Procedure
- Re-verify before deleting: run `rg -n "<member>" scripts` and confirm the only hits are the definition itself (and the docstring sentence where the procedure names one); if a production caller appears, stop and report instead of deleting.
- Delete `def write_progress(self, msg: str) -> None: ...` and `def clear_progress(self) -> None: ...` from the `OutputPort` protocol (`scripts/agent/output_port.py:67` and `:71`).
- Delete `CliOutputPort.write_progress` and `CliOutputPort.clear_progress` (`:192-198`) including docstrings.
- When PROGRESS_CLEAR_WIDTH exists, keep it and change its comment to state that it is the blanking width used by `CLIView.stop_spinner`.

### Method
- Check that no other class implements the protocol with these members: `rg -n "class .*OutputPort" scripts tests`.

### Details


### Companion test files
- `tests/test_output_port.py`
  - Procedure: Remove `"write_progress"` and `"clear_progress"` from the protocol-shape parametrize list (`tests/test_output_port.py:41-42`) without deleting the test. Delete `test_write_progress_method`, `test_clear_progress_method` (`:116-122`), `test_clioutputport_write_progress_overwrites_line`, and `test_clioutputport_clear_progress` (`:265-278`). When replrev001 has landed, its strengthened version of the last test goes too.
  - Validation: `uv run pytest tests/test_output_port.py tests/test_cli_view.py -q`.

## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/test_output_port.py tests/test_cli_view.py -q`
- ruff, mypy, fast gates.

## Completion criteria
- The protocol and `CliOutputPort` no longer carry the pair; the shape test passes against the surviving protocol.

## Out of Scope
- Spinner methods; the `write_*` methods that are in use.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the protocol members | Completed | 20261222-162745 | 20261222-162745 |  |
| 2 | Delete the implementations | Completed | 20261222-162745 | 20261222-162745 |  |
| 3 | Update the shape list and delete the sole-subject tests | Completed | 20261222-162745 | 20261222-162745 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162745 | 20261222-162745 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003` (shape list updated, not deleted)
- **Source issue**: issues/20261221-010544_replrev007_unowned-public-surfaces.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-103831_replrev007_unowned-public-surfaces.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110744
- **Related target files**: `scripts/agent/output_port.py`, `tests/test_output_port.py`
