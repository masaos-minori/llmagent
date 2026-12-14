# Single-source the REPL reserved-command set

## Priority
Low

## Summary
The REPL-reserved command set (`/exit`) has three independent owners: the live constant in `scripts/agent/repl.py:44`, a copy in `tools/check_docs_consistency.py:224`, and a hardcoded help line in `scripts/agent/commands/registry.py:123`. Move the value to the lightweight command-definition module that already owns the command list, and have the other two consume it.

## Background
- `scripts/agent/repl.py:44` defines `_REPL_RESERVED_COMMANDS = frozenset(["/exit"])`, exposed through `reserved_repl_command_names()` (lines 54-56) and merged into `completion_command_names()` (lines 59-61). Consumers are tab completion (`SLASH_COMMANDS`, `repl.py:73-76`) and the test contracts `tests/agent/commands/test_command_def_sync.py:296-297` and `tests/agent/commands/test_command_registry_consistency.py:156-161`.
- `tools/check_docs_consistency.py:224` defines its own `_REPL_RESERVED_COMMANDS = frozenset({"/exit"})`, with the comment "handled by the REPL itself, so absent from _COMMANDS by design", and uses it at line 256 to exempt reserved commands from the docs-index coverage check.
- The same checker already imports the live command list lazily: `from agent.commands.command_defs_list import _COMMANDS  # noqa: PLC0415` at line 319 (and `agent.commands.command_defs.format_usage` at line 438). `tools/generate_mcp_inventory.py:8` imports `agent.config_builders` at module level, so importing agent code from `tools/` is an established pattern in this repository (Explicit in code, Confidence: High).
- `scripts/agent/commands/command_defs_list.py` is the declared single source of truth for `_COMMANDS` (`registry.py:19-22`) and imports only `agent.commands.command_defs` (line 26), i.e. it is a lightweight module with no REPL runtime dependencies (Explicit in code).
- `CommandRegistry._cmd_help` prints the reserved command as a literal: `self._out.write("  /exit                       Exit the REPL")` (`registry.py:122-123`), separate from the `_COMMANDS`-driven loop at lines 119-120.
- A third copy in `scripts/agent/repl_input_loop.py:35` is unreferenced and is removed by `issues/20261214-102122_replrev004_remove-input-loop-residue.md`.

## Problem
Adding a second REPL-reserved command (the natural next step after `/exit`) requires four coordinated edits — `repl.py`, the docs checker constant, the `_cmd_help` literal, and the docs index chapters `agent_07_07_`..`agent_07_10_` — with nothing linking them. The docs gate would keep passing if the checker constant were not updated, because the exempted name would simply be treated as reserved (Explicit in code, Confidence: High). Two constants that must agree, with no test comparing them, is a drift pattern the repository already treats as a defect elsewhere (`tests/agent/commands/test_command_def_sync.py` exists precisely to keep command sets in sync).

## Reason for Change
The command-definition module already has the "single source of truth" role for registered commands; extending it to reserved commands removes the only remaining place where the REPL's command surface is duplicated.

## Implementation Intent
- Add `REPL_RESERVED_COMMANDS: frozenset[str] = frozenset({"/exit"})` to `scripts/agent/commands/command_defs_list.py` (with a comment that reserved commands are handled by the REPL and are deliberately absent from `_COMMANDS`).
- `scripts/agent/repl.py` imports it and `reserved_repl_command_names()` returns it; delete the local constant at line 44.
- `tools/check_docs_consistency.py` imports it lazily next to the existing `_COMMANDS` import (line 319 style, `# noqa: PLC0415`) and deletes its own constant at line 224.
- `CommandRegistry._cmd_help` renders reserved commands from the shared constant instead of the hardcoded `/exit` line, keeping the current visual output for `/exit` byte-identical (name column width 22, help text "Exit the REPL").

## Target Files or Areas
- `scripts/agent/commands/command_defs_list.py` (new constant)
- `scripts/agent/repl.py` (lines 44, 54-56)
- `tools/check_docs_consistency.py` (lines 224, 256, and the import region near line 319)
- `scripts/agent/commands/registry.py` (`_cmd_help`, lines 119-125)
- `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_command_registry_consistency.py` (confirm the existing contract still reads the same value)

## Required Changes
- One owner for the reserved set in `command_defs_list.py`.
- Import-based consumers in `repl.py`, `check_docs_consistency.py`, and the `/help` rendering path.
- `check_docs_consistency.py` must keep working standalone (the import stays lazy and inside the function that already imports `_COMMANDS`).

## Constraints
- Import direction: `command_defs_list.py` must not import anything from the REPL runtime (`agent.repl`, `agent.cli_view`) — it stays a leaf definition module so the docs checker and `registry.py` can both import it cheaply.
- `/help` output for the current command set must stay identical, including the "REPL control commands:" heading and the column alignment that `tests/agent/commands/` `/help` assertions rely on; verify the assertions before changing the rendering.
- The docs gate behavior must not change for the existing docs set: with only `/exit` reserved, `check_command_coverage` must produce the same findings it produces today (`--domain agent` run before and after).
- `completion_command_names()` semantics stay: registered names plus reserved names.

## Acceptance Criteria
- `rg "frozenset\(\[?\"?/?exit" scripts tools` matches exactly one definition (in `command_defs_list.py`).
- `rg -n "reserved" scripts/agent/repl.py tools/check_docs_consistency.py` shows imports, not local definitions.
- `uv run python tools/check_docs_consistency.py --domain agent` reports the same result as before the change.
- `/help` output is unchanged for the current command set.

## Testing Expectations
- Existing `tests/agent/commands/test_command_def_sync.py` and `test_command_registry_consistency.py` keep passing; add one small assertion in `test_command_def_sync.py` that `tools/check_docs_consistency.py`'s exemption path sees the shared constant (import the constant and the checker function, or assert the checker source no longer defines a literal), so the parity is now test-enforced.
- Full suite plus `uv run ruff check` and `uv run mypy --no-namespace-packages` on the edited scripts.

## Documentation Impact
`docs/23_agent/agent_07_01_cli-and-commands.md` (and the `agent_07_07_`..`agent_07_10_` command chapters) describe `/exit` as REPL-handled; confirm the wording still matches the single-owner design. `docs/TOOL_DESCRIPTIONS.md` and `tools/TOOL_DESCRIPTIONS.md` drift check: `check_docs_consistency.py`'s row must stay accurate (its behavior is unchanged, only its constant's owner).

## Out of Scope
- Adding new reserved commands.
- The docs gate's other checks (broken links, removed-file references, path and function-name refs).
- The unreferenced copy in `repl_input_loop.py` (handled by the companion issue).

## Dependencies
- Pairs with `issues/20261214-102122_replrev004_remove-input-loop-residue.md`; land either first, the second rebases (both concern the reserved set).

## Unresolved Questions
- Whether `/help` should list reserved commands from a name-to-help mapping (needed once a second reserved command exists) or keep a literal help string per name (`不明`; the acceptance criteria require today's output, so the mapping choice can be deferred to the implementation with a recorded decision).

## AI Implementation Instruction
Constant-extraction change only. Do not move `_COMMANDS` itself, and do not let `command_defs_list.py` gain any runtime import.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102123
- **Related target files**: `scripts/agent/commands/command_defs_list.py`, `scripts/agent/repl.py`, `tools/check_docs_consistency.py`, `scripts/agent/commands/registry.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_command_registry_consistency.py`
