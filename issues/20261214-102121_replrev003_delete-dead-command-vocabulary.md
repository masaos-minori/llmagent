# Delete the dead command vocabulary: `commands/enums.py` and `MaskedArgs`

## Priority
Low

## Summary
`scripts/agent/commands/enums.py` (998 B) defines four `StrEnum` classes used by no production code, and `scripts/agent/commands/models.py` defines one DTO (`MaskedArgs`) used by no code at all. Delete both, repoint the single test that touches them, and record the outcome of the mandated sub-2KB consolidation review for the `commands/` package.

## Background
`scripts/agent/commands/enums.py` (Explicit in code, Confidence: High):
- `CommandKind` (line 11), `DbAction` (line 23), `McpAction` (line 36), `SessionAction` (line 43).
- `DbAction`'s own docstring says it documents "the legacy /db command group, absent from _COMMANDS" — a record of removed commands, not a live set.
- Repo-wide, exactly one file imports the module: `tests/agent/commands/test_cmd_mcp.py:1317-1319`, whose `test_mcp_action_no_install` asserts `not hasattr(McpAction, "INSTALL")`.
- The behavior that test is guarding is already asserted with live code in the same file: `test_cmd_mcp.py:637` asserts `pytest.raises(UnknownSubcommandError, match="Unknown subcommand 'install'")`, raised by `_McpMixin._cmd_mcp` (`cmd_mcp.py:432` raises `UnknownSubcommandError(sub, ("status", "tools"))`). Removed-command coverage also exists in `tests/agent/commands/test_removed_commands.py` and `tests/agent/commands/test_command_def_sync.py`.
- The live subcommand sets are literal tuples at the raise sites (`cmd_mcp.py:432`, `cmd_session.py:508`, `cmd_debug.py:84`), and the live command set is `_COMMANDS` in `command_defs_list.py` (single source of truth, `registry.py:19-22`).

`scripts/agent/commands/models.py` (1188 B):
- `LatencySnapshot` and `StatsViewModel` are live (imported and used by `cmd_config_stats.py:18,48,52,79`).
- `MaskedArgs` (line 21) has no reference anywhere in `scripts/`, `tests/`, or `tools/` outside its own definition.

## Problem
- Two parallel, unsynchronized descriptions of the command set exist: `_COMMANDS` (enforced by `registry.py` and `tests/agent/commands/test_command_def_sync.py` / `test_command_registry_consistency.py`) and the enum sets in `enums.py` (referenced by nothing) (Explicit in code, Confidence: High). The enums have already drifted: `DbAction` names a command group that no longer exists, and `McpAction` lists `PROBE`, which is not an accepted `/mcp` subcommand at `cmd_mcp.py:432`.
- `test_mcp_action_no_install` asserts against a data structure that production does not consult, so it can pass even if the `/mcp` handler accepted an `install` subcommand — coverage it appears to provide is not real; the real guard at line 637 is what actually protects the behavior.
- `MaskedArgs` presents a public-looking DTO for argument masking that no code produces or consumes.

## Reason for Change
The review brief for this task explicitly requires a consolidation pass over files of 2KB or smaller. `enums.py` is the only such file in `scripts/agent/commands/` whose content is dead, so deleting it is both the dead-code fix and the consolidation outcome.

## Implementation Intent
- Delete `scripts/agent/commands/enums.py`.
- Delete `test_mcp_action_no_install` from `tests/agent/commands/test_cmd_mcp.py` (its behavior is already covered at `test_cmd_mcp.py:637`), or repoint it to `_McpMixin._cmd_mcp("install")` if the maintainer wants an explicit named test for the removed subcommand.
- Delete `MaskedArgs` from `models.py`; keep `LatencySnapshot` and `StatsViewModel` unchanged.
- Record the consolidation review for the remaining sub-2KB files in `scripts/agent/commands/` (sizes at HEAD, count of files importing each):
  - `__init__.py` (41 B, 0 importers): package marker, not mergeable.
  - `enums.py` (998 B, 1 importing file, test-only): deleted by this issue.
  - `models.py` (1188 B, 1 importing file): live DTOs used by `/stats`; merging into `cmd_config_stats.py` is acceptable only if no other module later needs the view models, so it stays (default).
  - `cmd_tooling.py` (1544 B, 2 importing files): a mixin in the `CommandRegistry` MRO, must stay its own module to match the other command mixins.
  - `token_display.py` (1694 B, 3 importing files): shared collaborator of `_ContextMixin`; merging it into `cmd_context.py` would remove a shared seam for no gain.
  - `mixin_base.py` (1882 B, 10 importing files) and `exceptions.py` (1960 B, 15 importing files): small but the most imported modules in the package; merging them would concentrate a fan-in point into one file.

## Target Files or Areas
- `scripts/agent/commands/enums.py` (deleted)
- `scripts/agent/commands/models.py` (`MaskedArgs` removed)
- `tests/agent/commands/test_cmd_mcp.py` (`test_mcp_action_no_install` removed or repointed)

## Required Changes
- Remove the file and its two `from agent.commands.enums import` uses.
- Remove `class MaskedArgs` from `models.py`.
- Keep the `models.py` docstring accurate after the DTO removal.

## Constraints
- Do not replace the enums with a new registry-derived constant; `_COMMANDS` plus `reserved_repl_command_names()` (see `issues/20261214-102123_replrev005_single-source-reserved-commands.md`) is already the single source, and `tests/agent/commands/test_command_def_sync.py` enforces it.
- Removing `test_mcp_action_no_install` must not reduce real coverage: the `/mcp install` rejection assertion (`test_cmd_mcp.py:637`) must remain.
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md` currently lists the enums; the generated file must be regenerated, not hand-edited.

## Acceptance Criteria
- `rg "commands\.enums|commands/enums" scripts tests docs` matches nothing outside historical `issues/done/` and `plans/` documents.
- `rg "MaskedArgs" scripts tests` matches nothing.
- `tests/agent/commands/test_cmd_mcp.py` passes with the `/mcp install` rejection assertion intact.

## Testing Expectations
- Test-deletion/repoint change only; run `uv run pytest tests/agent/commands -q` before and after and confirm the only removed node is `test_mcp_action_no_install` (or that its repointed form passes).
- Full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages`.

## Documentation Impact
Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `docs/23_agent/agent_13_reference-api-generated.md` (the stale-claim gate must show no surviving entry for `McpAction`, `DbAction`, `CommandKind`, `SessionAction`, or `MaskedArgs`). Verify no hand-written doc describes the `/db` enum group as live.

## Out of Scope
- The `/mcp` handler's subcommand validation logic itself.
- The pass-through mixin constructors and unused exceptions (separate issues).
- Test-file docstring paths that name pre-move locations (repo-wide pattern across 500+ test files; not a REPL-runtime finding).

## Dependencies
- Independent. The reserved-command single-sourcing issue (`issues/20261214-102123_replrev005_single-source-reserved-commands.md`) is the companion that keeps the live command set in one owner; land in either order.

## Unresolved Questions
- Whether `models.py` should be merged into `cmd_config_stats.py` once `MaskedArgs` is gone (`Needs confirmation`; the default here is to keep the module because the view models are a public display contract).

## AI Implementation Instruction
Deletion-only change plus one test decision. Do not re-create the enum values as string constants elsewhere, and do not hand-edit generated reference API files.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102121
- **Related target files**: `scripts/agent/commands/enums.py`, `scripts/agent/commands/models.py`, `tests/agent/commands/test_cmd_mcp.py`
