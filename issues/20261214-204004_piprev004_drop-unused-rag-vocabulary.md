# Eleven declared names in the rag DTO, enum, and exception modules have no consumer while one docs page presents them as live

## Priority
High

## Summary
`scripts/rag/models_result.py`, `scripts/rag/models_data.py`, `scripts/rag/types.py`, `scripts/rag/enums.py`, and `scripts/rag/exceptions.py` declare 11 names that no file in `scripts/` or `tests/` imports, references, raises, or catches: five result DTOs, one data DTO plus `EmbeddingResponse`, one pipeline type, two enums, and three exception classes. `docs/21_rag/rag_04_dto-models-types.md` documents seven of them as part of the current data model, including the false claim that `ChunkRecord` is "used by query pipeline" (`:58-60`). One of the dead DTOs is the sole consumer of a dead enum (`ExpandedQuerySet.status: MqeStatus`), so the deletions cascade. This issue records the per-name evidence, the docs pages that must change, and the regression-guard convention the repository already uses for removed names.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14 with `rg -n "\b<Name>\b" scripts tests`.

Dead result DTOs (`scripts/rag/models_result.py`):
- `ExpandedQuerySet` (`:18-23`) - 0 references outside its own declaration.
- `RagSearchRequest` (`:34-39`) - 0 references in `scripts/`. Its only test matches are a guard against a *different* module: `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py:11-20` asserts `RagSearchRequest` does not exist in `mcp_servers.rag_pipeline.rag_pipeline_models`.
- `RagSearchResult` (`:42-48`) - 0 references. Its `context_str: str` field duplicates the raw-chunk block that `RagPipeline.augment()` returns as a plain `str` (`scripts/rag/pipeline.py:213-267`).
- `PipelineExecutionResult` (`:51-58`) - 0 references. Its `success`/`processed`/`failed` shape does not match `PipelineRunResult` (`scripts/rag/types.py:34-43`) or `PipelineOutcome` (`scripts/rag/enums.py:22-28`), both of which are live.
- `SearchDocsResult` (`:61-67`) - 0 references; its docstring says "Result of searching documents via the MDQ store", and `scripts/mcp_servers/mdq/` has its own models module (`scripts/mcp_servers/mdq/mdq_models.py`), so this is a leftover from a removed integration.

Dead data DTOs (`scripts/rag/models_data.py`):
- `EmbeddingResponse` (`:16-21`) - 0 references. Embeddings are returned as `list[float]` by `rag.llm_client.get_embedding` and validated through `shared.vector_validation.first_element_violation` (`scripts/rag/utils.py:15`).
- `ChunkRecord` (`:59-68`) - 0 references. The same-named `ChunkRecord` at `scripts/mcp_servers/mdq/mdq_models.py:60` is an unrelated `TypedDict`. Indexed chunks reach SQLite as `PreparedChunk` (`scripts/rag/models_data.py:71-81`), which is live (15 references in `scripts/`).

Dead pipeline type (`scripts/rag/types.py`):
- `RagQuery` (`:26-31`) - 0 references, including 0 in `tests/`. `PipelineContext.query` is a plain `str` (`scripts/rag/stage.py:44`) and `PipelineContext.queries` is `list[str]` (`:46`).

Dead enums (`scripts/rag/enums.py`):
- `HitKind` (`:41-47`) - 0 references. Hit kind is expressed structurally by the hit dataclass subclasses (`RawHit`, `MergedHit`, `RankedHit` in `scripts/shared/types.py`).
- `SearchBackend` (`:50-55`) - 0 references. The retrieval legs are named by `SearchDiagnostics` field names (`vector_*`, `fts_*`, `scripts/rag/models_result.py:84-102`) and by `fusion_mode` in diagnostics output (`scripts/rag/diagnostics.py:38`).
- `MqeStatus` (`:58-62`) - referenced only by `ExpandedQuerySet.status` (`scripts/rag/models_result.py:22`), so it becomes unreachable the moment that DTO is deleted. `MqeStage` records its outcome through `StageStatus` and a reason string instead (`scripts/rag/stages/mqe.py`).

