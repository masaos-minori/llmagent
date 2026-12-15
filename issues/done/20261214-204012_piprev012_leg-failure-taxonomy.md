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

## Adversarial Verification (2026-12-15)
Verification method: read every cited site at HEAD `7f878cd0fedc9ddde8692dce62d4445a2361b2d0`, ran a temporary
probe test file (`tests/rag/test_tmp_probe_piprev012.py`, 8 tests, all passing, then deleted; `git status` for
`scripts/` and `tests/` is clean), and ran `rg` over `scripts tests docs tools`. Probe results are recorded as
measured behavior, not as inference. No production file was modified.

### Confirmed as written
- `scripts/rag/stages/search.py`: `_vector_leg` `:53-68` and `_fts_leg` `:70-85` catch verbatim-identical
  five-type tuples (`sqlite3.OperationalError, RuntimeError, ValueError, OverflowError, struct.error` at `:61-65`
  and `:78-82`), log a warning (`:67`, `:84`), and return `([], True)` (`:68`, `:85`). Counters accumulate at
  `:118` and `:126`. Leg docstrings (`:56`, `:73`) already claim "never raises past its leg".
- `scripts/rag/stage_lifecycle.py`: `except (` at `:91`, members at `:92-96` (`RuntimeError`,
  `sqlite3.OperationalError`, `httpx.HTTPStatusError`, `httpx.RequestError`, `TimeoutError`), `) as e:` at `:97`,
  warning at `:99`, `StageStatus.FAILURE` + `exc_msg` at `:104`. The tuple is a different five-type set from the
  legs. Downstream `SKIPPED` records with `dependency_failed:<stage class name>` are written at `:129-136`.
- `scripts/rag/db_connection.py:65-66` catches `(sqlite3.OperationalError, sqlite3.DatabaseError)` and re-raises
  `RuntimeError("DB open failed (RAG unavailable): ...")`.
- `scripts/rag/pipeline.py:230-232` is `except RuntimeError as e:` (the DB-open boundary) and
  `raise RagPipelineError(...)`; `RagPipeline.run()` (`:150-180`) has `try`/`finally` only - it catches nothing.
- `scripts/rag/pipeline_refiner.py:123-125` catches
  `(httpx.HTTPStatusError, httpx.RequestError, ValueError)` and returns
  `RefineResult(text=None, reason=f"refiner_exception: {e}")`; `scripts/rag/diagnostics.py:51-54` counts it by
  prefix.
- `scripts/rag/repository.py:183` is `def fts_search` and `:186` is the sentence
  "Raises sqlite3.OperationalError on FTS syntax errors - callers must handle." `_validate_top_k` raises
  `ValueError` at `:145-147`; `_execute_with_timing` (`:150-157`) calls `db.fetchall` at `:155` with no wrapping.
- `scripts/db/helper.py:593-600` is `fetchall` with no error wrapping; `_require_conn` raises
  `RuntimeError("DB not open - call open() first")` at `:166`, i.e. a closed DB during retrieval raises
  `RuntimeError` and is absorbed by the leg tuples as a counter.
- `scripts/rag/exceptions.py:23-24` is `SearchQueryError(RagLayerError, ValueError)` with docstring "Raised when
  a search query cannot be executed." References repo-wide: the declaration (`:23`) plus
  `docs/21_rag/rag_05_04-error-handling-reference.md:102,105`; 0 in `tests/`, 0 raise sites, 0 catch sites.
