## Goal
Delete the uncalled `CLIView.write_progress` forwarder (`REQ-001`; `REQ-002`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Must land before the port members are deleted (seq 08), so the view never calls a missing method between steps.
- `CLIView.stop_spinner` stays; it is a different, live surface (replrev001 edits it to read PROGRESS_CLEAR_WIDTH).

## Design decisions
- Delete only the forwarder; the spinner methods and the other port delegations are unchanged.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/cli_view.py`

### Procedure
- Re-verify before deleting: run `rg -n "<member>" scripts` and confirm the only hits are the definition itself (and the docstring sentence where the procedure names one); if a production caller appears, stop and report instead of deleting.
- Delete `def write_progress(self, msg: str) -> None:` with its docstring and body (`scripts/agent/cli_view.py:109-112`), including the `self.stop_spinner()` call inside it.

### Method
- Check that no other `CLIView` method calls `write_progress`; `rg -n "write_progress" scripts` must then show only the port definitions.

### Details


### Companion test files
- `tests/test_cli_view.py`
  - Procedure: Delete `test_write_progress` and `test_clear_progress` (`tests/test_cli_view.py:141-148`) and `test_delegates_write_progress_to_outputport` (`:202-206`). Keep `test_stop_spinner_*` and every other case unchanged.
  - Validation: `uv run pytest tests/test_cli_view.py -q`.

## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/test_cli_view.py -q`
- ruff, mypy, fast gates.

## Completion criteria
- The forwarder and its three tests are gone and no other case fails.

## Out of Scope
- `CLIView.stop_spinner` and the spinner tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the forwarder | Completed | 20261222-162745 | 20261222-162745 |  |
| 2 | Delete the sole-subject tests | Completed | 20261222-162745 | 20261222-162745 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162745 | 20261222-162745 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Source issue**: issues/20261221-010544_replrev007_unowned-public-surfaces.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-103831_replrev007_unowned-public-surfaces.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110744
- **Related target files**: `scripts/agent/cli_view.py`, `tests/test_cli_view.py`
