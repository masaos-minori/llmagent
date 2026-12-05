## Goal

Carry out the frozen row 73 change on `scripts/agent/commands/registry.py` (Modify): Remove the `/memory` dispatch so the name dispatches as an unknown command.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 73): Modify. Requirement: REQ-005 (the `/memory` command route). Acceptance criterion: AC-05.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:17`, `:36`, `:61` route `/memory` to `cmd_memory.py`.
- Verified at HEAD: the three claims reproduce (`:17` the mixin docstring line, `:36` the import, `:61` the base-class entry); nothing else in this file names the retired symbol, so the change is the three-line deletion.
- Ordering constraint recorded per the caller decision: this row alone leaves `CommandRegistry.__init__`'s fail-fast handler validation raising `AttributeError: CommandDef references unknown handler: '_cmd_memory'`, because `command_defs_list.py` still registers `/memory` (row 78's scope). The companion test's 5 cases and the 7 registry-construction cases in `tests/agent/commands/test_command_registry_consistency.py` cannot pass in isolation, so the pair's evidence is the `tests/agent/commands` run at row 78's cycle; this row's evidence is the pin update below.
- Plan gap handled in this cycle per the standing caller decision: `tests/agent/commands/test_command_registry_consistency.py` has no plan row, and its mixin-count pins (7 direct, 9 total) are unplanned consumers of the removed mixin; they are updated to 6 and 8 with the class docstring, and the pin is renamed `test_direct_base_mixin_count_is_6` following the rename precedent in `implementations/done/20261126-230743_05_scripts_agent_commands_registry.py.md`.

## Design decisions

- `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer after the route is removed, so they are deleted with the route rather than re-pointed at another command taxonomy. The deletion itself is applied at row 79 (`scripts/agent/commands/enums.py`), which owns that file; this row does not touch it.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/commands/registry.py`

### Procedure
- Remove the `/memory` dispatch so the name dispatches as an unknown command.
- Apply the change at `scripts/agent/commands/registry.py:17`, `scripts/agent/commands/registry.py:36`, `scripts/agent/commands/registry.py:61`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:17`, `:36`, `:61` route `/memory` to `cmd_memory.py`.
- Related Tests (frozen row 73): `tests/agent/commands/test_command_registry_dispatch.py`.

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

- `scripts/agent/commands/registry.py` contains no reference to the retired names this row is responsible for, and AC-05 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-154317 | 20261205-154317 |  three-line deletion at :17 (mixin docstring line), :36 (import), :61 (base-class entry); nothing else in this file names the retired symbol. CommandKind.MEMORY and MemoryAction are applied at row 79, which owns enums.py |
| 2 | Add or update tests per Validation plan | Completed | 20261205-154317 | 20261205-154317 |  unplanned consumer handled in this cycle per the standing caller decision - tests/agent/commands/test_command_registry_consistency.py has no plan row and its mixin-count pins (7 direct, 9 total) are unplanned consumers of the removed mixin; updated to 6 and 8, the class docstring corrected and the pin renamed test_direct_base_mixin_count_is_6 (rename precedent implementations/done/20261126-230743_05_scripts_agent_commands_registry.py.md) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-154317 | 20261205-154317 | tests/agent/commands/test_command_registry_consistency.py 6 passed, 1 failed, 6 errors - the 7 registry-construction cases raise AttributeError 'CommandDef references unknown handler: _cmd_memory' from the fail-fast handler validation because command_defs_list.py still registers /memory (row 78), so the pair's evidence is the tests/agent/commands run at row 78's cycle per the caller decision. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-154317 | 20261205-154317 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/commands/registry.py`