- Hierarchy measured by import: `RagLayerError(Exception)` base; `ValueError` subclasses are
  `EmbeddingSchemaError`, `SearchQueryError`, `ChunkFormatError`, `UnknownMetadataError`; `RuntimeError` subclasses
  are `PipelineValidationError`, `TokenizationError`; `RagRerankError`, `RagExpansionError`, `RagPipelineError`
  mix in no builtin type.
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` quotes the two tuples' contents and the unconditional
  "never propagated as exceptions to the caller" claim verbatim.
- `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` is the raise-guidance paragraph (`:102` names
  `EmbeddingSchemaError`, `PipelineValidationError`, `SearchQueryError`, `TokenizationError`,
  `UnknownMetadataError`; `:104-105` is the "use `SearchQueryError` for an unexecutable search query" sentence).
  `:138` is the "Retrieval leg failure" row (`vector_errors` / `fts_errors`, `all search legs failed`,
  `search leg failure`); `:139` is the "Cross-encoder failure" row.
- `tests/rag/test_rag_utils.py:102-107`: `test_huge_int_raises_value_error_not_overflow_error` (`:102-104`), the
  comment "out-of-float32-range values previously escaped as `OverflowError`" (`:106`), and
  `test_out_of_range_mid_list_raises_value_error` (`:107-109`). No query-side code documents raising
  `OverflowError` today; `struct.error` remains live (`utils.py:166-168` re-raises it).
- `tests/rag/test_rag_stages.py` is the only file in the repository that injects leg failures
  (`rg -l "vector_search\.side_effect|fts_search\.side_effect" tests scripts` -> that one file): 9 sites at
  `:215,314,340,456,486,489,521,595,671`, all `sqlite3.OperationalError` or `ValueError`.
- Baselines at HEAD: `uv run pytest tests/rag/test_rag_stages.py -q` collects 76 (18 `TestSearchStage`,
  9 `TestSearchDiagnostics`); `uv run pytest tests/rag/test_stage_lifecycle.py -q` collects 42; the issue's impact
  set (`test_rag_stages.py test_stage_lifecycle.py test_diagnostics.py test_rag_pipeline.py
  test_pipeline_outcomes.py`) collects 253.

### Corrections to the issue text
- `scripts/rag/stage_lifecycle.py:85-106` should be `:83-108` (`_run_stage` starts at `:83`). `:91-97` is correct.
- `scripts/rag/repository.py:143-149` should be `:143-148`. `scripts/rag/utils.py:150-167` should be `:151-168`
  (`floats_to_blob` starts at `:151`); `struct.error` is re-raised at `:167-168`, not `:164-167`.
  `utils.py:157` reads `Raises TypeError  if *values* is not a list.` with a double space in the source.
- `scripts/rag/models_result.py:85-124` should be `:85-122`: the file ends at line 122. `SearchDiagnostics` is the
  last class in the file (`to_dict()` keys end at `:122`).
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46` contains a second false claim the issue does not
  list: "the stage reports `fallback` only when no leg returned any hit". `SearchStage.get_status`
  (`scripts/rag/stages/search.py:158-167`) never returns `fallback`: it returns `StageStatus.FAILURE` with reason
  `all search legs failed` when `attempted > 0 and failed == attempted`, and `StageStatus.DEGRADED` with reason
  `search leg failure` when `failed > 0`. `fallback` is not a `StageStatus` member - it is the `StageResult` key
  `fallback_reason` (`scripts/rag/stage.py:30-34`) - and the condition is "every attempted leg failed", not "no
  leg returned a hit". `docs/21_rag/rag_05_04-error-handling-reference.md:138` states both the status names and
  the condition correctly, so the two pages contradict each other. Both claims in `:46` are in scope for this
  issue's docs edit.
- Background bullet 25 and Unresolved Question 3 are wrong as written: `RagExpansionError` and `RagRerankError` do
  not reach `scripts/rag/stage_lifecycle.py`. `MqeStage.run` catches `RagExpansionError` itself
  (`scripts/rag/stages/mqe.py:46-53`: falls back to `[ctx.query]`, records reason `mqe_exception`, `logger.info`),
  and `RerankStage.run` catches `RagRerankError` itself (`scripts/rag/stages/rerank.py:64-69`: falls back to
  `_rerank_fallback`, records reason `rerank_exception`). `RagPipelineError` is raised only at
  `scripts/rag/pipeline.py:232` (DB open), which is outside the lifecycle. So the lifecycle tuple never sees a
  rag-layer class today, and "the lifecycle catches no `RagLayerError`" has no live consequence.
  `scripts/rag/llm_client.py` does the conversion: `expand_queries` wraps
  `httpx.HTTPStatusError, httpx.RequestError, orjson.JSONDecodeError, MqeParseError, ValueError` into
  `RagExpansionError` at `:166-171`; the "config defect stays loud" choice is the prompt built outside the `try`
  (`:146-147`), and the docstring sentence is at `:140` (the issue cites `llm_client.py:144-145`).
