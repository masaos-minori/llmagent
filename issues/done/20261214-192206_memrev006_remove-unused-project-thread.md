# The `project` argument is threaded through six call layers and the canonical data model has no field for it

## Priority
Medium

## Summary
A `project: str = ""` parameter travels from two service constructors through retrieval and scoring, and from one service constructor through extraction, and is discarded at the end of both chains: the episodic event model has no `project` field, the episodic table has no `project` column, the search SQL never binds it, and `score()` documents that it compares against nothing. It remains in two public signatures, one manifest entry, and the generated API table. Either give it a data model and a filter, or remove it from the six sites.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Retrieval chain (five hops, then dropped):
1. `scripts/agent/memory/injection.py:114` `MemoryInjectionService.__init__(..., project: str = "", repo: str = "", branch: str = "", ...)`, stored at `:122` `self._project = project`.
2. `scripts/agent/memory/injection.py:198-205` passes `project=self._project` to `HybridRetriever.search`.
3. `scripts/agent/memory/retriever.py:282-289` `HybridRetriever.search(..., project: str = "", repo: str = "", branch: str = "", ...)`.
4. `scripts/agent/memory/retriever.py:295` `self._fts.search(query, limit, project, repo, branch, session_id)`.
5. `scripts/agent/memory/retriever.py:111-121` `FtsRetriever.search(..., project: str = "", ...)`, which forwards it only to `:126` `self._fetch_hits(sql, tuple(params), query, project, repo, branch)`.
6. `scripts/agent/memory/retriever.py:153-175` `_fetch_hits` passes it to `:173` `score(bm25_rank, hit, project, repo, self._recency_days, branch, query)`, and `scripts/agent/memory/scoring.py:49-56` `score()` never reads it.

The SQL path is the proof it is inert: `retriever.py:124` builds the query through `_build_search_query(fts_query, repo, branch, session_id)` (`:129-152`), whose parameters come from `_build_query_params(fts_query, self._fts_limit, repo, branch, session_id)`. `project` is absent from that signature, from the `WHERE` clauses (`repo_filter`, `branch_filter`, `exclusion`), and from the parameter tuple.

Extraction chain (two hops, then dropped):
1. `scripts/agent/memory/ingestion.py:61` `MemoryIngestionService.__init__(..., project: str = "", ...)`, stored at `:76`.
2. `scripts/agent/memory/ingestion.py:94-102` passes `project=self._project` to `extract_memories`, whose signature accepts it at `scripts/agent/memory/extract.py:286` and never uses it (`rg -n "project" scripts/agent/memory/extract.py` returns that one line).

The data model has no place for it:
- `EpisodicEvent` carries `repository: str = ""` and `branch: str = ""` (`scripts/agent/memory/models.py:55-56`) and no `project` field; `rg -n "project" scripts/agent/memory/models.py` returns nothing.
- The episodic table definition contains no `project` column (`rg -n "project" scripts/db/schema_sql.py` returns nothing), so there is no column to filter on and no column `SELECT m.*` could return.
- `scripts/agent/memory/scoring.py:67-70` states it plainly: "`project` has no canonical field to compare against, so it stays only as the argument the caller passes; the canonical context factor reads repository and branch."
- The context factor implements only the two real fields: `scoring.py:87-91` compares `event.branch == branch` and `event.repository == repo`.

The suite locks the inertness rather than the behavior:
- `tests/agent/memory/test_memory_retriever.py:384-387` `test_project_contributes_no_canonical_context`, comment at `:385`: "The canonical event shape has no project field, so the argument matches nothing." It asserts the score is unchanged when `project="proj"` is passed.

Public surface that advertises it:
- `registry/manifests/memory_api.yaml:90` `signature: def extract_memories(history, session_id, turn_id, project, repo, branch, ...)` and `:177` `signature: def score(bm25_rank, hit, project, repo, recency_days, branch, query)`.
- Those signatures are rendered into `docs/23_agent/agent_11_04_memory-module-reference-generated.md:58` and `:75`, so the generated API reference lists `project` as a parameter of two public functions while no document explains what it is for (`rg -n "\bproject\b" docs/23_agent/agent_11_0*.md` matches only those two generated rows).

Contrast - the sibling arguments are live: `repo` reaches `event.repository` through the `WHERE` filter and the context factor, `branch` reaches `event.branch` the same way, and `session_id` reaches the exclusion clause. Only `project` has no destination.

