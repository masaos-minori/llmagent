# Make the /stats help text and handler docstring name only rows the command prints

## Priority
Medium

## Summary
The `/stats` help text promises "RAG hits" and the handler docstring claims "cache hits", but the command
prints neither. Correct both to the groups `/stats` actually reports, and add the check that keeps the
help text tied to the printed rows.

## Background
- `scripts/agent/commands/command_defs_list.py:51` defines the `/stats` help as "Session statistics
  (turns, tool calls, RAG hits, error counts)". `/help` renders this string, so it is operator-visible.
  (Explicit in code)
- `scripts/agent/commands/cmd_config_stats.py:103` states the handler prints "turns, tool calls, cache
  hits, latency". The method (`:104-150`) prints session id, turns, tool calls, tool errors, LLM
  reconnects, heartbeat timeouts, partial completions, parse errors, compression, fallback truncation,
  memory mode and embed state, Repository Context aggregate state, input and output tokens, debug mode, a
  consistency hint, and latency. No row reports RAG hits or cache hits. (Explicit in code)
- `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48` describes `/stats` as session
  statistics plus the memory embedding state and the Repository Context aggregate state, which matches the
  implementation. The help text and the docstring are the parts that disagree. (Confirmed by repository
  evidence)
- `scripts/agent/commands/command_defs_list.py:3-8` declares itself the single source of truth for
  `_COMMANDS`, and `:15-18` records that the subcommand and argument contract is checked against the
  command docs by `tools/check_docs_consistency.py` (GV-023). That check covers the subcommand and
  `ArgSpec` contract, not the help text, so a wrong help string is not caught by the gate. (Explicit in
  code)
- No production counter for cache hits or RAG hits exists in the command's statistics model
  (`scripts/agent/commands/models.py:18-40`). (Confirmed by repository evidence)

## Problem
Two operator-facing descriptions promise values the command does not produce. An operator who reads the
help text runs `/stats` expecting retrieval hit counts, and a reader of the docstring expects cache-hit
reporting that no statistics field carries. Because the help string is not covered by the documentation
consistency check, the mismatch can persist through a change that fixes the docs.

## Reason for Change
The help text and the docstring are the command's contract for what it reports, and they name counters
from a retired retrieval path rather than the counters the command reads today. Correcting them keeps the
command's stated output equal to its actual output, and adding the tie between help text and printed rows
prevents the same drift on the next statistics change.

## Implementation Intent
Change the help string to name the groups `/stats` prints, using the same wording the command
documentation already uses, and change the handler docstring to the rows the method actually emits. Do
not add a new counter for a value the help text names: removing a claim is the fix, not implementing it.
Keep the printed rows and their formatting unchanged.

## Target Files or Areas
- `scripts/agent/commands/command_defs_list.py:51` (`/stats` help string)
- `scripts/agent/commands/cmd_config_stats.py:103` (handler docstring)
- `scripts/agent/commands/models.py:18-40` (the statistics model, read only)
- `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48` (read only, the statement that is
  already correct)
- `tests/agent/commands/` coverage of `/stats` output and the help rendering

## Required Changes
- Replace "RAG hits" in the help string with the group the command reports, following the documentation's
  wording (memory embedding state, Repository Context aggregate state, token counts).
- Replace "cache hits" in the handler docstring with the rows the method emits.
- Add a check that the help string names only groups the handler prints, so a future statistics change
  cannot reintroduce an unprinted claim.
- Do not change any printed row or its format.

## Constraints
- `scripts/agent/commands/command_defs_list.py` is the single source of truth for `_COMMANDS`; the help
  string must change there, not in the docs or in a handler.
- The documentation consistency contract GV-023 must stay green; if the help wording changes, the command
  docs must be checked against it in the same change.
- `scripts/agent/commands/command_defs_list.py` is 7548 B and `scripts/agent/commands/cmd_config_stats.py`
  is 6968 B, so neither is an `ADR-019` merge candidate; no merge is proposed here.
- `/help` rendering behavior must not change.

## Acceptance Criteria
- The `/stats` help string and the handler docstring name only values the command prints.
- The new check fails if a help string names a group the handler does not print.
- `uv run pytest tests/agent/commands/` and `tools/check_docs_consistency.py` pass.

## Testing Expectations
- Targeted test for the help string of `/stats` in the commands test suite, asserting the named groups
  match the printed rows.
- Existing `/stats` output tests must stay green; no format change is expected.
- Documentation consistency check for the commands domain (GV-023), plus the fast validation gates.

## Documentation Impact
`docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48` already states the correct behavior,
so the expected change there is none; the source strings are the part to fix. Keep the documentation at
behavior level and do not add a list of printed rows.

## Out of Scope
- The debug-mode flag and its `/stats` display row, tracked in a separate issue of this batch.
- The `/debug verbose` reason rows, tracked in a separate issue.
- Adding any new statistics counter, including retrieval or cache counters.
- Any merge in the commands package under `ADR-019`.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the merge policy; this
  issue requests no merge.
- `tools/check_docs_consistency.py` GV-023, which already governs the command contract.

## Unresolved Questions
- Whether the help string should be checked by extending GV-023 in `tools/check_docs_consistency.py` or by
  a test in `tests/agent/commands/`. (Needs confirmation; the maintainer chooses the place the check
  belongs)

## AI Implementation Instruction
Change only the help string, the handler docstring, and the new check. Do not add a counter, do not change
printed rows or their formatting, and do not edit the documentation page that is already correct. Run the
commands test module, `tools/check_docs_consistency.py`, and the validation gates.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114228
- **Related target files**: `scripts/agent/commands/command_defs_list.py`,
  `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/models.py`,
  `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, `tests/agent/commands/`
