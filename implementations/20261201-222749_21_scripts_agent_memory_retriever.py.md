# Episodic-Only Retrieval With Hard Repository and Branch Filters

## Goal

Retrieve canonical events through FTS with optional Vector and hybrid merge, exclude the current session, and
apply repository and branch as hard filters (`REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/retriever.py` changes: the filter clause, the session exclusion, and the returned
  shape.
- The query builder is the `scripts/agent/memory/fts_query.py` row; the merge is the `scripts/agent/memory/rrf.py`
  row; the scoring factors are the `scripts/agent/memory/scoring.py` row.

## Assumptions

- The current branch filter is permissive (`AND (? = '' OR m.branch = '' OR m.branch = ?)`), so an empty value
  matches every row today; making it a hard filter is the change the Plan names.
- `retriever.py` is not a legacy-token owner in the fence inventory, so this document must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The retrieval test row is standalone, so this document carries no companion.
- FTS-only degraded mode is recorded safely when Vector is disabled or an embedding fails; no exception is raised
  for an optional component.

## Design decisions

- The filter clause requires both the repository and the branch to match the caller's values; an empty value no
  longer matches rows that carry a different value.
- Episodic-only retrieval is applied by selecting the canonical event table, so no Semantic row can be returned.
- The current-session exclusion is applied in the retrieval query, which is the boundary that has the session
  identity; `scripts/agent/memory/injection.py`'s existing helper stays as the caller-side guard and is not the
  mechanism this row changes.

## Alternatives considered

- Keep the empty-value pass-through and filter at injection time: rejected, `AC-04` requires the hard filters at
  retrieval, and a post-retrieval filter would still return rows from another branch.
- Move the session exclusion to the store read path: rejected, the store row does not have the caller's session
  context, and the retriever already receives it.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`

### Procedure

- Change `_build_filters` so the repository and branch conditions are hard filters and add the
  current-session exclusion to the returned clause (`_build_exclusion` (new)).
- Return `EpisodicHit` (new) from `FtsRetriever`, `VectorRetriever`, and `HybridRetriever`, through
  `row_to_event` (new).
- Keep `_FTS_CANDIDATE_LIMIT`, `_build_query_params`, and the hybrid call shape unchanged.

### Method

- Clause construction stays in the single helper, so the three retrievers share one filter definition and cannot
  drift.

### Details

- FTS-only mode returns results without an embedding; the hybrid path is entered only when Vector is enabled, per
  the `rrf.py` row.
- The degraded-mode record is written through the existing logger path, so no new error class is introduced.

### Companion test files
N/A: no companion for this row; the retrieval test row (seq 47,
tests/agent/memory/test_memory_retriever.py) has its own document.
## Compatibility considerations

- `scripts/agent/memory/types.py` `MemoryQuery` stays unchanged until the amem008 cutover, so callers that pass the
  legacy query shape continue to work; the canonical path uses the canonical DTO.

## Security considerations

- Hard filters keep events from another repository or branch out of the injected context, and the current-session
  exclusion keeps the model from re-reading its own turn.

## Rollback considerations

- Revert the commit; the permissive clause returns with the module.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_retriever.py`
- Expected: FTS-only, optional Vector, and hybrid retrieval return the canonical shape; hard filters and the
  current-session exclusion are applied; FTS-only mode works when Vector is disabled.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Retrieval returns only canonical events with the hard filters and the current-session exclusion applied, and
  FTS-only mode remains usable when Vector is unavailable.

## Out of Scope

- Query building (`fts_query.py`), hybrid merge (`rrf.py`), ranking factors (`scoring.py`), and the hit shape
  (`models.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the repository and branch filters hard filters | Pending | — | — | Current clause is permissive |
| 2 | Add `_build_exclusion` (new) for the current-session exclusion | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-009` (Episodic-only retrieval with hard filters, session exclusion, ranking, and optional Vector)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/retriever.py`
