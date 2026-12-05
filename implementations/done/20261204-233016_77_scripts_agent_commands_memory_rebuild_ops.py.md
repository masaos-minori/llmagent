## Goal

Carry out the frozen row 77 change on `scripts/agent/commands/memory_rebuild_ops.py` (Delete): Remove the legacy rebuild handlers.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 77): Delete. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-005 (the `/memory` command route). Acceptance criterion: AC-02, AC-05.

## Assumptions

- Verified at the current source: Step 2: a named command file; consumer of `rebuild_ops`.

## Design decisions

- `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer after the route is removed, so they are deleted with the route rather than re-pointed at another command taxonomy.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/commands/memory_rebuild_ops.py`

### Procedure
- Remove the legacy rebuild handlers.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: a named command file; consumer of `rebuild_ops`.
- Related Tests (frozen row 77): `tests/agent/commands/test_memory_rebuild_guard.py`.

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

- `scripts/agent/commands/memory_rebuild_ops.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-05 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-163143 | 20261205-163143 |  whole-file Delete with git rm. Verified at HEAD: no production consumer. The module was already unimportable at HEAD - :15 imports agent.memory.import_ops (deleted at row 23) and :30 imports from cmd_memory.py (row 74). Its :385 'stat_memory_consistency_failures += 1' was the last producer of the retained RuntimeStats memory counters, so after this row those counters have no producer (orphan gap recorded at rows 58 and 75) |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-163143 | 20261205-163143 |  no test change in this cycle - row 84's companion test tests/agent/commands/test_memory_rebuild_guard.py remains red (collection error) until its own cycle |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-163143 | 20261205-163143 | tests/agent/commands 293 passed, 35 failed, 16 errors; the deleted module's parametrize entry left test_command_modules_import.py. Gates clean except the recorded amem009 generate_reference_table --check drift; detect_stale_references reports source_missing for this row's deleted target (accepted for whole-file deletions) unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-163143 | 20261205-163143 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-005 (the `/memory` command route)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/commands/memory_rebuild_ops.py`
