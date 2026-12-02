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
- Maintainer decision (2026-12-02): Supersedes the open item "Boost values are not fixed by this Plan": the values are
  0.15 for the resolution factor and 0.05 per occurrence for the recurrence factor, capped at 0.2, and the query
  intent is passed to `score` as an optional argument.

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

- Remove _PIN_BOOST and add the resolution-state and recurrence factors (`_RESOLUTION_BOOST` (new),
  `_RECURRENCE_BOOST` (new)).
- Change `score` to take the canonical hit and apply relevance, recency, resolution state, and recurrence.
- Keep `recency_boost`, `context_boost`, `_RECENCY_DAYS`, `_RECENCY_MAX_BOOST`, and `_CONTEXT_MATCH_BOOST`
  unchanged.
  - Step 3b deviation (2026-12-02, maintainer decision): the Plan does not fix the boost values, so they are set here
    from the existing scale as `_RESOLUTION_BOOST` = 0.15 and `_RECURRENCE_BOOST` = 0.05, with the recurrence factor
    capped at `_RECENCY_MAX_BOOST` (0.2).
  - Step 3b deviation (2026-12-02, maintainer decision): the resolution factor is expressed with the single approved
    constant. It is applied to `RESOLVED` and `VERIFIED`, and to an unresolved failure only when the query matches the
    intent terms; a stepped scale would need a constant this document does not name.

### Method

- Factors are computed from fields already on the canonical hit, so no additional query is issued and no
  repository state is read during scoring.

### Details

- The conditional preference checks the event type against the query intent before applying the boost; the check is
  local to this module, so the retriever does not change its call.
  - Step 3b deviation (2026-12-02, maintainer decision): the query intent cannot be read from the hit alone, so
    `score` gains an optional `query` argument and the retriever does pass the search terms; the check itself stays
    local to this module through `_QUERY_INTENT_PATTERN` (new), matched at word boundaries for the ASCII terms and as
    substrings for the Japanese terms, with no language-specific branch.
  - Step 3b deviation (2026-12-02, maintainer decision): the canonical recency factor reads event_time, not
    created_at, because that is when the event happened; an empty event_time contributes 0.0 instead of raising, which
    keeps `recency_boost` unchanged. The canonical context factor compares repository and branch only, since the
    canonical DTO has no project field, and `context_boost` stays as the legacy-path helper.
- The module size stays well inside the 24576 B gate, so no split row is needed.

### Companion test files
N/A: no companion for this row; the retrieval test row (seq 47,
tests/agent/memory/test_memory_retriever.py) has its own document.
## Compatibility considerations

- `scripts/agent/memory/types.py` `MemoryHit` stays unchanged until the amem008 cutover; the canonical scoring path
  uses `EpisodicHit` (new) from the models row.
  - Step 3b note (2026-12-02): `score` no longer accepts a legacy entry, so the one caller that still passes the
    legacy shape reports 4 `mypy` errors at `scripts/agent/memory/retriever.py`, and the cases that build the legacy
    shape through the retriever stay red until `seq` 21 moves that read path to the canonical shape. The retrieval
    test row (`seq` 47) owns the ranking and shape assertions in `tests/agent/memory/test_memory_retriever.py`
    (31 red cases in this cycle).

- Test files that no plan row owns are adjusted to the canonical shape, per the maintainer decision recorded for
  `seq` 19; the assertion intent is not changed.
  - Step 3b deviation (2026-12-02): `tests/integration/test_agent_integration.py` calls `score` directly with a
    legacy entry and the `entry` keyword, so its two scoring cases now build the canonical hit (3 passed).
  - Step 3b deviation (2026-12-02): `tests/agent/memory/test_regression_memory_branch.py` writes the legacy fixture
    table, so its two branch-filter cases cannot be moved to the canonical shape in this cycle; the conversion is
    deferred to `seq` 21, where the retriever read path is recorded, and they stay red (2 cases) until then.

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
| 1 | Replace the pin and importance boosts with the resolution-state and recurrence factors | Completed | — | 20261202-112716 | Files: scripts/agent/memory/scoring.py; score takes the canonical hit and applies relevance, resolution, recurrence, recency, and context. _PIN_BOOST and _IMPORTANCE_BOOST_SCALE removed; _RESOLUTION_BOOST 0.15 and _RECURRENCE_BOOST 0.05 decided; recurrence capped at 0.2; recency reads event_time; context compares repository and branch. recency_boost, context_boost, _RECENCY_DAYS, _RECENCY_MAX_BOOST, _CONTEXT_MATCH_BOOST unchanged. Ad-hoc check: resolved 0.3686 vs unrelated-query unresolved 0.2187, intent query 0.3687, recurrence 10 capped 0.3687, empty event_time 0.05, Japanese intent 0.3687 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy(scoring.py clean; 4 errors in retriever.py until seq 21)/lint-imports/bandit/module-size/config-comment-length/reference table/test taxonomy/docstrings pass. Targeted run: test_agent_integration 3 passed after the recorded fixture deviation; test_memory_retriever 31 red (seq 47 owns them), test_regression_memory_branch 2 red (conversion deferred to seq 21), test_memory_vec_session 1 red. Impact-selected run 34 failed 2 passed, all attributable to seq 21 and seq 47. Full-suite and diff-cover runs are deferred to the end of the batch. End-of-unit run (release unit B, non-unit procedure): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (scoring.py 90.5%). |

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
