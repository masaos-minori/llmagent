## Goal

Carry out the frozen row 74 change on `scripts/agent/commands/cmd_memory.py` (Delete): Remove the `/memory` handler and its help category contribution.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 74): Delete. Requirement: REQ-005 (the `/memory` command route). Acceptance criterion: AC-05.

## Assumptions

- Verified at the current source: Step 2: a named command file of the legacy route; 16 legacy references.

## Design decisions

- `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer after the route is removed, so they are deleted with the route rather than re-pointed at another command taxonomy.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/commands/cmd_memory.py`

### Procedure
- Remove the `/memory` handler and its help category contribution.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: a named command file of the legacy route; 16 legacy references.
- Companion test coverage: `tests/agent/commands/test_cmd_memory.py`.

### Companion test files
- `tests/agent/commands/test_cmd_memory.py`
  - Procedure: The test targets the deleted route and handlers (frozen row 80, Delete).
  - Validation: `uv run pytest tests/agent/commands` (the companion is deleted, so the run confirms the retained tests only)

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

- `scripts/agent/commands/cmd_memory.py` contains no reference to the retired names this row is responsible for, and AC-05 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Pending | — | — |  |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/commands/cmd_memory.py`, `tests/agent/commands/test_cmd_memory.py`
