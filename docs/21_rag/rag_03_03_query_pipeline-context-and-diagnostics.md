---
title: "RAG Query Pipeline Context and Diagnostics"
area: rag
tags:
  - pipeline-context
  - search-diagnostics
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_03_01_query_pipeline-overview.md
  - rag_04_dto-models-types.md
  - rag_05_01-configuration-reference.md
  - mcp_04_03_rag-pipeline-and-cicd.md
---


# RAG Query Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)
- Type Definitions → [rag_04_dto-models-types.md](rag_04_dto-models-types.md)

---

## 4. PipelineContext Dataclass (`scripts/rag/stage.py`)

Fields and defaults are defined in `scripts/rag/stage.py::PipelineContext`. Each
stage-populated field is written by a specific pipeline stage:

- `queries` — written by `MqeStage`
- `search_results` — written by `SearchStage`
- `merged` — written by `FusionStage`
- `reranked` — written by `RerankStage`
- `augment_result` — written by `AugmentStage`, read by `RagPipelineStageLifecycle.run()` and carried out of the stage loop as `PipelineRunResult.augment_result`, which `RagPipeline.augment_run()` consumes for the raw-chunk fallback
- `stage_results` — appended per stage by `RagPipelineStageLifecycle.run()` and by `AugmentRefiner` for the refiner record
- `search_diagnostics` — replaced by `SearchStage` with a new `SearchDiagnostics`
  object holding the per-run counters: embedding counters plus, for each retrieval
  leg, attempted, succeeded, failed and hit counts. A failure in one leg does not
  count against the other leg.

### 4.2 SearchDiagnostics (`scripts/rag/models_result.py`)

Field definitions: `SearchDiagnostics` in `scripts/rag/models_result.py` (summary in [rag_04_dto-models-types.md](rag_04_dto-models-types.md)). Its counters are per retrieval leg: `vector_errors` counts vector-leg failures and `fts_errors` counts FTS-leg failures only, so the two counters no longer share one number. Each leg also records attempted, succeeded and hit counts, and `degraded` is true when any embedding, vector or FTS error occurred.

### 4.3 Per-run result fields

`RagPipeline.augment_run()` returns an `AugmentRunResult` carrying the context text, the fetch result, per-stage timings and results, the `SearchDiagnostics` of the run, and the derived outcome (`scripts/rag/stage.py`). Each request reads its own result; the shared pipeline instance keeps no per-request state and no cumulative counter. Degradation is a `degraded` stage result: `disabled` (configured disablement) and `skipped` (a stage that could not run behind a failed stage) are not degradation.

> **Note:** The `POST /v1/call_tool` response of the rag-pipeline MCP server is the common `CallToolResponse`; the structured `selected_hits` field is pipeline-internal and is not exposed on any HTTP endpoint (see `mcp_04_03_rag-pipeline-and-cicd.md`).

`RagPipeline.run()` records one immutable `StageResult` (`stage_name`, `status`, `elapsed_seconds`, `fallback_reason`) per stage; `status` is one of the canonical statuses `success`, `degraded`, `skipped`, `disabled`, `failure`. `stage_name` carries the stage class name for the lifecycle-recorded stages and the single declared `RefinerStageName.REFINER` value for the refiner record, and the `timings` keys are the class names. Each stage reports its own status and reason, so several reasons survive the same run; `fallback_reason` is unset only for a `success` result, and a `skipped` result names the stage it could not depend on. A configured disablement is recorded as `disabled`, not as degradation. The full collection is returned in the run result and is also stored in `PipelineContext.stage_results` for debugging and inspection.

## Keywords

- pipeline-context
- search-diagnostics
- rag
