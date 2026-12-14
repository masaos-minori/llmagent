# Four different catch policies classify one retrieval failure domain, two of them verbatim duplicates, and the class the docs tell callers to raise is never raised

## Priority
Medium

## Summary
Query-side failures in `scripts/rag/` are classified by four independently written catch policies with no shared definition: `scripts/rag/stages/search.py:60-66` and `:77-83` catch a verbatim-identical five-type tuple in the vector leg and the FTS leg; `scripts/rag/stage_lifecycle.py:91-97` catches a different five-type tuple around every stage; `scripts/rag/db_connection.py:65-66` catches `(sqlite3.OperationalError, sqlite3.DatabaseError)` and converts it to `RuntimeError`; `scripts/rag/pipeline_refiner.py:123-125` catches `(httpx.HTTPStatusError, httpx.RequestError, ValueError)` and converts it to a reason string. `scripts/rag/repository.py:183-186` documents the FTS contract as "Raises `sqlite3.OperationalError` on FTS syntax errors - callers must handle", and `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` tells callers to raise `SearchQueryError` - "use `SearchQueryError` for an unexecutable search query" - the class whose docstring names exactly that condition (`scripts/rag/exceptions.py:23-24`) and which no code ever raises (`rg -n "\bSearchQueryError\b" scripts tests` returns the declaration only; `piprev004` proposes deleting it). `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` states leg errors "are caught per leg within `SearchStage` and never propagated as exceptions to the caller", but neither leg tuple nor the lifecycle tuple covers `sqlite3.DatabaseError` or `TypeError`, so the documented "never propagated" guarantee is narrower than the code's actual coverage. This issue decides the retrieval-leg failure taxonomy: one declared set of leg-catchable exceptions, or an explicit statement that leg failures are diagnostics counters only and unclassified exceptions abort the run.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Policy 1 and 2 - the two retrieval legs (`scripts/rag/stages/search.py`):
- `_vector_leg` (`:53-68`) catches `sqlite3.OperationalError, RuntimeError, ValueError, OverflowError, struct.error` (`:60-66`), logs a warning, and returns `([], True)`.
- `_fts_leg` (`:70-85`) catches the same five types in the same order (`:77-83`) and returns `([], True)`.
- Both tuples are identical text; the failure they describe is the same (`repo.vector_search` / `repo.fts_search` on the same `SQLiteHelper` connection).
- Where those five types come from: `sqlite3.OperationalError` from `SQLiteHelper.fetchall` (`scripts/db/helper.py:593-600`, a plain `conn.execute(...).fetchall()` with no wrapping); `ValueError` from `RagScorer._validate_top_k` (`scripts/rag/repository.py:143-149`) and from `scripts/rag/utils.py::floats_to_blob` (`:150-167`, documented `ValueError`); `struct.error` from the same packing helper (`utils.py:164-167`).
- `OverflowError` in both tuples is a residual of a fixed bug, not a current path: `tests/rag/test_rag_utils.py:102-107` records "ragvec001: out-of-float32-range values previously escaped as OverflowError" and asserts `ValueError` instead, matching `scripts/rag/utils.py:157-161`'s documented raises. No query-side code documents raising `OverflowError` today.
- Types the tuples do not list but the same call path documents raising: `TypeError` (`scripts/rag/utils.py:157` "Raises TypeError if *values* is not a list") and `sqlite3.DatabaseError` and its non-`OperationalError` subclasses (`InterfaceError`, `DataError`), which the rag layer catches elsewhere (`scripts/rag/db_connection.py:65`, `scripts/rag/ingestion/document_manager.py:136`, `scripts/rag/ingestion/http_fetcher.py:350-351`).
- The leg outcome is a counter, not an exception: `vector_errors`, `fts_errors` (`scripts/rag/stages/search.py:118,126`), stored in `SearchDiagnostics` (`scripts/rag/models_result.py:85-124`), and surfaced as `degraded` in diagnostics.

