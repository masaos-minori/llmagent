## Goal

Carry out the frozen row 44 change on `scripts/agent/memory/write_ops.py` (Modify): Remove the manual-write APIs.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 44): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 29 legacy references, including the retired-surface writes.

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/write_ops.py`

### Procedure
- Remove the manual-write APIs: `_build_row_params`, `_write_fts`, `_write_vec`, `add`, `upsert`, `_insert_entry`, `_upsert_entry`, `_delete_run`, `_postcondition`, `delete`, `_emit_delete_event` (the retired entry shape's CRUD, including the `memory_links` cascade and the JSONL change-event append).
- Retained canonical half: `_refuse_if_critical`, `MEMORY_STORE_KEY`, `_build_event_params`, `save_event`, `_insert_event`, `_event_postcondition`, `write_relation`, `increment_recurrence`.
- Caller decision recorded for this row: the canonical raise paths use the retained `MemoryStorageError` in place of the retired `MemoryConsistencyError` (no new exception type), so the module docstring and the two raise sites were updated accordingly.
- `sqlite3` stays (the relation write converts a DB error), `threading` goes with `delete`, and `_floats_to_blob` stays as the retained mapper helper (row 32 decision).
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 29 legacy references, including the retired-surface writes.
- Related Tests (frozen row 44): `tests/agent/commands/test_memory_data_ops.py`.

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

- `scripts/agent/memory/write_ops.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-120729 | 20261205-120729 | Manual-write half removed (_build_row_params, _write_fts, _write_vec, add, upsert, _insert_entry, _upsert_entry, _delete_run, _postcondition, delete, _emit_delete_event); canonical half retained (_refuse_if_critical, MEMORY_STORE_KEY, _build_event_params, save_event, _insert_event, _event_postcondition, write_relation, increment_recurrence). Caller decision applied: the raise sites use the retained MemoryStorageError. sqlite3 stays, threading goes, _floats_to_blob stays. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-120729 | 20261205-120729 | Companion test test_memory_data_ops.py is row 76 with its own procedure document and runs at that row sequence. This row targeted run (test_memory_store.py) is still red through services.py -> MemoryImportResult (row 35, consumer row 46). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-120729 | 20261205-120729 | Validation run 2 failed / 973 passed / 12 errors; the 2 failures are owned by row 53 (injection security expects the semantic snippet removed at row 39). ruff format/check and mypy clean on this file; check_mock_patch_targets and check_test_taxonomy clean. Gates pass except the recorded amem009 manifest-drift boundary. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-120729 | 20261205-120729 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/write_ops.py`
