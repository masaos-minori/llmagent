## Goal

Correct `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`: replace the stale `OperationalError` constraint with the cause-aware fallback contract, state the score semantics and the exact-dedup scope, separate the FTS indexed columns from the query terms, drop the generic strengths/weaknesses lists, and stop presenting the retired tables as present (`REQ-002`, `REQ-004`, `REQ-005`; `AC-002`, `AC-004`, `AC-005`).

## Scope
**Release unit**: N/A: not part of a release unit

One curated page: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`. Documentation-only: no code, config or ledger change.

## Assumptions

- Verified 20261210: line 36 states `HybridRetriever.search()` falls back to FTS5 only when the embedding endpoint is unavailable, and line 37 states `VectorRetriever.knn_search()` raises an `OperationalError` if `episodic_events_vec` does not exist with exceptions propagating whenever embeddings are enabled. Both are constraints the dependency Plan replaces with a cause-aware contract, so both lines are rewritten rather than tweaked.
- Verified 20261210: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 63 conflates the index with the query scope. The FTS index carries `content`, `summary` and `entities` (`scripts/db/schema_sql.py` lines 138-144, with `event_id UNINDEXED`), while the query builder scopes its terms to `content` and `summary` (`scripts/agent/memory/fts_query.py`, `_CANONICAL_FTS_COLUMNS`, docstring: "the canonical FTS table has no tags column").
- Verified 20261210: none of `memories`, `memories_fts`, `memories_vec`, `memory_links` is declared in `scripts/db/schema_sql.py`, and `episodic_events_vec` is appended to the session DDL only in the vector-enabled mode (`build_session_schema_sql`), so the "remain until SHARED-003 is resolved" phrasing at line 52 reads as a claim that they are still part of the schema.
- Execution precondition (Plan Blocker Log, Step 2): do not execute before the embedding/dedup Plan's steps 1-6 are `Completed`; the fallback wording, the dedup accessor name and the score semantics are what that Plan implements, and every statement here is re-verified against the code after it lands.
- The wiring claim at line 89 (`ctx.services.memory` is `None`) describes gate behavior, not production construction, and stays compatible with the Plan's rule that no page claims the Memory services are wired into the runtime (UNK-04).

## Design decisions

- This page owns the fallback contract and the score semantics for the Memory document family (Plan Design: describe each contract once and link from the others): `agent_11_01` and `agent_11_03` link here instead of restating it.
- Describe the contract in terms of purpose, boundary and failure behavior rather than code catalog (Implementation Intent): the page names the entry points and what a caller can rely on, never the SQL text or a parameter list.
- Replace the strengths/weaknesses lists with the constraints that already exist on the page (`### Key Constraints`) after the contract rewrite: the generic lists duplicate knowledge a reader gains from the contract and are the mechanical inventory REQ-005 removes.

## Alternatives considered

- Keep the per-strategy Strengths/Weaknesses bullets and only correct the FTS line: rejected, `REQ-005` names them explicitly and their content ("no semantic understanding", "requires embedding API calls") restates the mode and fallback statements already on the page.
- Move the FTS indexed-column list into `agent_09_01_data-layer-session-db.md`: rejected, `agent_09_01` owns the table inventory, not the search contract, and moving it would split one contract across two pages.

## Implementation
### Target file
`docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Procedure
- Rewrite the two constraint bullets at lines 36-37 as the cause-aware contract: a retrieval whose embedding call fails, or whose vector lookup fails because the vector index or the `vec0` extension is absent, degrades to the FTS-only path for that retrieval; a failure that is not a missing-capability failure propagates to the caller instead of silently returning fewer hits. State which entry point degrades and which propagates using the names the code carries after the dependency Plan lands (`HybridRetriever.search`, `VectorRetriever.knn_search`).
- Add a score-semantics bullet: the hybrid result score is the RRF merge rank and the FTS-only result score is the FTS5 BM25 rank rescored by the retrieval factors; both are ordering values for one retrieval, comparable only within the same mode, and neither is a semantic distance or a probability. Remove the phrasing that presents the relevance score as a quantity usable across modes.
- Add a dedup-scope statement to the data model part of the page: exact dedup compares normalized content hashes inside the current repository and branch pair, and it uses the full-scope accessor the dependency Plan adds rather than the capped event list; the near-duplicate `duplicate_of` relation stays described as it is on `agent_11_01`.
- Rewrite the FTS strategy bullet at line 63 into two separate statements: the indexed columns are `content`, `summary` and `entities` (`event_id` is unindexed), and the query terms a retrieval builds are scoped to `content` and `summary` only. State the consequence plainly: a term matching only the `entities` column is not a query term. 3b correction 20261210: drop the "entity text influences rescoring" clause — `scripts/agent/memory/scoring.py` `score()` reads `resolution_state`, `recurrence`, `event_time`, `repository`, `branch` and the query-intent pattern only; `entities` influences neither matching nor rescoring in the canonical path, so the page states only the matching consequence.
- Delete the Strengths and Weaknesses bullets from the FTS5, KNN and Hybrid subsections (lines 64-65, 71-72, 79-80 and the trailing hybrid pair before `## Disabled Behavior`) and keep the Engine, Index, Formula and Fallback bullets.
- Rewrite the legacy-table sentence at line 52: `episodic_events` and `episodic_relations` are the authoritative tables, `episodic_events_fts` is a derived index in both schema modes, and `episodic_events_vec` is a derived index only in the vector-enabled mode; the retired dual-model tables are historical record tracked under SHARED-003 and are not declared in the current schema. Link to `agent_09_01_data-layer-session-db.md` for the table inventory instead of listing it again.

