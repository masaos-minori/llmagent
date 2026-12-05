## Goal

Carry out the frozen row 79 change on `scripts/agent/commands/enums.py` (Modify): Remove `CommandKind.MEMORY` and `MemoryAction`.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 79): Modify. Requirement: REQ-005 (the `/memory` command route). Acceptance criterion: AC-05.

## Assumptions

- Verified at the current source: Step 2: `:14` declares `MEMORY = "memory"`, `:24` declares `MemoryAction`.
- Corrected this cycle: `:13` does not reproduce; `MEMORY = "memory"` is at `:14`.

## Design decisions

- `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer after the route is removed, so they are deleted with the route rather than re-pointed at another command taxonomy.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/commands/enums.py`

### Procedure
- Remove `CommandKind.MEMORY` and `MemoryAction`.
- Apply the change at `scripts/agent/commands/enums.py:14`, `scripts/agent/commands/enums.py:24`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: `:14` declares `MEMORY = "memory"`, `:24` declares `MemoryAction`.
- Companion test coverage: `tests/agent/commands/test_command_defs.py`.

### Companion test files
- `tests/agent/commands/test_command_defs.py`
  - Procedure: Remove the command-kind assertion for the retired category (frozen row 89, Modify).
  - Validation: `uv run pytest tests/agent/commands`, plus `uv run pytest tests/agent/commands/test_command_defs.py -q`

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

- `scripts/agent/commands/enums.py` contains no reference to the retired names this row is responsible for, and AC-05 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-163555 | 20261205-163555 |  CommandKind.MEMORY (:14) and the MemoryAction class (:24-32) removed. Verified at HEAD: neither name has any consumer in scripts/ or tests/ once the route is removed, so the deletion needs no rewiring; the frozen line references reproduce |
| 2 | Add or update tests per Validation plan | Completed | 20261205-163555 | 20261205-163555 |  row 89 executed in this cycle (row 89 has no procedure doc). tests/agent/commands/test_command_defs.py::test_known_commands_present listed /memory in the registered set; the retired name is removed from the expected tuple (15 passed). This file's only memory reference is that line - there is no separate CommandKind assertion at HEAD |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-163555 | 20261205-163555 | tests/agent/commands 335 passed, 3 failed, 5 errors; the remaining red state belongs to rows 81, 83, 84, 86, 87, 90, 91, 92 and the amem009 documentation table. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-163555 | 20261205-163555 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/commands/enums.py`, `tests/agent/commands/test_command_defs.py`