Dead exception classes (`scripts/rag/exceptions.py`):
- `EmbeddingSchemaError` (`:15-16`) - never raised, never caught, 0 references. Embedding schema failures raise `ValueError` paths in `scripts/rag/llm_client.py` and are caught as `ValueError` / `httpx` errors in `scripts/rag/stages/search.py:58-70`.
- `SearchQueryError` (`:23-24`) - 0 references. FTS syntax failures propagate as `sqlite3.OperationalError` and are recorded in `SearchDiagnostics.fts_errors` (`scripts/rag/stages/search.py`).
- `UnknownMetadataError` (`:35-36`) - 0 references. Metadata failures raise `ChunkFormatError`, which is live (`scripts/rag/ingestion/pipeline_utils.py:83-100`).
- The rest of the hierarchy is live: `RagLayerError` is the service-boundary catch (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:19`, `:202`); `ChunkFormatError`, `PipelineValidationError`, `RagRerankError`, `RagExpansionError`, `RagPipelineError`, `TokenizationError`, and `IngestionFailureReason` all have raise or catch sites.

Documented as live:
- `docs/21_rag/rag_04_dto-models-types.md:29-30` "#### EmbeddingResponse - Response from Embedding API".
- `docs/21_rag/rag_04_dto-models-types.md:58-60` "#### ChunkRecord - Chunk with embedding vector (used by query pipeline)".
- `docs/21_rag/rag_04_dto-models-types.md:89` "The remaining result DTOs (`ExpandedQuerySet`, `SkipInfo`, `RagSearchRequest`, `RagSearchResult`, `PipelineExecutionResult`, `SearchDocsResult`)" - presents the four dead ones beside the live `SkipInfo`.
- `docs/21_rag/rag_04_dto-models-types.md:95` "**RagQuery** - A query with optional context".
- No `docs/21_rag/` page mentions `HitKind`, `SearchBackend`, or `MqeStatus`. The three dead exception classes are mentioned: `docs/21_rag/rag_05_04-error-handling-reference.md:102-105` lists `EmbeddingSchemaError`, `SearchQueryError`, and `UnknownMetadataError` as live siblings of `ChunkFormatError` and instructs "Raise each class only when its docstring condition applies - e.g., use `SearchQueryError` for an unexecutable search query".

Live sibling evidence (names this issue does not touch): `SkipInfo` (`scripts/rag/ingestion/pipeline_utils.py:21`, `:342`, `:346`), `SanitizeResult`, `SearchDiagnostics`, `ChunkDocument`, `CrawlDocument`, `PreparedChunk`, `ChunkSettings`, `TwoStageFetchResult`, `RagConfigImpl`, `PipelineRunResult`, `PipelineOutcome`, `PipelineStageName`, `StageStatus`.

Removal convention already in the repository:
- `tests/agent/test_rag_get_cfg.py:161-165` asserts `PipelineStageResult` is not reintroduced into `rag.types`.
- `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py:11-20` asserts `RagSearchRequest` is not reintroduced into the MCP models module.
- `scripts/rag/maintenance.py` and `scripts/rag/mcp/__init__.py` show that empty modules survive here only when a gate names them (`tests/rag/test_fts_sync.py:345-351` allowlists `scripts/rag/maintenance.py`); no such gate covers any name in this issue.

Generated-document coupling: `registry/manifests/` contains `agent_api.yaml` and `memory_api.yaml` but no rag symbol manifest, and `tools/generate_reference_table.py` provides `generate_agent_reference_table` (`:392`), `generate_eventbus_reference_table` (`:396`), `generate_memory_reference_table` (`:400`), and `generate_rag_config_table` (`:136`) - a config table, not a symbol table. So deleting these names touches no generated symbol document today.

## Problem
- 11 declared names carry docstrings that assert behavior ("used by query pipeline", "Result of searching documents via the MDQ store") that no code implements, so a reader designing a change plans against types that are never constructed.
- The dead DTOs sit next to live ones in the same modules: `models_result.py` holds 5 dead DTOs and 3 live ones, and `enums.py` holds 3 dead enums and 3 live ones, so the public surface of each module must be read name by name.
- `docs/21_rag/rag_04_dto-models-types.md` is the entry point for the RAG data model, and its enumeration at `:89` and `:95` is the fastest way for a new contributor to learn the model; it is currently wrong for four names.
- `MqeStatus` and `HitKind`/`SearchBackend` show the same failure mode twice: an enum was declared for a concept the code later expressed structurally (hit subclasses) or via diagnostics counters, and the enum was never removed.
- Left-in names are not neutral: `EmbeddingSchemaError` and `SearchQueryError` invite future raises that would bypass the existing catch sites (`scripts/rag/stages/search.py` leg handlers, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202`).