## Problem
- Two public constructors and two public functions carry a parameter that cannot affect behavior, and the generated API reference presents it as part of the contract.
- A reader who sets `project` on a service (the natural way to scope memory to a workspace) gets silent scoping failure, while `repo` and `branch` beside it do scope.
- The inertness is enforced by a test (`test_memory_retriever.py:384-387`) that would fail if someone later wired it, so the test now protects the dead path rather than the live behavior.
- Six signatures must be carried through every future retrieval or extraction change, and every memory review re-derives that the argument goes nowhere.

## Reason for Change
- Architecture: an unused parameter in a public signature is a fake extension point; the repository treats single-source contracts as binding (`skills/DESIGN.md` Shared Vocabulary).
- Correctness risk: the asymmetry between `project` (inert) and `repo`/`branch` (live) is a plausible source of a future bug, because the naming invites treating the three as the same kind of filter.
- Maintenance: removing it deletes one argument from four call sites, one test whose only purpose is asserting inertness, and two manifest signatures.

## Implementation Intent
Preferred option - remove the parameter:
- Drop `project` from `MemoryInjectionService.__init__` (`injection.py:114`), `MemoryIngestionService.__init__` (`ingestion.py:61`), `HybridRetriever.search` (`retriever.py:284`), `FtsRetriever.search` (`retriever.py:115`), `FtsRetriever._fetch_hits` (`retriever.py:157`), `score()` (`scoring.py:52`), and `extract_memories` (`extract.py:286`), plus the forwarding lines `injection.py:201`, `retriever.py:126`, `retriever.py:173`, `ingestion.py:98`.
- Update `registry/manifests/memory_api.yaml:90,177` and regenerate `docs/23_agent/agent_11_04_memory-module-reference-generated.md` with `uv run python tools/generate_reference_table.py --manifests`.
- Delete `tests/agent/memory/test_memory_retriever.py:384-387` and every test that passes `project=` as a keyword (for example the same file's call at `:387`); do not keep a stub argument to preserve the signature.

Alternative - implement it:
- Add a `project` column to `episodic_events` (a schema change owned by `scripts/db/`, not by this issue, and it needs explicit approval and a migration), add it to `EpisodicEvent` (`models.py:55-56` neighborhood), add the `WHERE` filter in `_build_query_params`, and give the scoring context factor a documented project-match weight. The reviewer does not recommend this without a stated product need.

If the owner wants to keep the parameter as a reserved hook, it must at minimum be documented: the docstrings at `scoring.py:67-70` and the manifest signature are where a reservation is made visible.

## Target Files or Areas
- `scripts/agent/memory/injection.py` (`:114`, `:122`, `:201`)
- `scripts/agent/memory/ingestion.py` (`:61`, `:76`, `:98`)
- `scripts/agent/memory/retriever.py` (`:115`, `:126`, `:157`, `:173`, `:284`, `:295`)
- `scripts/agent/memory/scoring.py` (`:49-56`, `:67-70`, `:87-91`)
- `scripts/agent/memory/extract.py` (`:286`)
- `registry/manifests/memory_api.yaml` (`:90`, `:177`)
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` (`:58`, `:75`) - generated
- `tests/agent/memory/test_memory_retriever.py` (`:384-387`) and other `project=` call sites under `tests/agent/memory/`

## Required Changes
- Remove the parameter at all seven declaration sites and the four forwarding sites in one commit, or implement it end to end; leaving one hop carrying it is worse than today, because the docstring at `scoring.py:67-70` would no longer be the single place stating the inertness.
- Update the two manifest signatures and regenerate the generated reference table in the same commit, so the docs do not advertise a removed parameter.
- Rewrite the `score()` docstring to drop the "stays only as the argument the caller passes" sentence once the argument is gone.
- Keep `repo`, `branch`, and `session_id` behavior byte-identical: the removal must be provably no-op, which the existing `test_project_contributes_no_canonical_context` already demonstrates.

## Constraints
- Do not change `scripts/db/` schema in this issue. Adding a `project` column crosses into the DB layer and its migration and consistency tooling (`db/schema_sql.py`, `db/session_consistency.py`), which requires explicit owner approval; this issue's recommended option needs no schema change.
- Do not touch the scoring weights (`_RESOLUTION_BOOST`, `_RECURRENCE_BOOST`, `_CONTEXT_MATCH_BOOST`, `_RECENCY_MAX_BOOST`) or the repository/branch match rules; the context factor's behavior is out of scope.
- `project` is a keyword argument with a default at every site, so external keyword callers would break on removal; confirm no caller outside `scripts/agent/memory/` and `tests/agent/memory/` passes it before deleting (`rg -n "project=" scripts tests` currently matches only `test_memory_retriever.py:387`).
- `docs/` stays English, and `agent_11_04` must change only through regeneration, not by hand.
- `extract.py`, `models.py`, and `enums.py` are shared with `memrev009` and `memrev010`; land this removal in its own commit.

## Acceptance Criteria
- `rg -n "\bproject\b" scripts/agent/memory registry/manifests/memory_api.yaml docs/23_agent/agent_11_04_memory-module-reference-generated.md` returns no match.
- `uv run python tools/check_signatures.py` (or the signature gate the repository's validation toolchain reports for manifest drift) shows no mismatch between the `memory_api.yaml` signatures and the source.
- `uv run pytest tests/agent/memory -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green.
- No test asserts that a no-op argument is a no-op.

## Testing Expectations
- Before deleting, run the memory suite and confirm `test_project_contributes_no_canonical_context` passes; it is the characterization proof that removal changes no score.
- After deletion, mutation-check the sibling filters: perturb `repo` and `branch` handling and confirm `tests/agent/memory/test_memory_retriever.py` fails, so the removal did not quietly disable a real filter.
- Confirm `tests/agent/memory/test_memory_extract.py` and `test_memory_layer.py` stay green without passing `project=`, since both build the ingestion service and the extraction call.

## Documentation Impact
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` regenerates from `registry/manifests/memory_api.yaml` (`:90`, `:177`).
- No narrative docs page documents `project` today, so nothing else needs prose edits; if the reservation option is chosen instead, `docs/23_agent/agent_11_03_memory-module-reference.md` must state what `project` is reserved for.
- Applies under the `docs/00_index.md` task-scope mapping for the memory module-reference page only.

## Out of Scope
- Adding a `project` column to `episodic_events` and its migration, which is a DB-layer change requiring separate approval.
- The scoring formula's weights and the resolution/recurrence/context boosts, which are settled behavior.
- `repo`/`branch` semantics and the Repository Context mechanism, which are a separate subsystem (ADR-008 Decision Detail #24).
- `SourceType` and the retired dual-model vocabulary (`memrev010`), even though the retired model is the likely origin of the `project` concept.

## Dependencies
- Should land before the `memrev001` construction site: that issue was decided as Option A (wire) on 2026-12-15, so a real constructor call will appear and is the one place that could pass `project`; removing the parameter first avoids wiring an argument that gets deleted.
- `memrev009` may merge or move small memory modules; if it moves `scoring.py` or `extract.py`, order this removal first or in the same commit to avoid re-doing it.
- Shares `registry/manifests/memory_api.yaml` and the generated table with `memrev003` and `memrev010`; regenerate once per commit that changes the manifest.

## Unresolved Questions
- Whether `project` is a deliberate reservation for multi-project memory scoping or residue of the retired dual-model memory layout: `不明`. No docs page, ADR, or done issue names a project-scoping requirement.
- Whether the owner wants `episodic_events` to be scoped by project at all: `不明`. The current model scopes by repository and branch only. Production use (2026-12-15) may surface a real multi-project need (one `/opt/llm` memory shared across repositories); if so, the implement-it alternative becomes a product decision rather than a cleanup.
- Whether any external caller (for example a script under `scripts/` outside the memory package) is expected to construct these services with `project=`: `不明`; the repository scan finds no such caller today.

## AI Implementation Instruction
Delete bottom-up, not top-down: start at `scoring.py:52` and its call at `retriever.py:173`, then `_fetch_hits`, then `FtsRetriever.search`, then `HybridRetriever.search`, then the two service constructors and their forwarding lines, then `extract.py:286`. Run `uv run mypy scripts` after each removal so the unused-parameter chain surfaces as one clean sequence instead of scattered errors. Then update the manifest and regenerate the reference table. Do not add a `project` column, and do not keep the parameter with a "reserved" comment unless the owner explicitly chooses that option.

## Traceability
- Finding: parameter threaded through six layers with no destination in the data model or SQL.
- Evidence: `scripts/agent/memory/injection.py:114,122,201`; `scripts/agent/memory/ingestion.py:61,76,98`; `scripts/agent/memory/retriever.py:115,126,157,173,284,295`; `scripts/agent/memory/scoring.py:52,67-70,87-91`; `scripts/agent/memory/extract.py:286`; `scripts/agent/memory/models.py:55-56`; `scripts/db/schema_sql.py` (no `project` match); `registry/manifests/memory_api.yaml:90,177`; `docs/23_agent/agent_11_04_memory-module-reference-generated.md:58,75`; `tests/agent/memory/test_memory_retriever.py:384-387`.
- Related done work: `amem003` canonical episodic core (repository/branch scoping), `memc002` (canonical retrieval contracts).
- Related open issues: `memrev001`, `memrev009`, `memrev010`.
