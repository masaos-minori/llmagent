## Goal

Carry out the frozen row 46 change on `scripts/agent/memory/services.py` (Modify): Remove `MemoryServices` construction state, statistics and the retired shutdown behavior.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 46): Modify. Requirement: REQ-007 (retired protocols, exceptions and package exports); REQ-010 (startup and shutdown without a JSONL directory); REQ-012 (write success reported only from the SQLite commit). Acceptance criterion: AC-07, AC-10, AC-12.

## Assumptions

- Verified at the current source: Step 3: 19 legacy references; `on_session_stop` at `:88` is the only lifecycle method and no `close` or `shutdown` exists.
- Corrected this cycle: `:87` does not reproduce; `on_session_stop` is at `:88` and no `close` or `shutdown` exists in the module.

## Design decisions

- `on_session_stop` is the only lifecycle method at the current source, so the retired shutdown behavior is removed as state and statistics, not as a method to replace.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/services.py`

### Procedure
- Remove `MemoryServices` construction state, statistics and the retired shutdown behavior.
- Apply the change at `scripts/agent/memory/services.py:88` (`on_session_stop`, the only lifecycle method; nothing is removed there — it is the point the row's evidence named).
- Caller decision recorded for this row: "construction state" does not reproduce at HEAD (`use_memory_layer` is a retained configuration key and `db_config` a retained contract), so the change is the statistics plus the delegation and forwardings that the earlier rows made dead:
  - `get_stats` (its counts are the retired shape; its only production consumer is `scripts/agent/commands/memory_status.py`, deleted at row 75),
  - `on_session_start` (the delegation of the retired semantic top-retrieval path removed at row 39),
  - the maintenance forwardings `pinned_count`, `delete`, `pin`, `unpin`, `prune`, `reindex`, `rebuild`, `import_jsonl` and their section comment (the `MemoryStore` accessors they named were removed at row 43),
  - the `MemoryImportResult` import (retired DTO, row 35), the `MemoryMaintenanceResult` import (no longer used) and `threading` (used only by the removed forwardings).
- Plan gap recorded: `self._db_config` has no consumer after `get_stats` is removed; it stays as the retained constructor contract, so the row does not change the public constructor signature.
- Retained: `get_activation_mode`, `on_session_stop`, `on_user_prompt`, the constructor, `use_memory_layer`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: 19 legacy references; `on_session_stop` at `:88` is the only lifecycle method and no `close` or `shutdown` exists.
- Related Tests (frozen row 46): `tests/agent/memory/test_memory_layer.py`.

## Compatibility considerations

The retained RAG half of `rebuild_fts` and the message-level `pinned` flag are outside this row, so the change must not rename or move them.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/memory/services.py` contains no reference to the retired names this row is responsible for, and AC-07, AC-10, AC-12 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-121353 | 20261205-121353 | Caller decision: construction state does not reproduce at HEAD. Removed get_stats, the on_session_start delegation, the dead maintenance forwardings (pinned_count, delete, pin, unpin, prune, reindex, rebuild, import_jsonl) and their section comment, MemoryImportResult, MemoryMaintenanceResult and threading. Retained: get_activation_mode, on_session_stop, on_user_prompt, constructor. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-121353 | 20261205-121353 | Companion test test_memory_layer.py is row 49 with its own procedure document and runs at that row sequence. Plan gap: self._db_config has no consumer after get_stats is removed; constructor signature unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-121353 | 20261205-121353 | Validation run 2 failed / 1018 passed / 6 errors (rows 47, 49, 50, 51, 52, 56; the failures are owned by row 53). tests/agent/memory/test_memory_store.py green (6 passed). ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-121353 | 20261205-121353 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-007 (retired protocols, exceptions and package exports); REQ-010 (startup and shutdown without a JSONL directory); REQ-012 (write success reported only from the SQLite commit)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/services.py`