### Method
- Bullet-level edits inside `## Key Constraints`, `### EpisodicEvent`, `## Search Strategies`; no section renames and no new headings.
- After the deletions, confirm each surviving strategy subsection still states what it requires and what it guarantees, so removing the lists does not drop a caution.

### Details
- The `OperationalError` wording also appears on `agent_11_03` (Plan row 3), which links to this page for the gate contract; that page's procedure points here rather than restating the contract, so this rewrite must be readable on its own.
- Keep the `memory_rrf_k` pointer style at line 78 (value: see `MemoryConfig` in `scripts/agent/config_dataclasses.py`): the page names the owner instead of copying the number, which is the pattern the Plan keeps.
- The `MemorySnippet` description (line 57) is the score-semantics anchor: rewrite it together with the score bullet so the page states the semantics once.

## Compatibility considerations

- `### Disabled Behavior` (lines 88-91) states the gate behavior for `use_memory_layer=False` and `EmbeddingClient.enabled=False`; it stays consistent with the rewritten constraints and is not extended into a wiring claim.
- The dependency Plan regenerates the generated reference page `docs/23_agent/agent_11_04_memory-module-reference-generated.md`; this page links to generated references rather than naming signatures, so a signature change there cannot make this page stale.

## Security considerations

- N/A: documentation-only edit. The user-data statements (repository and branch hard filters at line 54) stay unchanged: an empty filter value matches only events with an empty value.

## Rollback considerations

- Revert this file alone (`git checkout -- docs/23_agent/agent_11_02_memory-gate-data-model-search.md`); no generated artifact depends on it.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent` exits 0.
- `uv run python tools/run_validation_gates.py` exits 0.
- `git diff --stat` shows only the five curated pages changed across the Plan, and no ADR or ledger file.
- Manual read for terminology, typos and fence integrity (`REQ-006`), plus a check that no page in the family now duplicates the fallback contract.

## Completion criteria

- No constraint on the page says an `OperationalError` propagates for a missing vector table; the page states the cause-aware contract and the FTS-only guarantee.
- The page separates the FTS indexed columns from the query terms and states the score semantics and the exact-dedup scope.
- No Strengths/Weaknesses list remains on the page, and no retired table is described as part of the current schema.
- Both validation commands exit 0, with commands and exit codes recorded.

## Out of Scope

- The table inventory and the schema-mode contract wording, owned by `docs/23_agent/agent_09_01_data-layer-session-db.md` (Plan row 4).
- The `agent_11_03` module-reference corrections (Plan row 3), including its `memories_vec` citation.
- The `### Memory Injection Failure` and injection statements on `agent_11_01` (Plan row 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify the constraints, FTS columns and score statements against current code (precondition: dependency Plan steps 1-6 `Completed`) | Completed | — | 20261210-111635 | re-verify: Pass; cause-aware contract verified (retriever.py _missing_vector_capability, reasons embedding_disabled_or_none/vector_mode_disabled/vec_returned_empty); FTS columns schema_sql.py:138-144, query columns fts_query.py:6; iter_events full-scope accessor store.py:11, ingestion.py:165; episodic_events_fts in both modes, vec only when enabled (schema_sql.py:178-188); 3b: entities rescoring claim dropped (scoring.py) |
| 2 | Apply the Procedure edits to the page | Completed | 20261210-111635 | 20261210-111741 | edits: Files: docs/23_agent/agent_11_02_memory-gate-data-model-search.md; cause-aware constraints + score bullet + dedup-scope paragraph + FTS index/query split + legacy-table rewrite + strengths/weaknesses removed |
| 3 | Run the documentation checks and record commands and exit codes | Completed | — | 20261210-111741 | checks: check_docs_consistency.py --domain agent Pass exit 0; run_validation_gates.py Pass exit 0 |
| 4 | Read the per-file diff and report it | Completed | — | 20261210-111741 | diff: 1 file, +14/-15 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Dependency Plan memc002 procedures are not executed yet; the fallback, dedup and score wording must be re-verified after they land | Yes | 20261210-112135 (memc002 steps 1-6 Completed, commit cacd6aa6f) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261207-160243_memc005_memory-design-reconcile.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110410_memc005_memory-design-reconcile.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-082637
- **Related target files**: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`
