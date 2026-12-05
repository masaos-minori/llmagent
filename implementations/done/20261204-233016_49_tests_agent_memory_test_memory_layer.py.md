## Goal

Carry out the frozen row 49 change on `tests/agent/memory/test_memory_layer.py` (Modify): Drop `write_semantic` and the JSONL persistence assertions.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 49): Modify. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-02, AC-03, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 75 measured legacy references.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_memory_layer.py`

### Procedure
- Drop `write_semantic` and the JSONL persistence assertions: `TestWriteSemanticEpisodic` (2 cases, the manual-write group was removed at row 38), every `mock_jsonl` fixture and the `jsonl=` constructor argument (row 38), and `test_no_jsonl_write_on_the_canonical_path`, whose premise no longer exists.
- Drop the cases whose owner was removed by another row: `TestOnSessionStart` (6 cases; `MemoryInjectionService.on_session_start` was deleted at row 39), `TestIngestionDedup` (2 cases measured through `_persist_entry_with_dedup`, removed at row 38), `test_retention_continues_at_critical` (the retention write `write_ops.delete` was removed at rows 44/45), `test_on_session_start_delegates` and `test_maintenance_accessors_delegate_to_the_store` in `TestMemoryServicesFacade` (rows 39/43/45/46).
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants: the 8 `TestOnUserPrompt` cases now seed one canonical retrieval result per case (the canonical path performs a single retrieval after row 39) and read `source == "episodic"`; `TestLinkDuplicates` became `TestCanonicalDuplicateLinks` on the retained `_link_canonical_duplicates`; `TestStatEmbedSkip` is measured through `_persist_event_with_dedup` and the extraction path; the capacity-admission class is asserted through the canonical `write_ops.save_event`, so the retired entry-write cases were converted.
- Corrected this cycle: the retired `MemoryConsistencyError` in the capacity assertions uses the retained `MemoryStorageError` (caller decision, applied at this file before its own raise/except row); `dataclasses` and `ExtractionPolicy` stay because the retained cases use them.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 75 measured legacy references.
- Related Tests (frozen row 49): `tests/agent/memory/test_memory_layer.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_layer.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_memory_layer.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-03, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-124109 | 20261205-124109 | Retired-shape cases and fixtures removed: the JSONL group (mock_jsonl, the jsonl= argument, TestWriteSemanticEpisodic, test_no_jsonl_write_on_the_canonical_path), the cases whose owner another row deleted (TestOnSessionStart, TestIngestionDedup, test_retention_continues_at_critical, the facade on_session_start and maintenance-forwarding cases), _make_entry with MemoryEntry. Assertions retargeted to the canonical shape: one retrieval result per case, the retained _link_canonical_duplicates helper, and the canonical save_event write path. MemoryStorageError replaces the retired exception type per the caller decision. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-124109 | 20261205-124109 | 38 passed for this file. Retained coverage: the injection redaction and size rules, the current-session exclusion, the exact-hash and near-duplicate dedup decisions, the relation write, the embed-skip counter and summary log, the EmbeddingClient timeout and circuit breaker, the facade lifecycle delegation, capacity admission at the write path. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-124109 | 20261205-124109 | ruff check and format clean. Recurring run 1122 passed / 4 errors (rows 50, 51, 53, 56). lint-imports 10 kept / 0 broken, check_mock_patch_targets clean. Only the recorded amem009 manifest-drift gate fails; detect_stale_references reports symbol_missing for the names this row removed (accepted handling). tests/agent/memory/ is outside the mypy gate scope. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-124109 | 20261205-124109 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/memory/test_memory_layer.py`