Policy 3 - the stage loop (`scripts/rag/stage_lifecycle.py:91-97`):
- `_run_stage` catches `RuntimeError, sqlite3.OperationalError, httpx.HTTPStatusError, httpx.RequestError, TimeoutError` and turns them into `StageStatus.FAILURE` plus the exception text as `fallback_reason` (`:98`, `:104`).
- That tuple omits `ValueError`, `struct.error`, `OverflowError`, `TypeError`, and `sqlite3.DatabaseError`, i.e. three of the five types the leg handlers deliberately catch, and the two types the rag layer catches at its other DB boundaries.
- `sqlite3.OperationalError` appears in the lifecycle tuple because `fts_search` can raise it (`repository.py:186`); `RerankStage` re-raises nothing (`scripts/rag/stages/rerank.py:64-69` catches `RagRerankError` itself), and `MqeStage` relies on `llm_client` wrapping HTTP failures as `RagExpansionError` (`scripts/rag/llm_client.py:170`, `scripts/rag/stages/mqe.py:10`).
- Note that `RagExpansionError`, `RagRerankError`, and `RagPipelineError` are `RagLayerError` subclasses, so they are not caught by the lifecycle tuple either; they propagate past `lifecycle.run()` to the service boundary catch (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:19,202`).

Policy 4 - the DB boundary (`scripts/rag/db_connection.py:65-66`, `scripts/rag/pipeline.py:230-232`):
- `RagDatabaseConnection.__enter__` catches `(sqlite3.OperationalError, sqlite3.DatabaseError)` and re-raises `RuntimeError("DB open failed (RAG unavailable): ...")`; `RagPipeline.augment()` catches `RuntimeError` and re-raises `RagPipelineError`. The DB layer itself wraps nothing (`scripts/db/helper.py:593-600`).

Policy 5 - the refiner (`scripts/rag/pipeline_refiner.py:123-125`):
- catches `(httpx.HTTPStatusError, httpx.RequestError, ValueError)` and returns `RefineResult(text=None, reason=f"refiner_exception: {e}")`, which `scripts/rag/diagnostics.py:51-54` later counts by string prefix.

The dead name the docs still instruct raising:
- `scripts/rag/exceptions.py:23-24` - `class SearchQueryError(RagLayerError, ValueError)` with docstring "Raised when a search query cannot be executed."
- References: 1 in `scripts/` (the declaration), 0 in `tests/`. No raise site, no catch site.
- `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` names it as a live sibling of `ChunkFormatError` and instructs: "Raise each class only when its docstring condition applies - e.g., use `SearchQueryError` for an unexecutable search query, not a malformed chunk document."
- `docs/21_rag/rag_05_04-error-handling-reference.md:138` documents the intended outcome of a leg failure as counters plus stage status (`vector_errors` / `fts_errors`, `all search legs failed`, `search leg failure`), i.e. the payload already has a taxonomy - it is just not expressed in code as a named set.
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` states the coverage claim explicitly: "Errors raised by the vector or BM25 retrieval legs - `sqlite3.OperationalError` / `RuntimeError`, plus packing failures (`ValueError`, `OverflowError`, `struct.error`) surfacing from the search path - are caught per leg within `SearchStage` and never propagated as exceptions to the caller." That sentence lists the two tuples' contents and nothing else, so the docs match the tuples but not the boundaries the rag layer acknowledges elsewhere (`db_connection.py:65`, `utils.py:157`).

Cross-layer consequence:
- Anything not caught by the leg tuples or the lifecycle tuple leaves `RagPipeline.run()` (`scripts/rag/pipeline.py:150-180`, `try`/`finally` only) and reaches the caller; the rag-pipeline MCP converts only `RagLayerError` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:19,202`), so a `TypeError` or `sqlite3.DatabaseError` escaping a leg becomes a transport-level failure rather than a degraded tool result.

Sibling reviews:
- `piprev004` deletes `SearchQueryError`, `EmbeddingSchemaError`, and `UnknownMetadataError` as unused names; that decision makes the docs sentence at `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` false unless it is edited in the same commit. `piprev004`'s Background currently states no `docs/21_rag/` page mentions these three classes, which is incorrect for `rag_05_04-error-handling-reference.md:102-105`; that bullet needs correction, and this issue owns the docs sentence's replacement.
- The settled per-leg counter design is recorded in `docs/21_rag/rag_04_dto-models-types.md:91` and `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:43`; this issue does not reopen it.

## Problem
- Two identical five-type tuples in one function pair (`scripts/rag/stages/search.py:60-66`, `:77-83`) mean a new failure type in the retrieval path must be added twice, and forgetting one leg silently changes that leg's degradation behavior while the other keeps degrading.
- The lifecycle's tuple (`scripts/rag/stage_lifecycle.py:91-97`) is a second, different policy over the same call graph: a `ValueError` raised by a stage that is not wrapped by its own leg handler aborts the whole run instead of recording `StageStatus.FAILURE`, even though the lifecycle exists precisely to record stage outcomes.
- `sqlite3.DatabaseError` is caught at the rag layer's DB-open boundary (`scripts/rag/db_connection.py:65`) and at two ingestion boundaries (`scripts/rag/ingestion/document_manager.py:136`, `scripts/rag/ingestion/http_fetcher.py:350-351`) but at neither query-side boundary, so the same error family is treated as recoverable everywhere except during retrieval.
- The taxonomy the payload exposes (`StageStatus` + `fallback_reason` + `SearchDiagnostics` counters) has no code-level definition: the set of "leg-catchable" exceptions exists only as two literal tuples and three doc sentences.
- The docs actively instruct raising a class that is never raised (`docs/21_rag/rag_05_04-error-handling-reference.md:105`), so a contributor following the documented guidance would introduce a fourth behavior at the same call site.
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46`'s "never propagated as exceptions to the caller" is broader than the code's coverage, and no test asserts coverage for a non-`OperationalError` `sqlite3.DatabaseError` or a `TypeError` from the packing helper.

## Reason for Change
- Duplication: one failure domain should have one declared catch set.
- Boundary honesty: the guarantee in `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` must match what the code can actually catch, or be narrowed in the docs.
- Vocabulary ownership: `SearchQueryError` either names this condition in code or is deleted by `piprev004` and the docs stop naming it.

## Implementation Intent
One decision, two independent cleanups.

1. Independent cleanup - extract the shared leg catch set:
   - Define one module-level constant in `scripts/rag/stages/search.py` (for example `_LEG_ERRORS: tuple[type[BaseException], ...]`) and use it in both legs (`:60-66`, `:77-83`). No behavior change; the two tuples currently hold identical members, so behavior is byte-identical and characterization tests must not change.
   - Do not widen the set in this step.
2. Decision - what the taxonomy is:
   - Option A (recommended): state in code and docs that retrieval legs degrade only a declared set of exception types, and that anything else aborts the run by design. Then narrow `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` to name the set and name what escapes, and add a test that a `sqlite3.DatabaseError` raised by `fetchall` during a leg is not converted into a counter (recording today's behavior as behavior).
   - Option B: make degradation cover the whole `sqlite3` family by replacing `sqlite3.OperationalError` with `sqlite3.DatabaseError` in the leg set and in `scripts/rag/stage_lifecycle.py:91-97`, matching `scripts/rag/db_connection.py:65`. This widens production behavior: an error that currently aborts the run would become a degraded result with `vector_errors`/`fts_errors` and a `StageStatus.DEGRADED`/`FAILURE` record, so the owner must accept a payload-visible change and a decision about whether a corrupt-database run should still return `empty` results.
   - Option C: raise a named rag error instead of catching the sqlite family - i.e. have `RagScorer.fts_search`/`vector_search` wrap DB failures in `SearchQueryError` (or the `piprev004`-kept name) and let the legs catch that one name. This moves the policy into the repository module, which the docs currently describe as raising raw `sqlite3.OperationalError` (`scripts/rag/repository.py:186`), so the docs and every existing leg-catch test must change in the same commit. It also changes what `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202` sees.
   - Do not pick Option C by inference: it converts a documented raw-DB-error contract into a rag-error contract across a module boundary.
3. Independent cleanup - lifecycle coverage review:
   - Record which stage-raised exception types `scripts/rag/stage_lifecycle.py:91-97` is intended to catch, by listing each stage's documented raises: `MqeStage` (`RagExpansionError`, plus `TypeError`/`ValueError` deliberately unconverted per `scripts/rag/llm_client.py:144-145`), `SearchStage` (nothing, by leg design), `RerankStage` (nothing), `AugmentStage` (nothing). Then either add the missing types or state that stage-level rag errors are meant to reach the service boundary, which is what actually happens today for `RagExpansionError`.

## Target Files or Areas
- `scripts/rag/stages/search.py` (`:53-85`, `:94-96`, `:118,126`)
- `scripts/rag/stage_lifecycle.py` (`:85-106`, `:91-97`)
- `scripts/rag/repository.py` (`:143-149`, `:159-200`, `:183-186`)
- `scripts/rag/utils.py` (`:150-167`) - documented raise types, read-only unless Option C widens the leg set
- `scripts/rag/db_connection.py` (`:60-68`), `scripts/rag/pipeline.py` (`:228-232`) - the DB boundary that already owns one policy
- `scripts/rag/pipeline_refiner.py` (`:123-125`) - read-only evidence of policy 5
- `scripts/rag/exceptions.py` (`:23-24`) - owned by `piprev004`; this issue only decides whether a name replaces the catch tuples
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (`:19`, `:202`) - read-only evidence; any change here crosses the mcp_servers boundary and needs explicit owner approval
- `tests/rag/test_rag_stages.py` (the only file that injects leg failures via `vector_search.side_effect` / `fts_search.side_effect`), `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_diagnostics.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_utils.py` (`:102-107`)
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` (`:43`, `:46`), `docs/21_rag/rag_05_04-error-handling-reference.md` (`:101-116`, `:138`), `docs/21_rag/rag_04_dto-models-types.md` (`:91` - settled, do not restate)

## Required Changes
- The tuple extraction (step 1) must be provably behavior-preserving: the extracted constant's members must be listed in the test that covers each leg, and `git diff` for step 1 must touch only `scripts/rag/stages/search.py` and its tests.
- Under Option A the docs sentence at `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` must list the catch set and name what escapes it, replacing the unconditional "never propagated as exceptions to the caller".
- Under Option B or C the payload change must be recorded in `docs/21_rag/rag_05_04-error-handling-reference.md:138` in the same commit as the code change.
- The `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` raise-guidance paragraph must be edited in the same commit as whatever `piprev004` does with `SearchQueryError`, `EmbeddingSchemaError`, and `UnknownMetadataError`; leaving it as-is after deletion documents classes that no longer exist.
- `scripts/rag/repository.py:186`'s "Raises `sqlite3.OperationalError` on FTS syntax errors - callers must handle" must match whichever policy is chosen; under Option C it becomes a rag-error contract and the docstring must say so.
- `piprev004`'s Background claim that no `docs/21_rag/` page mentions the three dead exception classes is wrong (`docs/21_rag/rag_05_04-error-handling-reference.md:102-105`); correct that bullet before either issue is implemented.

## Constraints
- Do not change counter semantics in `SearchDiagnostics`: the per-leg counter design is settled by `docs/21_rag/rag_04_dto-models-types.md:91`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:43`, and `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`.
- Do not change `SQLiteHelper.fetchall` (`scripts/db/helper.py:593-600`): wrapping sqlite errors in the db layer is a cross-layer decision shared with agent, session, workflow, and ingestion paths and requires explicit owner approval.
- Do not change `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`'s `RagLayerError` catch (`:19`, `:202`) in this issue.
- Do not touch the refiner's reason strings (`refiner_exception: ...`, `scripts/rag/pipeline_refiner.py:125`, `scripts/rag/diagnostics.py:51-54`): the prefix match is pinned by `tests/rag/test_pipeline_refiner_fallback_counters.py`.
- Do not touch the ingestion catch tuples (`scripts/rag/ingestion/document_manager.py:136`, `scripts/rag/ingestion/http_fetcher.py:350-351`): they are the ingester/crawler review's scope.
- Keep `rag must not import from agent or mcp_servers` intact (`PYTHONPATH=scripts uv run lint-imports`).
- Do not delete `SearchQueryError` here; deletion is `piprev004`'s decision.

## Acceptance Criteria
- `rg -n "sqlite3.OperationalError" scripts/rag/stages/search.py` returns at most one match after step 1, and the extracted name is used by both legs.
- A test proves today's coverage boundary: an exception type outside the leg set (`sqlite3.DatabaseError` constructed directly, or `TypeError` from `scripts/rag/utils.py::floats_to_blob`) is not converted into a leg counter. Whichever option is chosen, that test states the resulting behavior - counted, or propagating by design.
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` no longer contains an unconditional "never propagated" claim unless a test proves the widened set covers it.
- `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` names only classes that exist and are raised, after coordination with `piprev004`.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` stay green.

## Testing Expectations
- Before editing, run the leg tests and record their count as the characterization baseline; step 1 must leave the count and every assertion unchanged (`git diff -- tests/` shows only the new coverage-boundary test).
- Add the coverage-boundary test described above for both legs, each asserting the counter does not move when the exception type is outside the set (`pytest.raises` for the propagating case).
- Add a test that both legs degrade for the same injected exception type, so the "two identical tuples must stay in sync" invariant is enforced by behavior rather than by review.
- Under Option B, extend `tests/rag/test_diagnostics.py` with a case where a `sqlite3.DatabaseError` produces `vector_errors`/`fts_errors` and a `degraded` payload, and confirm `derive_outcome` (`scripts/rag/pipeline.py:174-177`) classifies the run as documented in `docs/21_rag/rag_05_04-error-handling-reference.md:138`.
- Impact set: `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_stage_lifecycle.py tests/rag/test_diagnostics.py tests/rag/test_rag_pipeline.py tests/rag/test_pipeline_outcomes.py -q`.

## Documentation Impact
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46`: replace the coverage sentence with the declared catch set plus an explicit "and these types propagate". `:43` needs no change unless logging changes.
- `docs/21_rag/rag_05_04-error-handling-reference.md:101-105`: rewrite the raise-guidance paragraph to name only live classes, coordinated with `piprev004`. `:138`: record the final leg-failure taxonomy (and the payload change under Option B or C).
- `docs/21_rag/rag_04_dto-models-types.md`: no change; the counter design it records at `:91` stays.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_03_04` and `rag_05_04` pages.

## Out of Scope
- Deleting `SearchQueryError`, `EmbeddingSchemaError`, and `UnknownMetadataError` (`piprev004`).
- The `stage_name` vocabulary that `StageResult` records (`piprev010`).
- The cumulative cross-run counters (`piprev008`).
- The refiner's exception-to-string conversion design itself, and `tests/rag/test_pipeline_refiner_fallback_counters.py`'s expectations.
- Ingestion-layer catch policies and the `scripts/db/helper.py` error wrapping.
- Removing `OverflowError` from the leg tuples: this issue records it as a residual type from the pre-ragvec001 packing path (`tests/rag/test_rag_utils.py:102-107`) but does not decide its removal.

## Dependencies
- `piprev004` owns `SearchQueryError`'s deletion and the `docs/21_rag/rag_05_04` paragraph's correction; sequence this issue after it, or land the docs paragraph edit in `piprev004`'s commit and re-verify `scripts/rag/exceptions.py` line references afterward.
- `piprev010` also edits stage recording (`scripts/rag/stage_lifecycle.py`) for `stage_name` vocabulary; keep the two edits in separate commits and re-verify `:91-97` line numbers for the second.
- Option B or C changes what `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202` observes in practice; coordinate with the `mcpsrvrev*` batch if any of those issues touches the same catch.
- The db-layer catch policy (`scripts/db/helper.py:593-600`) is the shared dependency for Option B's rationale; it needs owner approval before being used as justification.

## Unresolved Questions
- Whether a `sqlite3.DatabaseError` that is not an `OperationalError` is reachable during query-side retrieval in practice (corrupt FTS index, missing `vec0` module, `InterfaceError`): `不明`. The rag layer treats the family as catchable at its open boundary (`scripts/rag/db_connection.py:65`) and at two ingestion boundaries, which suggests reachability, but no test or document records a query-side occurrence.
- Whether the owner prefers degradation to cover the whole sqlite family (Option B) or deliberately aborts on it (Option A): `不明`. This is a production-behavior decision about corrupt-database runs.
- Whether `RagExpansionError` escaping `scripts/rag/stage_lifecycle.py:91-97` is intended (the stage loop catches no `RagLayerError`), i.e. whether the lifecycle is meant to record LLM-failure stage status at all: `不明`. The `MqeStage` docstring at `scripts/rag/llm_client.py:144-145` shows a deliberate "config defect stays loud" choice, but nothing states the stage-status consequence.

## AI Implementation Instruction
Do step 1 alone first: extract the shared tuple in `scripts/rag/stages/search.py`, run `uv run pytest tests/rag/test_rag_stages.py -q`, and confirm the test count and assertions are unchanged. Then add the two coverage-boundary tests without changing any catch site, so the current propagation behavior is captured as a regression baseline. Then stop and report the test results to the owner and ask which option (A, B, or C) they want, because Option B changes whether a corrupt-database run returns degraded results or an error, and Option C rewrites the documented `repository.py:186` contract across a module boundary. Do not touch `scripts/rag/exceptions.py`, `scripts/db/helper.py`, or `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` in this issue.

## Traceability
- Finding: four separate catch policies over one retrieval failure domain, two of them verbatim duplicates, a documented raise-guidance sentence naming a class nothing raises, and a docs coverage claim wider than the tuples.
- Evidence: `scripts/rag/stages/search.py:53-85,94-96,118,126`; `scripts/rag/stage_lifecycle.py:85-106`; `scripts/rag/repository.py:143-149,159-200,183-186`; `scripts/rag/utils.py:150-167`; `scripts/rag/db_connection.py:60-68`; `scripts/rag/pipeline.py:228-232,150-180`; `scripts/rag/pipeline_refiner.py:123-125`; `scripts/rag/exceptions.py:23-24`; `scripts/rag/models_result.py:85-124`; `scripts/rag/stages/rerank.py:64-69`; `scripts/rag/stages/mqe.py:10`; `scripts/rag/llm_client.py:144-145,170`; `scripts/rag/ingestion/document_manager.py:136`; `scripts/rag/ingestion/http_fetcher.py:350-351`; `scripts/db/helper.py:593-600`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:19,202`; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:43,46`; `docs/21_rag/rag_05_04-error-handling-reference.md:101-116,138`; `docs/21_rag/rag_04_dto-models-types.md:91`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:43`; `tests/rag/test_rag_utils.py:102-107`; `tests/rag/test_rag_stages.py`.
- Related done work: `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`, `issues/done/20260825_config_validators_duplicate_range_checks_issue.md`.
- Related open issues: `piprev004`, `piprev008`, `piprev010`.