- New finding, not in the issue: the lifecycle tuple has no reachable raiser in the current four-stage query
  pipeline. `MqeStage` and `RerankStage` convert their own rag-layer errors (above); `SearchStage` catches
  `sqlite3.OperationalError` and `RuntimeError` inside its legs (including `helper.py:166`'s "DB not open"), and
  embedding HTTP failures are captured by `asyncio.gather(..., return_exceptions=True)`
  (`scripts/rag/stages/search.py:93-95`) into `embed_failed` (`:108-113`); `FusionStage.run`
  (`scripts/rag/stages/fusion.py:31-39`) and `AugmentStage.run` (`scripts/rag/stages/augment.py:52-55`) touch
  neither DB nor HTTP. So `:91-97` is defensive coverage whose behavior is pinned by tests that inject synthetic
  stages: `tests/rag/test_stage_lifecycle.py::TestRunStageDirect::test_absorbed_exceptions_record_failure`
  (`:535-554`, parametrized over exactly the five tuple members, asserts `status == "failure"` and
  `fallback_reason == str(exc)`) and `test_unlisted_exception_propagates_without_result` (`:556-566`, asserts a
  `ValueError` outside the tuple propagates and records nothing). The issue's AC that a coverage-boundary test
  must exist is therefore already satisfied for the lifecycle layer; the missing tests are the two leg tests.
- The `ValueError`-conversion premise at Background bullet 16/23 is finer than stated: `scripts/rag/llm_prompts.py`
  raises `RagRerankError` for malformed rerank output (`:247,253,260,269,274,277`) and
  `scripts/rag/ingestion/chunk_splitter.py` raises `PipelineValidationError` (`:147,170-195`) - both on the
  ingestion/prompt side, not on the retrieval legs - so the leg tuples' `ValueError` entry is reachable only from
  `repository.py:145-147` and `utils.py::floats_to_blob`, both measured.
- Issue Required Changes bullet "correct `piprev004`'s Background claim before either issue is implemented" is
  already done: `issues/done/20261214-204004_piprev004_drop-unused-rag-vocabulary.md:42` records that
  `docs/21_rag/rag_05_04-error-handling-reference.md:102-105` mentions the three dead classes, and piprev004's
  Frozen plan (`plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` `REQ-010`) rewrites `:101-103` and
  replaces the `:104-105` guidance in the same commit as the deletion, explicitly "do not pre-empt the piprev012
  taxonomy decision". piprev012 must not re-edit `:101-105`; it sequences after piprev004 and owns `:138` (and the
  `:46` fix in the other page).
- Option B's premise is measured as unsound: `issubclass(sqlite3.OperationalError, sqlite3.DatabaseError)` is
  `True`, so `scripts/rag/db_connection.py:65`'s pair is redundant (`DatabaseError` alone covers
  `OperationalError`) and is not evidence of a whole-family policy. `issubclass(sqlite3.InterfaceError,
  sqlite3.DatabaseError)` is `False` while `DataError` is `True`, so widening the leg set to `DatabaseError`
  would not close the gap the issue names (`InterfaceError` is one of the two escape types the issue cites at
  Background bullet 18).
- Citation precision for Option B's test note: `derive_outcome` is defined at `scripts/rag/pipeline.py:52-77` (the
  issue's `pipeline.py:174-177` is the first call site, `:172-176`); the second derivation is at `:250-254`.

### Measured behavior (probe, reverted)
All eight probe assertions passed on HEAD before deletion.
- `sqlite3.DatabaseError("corrupt fts index")` injected into the vector leg: propagates out of `SearchStage.run`;
  no counter moves. Same for `sqlite3.InterfaceError` on the FTS leg and `TypeError("floats_to_blob: not a list")`
  on the vector leg. The docs' "never propagated" claim is therefore confirmed narrower than the code.
- `OverflowError` then `struct.error` injected on the vector leg across two queries: both counted
  (`vector_errors == 2`), i.e. the residual type in Out of Scope is still caught.
- A stand-in class `class _FakeRagValueError(RagLayerError, ValueError)` raised on the vector leg is caught and
  counted (`vector_errors == 1`, `fts_errors == 0`). This inverts the issue's Premise at Problem bullet 5 and at
  piprev004's Discussion: raising the documented `SearchQueryError` would not bypass the catch sites, it would be
  silently absorbed into a leg counter. That is a stronger argument for piprev004's deletion (REQ-007) and REQ-010's
  replacement sentence, and it means Option C would introduce no protection - only a rename that both legs already
  swallow.
