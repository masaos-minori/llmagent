## Goal

Carry out the frozen row 75 change on `scripts/agent/commands/memory_status.py` (Delete): Remove the command half; the diagnostics content belongs to amem007.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 75): Delete. Requirement: REQ-005 (the `/memory` command route). Acceptance criterion: AC-05.

## Assumptions

- Verified at the current source: Step 2: a named command file; amem001 classifies the embedding and circuit half as move-to-diagnostics owned by amem007.
- Verified at HEAD: the whole-file Delete holds and the companion test is this file's only consumer; the import of `_untracked_or_count` and `build_memory_status` from `scripts/agent/commands/cmd_config_stats.py` was already removed by the earlier cycle recorded in `/tmp/opencode/amem008/failure_log.md`. The amem007-owned diagnostics half is not present at HEAD, so nothing here moves.
- Plan gap handled in this cycle per the caller decision: `scripts/agent/commands/cmd_config_stats.py` has no plan row, and its `_get_mem_circuit_open()` / `_get_mem_fts_fallback()` helpers read `ctx.services_required.memory`, which row 58 removed, so they raised `AttributeError` in production (the tests stayed green through `MagicMock`). The helpers are removed and the call sites read the retained `RuntimeStats` counters through `_safe(ctx.stats, "stat_memory_circuit_open", False)` and `_safe(ctx.stats, "stat_memory_fts_fallback_count", 0)`; the display rows and the `StatsViewModel` fields (`scripts/agent/commands/models.py:41-42`) are kept. The counters have no producer after row 77, so they render as defaults; recorded as an orphan gap.
- Red state carried: `tests/agent/commands/test_agent_cmd_config.py` (row 91's own procedure doc) imports `MemoryStatus` from this module and cannot collect.
- UNK-04: the owner of the `/memory status` diagnostic content after the route is removed is undecided by amem007; this row deletes the command half only.

## Design decisions

- `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer after the route is removed, so they are deleted with the route rather than re-pointed at another command taxonomy.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/commands/memory_status.py`

### Procedure
- Remove the command half; the diagnostics content belongs to amem007.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: a named command file; amem001 classifies the embedding and circuit half as move-to-diagnostics owned by amem007.
- Companion test coverage: `tests/agent/commands/test_memory_status.py`.

### Companion test files
- `tests/agent/commands/test_memory_status.py`
  - Procedure: The test targets the deleted status handler (frozen row 82, Delete).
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

- `scripts/agent/commands/memory_status.py` contains no reference to the retired names this row is responsible for, and AC-05 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The embedding and circuit diagnostics content, whose owner amem007 has not decided (UNK-04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-163033 | 20261205-163033 |  whole-file Delete with git rm; the companion test was this module's only consumer at HEAD, and the amem007 diagnostics half is not present at HEAD so nothing moves. Caller decision applied in this cycle for the plan-gap consumer scripts/agent/commands/cmd_config_stats.py: _get_mem_circuit_open() and _get_mem_fts_fallback() read ctx.services_required.memory (removed by row 58, AttributeError in production), so the helpers are removed and the call sites read the retained counters through _safe(ctx.stats, ...); the display rows and scripts/agent/commands/models.py:41-42 are kept as orphans with no producer after row 77, and the now-unused AgentContext TYPE_CHECKING import was dropped |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-163033 | 20261205-163033 |  row 82's companion test tests/agent/commands/test_memory_status.py deleted in this cycle (row 82 has no procedure doc). tests/agent/commands/test_agent_cmd_config.py is row 91's own document and stays red (ImportError on MemoryStatus) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-163033 | 20261205-163033 | tests/agent/commands 293 passed, 37 failed, 16 errors - all remaining red state is attributable to later rows (78, 81, 83, 84, 86, 87, 91, 92 and the fail-fast pair). Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-163033 | 20261205-163033 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/commands/memory_status.py`, `tests/agent/commands/test_memory_status.py`
