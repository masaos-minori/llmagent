## Goal
- Every usage string the command handlers print comes from the command definitions.

## Priority
Low

## Scope
- **In-Scope**: A lookup by command name, a `usage(subcommand)` method, replacement of every handler usage literal, raising instead of printing for invalid arguments, removal of the redundant `try` blocks and the separate session-id parser, and the affected tests and generated reference.
- **Out-of-Scope**: Adding or removing commands, the `help` texts in the definitions, the `dispatch()` boundary, and accepted arguments.
- **Dependencies**: Runs before the session jobs mixin split (cmdref004). The Ctrl-C job Plan (replref006) edits another method of the same file.

## Background
`command_defs_list` is declared the single source of truth for commands and subcommands, and `CommandDef.usages()` renders usage lines. No production code calls it.

## Problem
The `/session` fallback message omits `retention` and `--output`; `/session list [n]`, `/session rename <title>`, `/history [n]`, `/jobs <sub> <id>`, and `/session purge …` are repeated as literals; `_session_list()` and `_cmd_history()` catch `CommandValidationError` only to print what the boundary prints; `_parse_positive_session_id()` duplicates `parse_int_arg(minimum=1)`.

## Reason for Change
Every new subcommand must be added in several places, and one has already been missed.

## Implementation Intent
Add a lookup next to the definition list and `usage(subcommand)` next to `usages()`, use them for every literal, and let `CommandValidationError` or `UnknownSubcommandError` reach `dispatch()`.