## Reason for Change
- Review conclusion: a public surface that is documented as live but has zero consumers is a maintenance liability larger than the lines it saves.
- Documentation accuracy: the DTO page is the canonical description of the RAG data model and must describe what the code actually constructs.
- Architecture: the rag layer's DTO modules should contain only the shapes that cross a real boundary (`PipelineRunResult`, `TwoStageFetchResult`, `StageResult`, `SearchDiagnostics`, `SanitizeResult`).

## Implementation Intent
Two decision groups; each name must land in exactly one.

Group 1 - delete (recommended for all 11 unless the owner declares a reservation):
- Delete `ExpandedQuerySet` and `SearchDocsResult` and `PipelineExecutionResult` and `RagSearchResult` and `RagSearchRequest` from `scripts/rag/models_result.py`, leaving `SkipInfo`, `SanitizeResult`, `SearchDiagnostics`.
- Delete `EmbeddingResponse` and `ChunkRecord` from `scripts/rag/models_data.py`.
- Delete `RagQuery` from `scripts/rag/types.py` and remove it from `__all__` (`:19-23`).
- Delete `HitKind`, `SearchBackend`, and `MqeStatus` from `scripts/rag/enums.py`, and remove the now-unneeded `from rag.enums import MqeStatus` import at `scripts/rag/models_result.py:12`.
- Delete `EmbeddingSchemaError`, `SearchQueryError`, `UnknownMetadataError` from `scripts/rag/exceptions.py`.
- Add a reintroduction guard per module, following `tests/agent/test_rag_get_cfg.py:161-165`: for example `test_dead_rag_dtos_not_reintroduced` asserting `not hasattr(rag.models_result, "SearchDocsResult")` and its siblings, and one asserting `not hasattr(rag.enums, "MqeStatus")`.

Group 2 - wire instead of delete (only with an owner decision that names the consumer):
- `SearchQueryError` could replace raw `sqlite3.OperationalError` handling at the FTS leg, and `EmbeddingSchemaError` could replace the `ValueError` path in the embedding client. Either one requires changing the catch sites in the same commit, plus a decision about whether `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202` may catch a name it does not currently see raised.

Do not keep names "for future use" without a document that says so; if the owner reserves any name, the reservation must be written into `docs/21_rag/rag_04_dto-models-types.md` next to the name.

## Target Files or Areas
- `scripts/rag/models_result.py` (`:12`, `:18-23`, `:34-39`, `:42-48`, `:51-58`, `:61-67`)
- `scripts/rag/models_data.py` (`:16-21`, `:59-68`)
- `scripts/rag/types.py` (`:19-23`, `:26-31`)
- `scripts/rag/enums.py` (`:41-47`, `:50-55`, `:58-62`)
- `scripts/rag/exceptions.py` (`:15-16`, `:23-24`, `:35-36`)
- `tests/rag/` new guard test (for example `tests/rag/test_removed_rag_names.py`, matching `tests/audit_store/test_removed_audit_names.py` and `tests/agent/test_rag_get_cfg.py:161-165`)
- `docs/21_rag/rag_04_dto-models-types.md` (`:29-30`, `:58-60`, `:89`, `:95`)

## Required Changes
- Deleting a whole class is a behavior-preserving change only if the consumer count stays zero after the deletion; re-run `rg -n "\b<Name>\b" scripts tests docs` after each group and confirm no new reference appears.
- Removing `ExpandedQuerySet` requires removing `from rag.enums import MqeStatus` (`scripts/rag/models_result.py:12`) in the same commit, otherwise `ruff` reports an unused import (F401) and `mypy` keeps a live dependency on a dead enum.
- `scripts/rag/models_data.py:12-13` imports `RagHit` under `if TYPE_CHECKING:` solely for `TwoStageFetchResult`; deleting `ChunkRecord` must not disturb that import.
- The `tools/check_docstrings_baseline.txt` rows are file-level (`rag/models_data.py` `:225`, `rag/models_result.py` `:226`, `rag/types.py` `:235`, `rag/enums.py` `:203`, `rag/exceptions.py` `:204`): deleting names does not change them, so this issue must not touch that file, and `tools/check_docstrings.py` must stay at its current baseline result.
- Add one guard test per affected module rather than one global test, so a future re-introduction fails with the module named.

