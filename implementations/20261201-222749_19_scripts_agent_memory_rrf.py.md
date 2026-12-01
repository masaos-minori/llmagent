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

### Companion test files
N/A: no companion for this row; the retrieval test row (seq 47,
tests/agent/memory/test_memory_retriever.py) has its own document.
## Compatibility considerations

- `scripts/agent/memory/types.py` `MemoryHit` stays unchanged until the amem008 cutover, so callers that still use
  the legacy shape are unaffected by this row.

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
| 1 | Re-point `rrf_merge` at `EpisodicHit` (new) | Pending | — | — | Hit shape defined by the models row |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
