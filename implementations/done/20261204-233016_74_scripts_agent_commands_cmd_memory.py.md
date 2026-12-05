## Goal

Carry out the frozen row 74 change on `scripts/agent/commands/cmd_memory.py` (Delete): Remove the `/memory` handler and its help category contribution.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 74): Delete. Requirement: REQ-005 (the `/memory` command route). Acceptance criterion: AC-05.

## Assumptions

- Verified at the current source: Step 2: a named command file of the legacy route; 16 legacy references.
- Verified at HEAD: the whole-file Delete holds. The frozen claim's "help category contribution" is not a change in this file: help entries and completion are derived from the `/memory` `CommandDef` in `command_defs_list.py` (row 78) and the category name from `CommandKind.MEMORY` in `enums.py` (row 79), so this row deletes only the module.
- Verified at HEAD for consumers: `scripts/agent/commands/memory_data_ops.py:36` and `scripts/agent/commands/memory_rebuild_ops.py:30` import `MemoryOpResult` and `_emit_memory_audit` from this module; both files are deleted by rows 76 and 77, so no rewiring is required here and the import failure between the rows is red state inside the same release unit.
- Plan gap handled in this cycle per the standing caller decision: `tests/agent/commands/test_cmd_mcp.py::TestCmdMcpStatusToolDiagnostics::test_memory_is_none_when_not_enabled` has no plan row and asserted `AppServices.memory`, which row 58 removed; the case had no producer left, so it is removed here.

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
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-154735 | 20261205-154735 |  whole-file Delete with git rm. The frozen claim's 'help category contribution' is not a change in this file: help entries and completion come from the /memory CommandDef in command_defs_list.py (row 78) and the category name from CommandKind.MEMORY in enums.py (row 79). Consumers memory_data_ops.py:36 and memory_rebuild_ops.py:30 are deleted by rows 76 and 77, so no rewiring is needed here |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-154735 | 20261205-154735 |  row 80's companion test tests/agent/commands/test_cmd_memory.py deleted in this cycle. Unplanned consumer handled per the standing caller decision: tests/agent/commands/test_cmd_mcp.py::TestCmdMcpStatusToolDiagnostics::test_memory_is_none_when_not_enabled asserted AppServices.memory (removed by row 58) and had no producer left, so it is removed here and recorded as a plan gap |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-154735 | 20261205-154735 | tests/agent/commands 365 passed, 47 failed, 15 errors - every remaining red state is attributable to later rows (78 fail-fast handler validation, 81, 83, 84, 86, 87, 91, 92); test_cmd_mcp.py 47 passed after the case removal. Gates: the stale check_docstrings baseline entry for the deleted module was removed with --update-baseline, detect_stale_references reports file_not_found for the deleted target (accepted for whole-file deletions), and the recorded amem009 generate_reference_table --check drift still fails unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-154735 | 20261205-154735 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