## Constraints
- Do not touch live DTOs or their fields in this issue, including `TwoStageFetchResult.max_chunks_per_doc` (consumed at `scripts/rag/diagnostics.py:59-63` and `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:165-170`) and `SearchDiagnostics` counters, whose per-leg design is settled by `docs/21_rag/rag_04_dto-models-types.md:91`.
- Do not change `RagLayerError` or the service-boundary catch (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202`); removing three leaves must not change what the boundary catches.
- Do not rename `scripts/mcp_servers/mdq/mdq_models.py:60`'s `ChunkRecord` from this issue: it is a different type in a different layer.
- Do not merge modules in the same commit as these deletions; module consolidation is `piprev013`.
- Keep the `rag must not import from agent or mcp_servers` contract intact (`PYTHONPATH=scripts uv run lint-imports`).

## Acceptance Criteria
- `rg -n "\b(ExpandedQuerySet|RagSearchRequest|RagSearchResult|PipelineExecutionResult|SearchDocsResult|EmbeddingResponse|ChunkRecord|RagQuery|HitKind|SearchBackend|MqeStatus|EmbeddingSchemaError|SearchQueryError|UnknownMetadataError)\b" scripts/rag` returns no match, and the same pattern over `scripts/` returns at most `scripts/mcp_servers/mdq/mdq_models.py`'s own `ChunkRecord`.
- Each deleted name has a guard assertion in a test file under `tests/rag/`.
- `docs/21_rag/rag_04_dto-models-types.md` no longer lists any deleted name, and the "used by query pipeline" claim for `ChunkRecord` is gone rather than reworded.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` stay green, and `uv run python tools/check_docstrings.py` reports no new baseline entry.

## Testing Expectations
- Before deleting, record the consumer count for each name with `rg -c` output, and attach it to the commit message so the deletion is auditable.
- Add the reintroduction guards as dataclass/enum-level assertions (`hasattr` on the module) rather than import-error assertions, matching the existing convention.
- No existing test asserts behavior of the deleted names (verified: the only test matches for `RagSearchRequest` are the MCP-module guard at `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py:11-20`), so the test diff must be additions only; if any existing test turns out to import a deleted name, that test must be re-pointed at the live equivalent rather than deleted.
- Impact set: `uv run pytest tests/rag tests/mcp_servers/rag_pipeline tests/agent/test_rag_get_cfg.py -q`.

## Documentation Impact
- `docs/21_rag/rag_04_dto-models-types.md`: remove the `EmbeddingResponse` (`:29-30`) and `ChunkRecord` (`:58-60`) sections, correct the result-DTO enumeration at `:89` to the surviving `SkipInfo`, `SanitizeResult`, `SearchDiagnostics`, and remove the `RagQuery` entry at `:95`.
- `docs/21_rag/rag_04_dto-models-types.md` title (`:2`) lists the four modules; if a later merge consolidates them (`piprev013`), the title and the section headings change there, not here.
- `docs/21_rag/rag_05_04-error-handling-reference.md:101-105`: the paragraph names `EmbeddingSchemaError`, `SearchQueryError`, and `UnknownMetadataError` as live siblings of `ChunkFormatError` and instructs raising them by docstring condition; deleting the three classes must rewrite that paragraph in the same commit so it names only classes that exist and are raised. `piprev012` owns the replacement wording for the retrieval-query case.
- No other `docs/21_rag/` page names these symbols, and `docs/00_index.md`'s task-scope mapping applies to the `rag_04` and `rag_05_04` pages for this change.

## Out of Scope
- The unconsumed module-level retrieval functions in `scripts/rag/repository.py` (`piprev005`), which are live code with consumers in tests rather than declarations with zero consumers.
- The dead log-key constants and `cosine_sim` in `scripts/rag/utils.py` (`piprev006`).
- Module consolidation of the DTO and vocabulary modules (`piprev013`).
- The `rag_04` page's claim that `rag.models_config.*` are ingestion TOML DTOs (`piprev014`).
- The `PipelineStageName` enum's unused values (`piprev010`), which is a live enum with unused members rather than an unused enum.

## Dependencies
- `piprev013` (module merges) may move these modules; if `models_result.py`, `models_data.py`, `models_config.py`, or `types.py` merge, the guard tests must name the surviving module. Either order is acceptable, but the merge commit must not carry deletions of behavior.
- `piprev001` (AugmentStage output) and `piprev004` both edit `scripts/rag/types.py`; sequence as separate commits and re-verify line numbers before the second.
- `piprev014` edits the same docs page (`:89`, `:95` region and `:107`); land whichever first and re-verify line numbers.
- `piprev012` owns the retrieval-failure taxonomy and the replacement wording for the `docs/21_rag/rag_05_04-error-handling-reference.md:101-105` raise-guidance paragraph; whichever issue lands first must leave that paragraph naming only classes that exist, and the second must re-verify its line numbers.

## Unresolved Questions
- Whether any of the 11 names is deliberately reserved for a planned feature: `不明`. No `docs/21_rag/` page, ADR, or comment states a reservation for `HitKind`, `SearchBackend`, `MqeStatus`, `RagQuery`, or the dead DTOs.
- Whether the repository wants a rag symbol manifest (`registry/manifests/rag_api.yaml`) so that this class of drift is caught by a generator the way agent and memory names are: `不明`. `tools/generate_reference_table.py` currently has `generate_rag_config_table` (`:136`) but no rag symbol generator.
- Whether `SearchQueryError` / `EmbeddingSchemaError` were intended to replace the current `sqlite3.OperationalError` and `ValueError` handling at the retrieval legs: `不明`. No document states that direction.
- Whether `docs/21_rag/rag_04_dto-models-types.md` is allowed to describe a removed name in a "removed" section, or must omit it entirely: `不明`. Existing pages in this repository record removals inline (for example `:67-68` on the removed `rag_query_service_url` key), which suggests inline is acceptable.

## AI Implementation Instruction
Do this in four commits, one per module group: `models_result.py` plus the `MqeStatus` import removal; `models_data.py`; `types.py`; `enums.py` plus `exceptions.py`. Before each commit, run `rg -n "\b<Name>\b" scripts tests docs` and confirm the name appears only in its declaration and in `docs/21_rag/rag_04_dto-models-types.md`. After each commit run `uv run ruff check .`, `uv run mypy scripts`, and `uv run pytest tests/rag -q`. Add the reintroduction guard in the same commit as the deletion it guards. Do not delete a name whose reference count is not zero, and do not touch `tools/check_docstrings_baseline.txt`: these deletions do not change its file-level rows.

## Traceability
- Finding: unused declarations in the rag DTO, enum, type, and exception modules, documented as live.
- Evidence: `scripts/rag/models_result.py:12,18-23,34-39,42-48,51-58,61-67`; `scripts/rag/models_data.py:16-21,59-68`; `scripts/rag/types.py:19-23,26-31`; `scripts/rag/enums.py:41-47,50-55,58-62`; `scripts/rag/exceptions.py:15-16,23-24,35-36`; `scripts/rag/ingestion/pipeline_utils.py:21,342,346`; `scripts/rag/ingestion/pipeline_utils.py:83-100`; `scripts/rag/stages/search.py:58-70`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:19,202`; `scripts/mcp_servers/mdq/mdq_models.py:60`; `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py:11-20`; `tests/agent/test_rag_get_cfg.py:161-165`; `tools/check_docstrings_baseline.txt:203,204,225,226,235`; `tools/generate_reference_table.py:136,392,396,400`; `docs/21_rag/rag_04_dto-models-types.md:29-30,58-60,89,95`.
- Related done work: `ragrev00x` RAG review batch, `refactor_005`, `refactor_006` (RAG concern module merges), `memrev010` (the equivalent unused-vocabulary finding on the memory side).
- Related open issues: `piprev001`, `piprev005`, `piprev006`, `piprev010`, `piprev012`, `piprev013`, `piprev014`.