- `RagExpansionError` raised on a leg propagates (it mixes in no builtin type), confirming Problem bullet 3's
  narrowness claim for the non-mixin rag-layer classes.
- Stage level: a stage raising `ValueError` aborts `RagPipelineStageLifecycle.run()` - `last_stage_results` stays
  empty, downstream stages never run - because `ValueError` is not in `:92-96`. A stage raising `RuntimeError`
  records `StageStatus.FAILURE` (log line confirmed at `scripts/rag/stage_lifecycle.py:99`) and records the
  remaining stages as `skipped` with `dependency_failed:<stage class name>` (`:129-136`), and the run completes.
- Boundary chain verified by reading: `pipeline.py` `run()` catches nothing; `rag_query`'s `except RuntimeError`
  (`:230`) converts only a DB-open failure; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202`
  converts only `RagLayerError`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:255-269`
  `_dispatch_rag_tool` converts only `RagPipelineServiceError`, and `:147-150` registers the handler for that class.
  So a `TypeError` or non-`OperationalError` `sqlite3.DatabaseError` from a leg is an unhandled transport failure,
  as the issue's Cross-layer consequence states.
- `docs/21_rag/rag_05_04-error-handling-reference.md:139` already documents the lifecycle tuple's contents and the
  `dependency_failed:<failed stage class name>` skip behavior, and it matches the probe measurement. The Problem
  bullet "the taxonomy ... has no code-level definition: ... only two literal tuples and three doc sentences"
  understates the docs: the stage-level half is documented at `:139` and test-pinned; what is missing is a named
  set for the legs and a written statement of what escapes them.

### Owner decision resolution
- Unresolved Question 1 (is a non-`OperationalError` `sqlite3.DatabaseError` reachable during retrieval): `不明`
  remains a fact - no test, log, or document records a query-side occurrence. What is now settled is that
  reachability cannot be used as justification for Option B, and that `InterfaceError` is outside `DatabaseError`.
- Unresolved Question 2 (degrade on the whole sqlite family, or abort deliberately): recommendation is
  **Option A**, with the evidence above. Option B converts a measured loud abort into silent degradation for an
  error class with no observed occurrence, changes `PipelineOutcome` from "exception escapes the boundary" to
  "degraded/empty payload", and changes what `rag_pipeline_service.py:202` observes in practice - which the issue's
  own Constraints forbid changing - while still leaving `InterfaceError` uncovered.
- Unresolved Question 3 (is a stage rag error meant to reach the lifecycle): resolved by measurement - no. Each
  stage converts its own rag-layer failure into a `DEGRADED` reason string. `scripts/rag/stage_lifecycle.py:91-97`
  is not edited by this issue; step 3 of the Implementation Intent becomes documentation only.

## Proposed Realization Approach
Decision: **Option A** (declared leg set, documented escape set, behavior locked by tests). Step 1 and step 2 are
independent cleanups and land in separate commits from the docs edit.

1. `scripts/rag/stages/search.py`: define one module-level `_LEG_ERRORS: tuple[type[BaseException], ...]` holding
   the five current members in their current order and use it in both legs (`:60-66`, `:77-83`). No member is
   added, removed, or reordered; `OverflowError` stays (Out of Scope). Change the leg docstrings' "never raises
   past its leg" to name `_LEG_ERRORS` so the claim is bounded by the constant. Expected `git diff`: this file
   only in this commit.
2. Tests in `tests/rag/test_rag_stages.py`, no catch-site change: (a) vector leg raises `sqlite3.DatabaseError`
   -> `pytest.raises` and `vector_errors`/`fts_errors` unchanged; (b) FTS leg raises `TypeError` -> same
   assertions on the FTS counters; (c) sync invariant: the same type (`sqlite3.OperationalError`) injected on both
   legs in one run moves both `vector_errors` and `fts_errors` by 1. Add one lifecycle-side assertion only if the
   existing `TestRunStageDirect` coverage is found lacking for `dependency_failed:` propagation; the probe
   measured it already works, so record it as verified rather than re-test it.
