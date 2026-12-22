## Goal
Give the progress-line clear width one owner in the output port (`REQ-002`: one shared width constant), and make `CliOutputPort.clear_progress` read it.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The shared width is 40 (Plan Assumptions, UNK-01 recommendation); the owner may override with 32 or 24, which only changes the constant's value.
- The constant lives in this module because `scripts/agent/cli_view.py` already imports `agent.output_port`, so no new import edge appears.

## Design decisions
- Define one module-level constant `PROGRESS_CLEAR_WIDTH` (new) next to the port classes and read it from `CliOutputPort.clear_progress`.
- The `write_progress` 24-column pad stays as is: it is a content width, not a clear width.

## Alternatives considered
N/A: the Plan's Assumptions record the chosen approach and the rejected width values; no further alternative applies at file level.

## Implementation
### Target file
`scripts/agent/output_port.py`

### Procedure
- Add the module-level constant `PROGRESS_CLEAR_WIDTH = 40` (new) with a one-line comment stating that it is the blanking width shared by the view and the port.
- Change `CliOutputPort.clear_progress` to print `" " * PROGRESS_CLEAR_WIDTH` instead of the literal `" " * 32`.

### Method
- Edit `clear_progress` in `CliOutputPort` (the print currently at `scripts/agent/output_port.py:198`); leave `write_progress` (`:194`) untouched.

### Details
- Keep the `end="\r", flush=True` arguments unchanged.
- Do not add the constant to the `OutputPort` protocol; it is a module-level value read by two modules.

### Companion test files
- `tests/test_output_port.py`
  - Procedure: extend `test_clioutputport_clear_progress` so it captures the printed text and asserts it equals `" " * PROGRESS_CLEAR_WIDTH` followed by `"\r"`, importing the constant from `agent.output_port`.
  - Validation: `uv run pytest tests/test_output_port.py -q`.

## Compatibility considerations
N/A: no public symbol is renamed or removed; the only visible change is the emitted blanking width and the absence of a clear when no spinner was live (Plan Risks).

## Security considerations
N/A: terminal output only; no input, path, or trust boundary is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/test_output_port.py -q`
- `uv run ruff check scripts/agent/output_port.py tests/test_output_port.py` and the fast gates of `rules/toolchain.md` for the changed files.

## Completion criteria
- The literal `32` no longer appears in `clear_progress`; the width is read from `PROGRESS_CLEAR_WIDTH` (new).
- The companion test pins the emitted width through the constant.

## Out of Scope
- The `write_progress` content pad, spinner glyphs, tag format.
- `scripts/agent/cli_view.py` (separate procedure, `seq` 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `PROGRESS_CLEAR_WIDTH` (new) and read it in `clear_progress` | Completed | 20261222-114334 | 20261222-114334 | Files: scripts/agent/output_port.py scripts/agent/cli_view.py tests/test_output_port.py tests/test_cli_view.py; targeted 5171 passed; full suite 20277 passed |
| 2 | Strengthen `test_clioutputport_clear_progress` | Completed | 20261222-114334 | 20261222-114334 | Files: scripts/agent/output_port.py scripts/agent/cli_view.py tests/test_output_port.py tests/test_cli_view.py; targeted 5171 passed; full suite 20277 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-114334 | 20261222-114334 | Files: scripts/agent/output_port.py scripts/agent/cli_view.py tests/test_output_port.py tests/test_cli_view.py; targeted 5171 passed; full suite 20277 passed |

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
- **Requirement ID**: `REQ-002` (single clear-width owner), `REQ-003` (width pinned by test)
- **Source issue**: issues/20261221-010538_replrev001_spinner-clear-per-token.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095013_replrev001_spinner-clear-per-token.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101045
- **Related target files**: `scripts/agent/output_port.py`, `tests/test_output_port.py`