## Requirements
- `REQ-001`: A function in the definition-list module returns the `CommandDef` of a command name, and `CommandDef.usage(subcommand)` returns that subcommand's usage line (the bare form for an empty name).
- `REQ-002`: No handler or handler helper holds a hand-written usage literal.
- `REQ-003`: An unknown `/session` subcommand raises `UnknownSubcommandError` with the names taken from the definition.
- `REQ-004`: Invalid arguments raise `CommandValidationError`; the redundant `try` blocks are removed; no job is registered and no approval asked for invalid purge arguments.
- `REQ-005`: Session ids are parsed with `parse_int_arg(minimum=1)`, keep the text `Invalid session ID: must be a positive integer`, and accept the same inputs as before.
- `REQ-006`: The generated subpackage reference and its manifest match the new public symbol.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs.py` | Add `CommandDef.usage(subcommand)` next to `usages()`, raising `KeyError` for an unknown name. | No per-subcommand rendering exists. | `REQ-001` / `AC-1` | `scripts/agent/commands/command_defs.py` `def usages(self) -> list[str]:` (checked in Step 2) | `tests/agent/commands/test_command_defs.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Add a public lookup function over `_COMMANDS` by name. | The list lives here; `command_defs` cannot import it without a cycle. | `REQ-001` / `AC-1` | `scripts/agent/commands/command_defs_list.py` `_COMMANDS: list[CommandDef] = [` (checked in Step 3) | `tests/agent/commands/test_command_defs.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify the handlers to take usage text from the definitions, raise for invalid input and unknown subcommands, and delete `_parse_positive_session_id` and both `try` blocks. | The literals have drifted. | `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005` / `AC-2`, `AC-3`, `AC-4` | `scripts/agent/commands/cmd_session.py` `def _parse_positive_session_id(`, `| /session stats|health|checkpoint|vacuum|purge|recover|rag-consistency`, `f"/jobs {sub} <id>"` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify `_cmd_history` to drop the `try` block and take the usage line from the definition. | It repeats the literal. | `REQ-002`, `REQ-004` / `AC-3` | `scripts/agent/commands/cmd_context.py` `usage="/history [n]"`, `self._out.write_validation_error("/history [n]")` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/commands/db_session_ops.py` | Modify `parse_purge_args` to take the purge usage line from the definition. | It passes the abbreviated literal. | `REQ-002` / `AC-2` | `scripts/agent/commands/db_session_ops.py` `usage="/session purge …"` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/commands/test_command_defs.py` | Add cases for the lookup and `usage()`. | New behavior. | `REQ-001` / `AC-1` | `tests/agent/commands/test_command_defs.py` `session.usages()` (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Change the direct-call cases to expect the exceptions and add the unknown-subcommand listing case. | They assert printed output of calls that now raise. | `REQ-003`, `REQ-004`, `REQ-005` / `AC-3`, `AC-4` | `tests/agent/commands/test_agent_cmd_session.py` `class TestCmdSessionUsage`, `assert "Invalid session ID" in out`, `assert "[usage]" in out` (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Change the `/history` invalid-argument cases to expect `CommandValidationError`. | Direct calls now raise. | `REQ-004` / `AC-3` | `tests/agent/commands/test_agent_cmd_context.py` `def test_history_invalid_n_shows_usage`, `def test_history_rejects_out_of_range` (checked in Step 2) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | A public function is added. | `REQ-006` / `AC-5` | `registry/manifests/agent_api.yaml` is the manifest named by `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (checked in Step 3) | `N/A: generated` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify the generated block by regenerating it. | A public function is added. | `REQ-006` / `AC-5` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` `AUTO-GENERATED: generate_reference_table.py agent-subpackages-class-function-reference` (checked in Step 3) | `N/A: generated` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/utils.py` | `parse_int_arg` raises `CommandValidationError` with the usage text passed in. | `REQ-004`, `REQ-005` |
| `scripts/agent/commands/registry.py` | `_emit_command_error` prints `str(exc)` for both exception types. | `REQ-003`, `REQ-004` |
| `tests/agent/commands/test_command_arg_parsing.py` | Its usage strings are inputs to `parse_int_arg`, not handler output. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The lookup returns the definition and `usage()` returns the same line `usages()` lists for each subcommand.
- `AC-2` (`REQ-002`): `rg` over the three handler modules finds no literal that starts with `/session `, `/history [`, or `/jobs {` in a usage position.
- `AC-3` (`REQ-003`, `REQ-004`): Through `dispatch()`, an unknown `/session` subcommand prints every defined name, invalid arguments print `[usage]`, and no job is registered for invalid purge arguments.
- `AC-4` (`REQ-005`): `/session load abc`, `0`, and `-1` print the same invalid-id text and valid ids still load.
- `AC-5` (`REQ-006`): `generate_reference_table.py --type agent_subpackages --check` reports no drift and `check_docs_consistency.py --domain agent` reports no issue.

## Tests
- `REQ-001`: Definition cases.
- `REQ-002`: Search.
- `REQ-003`, `REQ-004`, `REQ-005`: Updated session and history cases.
- `REQ-006`: Generator check and documentation gates.

## Documentation Impact
Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `registry/manifests/agent_api.yaml` (`REQ-006`); no prose document changes. The Issue asks to run `tools/check_docs_consistency.py` (GV-023).

## Assumptions
- The purge line may gain its option names (the Issue's Constraints allow this difference).
- The `{sub} <id>` form and `/session rename <title>` render the same text as the literals they replace.
- Overlap judgment: compatible. The maintenance-job interrupt Plan (replref006) edits another method and adds other cases in the same two files; the manifest shared with the dead-config-symbols and subprocess-predicate Plans is regenerated, not hand-edited, so order does not matter.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs.py` | Modify | Low | 0 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low | 9 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | 15 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Low | 11 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/db_session_ops.py` | Modify | Low | 5 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_defs.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 40 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: more than three files and a new public function.
- Lookup: `command_def(name) -> CommandDef` in `command_defs_list`, raising `KeyError`; the Issue lists `command_defs.py`, but the list is in the other module and an import back would be a cycle.
- Narrowing: `parse_int_arg` with no `default` is typed `int | None`; narrow the result without a suppression comment.
- The purge `try` block is removed too: the raise still happens before `_run_maintenance_job`, so no job is registered.
- A failed `set_title` (no active session) keeps printing the rename usage, as an exception.
- Consumer scan (`rg`): `_parse_positive_session_id` has no caller outside the module; direct callers of the changed handlers are the two test modules above (`test_command_def_sync.py` calls `_cmd_jobs` with an unknown subcommand, unchanged).
- Predictable fallout check: all modules stay under 32768 B; the generated reference needs regeneration.

## Implementation steps
1. **Phase 1: Definitions**
   - [ ] Add `usage(subcommand)` (`REQ-001`; `scripts/agent/commands/command_defs.py`).
   - [ ] Add the lookup function (`REQ-001`; `scripts/agent/commands/command_defs_list.py`).
2. **Phase 2: Handlers**
   - [ ] Replace the literals, raise, and delete the parser (`REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`; `scripts/agent/commands/cmd_session.py`).
   - [ ] Update `_cmd_history` (`REQ-002`, `REQ-004`; `scripts/agent/commands/cmd_context.py`).
   - [ ] Update the purge usage (`REQ-002`; `scripts/agent/commands/db_session_ops.py`).
3. **Phase 3: Tests**
   - [ ] Add and change the cases (`REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`; `tests/agent/commands/test_command_defs.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_agent_cmd_context.py`).
4. **Phase 4: Generated reference**
   - [ ] Run `uv run python tools/generate_reference_table.py --type agent_subpackages --manifests` (`REQ-006`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-006`; `scripts/agent/commands/cmd_session.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/commands/cmd_session.py`).

### Release units
**Unit**: usage generation | **Phases**: 2, 3 | **Reason**: direct-call tests expect printed output until both change

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Command tests | Unit | `uv run pytest tests/agent/commands` | All pass | Pass (included in a 1735-case batch run) |
| Generated reference and docs | Checkers | `uv run python tools/generate_reference_table.py --type agent_subpackages --check`; `uv run python tools/check_docs_consistency.py --domain agent` | No drift, no issues | No drift; no issues |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A caller invokes a handler directly and now receives an exception. → **Mitigation**: Re-run the `rg` search for the handler names before editing; only tests call them today.
- **Risk**: Arguments accepted before are rejected. → **Mitigation**: `parse_int_arg` applies the same `int()` conversion and the same minimum; keep the invalid-id cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add lookup and usage | Completed | — | 20261223-152406 |  |
| 2 | Use the definitions and raise | Completed | — | 20261223-152406 |  |
| 3 | Update cases | Completed | — | 20261223-152406 |  |
| 4 | Regenerate | Completed | — | 20261223-152406 |  |
| 5 | Validate and hand off | Completed | — | 20261223-152406 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-150620_01_scripts_agent_commands_command_defs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-150620_02_scripts_agent_commands_command_defs_list.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-150620_03_scripts_agent_commands_cmd_session.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261223-150620_04_scripts_agent_commands_cmd_context.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-150620_05_scripts_agent_commands_db_session_ops.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-150620_06_tests_agent_commands_test_command_defs.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-150620_09_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-150620_10_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003823_cmdref003_usage-from-command-defs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014423
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/commands/command_defs.py`, `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/db_session_ops.py`, `tests/agent/commands/test_command_defs.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_agent_cmd_context.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/agent/commands/command_defs.py` | 1 | AC-1 | `tests/agent/commands/test_command_defs.py` | Explicit in issue |
| REQ-001 | Implementation Intent | `scripts/agent/commands/command_defs_list.py` | 1 | AC-1 | `tests/agent/commands/test_command_defs.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/agent/commands/cmd_session.py` | 2, 5 | AC-2, AC-3, AC-4 | Search | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/commands/cmd_session.py` | 2, 5 | AC-2, AC-3, AC-4 | Unknown-subcommand case | Explicit in issue |
| REQ-004 | Required Changes; Constraints | `scripts/agent/commands/cmd_session.py` | 2, 5 | AC-2, AC-3, AC-4 | Invalid-argument cases | Confirmed by repository evidence |
| REQ-005 | Required Changes; Constraints | `scripts/agent/commands/cmd_session.py` | 2, 5 | AC-2, AC-3, AC-4 | Invalid-id cases | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria | `scripts/agent/commands/cmd_context.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; Constraints | `scripts/agent/commands/cmd_context.py` | 2 | AC-3 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria | `scripts/agent/commands/db_session_ops.py` | 2 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent | `tests/agent/commands/test_command_defs.py` | 3 | AC-1 | `tests/agent/commands/test_command_defs.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Required Changes; Constraints | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; Constraints | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; Constraints | `tests/agent/commands/test_agent_cmd_context.py` | 3 | AC-3 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `registry/manifests/agent_api.yaml` | 4 | AC-5 | Generator check | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-5 | Generator check | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-150620 -->
