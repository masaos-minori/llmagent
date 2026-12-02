# Hybrid Merge Over the Canonical Retrieval Result Shape

## Goal

Merge the FTS and Vector result sets over the canonical hit shape, and use the merge only when Vector is enabled
(`REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/rrf.py` changes: the merge operates on the canonical hit shape.
- The hit shape is the `scripts/agent/memory/models.py` row; the retriever that calls this merge is the
  `scripts/agent/memory/retriever.py` row.

## Assumptions

- `rrf.py` is not a legacy-token owner in the fence inventory, so this document must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The retrieval test row is standalone, so this document carries no companion.
- Vector stays optional, so the merge is not called in FTS-only mode; nothing in this module raises when an
  embedding is unavailable.

## Design decisions

- The merge is re-pointed at `EpisodicHit` (new) rather than keeping `MemoryHit`, so the ranked result shape is one
  shape across the retrieval, scoring, and injection rows.
- The rank formula and the constant stay as they are: the change is the result shape, not the ranking math.

## Alternatives considered

- Keep `MemoryHit` as the merge output and convert later: rejected, the injection and scoring rows would then need
  a second shape, and the canonical read path already returns the canonical DTO.

## Implementation
### Target file
`scripts/agent/memory/rrf.py`

### Procedure

- Change `rrf_merge` to accept and return `EpisodicHit` (new).
- Keep the rank constant, the input ordering, and the empty-input behavior unchanged.

### Method

- Type-only change; no new function and no new branch for the FTS-only case, which the retriever owns.

### Details

- The canonical hit carries the resolution state and recurrence fields the scoring row reads, so the merge output
  must not drop them.
- Tie handling stays as it is today, so the ranking order does not change when only the shape changes.
  - Step 3b deviation (2026-12-02): the canonical hit is a frozen dataclass, so the RRF score cannot be assigned
    in place; the merge returns new instances carrying the score. Verified equal to the previous behavior on the
    same inputs (order and scores), including the empty-input result.

### Companion test files
N/A: no companion for this row; the retrieval test row (seq 47,
tests/agent/memory/test_memory_retriever.py) has its own document.
  - Step 3b deviation (2026-12-02, maintainer decision): `tests/agent/memory/test_memory_docs_examples.py` is a
    separate plan row already executed (seq 11), so it is not this document's companion, but its RRF formula cases
    build the legacy hit shape and now fail. The fixture there returns `EpisodicHit` through the new helper
    `_make_event` (new), and the identifier read becomes `hit.event.event_id`; the formula assertions themselves are
    unchanged (21 passed).

## Compatibility considerations

- `scripts/agent/memory/types.py` `MemoryHit` stays unchanged until the amem008 cutover, so callers that still use
  the legacy shape are unaffected by this row.
  - Step 3b note (2026-12-02): the one caller that feeds the merge is the retriever, which still passes the legacy
    shape, so `mypy` reports 3 errors at `scripts/agent/memory/retriever.py` until `seq` 21 moves that read path to
    the canonical shape. The retrieval test cases that build the legacy shape (10) and the hybrid case in
    `tests/agent/memory/test_memory_vec_session.py` (1) fail for the same reason, and are the red states `seq` 21
    and `seq` 47 resolve.

## Security considerations

- N/A: no trust-boundary change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_retriever.py`
- Expected: the hybrid merge returns the canonical hit shape, and FTS-only mode bypasses the merge.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The hybrid merge operates on the canonical hit shape and is used only when Vector is enabled.

## Out of Scope

- The hit shape definition (`models.py`), the optional-Vector decision in the retriever, and the legacy DTO
  retirement (amem008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point `rrf_merge` at `EpisodicHit` (new) | Completed | — | 20261202-111111 | Files: scripts/agent/memory/rrf.py; rrf_merge accepts and returns EpisodicHit and is keyed on event_id. The canonical hit is frozen, so the score is carried by a new instance. RRF_K, input ordering, tie order, and the empty-input result unchanged; verified equal to the previous behavior on the same inputs |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy(scope: rrf.py clean)/lint-imports/module-size/db-separation/docstrings/test-taxonomy pass. mypy reports 3 errors in retriever.py until seq 21. Targeted runs: docs_examples 21 passed after the approved fixture change; test_memory_retriever 49 passed 11 failed; impact-selected 21 passed 12 failed, all attributable to seq 21 and seq 47. Full-suite and diff-cover runs are deferred to the end of the batch. End-of-unit run (release unit B, non-unit procedure): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (rrf.py 100%). |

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
- **Requirement ID**: `REQ-009` (Episodic-only retrieval, optional Vector, hybrid merge, hard filters, and ranking)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/rrf.py`
