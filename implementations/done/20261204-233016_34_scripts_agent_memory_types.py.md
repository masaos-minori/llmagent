## Goal

Carry out the frozen row 34 change on `scripts/agent/memory/types.py` (Modify): Remove the legacy DTOs `MemoryEntry`, `MemoryHit`, `MemoryQuery` and the entry `pinned` flag.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 34): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-03, AC-04.

## Assumptions

- Verified at the current source: Step 3: amem003 states the legacy DTOs stay until the amem008 cutover; the importance-range check lives here.
- Verified at this cycle: the importance-range check here was `MemoryEntry.__post_init__` (`:112-113`); the retained copy in
  `scripts/agent/memory/models.py:81` (`EpisodicEvent`) is a different owner and was not touched.
- Recorded at this cycle: the file-level helpers `_coerce_str_enum`, `_coerce_str_enum_or_none`, `_ISO8601_RE` and `_validate_iso8601`,
  plus the `MemoryType` import and the `TypeVar`/`cast`/`field` imports, served only the removed DTOs, so they were removed with them;
  ruff reports them as unused imports otherwise. `SourceType`, `EmbeddingErrorKind` and `EmbeddingResult` are unchanged, which matches
  the caller decision recorded at doc 32.
- Recorded at this cycle: the removed names are still referenced by files owned by later docs (36 mapper, 38 ingestion, 39 injection,
  40 scoring, 42 retriever, 43 store, 44 write_ops, 76 memory_data_ops) and by `registry/manifests/memory_api.yaml` (doc 106). The frozen
  companion `tests/agent/memory/test_memory_types.py` is its own plan row (doc 50) and runs at its own sequence.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/types.py`

### Procedure
- Remove the legacy DTOs `MemoryEntry`, `MemoryHit`, `MemoryQuery` and the entry `pinned` flag.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: amem003 states the legacy DTOs stay until the amem008 cutover; the importance-range check lives here.
- Related Tests (frozen row 34): `tests/agent/memory/test_memory_types.py`.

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

- `scripts/agent/memory/types.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-04 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-103808 | 20261205-103808 | Removed MemoryEntry, MemoryQuery, MemoryHit and the entry pinned flag; SourceType, EmbeddingErrorKind and EmbeddingResult unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-103808 | 20261205-103808 | Not closed by this row alone: docs 36, 38, 39, 40, 42, 43, 44, 76 and registry/manifests/memory_api.yaml (doc 106) still name the removed DTOs. Companion test_memory_types.py is doc 50 and runs at its own sequence. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-103808 | 20261205-103808 | Validation run: 895 passed, 11 collection errors, all owned by later docs. The file-level helpers and imports that served only the removed DTOs were removed with them. ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-103808 | 20261205-103808 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-004 (pin, manual CRUD and the retired configuration keys)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/types.py`
