## Goal

Add the `/session retention` subcommand spec and the matching help string entry, so the command registry exposes the run as a usage entry rather than an unknown subcommand (REQ-012; AC-07).

## Scope
**Release unit**: run path

## Assumptions

- The spec takes no arguments: the retention policy comes from configuration, so the command cannot override the period, batch size, or threshold. Non-blocking `Needs confirmation` if the owner wants an explicit `--dry-run` or period argument; the Plan does not define one.
- The help string stays the single continuation line at `scripts/agent/commands/command_defs_list.py:107`, extended with `|retention` at the end of the DB action list.

## Design decisions

- `SubcommandSpec("retention", "Run Episodic retention", ())` with no `ArgSpec`, matching the zero-argument specs for `stats` and `health` (`scripts/agent/commands/command_defs_list.py:126-127`), because an argument would create a second source for the policy values that the config contract owns.
- The spec is appended after `recover` (`scripts/agent/commands/command_defs_list.py:134-140`), in the destructive-action group with `purge`.

## Alternatives considered

- Adding `ArgSpec("--max-rows <n>")`: rejected, the per-cycle bound is a validated configuration field (Plan rows 2, 4, 5), and a command-line override would bypass the cross-field bound.

## Implementation
### Target file
`scripts/agent/commands/command_defs_list.py`

### Procedure
- Add one `SubcommandSpec("retention", "Run Episodic retention", ())` after the `recover` spec in the session command group (`scripts/agent/commands/command_defs_list.py:139-141`; `:135` is the `purge` spec's name line).
- Extend the help string continuation at `scripts/agent/commands/command_defs_list.py:107` with `|retention`.

### Method

- One spec and one help-token addition; no change to any other command definition.

### Details

- The help string and the spec list are the two places usage is rendered; `tests/agent/commands/test_command_registry_consistency.py` validates handler and spec consistency, and its `test_unknown_subcommand_renders_as_usage_error` case stays passing only if the new name is present in the spec list.
- The docs row for this command is `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` (Plan row 31), which lists the subcommand rows and the off-loop subcommand list; it must be updated in the same change set.

## Compatibility considerations

- Existing subcommand names and their specs are unchanged, so current usage output only gains one token.

## Security considerations

- The spec declares the entry; it does not grant approval. The run still requires the confirm-level grant through the operation profile (Plan row 11).

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Registry and handler consistency | `uv run pytest tests/agent/commands/test_command_registry_consistency.py` | Pass with the new spec |
| Command dispatch | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass after Plan row 23 adds the case |
| Docs consistency for the command row | `uv run python tools/check_docs_consistency.py --domain agent` | Pass after Plan rows 31 and 32 are updated |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

`/session retention` is a registered subcommand with a help entry, the usage text lists it, and the docs command row and off-loop list match the registry.

## Out of Scope

- The dispatch and job registration (Plan rows 14, 15) and the docs command table (Plan rows 31, 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `retention` subcommand spec and the help token | Completed | — | 20261203-130937 | Plan Phase 3 Step 1 executed. Changed file: scripts/agent/commands/command_defs_list.py — SubcommandSpec("retention", "Run Episodic retention", ()) appended after the recover spec in the session command group, and the help continuation line gained the retention token after recover, which is the end of the DB action list before the rag entries. No ArgSpec, so the policy values stay owned by the config contract. |
| 2 | Run the registry consistency and command tests | Completed | — | 20261203-130937 | Depends on Plan rows 14, 15, 23 Step 2 executed: ruff format and check pass; mypy primary scope Success (682 files); lint-imports 9 kept 0 broken; pytest tests/agent/commands/test_command_registry_consistency.py = 13 passed including test_unknown_subcommand_renders_as_usage_error. The dispatch case is Plan row 23 own target file and is added in that cycle. |
| 3 | Confirm the docs command rows match the registry | Completed | 20261203-144755 | 20261203-144755 | Re-run 2026-12-03 after procedures 31 and 32 landed. check_docs_consistency.py --domain agent reports no finding, so the registered usage /session retention is now documented in the session chapter and the mapping line. The pre-existing warning at agent_14_reference-api-subpackages-generated.md:49 is unchanged and unrelated to this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-012` (the `/session retention` command surface)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/commands/command_defs_list.py`
