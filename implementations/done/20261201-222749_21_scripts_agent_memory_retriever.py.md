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
  - Step 3b deviation (2026-12-02, maintainer decision): `_build_query_params` cannot stay literally unchanged once
    the repository filter and the exclusion clause need values, so it takes the repository, branch, and session as
    arguments and returns the params plus the three clauses. Param order matches clause order (primary, repo, branch,
    [session], limit), which is why the clauses are returned rather than assembled at the call site.
  - Step 3b deviation (2026-12-02, maintainer decision): the canonical event table has no `memory_type` column, so the
    type filter is not applied on the canonical path; the argument is kept for the unchanged caller shape.
    Episodic-only retrieval is realized by the table selection, as the Design decisions state.
  - Step 3b deviation (2026-12-02, maintainer decision): a row without a session is not the current session, so the
    exclusion clause is `(session_id IS NULL OR session_id != ?)`. This differs from the store row's `session_id != ?`,
    which drops NULL rows through SQL's three-valued logic; the store row is not changed here.
  - Step 3b deviation (2026-12-02, maintainer decision): `HybridRetriever.knn_search` gains the `repo` argument so the
    delegation can forward the hard filter to `VectorRetriever`; the KNN candidate scan cannot keep the hard filter
    otherwise, and the ingestion dedup path that calls it through this signature passes the service's values.
  - Step 3b deviation (2026-12-02, maintainer decision): the retriever passes the search terms as `score`'s query
    argument, which is the contract the scoring row added for the query-intent factor.
  - Step 3b deviation (2026-12-02, maintainer decision): the KNN consumers in `scripts/agent/memory/ingestion.py` read
    the hit shape at the single point recorded by the ingestion row, so they now read `hit.event.event_id`, and the two
    legacy dedup helpers pass the service's repository and branch so the hard filter does not restrict their
    candidates to rows carrying empty values.

### Companion test files
N/A: no companion for this row; the retrieval test row (seq 47,
tests/agent/memory/test_memory_retriever.py) has its own document.
  - Step 3b deviation (2026-12-02, maintainer decision): `tests/agent/memory/test_memory_vec_session.py` is not a plan
    target row. Its three retrieval cases seeded the legacy entry table, so they now seed the canonical event table and
    the canonical Vector table and read `h.event.event_id`; the assertion intent is unchanged. The case that asserted a
    type filter cannot hold on the canonical path, so it asserts that the type argument is accepted and not applied;
    the branch case asserts the hard behavior. The write, count, and interrupted-rebuild cases stay on the legacy path.
  - Step 3b deviation (2026-12-02, maintainer decision): `tests/agent/memory/test_regression_memory_branch.py` is not a
    plan target row. Its three FTS cases now seed the canonical event table and read `hit.event.event_id`; the case that
    asserted the untagged pass-through is inverted to assert exclusion, because the hard filter compares the caller's
    value with the row. The `top_semantic` cases stay unchanged as the legacy path, which is why the legacy fixture
    schema is kept beside the canonical one.
  - Step 3b deviation (2026-12-02, maintainer decision): `tests/agent/memory/test_memory_layer.py` is the ingestion
    row's companion. The two fixtures that feed the KNN helpers build the canonical hit, and the assertion intent is
    unchanged.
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
| 1 | Make the repository and branch filters hard filters | Completed | 20261202-115857 | 20261202-115857 | scripts/agent/memory/retriever.py. Hard repository and branch clauses plus the exclusion clause; param order (primary, repo, branch, [session], limit) matches clause order, which required the added arguments recorded as a deviation. Ad-hoc check against an in-memory canonical schema: same branch returned, other branch and untagged excluded, other repository excluded, NULL-session row kept, current-session row excluded. |
| 2 | Add `_build_exclusion` (new) for the current-session exclusion | Completed | 20261202-115857 | 20261202-115857 | _build_exclusion (new) returns no clause when the caller has no session and keeps rows with a NULL session. Both read paths build EpisodicHit through row_to_event; row_to_entry stays for the legacy top_semantic path. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff format/check, lint-imports, bandit, module-size, config-comment-length, reference table (regenerated with --manifests), test taxonomy, docstrings, db separation pass. mypy reports 4 errors in 2 files: injection 2 until seq 23, memory_data_ops 2 with no plan row (Blocker Log). Targeted run over the affected files: 209 passed, including the converted test_memory_vec_session (8), test_memory_layer (56 with test_regression_memory_branch), test_agent_integration (3). test_memory_retriever stays red at 34 cases, owned by seq 47. Impact-selected run: 34 failed / 87 passed, all attributable to seq 47. Full suite and diff-cover are deferred to the end of the batch. End-of-unit run (release unit B, non-unit procedure): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (retriever.py 93.1%). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `scripts/agent/commands/memory_data_ops.py` prints the legacy hit shape through `hit.entry`, and no plan row owns that read; it is left as the legacy display path until the amem008 cutover, so `mypy` reports 2 errors there | Yes | 20261202 — the read itself is unchanged, so the display still reads the legacy shape at runtime and is broken until the amem008 cutover. The 2 errors are silenced with a justified `type: ignore[attr-defined]` because the pre-commit `mypy` hook blocks any commit while they stand; the file has no plan row, so the suppression is a deviation from the frozen target table, approved by the maintainer on 2026-12-02. |
| 2 | `scripts/agent/memory/injection.py` passes the retrieval result to `_exclude_current_session`, which still expects the legacy hit shape; the injection row (seq 23) owns that read, so `mypy` reports 2 errors there until then | No | — |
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