3. `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:46`: replace the coverage sentence with the named set
   plus an explicit escape list (`sqlite3.DatabaseError` that is not `OperationalError`, `InterfaceError`,
   `TypeError`, rag-layer classes that mix in no builtin type), and fix the status claim to `failure` /
   `all search legs failed` and `degraded` / `search leg failure` with the "every attempted leg failed"
   condition, matching `:138` of the error-handling page. Do not restate `docs/21_rag/rag_04_dto-models-types.md:91`.
4. `docs/21_rag/rag_05_04-error-handling-reference.md:138`: extend the "Retrieval leg failure" row with the
   declared catch set and the escape set, and add one sentence recording that `MqeStage` and `RerankStage`
   convert their own rag-layer errors before the lifecycle sees them (`mqe_exception`, `rerank_exception`), so the
   lifecycle tuple is the defensive net documented at `:139`. Sequenced after piprev004's `:101-105` edit in the
   same file.
5. Record-only follow-ups (no code change here, candidate issues): removing `OverflowError` from `_LEG_ERRORS`;
   collapsing the redundant `(sqlite3.OperationalError, sqlite3.DatabaseError)` pair at
   `scripts/rag/db_connection.py:65` and the two ingestion pairs; the `scripts/rag/utils.py:157` double space; and
   whether `tests/rag/test_rag_stages.py` should carry a guard that both legs reference the same constant.

## Traceability
- Finding: four separate catch policies over one retrieval failure domain, two of them verbatim duplicates, a documented raise-guidance sentence naming a class nothing raises, and a docs coverage claim wider than the tuples.
- Evidence: `scripts/rag/stages/search.py:53-85,94-96,118,126`; `scripts/rag/stage_lifecycle.py:85-106`; `scripts/rag/repository.py:143-149,159-200,183-186`; `scripts/rag/utils.py:150-167`; `scripts/rag/db_connection.py:60-68`; `scripts/rag/pipeline.py:228-232,150-180`; `scripts/rag/pipeline_refiner.py:123-125`; `scripts/rag/exceptions.py:23-24`; `scripts/rag/models_result.py:85-124`; `scripts/rag/stages/rerank.py:64-69`; `scripts/rag/stages/mqe.py:10`; `scripts/rag/llm_client.py:144-145,170`; `scripts/rag/ingestion/document_manager.py:136`; `scripts/rag/ingestion/http_fetcher.py:350-351`; `scripts/db/helper.py:593-600`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:19,202`; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:43,46`; `docs/21_rag/rag_05_04-error-handling-reference.md:101-116,138`; `docs/21_rag/rag_04_dto-models-types.md:91`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:43`; `tests/rag/test_rag_utils.py:102-107`; `tests/rag/test_rag_stages.py`; verification additions:
`scripts/rag/stages/mqe.py:46-53`; `scripts/rag/stages/rerank.py:64-69`; `scripts/rag/stages/fusion.py:31-39`;
`scripts/rag/stages/augment.py:52-55`; `scripts/rag/stage.py:30-34`; `scripts/rag/llm_client.py:140,146-147,166-171`;
`scripts/rag/llm_prompts.py:247-277`; `scripts/rag/ingestion/chunk_splitter.py:147,170-195`;
`scripts/rag/pipeline.py:52-77,172-176,230-232,250-254`; `scripts/db/helper.py:163-166,593-600`;
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:147-150,255-269`;
`tests/rag/test_stage_lifecycle.py:535-554,556-566`; `docs/21_rag/rag_05_04-error-handling-reference.md:139`.
- Related done work: `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`, `issues/done/20260825_config_validators_duplicate_range_checks_issue.md`.
- Related open issues: `piprev004`, `piprev008`, `piprev010`. Frozen-plan `Implementation Target Files` row
  overlaps measured against the Frozen plans under `plans/`:
  `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` (piprev005, piprev007, piprev011),
  `docs/21_rag/rag_05_04-error-handling-reference.md` (piprev004, piprev009),
  `scripts/rag/stage_lifecycle.py` (piprev001, piprev008, piprev011),
  `scripts/rag/stages/search.py` (piprev011), `tests/rag/test_rag_stages.py` (piprev007, piprev011).
