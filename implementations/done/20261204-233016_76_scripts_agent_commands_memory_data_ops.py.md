## Goal

Carry out the frozen row 76 change on `scripts/agent/commands/memory_data_ops.py` (Delete): Remove the manual CRUD handlers.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 76): Delete. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-005 (the `/memory` command route). Acceptance criterion: AC-04, AC-05.

## Assumptions

- Verified at the current source: Step 2: a named command file; 43 legacy references.

## Design decisions

- `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer after the route is removed, so they are deleted with the route rather than re-pointed at another command taxonomy.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/commands/memory_data_ops.py`

### Procedure
- Remove the manual CRUD handlers.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: a named command file; 43 legacy references.
- Related Tests (frozen row 76): `tests/agent/commands/test_memory_data_ops.py`.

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

- `scripts/agent/commands/memory_data_ops.py` contains no reference to the retired names this row is responsible for, and AC-04, AC-05 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-163113 | 20261205-163113 |  whole-file Delete with git rm. At HEAD the only consumer was its companion test (row 83, own procedure doc, executed in that cycle, so the test file is left in place here); the module's MemoryOpResult and _emit_memory_audit imports came from cmd_memory.py, deleted at row 74 |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-163113 | 20261205-163113 |  no test change in this cycle - row 83's companion test remains red (collection error on the deleted module) until its own cycle |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-163113 | 20261205-163113 | tests/agent/commands 293 passed, 36 failed, 16 errors; the parametrize entry for the deleted module disappeared from tests/agent/commands/test_command_modules_import.py (file-system discovery). Gates clean except the recorded amem009 generate_reference_table --check drift; detect_stale_references reports source_missing for this row's deleted target (accepted for whole-file deletions) unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-163113 | 20261205-163113 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-005 (the `/memory` command route)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/commands/memory_data_ops.py`
