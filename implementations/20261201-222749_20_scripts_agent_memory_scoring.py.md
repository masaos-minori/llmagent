# Rank Canonical Events by Relevance, Recency, Resolution State, and Recurrence

## Goal

Score retrieved canonical events by relevance, recency, resolution state, and recurrence, and prefer unresolved
failures only when they are relevant to the query (`REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/scoring.py` changes: the ranking factors.
- The retrieval that supplies the scored rows is the `scripts/agent/memory/retriever.py` row; the resolution state
  and relation values are the `scripts/agent/memory/enums.py` row.

## Assumptions

- `scoring.py` is not a legacy-token owner in the fence inventory, so this document must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The retrieval test row is standalone, so this document carries no companion.
- The canonical event has no `pinned` field, so the pin boost has no canonical input and is removed from the
  canonical ranking path.

## Design decisions

- The importance and pin boosts are replaced by the resolution-state and recurrence factors, since `REQ-009` names
  relevance, recency, resolution state, and recurrence as the ranking inputs.
- Unresolved-failure preference is applied only when the query is about a failure or a resolution, so the ranking
  does not promote an unrelated unresolved event.
- `recency_boost` and `context_boost` keep their current constants; new factors are added beside them.

## Alternatives considered

- Keep the importance boost as a ranking factor: rejected, importance is a persisted attribute that no longer drives
  ordering under the canonical model, and keeping it would preserve behavior the Plan replaces.
- Apply unresolved-failure preference to every query: rejected, `REQ-009` names the preference as conditional.

## Implementation
### Target file
`scripts/agent/memory/scoring.py`

### Procedure

- Remove `_PIN_BOOST` and add the resolution-state and recurrence factors (`_RESOLUTION_BOOST` (new),
  `_RECURRENCE_BOOST` (new)).
- Change `score` to take the canonical hit and apply relevance, recency, resolution state, and recurrence.
- Keep `recency_boost`, `context_boost`, `_RECENCY_DAYS`, `_RECENCY_MAX_BOOST`, and `_CONTEXT_MATCH_BOOST`
  unchanged.

### Method

- Factors are computed from fields already on the canonical hit, so no additional query is issued and no
  repository state is read during scoring.

### Details

- The conditional preference checks the event type against the query intent before applying the boost; the check is
  local to this module, so the retriever does not change its call.
- The module size stays well inside the 24576 B gate, so no split row is needed.

### Companion test files
N/A: no companion for this row; the retrieval test row (seq 47,
tests/agent/memory/test_memory_retriever.py) has its own document.
## Compatibility considerations

- `scripts/agent/memory/types.py` `MemoryHit` stays unchanged until the amem008 cutover; the canonical scoring path
  uses `EpisodicHit` (new) from the models row.

## Security considerations

- N/A: no trust-boundary change.

## Rollback considerations

- Revert the commit; the removed pin boost returns with the module.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_retriever.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Ranking uses relevance, recency, resolution state, and recurrence, and the unresolved-failure preference is
  applied only when relevant.

## Out of Scope

- The hit shape (`models.py`), the retrieval filters (`retriever.py`), and the pin behavior retirement (amem008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the pin and importance boosts with the resolution-state and recurrence factors | Pending | — | — | Boost values are not fixed by this Plan |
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
- **Requirement ID**: `REQ-009` (ranking by relevance, recency, resolution state, and recurrence)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/scoring.py`
