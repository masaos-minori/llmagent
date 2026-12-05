## Goal

Carry out the frozen row 78 change on `scripts/agent/commands/command_defs_list.py` (Modify): Remove the `/memory` `CommandDef` block, which also removes its completion entry.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 78): Modify. Requirement: REQ-005 (the `/memory` command route). Acceptance criterion: AC-05.

## Assumptions

- Verified at the current source: Step 2: `:165` registers `name="/memory"`; completion is derived from this file per amem001.
- Verified at HEAD: `:165` reproduces. The `CommandDef` block is `:164-208`, including the `handler="_cmd_memory"` string at `:168`, so the change is the whole block rather than the single line.
- Companion test (frozen row 88, no procedure doc, executed in this cycle): `test_get_handler_prefix_command` used `/memory` as its example and is re-pointed at the retained prefix command `/mcp`; `test_memory_registered_subcommands_equal_the_handler_valid_set` asserted the retired handler's subcommand table and has no producer, so it is removed. `test_documented_command_set_equals_the_registry` reads the Built-in Command Index table in `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, which still lists `/memory`; the documentation block is amem009's scope, so that case stays red and is recorded here.
- With this row the row 73 pair resolves: `CommandRegistry.__init__` no longer sees a `CommandDef` whose handler is gone, so the fail-fast errors recorded at row 73 are cleared.

## Design decisions

- `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer after the route is removed, so they are deleted with the route rather than re-pointed at another command taxonomy.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/commands/command_defs_list.py`

### Procedure
- Remove the `/memory` `CommandDef` block, which also removes its completion entry.
- Apply the change at `scripts/agent/commands/command_defs_list.py:165`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: `:165` registers `name="/memory"`; completion is derived from this file per amem001.
- Companion test coverage: `tests/agent/commands/test_command_def_sync.py`.

### Companion test files
- `tests/agent/commands/test_command_def_sync.py`
  - Procedure: Remove the `/memory` command-def sync assertion (frozen row 88, Modify).
  - Validation: `uv run pytest tests/agent/commands`, plus `uv run pytest tests/agent/commands/test_command_def_sync.py -q`

## Compatibility considerations

`/memory` must dispatch as an unknown command, which is the behavior the removed-name tests already assert for the other retired names.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/commands`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/commands/command_defs_list.py` contains no reference to the retired names this row is responsible for, and AC-05 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-163348 | 20261205-163348 |  the /memory CommandDef block (:164-208 at HEAD) removed, including the handler="_cmd_memory" string; completion is derived from this file so its entry disappears with the block |
| 2 | Add or update tests per Validation plan | Completed | 20261205-163348 | 20261205-163348 |  row 88 executed in this cycle (row 88 has no procedure doc): test_get_handler_prefix_command re-pointed from /memory to the retained prefix command /mcp, test_memory_registered_subcommands_equal_the_handler_valid_set removed with no producer. test_documented_command_set_equals_the_registry stays red because it reads the Built-in Command Index table in docs/23_agent/agent_07_03_cli-and-commands-command-registry.md, which still lists /memory (documentation is amem009's scope) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-163348 | 20261205-163348 | tests/agent/commands 334 passed, 4 failed, 5 errors; test_command_def_sync.py 21 passed, 1 failed. The row 73 fail-fast pair is cleared - CommandRegistry constructs again. Remaining red state belongs to rows 81, 83, 84, 87, 89, 91, 92 and the amem009 documentation block. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-163348 | 20261205-163348 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-005 (the `/memory` command route)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/commands/command_defs_list.py`, `tests/agent/commands/test_command_def_sync.py`
