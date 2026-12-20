# Stop the per-token spinner clear from blanking the streaming answer line

## Priority
Medium

## Summary
`CLIView.stop_spinner` prints a 40-column blank line outside its spinner-active guard, and `CLIView.write_token` calls it on every streamed token. The answer line is therefore blanked at columns 0-39 before each token. Move the clear inside the spinner-active branch and give the clear width a single owner.

## Background
`scripts/agent/factory.py` wires the LLM token callback to `CLIView.write_token`, which calls `self.stop_spinner()` and then `CliOutputPort.write_token`. `CliOutputPort.write_token` accumulates the answer on one line (`print(token, end="", flush=True)`). In `scripts/agent/cli_view.py`, `stop_spinner` sets the stop event only when the spinner task is live, but the line `print("\r" + " " * 40 + "\r", end="", flush=True)` sits outside that branch and runs on every call. A byte capture of the shipped path confirms the sequence `\r<40 spaces>\r<token>` repeats per token. The clear width has independent owners: 40 spaces in `CLIView.stop_spinner`, 32 in `CliOutputPort.clear_progress`, and a 24-column pad in `CliOutputPort.write_progress`. `docs/23_agent/agent_07_02_cli-and-commands-cliview.md` documents stopping the spinner before token output as intentional.

## Problem
Every token rewrites columns 0-39 of the accumulating answer line before appending the token, so a streaming answer flickers and the leading part of the line is repeatedly destroyed and re-overwritten; content the user already saw beyond column 39 is left inconsistent until later tokens overwrite it. The same fix also removes a constant per-token write on a hot path. The three different clear widths mean the spinner line and the progress line cannot be kept visually consistent.

## Reason for Change
The clear is correct once per spinner lifecycle but wrong per token; the current shape makes the shipped streaming output depend on column position in a way no test pins down. The duplicate width literals are the same output-format ownership problem already settled for untagged writes in `issues/done/20261214-102128_replrev010_dedup-output-port-writes.md`.

## Implementation Intent
Keep the documented behavior "token output stops the spinner first", but make the line clear happen only when a spinner was actually active, and keep one width constant shared by the view clear and the port's progress clear. No change to the spinner animation itself.

## Target Files or Areas
- `scripts/agent/cli_view.py` (`CLIView.stop_spinner`, `CLIView.write_token`)
- `scripts/agent/output_port.py` (`CliOutputPort.write_progress`, `CliOutputPort.clear_progress` width owner)
- `tests/test_cli_view.py` and `tests/test_output_port.py`

## Required Changes
- Emit the clear sequence only when the spinner task was live at the call.
- Single source for the clear width used by both the view and the port.
- Test: a token written while no spinner is active performs no clear print; a token written while the spinner is active produces exactly one clear.

## Constraints
- Spinner stop before the first token stays intact (documented in `docs/23_agent/agent_07_02_cli-and-commands-cliview.md`).
- `CliOutputPort.write_token` accumulation semantics unchanged.
- No new terminal-control escape sequences beyond the current `\r`-based clear.

## Acceptance Criteria
- With no spinner active, `CLIView.write_token` writes the token only, with no blanking bytes.
- With the spinner active, the clear runs exactly once at stop, not once per token.
- The width constant has one definition; the view and the port both read it.
- Targeted cli_view/output_port tests pass and `uv run ruff check` reports no finding on the changed files.

## Testing Expectations
Targeted pytest on `tests/test_cli_view.py` and `tests/test_output_port.py`, including a byte-capture assertion for the no-spinner token case. No full-suite run needed for this scope.

## Documentation Impact
Verify the cliview documentation sentence stays accurate after the fix; no new documentation content.

## Out of Scope
Spinner glyph choice, progress-message text, the `[warn]`/`[fatal]` prefixes, and the output-port tag format owners settled in replrev010.

## Dependencies
- `issues/done/20261214-102127_replrev009_collapse-cli-view-delegation.md` (landed) — defines the CLIView-to-port delegation shape this fix must keep.

## Unresolved Questions
- Which clear width value the owner wants as the single constant (40, 32, or 24) (`Needs confirmation`); the issue only requires one owner, not one value.

## AI Implementation Instruction
Change only the spinner-clear placement in `CLIView.stop_spinner`, the shared width constant, and the two test modules. Do not change token accumulation in `CliOutputPort.write_token`. Do not alter spinner animation timing.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-010538
- **Related target files**: `scripts/agent/cli_view.py`, `scripts/agent/output_port.py`, `tests/test_cli_view.py`, `tests/test_output_port.py`
