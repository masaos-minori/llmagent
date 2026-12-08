## Goal
- Give the RAG pipeline an explicit per-run outcome (`success`, `empty`, `degraded`, `failure`) with one immutable, canonical-status result per stage, so a backend outage can no longer read as "No relevant documents found", and derive service and MCP errors from the structured outcome.

## Priority
High

## Scope
- **In-Scope**: outcome and stage-status vocabulary in the RAG layer; typed per-stage results held in one immutable collection that includes the Refiner and Augment stages; per-retrieval-leg counters including `vector_errors`; service-boundary conversion of domain exceptions to `RagPipelineServiceError`; MCP `is_error` from the structured outcome; per-outcome stage, service, and MCP endpoint tests; documentation updates.
- **Out-of-Scope**: rerank validation and context boundaries (issue `20261125-093150_ragrem005_rag-rerank-context-trust.md`); changing public tool names or input schemas; changing the documented empty-result text.
- **Dependencies**: depends on the runtime configuration DTO plan; blocks the rerank context trust plan.
  - **Depends on**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md | phase all | the service boundary reads the same single immutable runtime configuration object that plan establishes; this plan waits for that plan.

## Background
Verified against the evidence revision `e1f441e4220edb2f322db9dc63819d84c816e23e`:

- Confirmed: `fmt_run_pipeline` returns `"(No relevant documents found in the knowledge base.)"` for any empty `augmented_text` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:222`), and each retrieval leg returns `[], True` on failure (`scripts/rag/stages/search.py:58-83`).
- Confirmed: the fallback reason is one shared slot, `ctx._fallback_reason` (`scripts/rag/stage.py:51`), overwritten by `mqe` and `rerank` (`scripts/rag/stages/mqe.py:43-53`, `scripts/rag/stages/rerank.py:59-69`), so only one reason survives a run.
- Confirmed: `PipelineStageName` has no `REFINER` member (`scripts/rag/enums.py:11-17`); the Refiner result is appended with the literal name `"Refiner"` (`scripts/rag/augment.py:105-111`).
- Confirmed in part: `AugmentStage.get_status` returns `fallback` only for no reranked results (`scripts/rag/stages/augment.py:43-48`); it never reflects the formatting outcome.
- Confirmed: `fts_errors` counts one per failed leg including vector-leg failures (`scripts/rag/stages/search.py:113`, `:120`); there is no `vector_errors` field (`scripts/rag/models_result.py:80`), and the module docstring states the single-counter design deliberately.
- Resolved this cycle (the issue left it unverified): a DB-open failure does not become an empty result on the MCP path — `RagPipeline.augment()` raises `RagPipelineError` (`scripts/rag/pipeline.py:196`), which `scripts/mcp_servers/dispatch.py` propagates for non-`ValueError` handler exceptions, so the documented tool-level `is_error` contract is bypassed (transport-level 500). Stage-level DB errors caught by `scripts/rag/stage_lifecycle.py:71-78` are recorded as `failure` per stage, after which the empty result reads as the empty-result text through the formatter.

## Problem
Normal zero-hit searches, supported degradation, and real failures are not distinguishable by callers or monitoring, and stage diagnostics lose information when two stages degrade in one run (`scripts/rag/diagnostics.py` reads the single surviving `fallback_reason` per `StageResult`).

## Reason for Change
Operators and the Agent need to tell an outage from "no hits"; error text built by the formatter cannot be used for monitoring. The per-stage structured results are also what the diagnostics snapshot and the MCP audit outcome read.

## Implementation Intent
Define outcomes `success`, `empty`, `degraded`, `failure` and per-stage results with canonical statuses (`success`, `degraded`, `skipped`, `disabled`, `failure`) held in one immutable collection that includes the Refiner and Augment stages. Derive service and MCP errors from the structured outcome; keep presentation text out of the decision. Implement the structured outcome before the service-boundary conversion; do not weaken existing fallbacks.

## Requirements
- `REQ-001`: Outcome model: `empty` only when at least one retrieval leg succeeded with zero hits; `degraded` when a supported fallback leaves usable results; `failure` when all legs fail or a non-recoverable stage fails; later dependent stages recorded as `skipped`.
- `REQ-002`: Replace the shared fallback slot with one immutable result per stage; configured disablement is `disabled`, not degradation.
- `REQ-003`: Add `vector_errors`; keep `fts_errors` FTS-specific; record attempted, succeeded, failed, and hit count per leg.
- `REQ-004`: Add `REFINER` to the stage enum and put Refiner and Augment results in the same collection with their real status.
- `REQ-005`: Convert domain exceptions to `RagPipelineServiceError` at the service boundary; MCP failures return `is_error=true`.
- `REQ-006`: Keep the documented empty-result text for real zero-hit searches.
- `REQ-007`: Keep the existing safe fallbacks (MQE, rerank) for degradation.
- `REQ-008`: Do not change public tool names or input schemas.
- `REQ-009`: Update the RAG pipeline, diagnostics, augment-stage, and error-handling documents for the outcome and stage-status vocabulary, and register the stage-status task mapping in the docs index.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 Implementation Target Files Validation passed at 20261206; all rows `Verified`; overlap check with other Frozen Plans: no shared target row).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/enums.py` | Add the pipeline-outcome enum and the canonical stage-status vocabulary; add `REFINER` to `PipelineStageName` | No outcome enum and no `REFINER` member exist (`scripts/rag/enums.py:11-17`) | REQ-001, REQ-004, AC-1 | Enum members read this cycle | `tests/rag/test_pipeline_outcomes.py` | Verified |
| `scripts/rag/stage.py` | Canonical `StageResult` status values; remove the `ctx._fallback_reason` shared slot; one result per stage recorded at creation time | The single slot is overwritten by MQE/rerank (`scripts/rag/stage.py:51`); the status Literal predates the canonical vocabulary (`:26-33`) | REQ-002, REQ-001, AC-1, AC-2 | `StageResult` TypedDict and `PipelineContext` read this cycle | `tests/rag/test_stage_lifecycle.py` | Verified |
| `scripts/rag/models_result.py` | Add `vector_errors` and per-leg attempted/succeeded/failed/hit counts to `SearchDiagnostics` | Only `fts_errors` exists and today counts vector-leg failures too (`scripts/rag/models_result.py:80`; `scripts/rag/stages/search.py:113`) | REQ-003, AC-3 | Dataclass read this cycle | `tests/rag/test_diagnostics.py` | Verified |
| `scripts/rag/stage_lifecycle.py` | Hold per-stage results in one immutable collection; record `skipped` for stages after a failed dependency; keep the per-stage exception catch as a `failure` result | The collection is a mutable list appended per stage; exception conversion at `:71-78` already produces `failure` but downstream stages continue with empty context | REQ-001, REQ-002, AC-1, AC-2 | `RagPipelineStageLifecycle` read this cycle | `tests/rag/test_stage_lifecycle.py` | Verified |
| `scripts/rag/stages/search.py` | Record the outcome per leg (attempted, succeeded, failed, hits) and count vector failures as `vector_errors`, not `fts_errors`; canonical `get_status` | The legs return `([], True)` and both failures increment `fts_errors` (`scripts/rag/stages/search.py:58-83`, `:113`, `:120`) | REQ-001, REQ-003, AC-1, AC-3 | Leg functions and counter loop read this cycle | `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `scripts/rag/stages/mqe.py` | Record the stage's own result with its reason instead of writing the shared slot; configured disablement is `disabled` | `ctx._fallback_reason` write at `:43-53`; `get_status` returns `fallback` for `use_mqe=False` | REQ-002, AC-2 | Stage read this cycle | `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `scripts/rag/stages/rerank.py` | Same per-stage result recording; `disabled` for `use_rerank=False`; keep the RRF fallback | Shared-slot write at `:59-69`; `get_status` returns `fallback` for disabled config | REQ-002, REQ-007, AC-2 | Stage read this cycle | `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `scripts/rag/stages/fusion.py` | Canonical status: `disabled` for `use_rrf=False` instead of `fallback` | `get_status` returns `fallback` for a configured disable (`scripts/rag/stages/fusion.py:24-30`) | REQ-002, AC-2 | Stage read this cycle | `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `scripts/rag/stages/augment.py` | Reflect the real formatting outcome in the stage status | Status is inferred from `ctx.reranked` emptiness only (`scripts/rag/stages/augment.py:43-48`) | REQ-001, REQ-004, AC-3 | Stage read this cycle | `tests/rag/test_rag_pipeline_stage.py` | Verified |
| `scripts/rag/augment.py` | Record the Refiner result in the same collection under the enum name with its real status | The result is appended with the literal `"Refiner"` name (`scripts/rag/augment.py:105-111`) | REQ-004, AC-3 | Refiner append read this cycle | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Verified |
| `scripts/rag/pipeline.py` | Derive the per-run outcome from the structured stage results; keep the DB-open `RagPipelineError` as a structured failure, not an empty result | `augment()` returns `""` for empty results and raises only for DB-open failure (`scripts/rag/pipeline.py:146-220`) | REQ-001, REQ-005, AC-1 | `augment()` body read this cycle | `tests/rag/test_pipeline_outcomes.py` | Verified |
| `scripts/rag/diagnostics.py` | Canonical status filter for the fallback counters (degraded, excluding `disabled`); per-leg counters in the snapshot | `to_dict` filters `status == "fallback"` (`scripts/rag/diagnostics.py:35`) and the refiner filter matches the literal name (`:41`) | REQ-002, REQ-003, REQ-004, AC-2, AC-3 | `to_dict` read this cycle | `tests/rag/test_diagnostics.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Empty-result text only when the outcome is `empty`; convert domain exceptions to `RagPipelineServiceError` at the service boundary | The formatter returns the presentation text for any empty `augmented_text` (`:222`) and no service-boundary conversion exists (`RagPipelineServiceError` appears only in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:30` and the server handler) | REQ-001, REQ-005, REQ-006, AC-1 | Formatter and dispatch table read this cycle | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | MCP tool failures return `is_error=true` from the structured outcome instead of raising to the transport | `dispatch_tool` raises non-`ValueError` handler exceptions (docstring at `scripts/mcp_servers/dispatch.py:431-436`), bypassing the documented tool-level `is_error` contract (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:75`) | REQ-005, AC-1 | `call_tool` and exception handler read this cycle | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `tests/rag/test_pipeline_outcomes.py` | Create: per-outcome stage-level and service-level tests, combined degradation, disabled stages, all-legs-failed failure | New outcome vocabulary has no stage-level test today | REQ-001, REQ-002, AC-1, AC-2 | New file | N/A: documentation or test row | Verified |
| `tests/rag/test_diagnostics.py` | Update the pinned snapshot key set and counters for the canonical statuses and per-leg fields | Lines 21-48 construct `SearchDiagnostics` and lines 175-176 pin the key set including `fallback_reasons` | REQ-002, REQ-003, AC-2, AC-3 | `tests/rag/test_diagnostics.py:21-48`, `:175-176` | N/A: documentation or test row | Verified |
| `tests/rag/test_stage_lifecycle.py` | Update status pins; add immutable-collection and skipped-stage assertions | Seven `"fallback"` pins in the file | REQ-001, REQ-002, AC-1, AC-2 | Grep this cycle | N/A: documentation or test row | Verified |
| `tests/rag/test_stage_observability.py` | Update status-vocabulary assertions | Three `"fallback"` pins | REQ-002, AC-2 | Grep this cycle | N/A: documentation or test row | Verified |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Update the pinned `"Refiner"` stage-name literals for the enum name and the degraded status | Four pins use the literal stage name and `fallback` status | REQ-004, AC-2, AC-3 | `tests/rag/test_pipeline_refiner_fallback_counters.py:64`, `:93`, `:122`, `:151` | N/A: documentation or test row | Verified |
| `tests/rag/test_rag_quality_regression.py` | Update status and stage-name pins | Three `"fallback"` pins and `stage_name="Refiner"` at `:263`, `:304`, `:345` | REQ-002, REQ-004, AC-2 | Grep this cycle | N/A: documentation or test row | Verified |
| `tests/rag/test_rag_pipeline_stage.py` | Update per-stage status assertions for `disabled`/`degraded` and the per-leg outcome | Four `"fallback"` pins, including disabled-config cases | REQ-001, REQ-002, AC-1, AC-2 | Grep this cycle | N/A: documentation or test row | Verified |
| `tests/rag/test_rag_pipeline.py` | Update the pinned `fallback_reasons` assertions; add per-outcome pipeline tests | `:397` and `:419` pin `fallback_reasons`, one for a disabled stage that must now read `disabled` | REQ-002, AC-2 | `tests/rag/test_rag_pipeline.py:397`, `:419` | N/A: documentation or test row | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Tests that the formatter returns the documented empty text only for `empty` and raises `RagPipelineServiceError` for failure outcomes | File already covers service dispatch outcomes; no per-outcome test exists | REQ-001, REQ-005, REQ-006, AC-1 | File identified by this cycle's scan | N/A: documentation or test row | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | MCP endpoint tests: `is_error=true` for failure outcomes; zero-hit search still 200 non-error text | File already covers `is_error` paths; no outcome-derived test exists | REQ-005, AC-1 | File identified by this cycle's scan | N/A: documentation or test row | Verified |
| `docs/21_rag/rag_03_01_query_pipeline-overview.md` | Document the outcome vocabulary and the per-run outcome derivation | `:55` documents `StageResult(stage_name="Refiner")` with `status="fallback"`; the task row "RAG pipeline modification" maps this doc | REQ-009, AC-4 | `docs/21_rag/rag_03_01_query_pipeline-overview.md:54-60` read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Document the canonical stage statuses and the updated snapshot keys | `:45` and `:51` pin the `fallback` status vocabulary and `fallback_reasons` key | REQ-009, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Document the Refiner stage under the enum name and the degraded counters | `:75`, `:101-102` pin the `fallback` status and `refiner_fallback_count` semantics | REQ-009, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Document the service-boundary conversion and the per-leg error counters | `:110` and `:126` describe the current error propagation and DB-open behavior | REQ-005, REQ-009, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Update the `StageResult` and `SearchDiagnostics` type descriptions for the new fields and statuses | The doc contains the status vocabulary claims | REQ-003, REQ-009, AC-4 | File identified by this cycle's scan; `rag_04` is mapped by the "RAG pipeline modification" task row | N/A: documentation row | Verified |
| `docs/00_index.md` | Add a "Document References by Task" row for the RAG pipeline stage-status and diagnostics task scope | No task row maps the diagnostics, augment-stage, or error-handling docs (`grep rag_03_03/rag_03_05` returned zero matches) | REQ-009, AC-4 | `docs/00_index.md` grep this cycle | N/A: documentation row | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of the `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dispatch.py` | `dispatch_tool` contract: non-`ValueError` handler exceptions raise for transport-level handling; the service boundary must convert before dispatch instead of relying on this path | REQ-005 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | `RagPipelineServiceError` definition (`:30`); the service boundary raises it, no new exception class is created | REQ-005 |
| `scripts/rag/exceptions.py` | `RagPipelineError` and `RagLayerError` hierarchy; the boundary maps domain exceptions without changing the classes | REQ-005 |
| `scripts/rag/types.py` | `PipelineCapture` and stage-facing types that consume stage results | REQ-002 |
| `scripts/mcp_servers/models.py` | `CallToolResponse` `is_error` field is the contract; no schema change (REQ-008) | REQ-005, REQ-008 |
| `docs/10_adr/adr_01_index.md` | ADR test citations for the RAG pipeline tests that pin current behavior; must stay consistent | REQ-001, REQ-002 |

## Acceptance Criteria
- AC-1: Zero-hit search returns the documented empty result; a single-leg failure with usable results is `degraded`; all legs failing is an MCP error (`is_error=true`); DB-open and unexpected stage errors never become an empty result (REQ-001, REQ-005, REQ-006).
- AC-2: MQE and rerank degradation reasons are both retained in one run; disabled stages are recorded as `disabled` and do not increment degradation counters (REQ-002).
- AC-3: Vector and FTS errors are observable separately; Augment status reflects its real outcome (REQ-003, REQ-004).
- AC-4: The RAG pipeline, context-and-diagnostics, augment-stages, error-handling, and DTO documents describe the outcome and stage-status vocabulary, and `docs/00_index.md` carries the stage-status task mapping row (REQ-009).

## Tests
- Stage-level and service-level tests for each outcome, combined degradation (MQE and rerank reasons retained together), and disabled stages in `tests/rag/test_pipeline_outcomes.py` (REQ-001, REQ-002, AC-1, AC-2).
- MCP endpoint tests for `is_error=true` on failure outcomes and the zero-hit non-error path in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` (REQ-005, AC-1).
- Update the pinned status, stage-name, and diagnostics-key assertions in `tests/rag/test_diagnostics.py`, `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_rag_pipeline.py` (REQ-002, REQ-003, REQ-004, AC-2, AC-3).
- Service-level formatter tests for the `empty`-only presentation text in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` (REQ-006, AC-1).
- Whole-suite run and changed-path gates per `rules/toolchain.md`.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task": the task "RAG pipeline modification" maps to `docs/21_rag/rag_03_01_query_pipeline-overview.md` (`:180`) and `docs/21_rag/rag_04_dto-models-types.md`, which carry the outcome-vocabulary and type claims (REQ-009, AC-4). The diagnostics, augment-stages, and error-handling docs carry pinned status claims (`:45`, `:51`, `:75`, `:101-102`, `:110`, `:126`) but have no task row, so the Plan adds one mapping row for the RAG stage-status and diagnostics task scope (REQ-009, AC-4). The MCP transport documents already define the tool-level `is_error=true` contract (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:75`); the code change brings the server into that documented contract, so those docs are not modified.

## Assumptions
- The stage-name change to the enum value (`refiner`, lowercase, consistent with existing `PipelineStageName` values) alters the observable stage-name string in the diagnostics snapshot; the consumer scan found exactly two consumers of the literal name (`scripts/rag/diagnostics.py:41` and the pinned tests), so both are target rows. If the maintainer requires the observable string to stay `Refiner`, the enum value choice is the single place to change.
- "Immutable result per stage" means each `StageResult` is created once per run and never mutated afterwards, held in a tuple collection; `StageResult` stays a `TypedDict` because the diagnostics snapshot consumes it through dict access (`scripts/rag/diagnostics.py:35-41`).
- `scripts/audit_store/events.py`, `scripts/agent/tool_approval.py`, and `scripts/agent/tool_audit.py` matched the consumer scan text pattern but carry their own `fallback_reason` fields for approval-preview semantics; they are not consumers of `StageResult` — `not affected`.
- No agent-side behavior is mapped to the empty-result text: the scan for the literal across `scripts/`, `tests/`, and `docs/` matched only `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, so the text is presentation-only and preserved unchanged (REQ-006).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether existing consumers parse `fallback_reasons` or the `"Refiner"` stage name (issue asked for a consumer scan before renaming) | None remaining: scan found `scripts/rag/diagnostics.py` (`fallback_reasons` key, `stage_name == "Refiner"` filter) plus pinned tests in `tests/rag/test_diagnostics.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_quality_regression.py` | Resolved this cycle; all consumers are target rows | False |
| UNK-02 | Whether the Agent maps the empty-result text to behavior | None remaining: literal scan matched only the formatter in `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Resolved this cycle; presentation-only, text preserved | False |
| UNK-03 | Whether a DB-open failure becomes an empty result in every path (issue marked it Not verified) | None remaining: `RagPipeline.augment()` raises `RagPipelineError` (`scripts/rag/pipeline.py:196`), which `dispatch_tool` propagates as a transport-level error; the docs already state this (`docs/21_rag/rag_03_01_query_pipeline-overview.md:60`, `docs/21_rag/rag_05_04-error-handling-reference.md:126`) | Resolved this cycle; the requirement is that the structured failure, not the presentation text, drives the MCP response | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/enums.py` | Modify | Importers across `scripts/rag/` and MCP server | 0 | High (80% single author) | not applicable (rsynced) |
| `scripts/rag/stage.py` | Modify | Consumers: `stage_lifecycle.py`, `pipeline.py`, `diagnostics.py`, each `scripts/rag/stages/` module, `tests/rag/test_stage_observability.py` imports the symbol to verify it is public | 0 | High (89% single author) | not applicable (rsynced) |
| `scripts/rag/models_result.py` | Modify | Additive with defaults; consumers: `diagnostics.py`, MCP service debug response | 3 | High (88% single author) | not applicable (rsynced) |
| `scripts/rag/stage_lifecycle.py` | Modify | Consumers: `pipeline.py`, `augment.py`; ADR-cited tests | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/stages/search.py` | Modify | Single pipeline consumer plus `tests/rag/test_rag_stages.py` | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/rag/stages/mqe.py` | Modify | Single pipeline consumer | 0 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/stages/rerank.py` | Modify | Single pipeline consumer | 0 | High (95% single author) | not applicable (rsynced) |
| `scripts/rag/stages/fusion.py` | Modify | Single pipeline consumer | 0 | High (93% single author) | not applicable (rsynced) |
| `scripts/rag/stages/augment.py` | Modify | Single pipeline consumer | 1 | High (93% single author) | not applicable (rsynced) |
| `scripts/rag/augment.py` | Modify | `pipeline.py` and `diagnostics.py` read the collection | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/pipeline.py` | Modify | Consumers: MCP service, agent `cmd_session.py` via `augment()`; observable status strings change for test pins only | 5 | High (98% single author) | not applicable (rsynced) |
| `scripts/rag/diagnostics.py` | Modify | Diagnostics snapshot consumers: MCP debug response, monitoring docs; `to_dict` is the only C-complexity function (17) | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify | MCP tool response for the Agent; audit outcome emission | 0 | High (90% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | MCP endpoint contract already documented as tool-level `is_error=true`; the change aligns code with the documented contract | 8 | High (96% single author) | not applicable (rsynced) |
| `tests/rag/test_pipeline_outcomes.py` | Create | Test-only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/test_diagnostics.py` | Modify | Test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_stage_lifecycle.py` | Modify | Test-only | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_stage_observability.py` | Modify | Test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify | Test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_quality_regression.py` | Modify | Test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline_stage.py` | Modify | Test-only | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline.py` | Modify | Test-only | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Modify | Test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | Test-only | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_01_query_pipeline-overview.md` | Modify | Docs consistency gates | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Modify | Docs consistency gates | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify | Docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | Docs consistency gates | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | Docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Docs index consistency checks | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification: the status vocabulary and diagnostics key set are consumed across the RAG layer, the MCP service, the agent command path, ADR-cited tests, and documentation claims, so full inspection was performed.

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — Outcome and status vocabularies**: a `PipelineOutcome` StrEnum (`success`, `empty`, `degraded`, `failure`) in `scripts/rag/enums.py` for the per-run outcome, and a canonical stage-status set (`success`, `degraded`, `skipped`, `disabled`, `failure`) replacing the current `Literal["success", "fallback", "failure"]`. `fallback` is retired: configured disablement maps to `disabled`, supported degradation to `degraded`. Alternative considered: keep `fallback` as an alias — rejected because the issue requires the canonical set and the pinned tests are target rows.
- **D2 — Refiner stage name**: add `REFINER = "refiner"` to `PipelineStageName`, matching the existing lowercase member values, and update the two literal-name consumers (`scripts/rag/diagnostics.py:41`, the pinned tests). Alternative considered: `REFINER = "Refiner"` to preserve the observable string — rejected for value consistency; the consumer scan confirms the full blast radius, so the choice is recorded here and reversible at one place.
- **D3 — Immutable per-stage result**: one `StageResult` created per stage per run, held in a tuple collection on the lifecycle; no mutation after creation. `StageResult` stays a `TypedDict` because the diagnostics snapshot and the MCP debug response consume dict access. Alternative considered: frozen dataclass — rejected to keep the dict-shaped consumers (diagnostics key set, test pins) source-compatible.
- **D4 — Outcome derivation single source**: the per-run outcome is derived once in `scripts/rag/pipeline.py` from the structured stage results (`failure` if all legs failed or a non-recoverable stage failed; `degraded` if a supported fallback left usable results; `empty` only when at least one leg succeeded with zero hits; otherwise `success`). `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` uses the outcome for the presentation decision, so text length never decides the outcome. Stages that cannot run because a dependency failed are recorded as `skipped`.
- **D5 — Service boundary**: domain exceptions (`RagPipelineError`, other `RagLayerError` subclasses) are converted to `RagPipelineServiceError` in the service dispatch handler, so the existing 503 handler and the tool-level `is_error=true` contract (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:75`) hold without new exception classes. The DB-open `RuntimeError` wrapper path in `scripts/rag/pipeline.py` keeps raising; the boundary catches and converts.
- **D6 — Per-leg counters**: `vector_errors` added to `SearchDiagnostics`; `fts_errors` becomes FTS-only. The deliberate single-counter design stated in the `scripts/rag/stages/search.py` docstring is superseded by this requirement; the docstring is updated with the plan's documentation row target scope (module docstrings are not a separate plan row; the change is inside `scripts/rag/stages/search.py`).

Consumer scan results (`tools/scan_change_consumers.py`):
- `StageResult`: candidates in `scripts/rag/stage_lifecycle.py`, `scripts/rag/pipeline.py`, `scripts/rag/diagnostics.py`, `scripts/rag/augment.py`, `scripts/rag/types.py`, `scripts/rag/stages/*`, plus ADR-cited tests (`tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_augment_integration.py`, `tests/rag/test_augment_refiner.py`); `test_stage_observability.py` imports the symbol explicitly. Target rows cover the pinned status assertions; the remaining test files assert stage behavior through `run()` and stay green if behavior is preserved.
- `fallback_reasons`: consumers are `scripts/rag/diagnostics.py` (target row) and pinned tests in `tests/rag/test_diagnostics.py` and `tests/rag/test_rag_pipeline.py` (target rows); `scripts/audit_store/events.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_audit.py` hold their own approval-preview field — `not affected`.
- `"Refiner"` stage name: consumers `scripts/rag/diagnostics.py` and the two pinned test files (target rows).
- Empty-result text: no consumer outside `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`; no agent behavior mapping (Assumptions).

Predictable fallout check:
- Module size: all Python targets far below the 32768 B gate (largest: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` 14944 B; RAG-layer targets 816-11000 B) — `not affected: no split row`.
- Skill size: no covered instruction file gains text — `not affected`.
- Pinned counts: status pins in six `tests/rag/` files (counts 7/4/4/3/3/1 this cycle), stage-name pins at `tests/rag/test_rag_quality_regression.py:263,304,345` and `tests/rag/test_pipeline_refiner_fallback_counters.py:64,93,122,151`, key-set pins at `tests/rag/test_diagnostics.py:175-176` — all target rows.
- Tool inventory / generated blocks: public tool names and input schemas unchanged (REQ-008) — `not affected`.
- Radon: all Python targets A except `scripts/rag/diagnostics.py` `to_dict` (C 17); the added per-leg counters grow that function slightly — keep within the existing dict-build pattern, no split required.

## Implementation steps
1. **Phase 1: Vocabularies and data shapes**
   - [ ] Add the outcome enum, canonical stage-status set, and `REFINER` member (REQ-001, REQ-004; `scripts/rag/enums.py`)
   - [ ] Canonical `StageResult` status values; remove the shared fallback slot (REQ-002; `scripts/rag/stage.py`)
   - [ ] Add `vector_errors` and per-leg counters to `SearchDiagnostics` (REQ-003; `scripts/rag/models_result.py`)
2. **Phase 2: Stage recording and outcome derivation**
   - [ ] Immutable per-run collection with `skipped` recording (REQ-001, REQ-002; `scripts/rag/stage_lifecycle.py`)
   - [ ] Per-leg outcome recording and `vector_errors` counting (REQ-001, REQ-003; `scripts/rag/stages/search.py`)
   - [ ] `disabled`/`degraded` statuses per stage (REQ-002; `scripts/rag/stages/mqe.py`)
   - [ ] `disabled`/`degraded` statuses per stage (REQ-002, REQ-007; `scripts/rag/stages/rerank.py`)
   - [ ] `disabled` status for configured disablement (REQ-002; `scripts/rag/stages/fusion.py`)
   - [ ] Real formatting outcome in the Augment stage status (REQ-001, REQ-004; `scripts/rag/stages/augment.py`)
   - [ ] Refiner result into the shared collection under the enum name (REQ-004; `scripts/rag/augment.py`)
   - [ ] Per-run outcome derivation from structured results (REQ-001; `scripts/rag/pipeline.py`)
   - [ ] Canonical status filters and per-leg counters in the snapshot (REQ-002, REQ-003, REQ-004; `scripts/rag/diagnostics.py`)
3. **Phase 3: Service and MCP boundary**
   - [ ] Presentation text decided by the outcome only; domain exceptions converted at the service boundary (REQ-001, REQ-005, REQ-006; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`)
   - [ ] `is_error=true` from the structured outcome (REQ-005; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`)
4. **Phase 4: Tests**
   - [ ] Create per-outcome, combined-degradation, and disabled-stage tests (REQ-001, REQ-002, AC-1, AC-2; `tests/rag/test_pipeline_outcomes.py`)
   - [ ] Update the pinned key set and counters (REQ-002, REQ-003; `tests/rag/test_diagnostics.py`)
   - [ ] Update status pins and add immutable-collection assertions (REQ-001, REQ-002; `tests/rag/test_stage_lifecycle.py`)
   - [ ] Update status-vocabulary assertions (REQ-002; `tests/rag/test_stage_observability.py`)
   - [ ] Update stage-name and status pins (REQ-004; `tests/rag/test_pipeline_refiner_fallback_counters.py`)
   - [ ] Update status and stage-name pins (REQ-002, REQ-004; `tests/rag/test_rag_quality_regression.py`)
   - [ ] Update per-stage status assertions (REQ-001, REQ-002; `tests/rag/test_rag_pipeline_stage.py`)
   - [ ] Update `fallback_reasons` pins and add pipeline outcome tests (REQ-002; `tests/rag/test_rag_pipeline.py`)
   - [ ] Formatter outcome tests for `empty`-only text and boundary conversion (REQ-005, REQ-006; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`)
   - [ ] MCP endpoint `is_error` tests per outcome (REQ-005; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`)
5. **Phase 5: Documentation, deployment verification, and gates**
   - [ ] Update the pipeline overview for the outcome vocabulary (REQ-009; `docs/21_rag/rag_03_01_query_pipeline-overview.md`)
   - [ ] Update the context-and-diagnostics doc for statuses and keys (REQ-009; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`)
   - [ ] Update the augment-stages doc for the Refiner stage (REQ-009; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`)
   - [ ] Update the error-handling reference for the boundary conversion and leg counters (REQ-005, REQ-009; `docs/21_rag/rag_05_04-error-handling-reference.md`)
   - [ ] Update the DTO/type descriptions (REQ-003, REQ-009; `docs/21_rag/rag_04_dto-models-types.md`)
   - [ ] Add the stage-status task mapping row (REQ-009; `docs/00_index.md`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path; deployment check: `deploy.sh` copies scripts to `/opt/llm/scripts/` with no entry or service change (REQ-008)

### Release units
**Unit**: canonical stage-status vocabulary with its pinned-test remapping | **Phases**: 1, 2, 4 | **Reason**: retiring the `fallback` status breaks the six status-pin test files, the stage-name pins, and the docs consistency claims simultaneously; the pins, the vocabulary, and the docs must land as one unit.

**Unit**: service-boundary outcome-derived response | **Phases**: 3, 4 | **Reason**: the formatter text decision and the exception conversion must land with the MCP endpoint `is_error` tests together; the service depends on the Phase 2 outcome derivation.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/` layer | Unit, per outcome and per leg | `uv run pytest tests/rag/test_pipeline_outcomes.py tests/rag/test_diagnostics.py tests/rag/test_stage_lifecycle.py tests/rag/test_stage_observability.py` | Pass |
| `scripts/rag/` pins | Unit, updated pins | `uv run pytest tests/rag/test_rag_pipeline_stage.py tests/rag/test_rag_pipeline.py tests/rag/test_rag_quality_regression.py tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_rag_stages.py tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py` | Pass; unmodified consumers stay green |
| `scripts/mcp_servers/rag_pipeline/` | Unit + endpoint tests (this module is omitted from the coverage config; validation relies on targeted tests + diff-cover) | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Pass |
| `docs/*.md` rows | Docs consistency gates | `uv run python tools/run_validation_gates.py` (docs checkers) | Pass |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines |

Coverage baseline (single full-suite run recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; this cycle's Python targets — `scripts/rag/` total 94%; per target: `scripts/rag/stage.py` 100%, `scripts/rag/stage_lifecycle.py` 100%, `scripts/rag/enums.py` 100%, `scripts/rag/models_result.py` 100%, `scripts/rag/diagnostics.py` 100%, `scripts/rag/stages/search.py` 100%, `scripts/rag/stages/mqe.py` 100%, `scripts/rag/stages/fusion.py` 100%, `scripts/rag/stages/rerank.py` 100%, `scripts/rag/stages/augment.py` 88% (miss 47-49), `scripts/rag/pipeline.py` 88% (miss 100, 179, 199, 212-220), `scripts/rag/augment.py` 77% (miss 58, 89-118); `scripts/mcp_servers/rag_pipeline/` files are omitted from the coverage config (`pyproject.toml [tool.coverage.run]`). The run reported 17651 passed, 4 skipped, 1 failed; the failure (`tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, `/memory` not registered) is pre-existing and unrelated to this Plan's scope. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%.

## Risks
- **Risk**: Retiring the `fallback` status value changes observable diagnostic output that docs, ADR-cited tests, and possibly monitoring read → **Mitigation**: the consumer scan enumerated every pinned consumer; all are target rows in one release unit; docs rows updated in the same pass.
- **Risk**: The `REFINER = "refiner"` value choice changes the stage-name string that `scripts/rag/diagnostics.py:41` filters on → **Mitigation**: the filter uses the enum member, not a literal; the choice is recorded in Design D2 as a single-place decision pending maintainer preference.
- **Risk**: The service-boundary exception conversion changes HTTP semantics for callers that currently see transport-level 500s for RAG failures → **Mitigation**: the documented MCP contract already defines tool-level `is_error=true`; the change aligns code with it; endpoint tests cover both paths.
- **Risk**: `StageResult` immutability is a convention (TypedDict cannot be frozen), so a stage could mutate its own result → **Mitigation**: results are created at recording time in the lifecycle and stages return reasons through their return values, not mutation; the lifecycle test asserts the collection shape.
- **Risk**: The `fts_errors` semantics change (vector failures no longer counted there) could mislead existing monitoring that reads the single counter → **Mitigation**: recorded in Assumptions/D6; docs and the module docstring are updated in the same plan.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Vocabularies and data shapes | Completed | — | 20261209-081944 | rows 1-3 |
| 2 | Phase 2: Stage recording and outcome derivation | Completed | — | 20261209-081944 | rows 4-12 |
| 3 | Phase 3: Service and MCP boundary | Completed | — | 20261209-081944 | rows 13-14 |
| 4 | Phase 4: Tests | Completed | — | 20261209-081944 | rows 15-24 |
| 5 | Phase 5: Documentation, deployment verification, and gates | Completed | — | 20261209-081944 | rows 25-31 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-153418_01_scripts_rag_enums.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-153418_02_scripts_rag_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-153418_03_scripts_rag_models_result.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-153418_04_scripts_rag_stage_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_05_scripts_rag_stages_search.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_06_scripts_rag_stages_mqe.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_07_scripts_rag_stages_rerank.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_08_scripts_rag_stages_fusion.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_09_scripts_rag_stages_augment.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_10_scripts_rag_augment.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_11_scripts_rag_pipeline.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_12_scripts_rag_diagnostics.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-153418_13_scripts_mcp_servers_rag_pipeline_rag_pipeline_service.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-153418_14_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-153418_15_tests_rag_test_pipeline_outcomes.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-153418_16_tests_rag_test_diagnostics.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-153418_17_tests_rag_test_stage_lifecycle.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-153418_18_tests_rag_test_stage_observability.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-153418_20_tests_rag_test_rag_quality_regression.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-153418_21_tests_rag_test_rag_pipeline_stage.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-153418_22_tests_rag_test_rag_pipeline.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-153418_25_docs_21_rag_rag_03_01_query_pipeline-overview.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-153418_26_docs_21_rag_rag_03_03_query_pipeline-context-and-diagnostics.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-153418_27_docs_21_rag_rag_03_05_query_pipeline-augment-stages.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-153418_28_docs_21_rag_rag_05_04-error-handling-reference.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-153418_29_docs_21_rag_rag_04_dto-models-types.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-153418_30_docs_00_index.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093149_ragrem004_rag-pipeline-outcomes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-201136
- **Evidence revision**: 1ed1c4723595dd556f60a995be265aceac17f3b9
- **Related target files**: `scripts/rag/enums.py`, `scripts/rag/stage.py`, `scripts/rag/models_result.py`, `scripts/rag/stage_lifecycle.py`, `scripts/rag/stages/search.py`, `scripts/rag/stages/mqe.py`, `scripts/rag/stages/rerank.py`, `scripts/rag/stages/fusion.py`, `scripts/rag/stages/augment.py`, `scripts/rag/augment.py`, `scripts/rag/pipeline.py`, `scripts/rag/diagnostics.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_diagnostics.py`, `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_rag_pipeline.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `docs/21_rag/rag_03_01_query_pipeline-overview.md`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/00_index.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (outcome model); Implementation Intent (outcome vocabulary) | `scripts/rag/enums.py` | 1 | AC-1 | `tests/rag/test_pipeline_outcomes.py` | Explicit in issue |
| REQ-004 | Required Changes (add REFINER to the stage enum); Background (confirmed): no REFINER member (`scripts/rag/enums.py:11-17`) | `scripts/rag/enums.py` | 1 | AC-1 | `tests/rag/test_pipeline_outcomes.py` | Explicit in issue |
| REQ-002 | Required Changes (replace the shared fallback slot); Background (confirmed): `ctx._fallback_reason` (`scripts/rag/stage.py:51`) | `scripts/rag/stage.py` | 1 | AC-1, AC-2 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-001 | Required Changes (later dependent stages recorded as `skipped`) | `scripts/rag/stage.py` | 1 | AC-1, AC-2 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-003 | Required Changes (add `vector_errors`, per-leg counts); Background (confirmed in part): no `vector_errors` (`scripts/rag/models_result.py:80`) | `scripts/rag/models_result.py` | 1 | AC-3 | `tests/rag/test_diagnostics.py` | Explicit in issue |
| REQ-001 | Required Changes (later dependent stages recorded as `skipped`) | `scripts/rag/stage_lifecycle.py` | 2 | AC-1, AC-2 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes (one immutable result per stage) | `scripts/rag/stage_lifecycle.py` | 2 | AC-1, AC-2 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-001 | Required Changes (`empty` only when a leg succeeded); Background (confirmed): legs return `[], True` on failure (`scripts/rag/stages/search.py:58-83`) | `scripts/rag/stages/search.py` | 2 | AC-1, AC-3 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-003 | Required Changes (`vector_errors`); Background (confirmed in part): per-failed-leg `fts_errors` (`scripts/rag/stages/search.py:113`) | `scripts/rag/stages/search.py` | 2 | AC-1, AC-3 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-002 | Required Changes (immutable result per stage); Background: shared-slot write (`scripts/rag/stages/mqe.py:43-53`) | `scripts/rag/stages/mqe.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-002 | Required Changes (immutable result per stage); Background: shared-slot write (`scripts/rag/stages/rerank.py:59-69`) | `scripts/rag/stages/rerank.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-007 | Constraints (keep the existing safe fallbacks for degradation) | `scripts/rag/stages/rerank.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-002 | Required Changes (configured disablement is `disabled`, not degradation); evidence: `get_status` returns `fallback` for `use_rrf=False` (`scripts/rag/stages/fusion.py:24-30`) | `scripts/rag/stages/fusion.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-001 | Required Changes (outcome model); Background (partly confirmed): `get_status` never reflects the formatting outcome (`scripts/rag/stages/augment.py:43-48`) | `scripts/rag/stages/augment.py` | 2 | AC-3 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-004 | Required Changes (Refiner and Augment results in the same collection with their real status) | `scripts/rag/stages/augment.py` | 2 | AC-3 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-004 | Required Changes (Refiner result in the collection under the enum name); Background (confirmed): literal `"Refiner"` append (`scripts/rag/augment.py:105-111`) | `scripts/rag/augment.py` | 2 | AC-3 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Explicit in issue |
| REQ-001 | Required Changes (outcome model); Implementation Intent (derive service and MCP errors from the structured outcome) | `scripts/rag/pipeline.py` | 2 | AC-1 | `tests/rag/test_pipeline_outcomes.py` | Explicit in issue |
| REQ-005 | Required Changes (service boundary); Unresolved Questions resolved this cycle: the Not-verified DB-open claim — `RagPipelineError` raises and propagates (`scripts/rag/pipeline.py:196`) | `scripts/rag/pipeline.py` | 2 | AC-1 | `tests/rag/test_pipeline_outcomes.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (degradation counters exclude `disabled`); evidence: `to_dict` filters `status == "fallback"` (`scripts/rag/diagnostics.py:35`) | `scripts/rag/diagnostics.py` | 2 | AC-2, AC-3 | `tests/rag/test_diagnostics.py` | Explicit in issue |
| REQ-003 | Required Changes (per-leg counters in the snapshot) | `scripts/rag/diagnostics.py` | 2 | AC-2, AC-3 | `tests/rag/test_diagnostics.py` | Explicit in issue |
| REQ-004 | Required Changes (same collection); Unresolved Questions consumer scan resolved this cycle: `stage_name == "Refiner"` filter (`scripts/rag/diagnostics.py:41`) | `scripts/rag/diagnostics.py` | 2 | AC-2, AC-3 | `tests/rag/test_diagnostics.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (outcome model); Background (confirmed): presentation text for any empty `augmented_text` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:222`) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-005 | Required Changes (convert domain exceptions to `RagPipelineServiceError` at the service boundary) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-006 | Constraints (keep the documented empty-result text for real zero-hit searches) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-005 | Required Changes (MCP failures return `is_error=true`) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 3 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-001 | Testing Expectations (stage-level and service-level tests for each outcome) | `tests/rag/test_pipeline_outcomes.py` | 4 | AC-1, AC-2 | `tests/rag/test_pipeline_outcomes.py` | Explicit in issue |
| REQ-002 | Testing Expectations (combined degradation and disabled stages) | `tests/rag/test_pipeline_outcomes.py` | 4 | AC-1, AC-2 | `tests/rag/test_pipeline_outcomes.py` | Explicit in issue |
| REQ-002 | Testing Expectations; pinned key set including `fallback_reasons` (`tests/rag/test_diagnostics.py:175-176`) | `tests/rag/test_diagnostics.py` | 4 | AC-2, AC-3 | `tests/rag/test_diagnostics.py` | Explicit in issue |
| REQ-003 | Testing Expectations; pins at `tests/rag/test_diagnostics.py:21-48` construct `SearchDiagnostics` | `tests/rag/test_diagnostics.py` | 4 | AC-2, AC-3 | `tests/rag/test_diagnostics.py` | Explicit in issue |
| REQ-001 | Testing Expectations (immutable-collection assertions) | `tests/rag/test_stage_lifecycle.py` | 4 | AC-1, AC-2 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-002 | Testing Expectations (status pins, seven in the file) | `tests/rag/test_stage_lifecycle.py` | 4 | AC-1, AC-2 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-002 | Testing Expectations (status pins) | `tests/rag/test_stage_observability.py` | 4 | AC-2 | `tests/rag/test_stage_observability.py` | Explicit in issue |
| REQ-004 | Testing Expectations; Unresolved Questions consumer scan resolved this cycle: `"Refiner"` pins at `tests/rag/test_pipeline_refiner_fallback_counters.py:64,93,122,151` | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 4 | AC-2, AC-3 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Confirmed by repository evidence |
| REQ-002 | Testing Expectations (status pins) | `tests/rag/test_rag_quality_regression.py` | 4 | AC-2 | `tests/rag/test_rag_quality_regression.py` | Explicit in issue |
| REQ-004 | Testing Expectations; consumer scan found the `stage_name="Refiner"` pins at `tests/rag/test_rag_quality_regression.py:263,304,345` | `tests/rag/test_rag_quality_regression.py` | 4 | AC-2 | `tests/rag/test_rag_quality_regression.py` | Confirmed by repository evidence |
| REQ-001 | Testing Expectations (per-leg outcome) | `tests/rag/test_rag_pipeline_stage.py` | 4 | AC-1, AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-002 | Testing Expectations (`disabled`/`degraded` pins) | `tests/rag/test_rag_pipeline_stage.py` | 4 | AC-1, AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Explicit in issue |
| REQ-002 | Testing Expectations; `fallback_reasons` pins at `tests/rag/test_rag_pipeline.py:397`, `:419`, one for a disabled stage | `tests/rag/test_rag_pipeline.py` | 4 | AC-2 | `tests/rag/test_rag_pipeline.py` | Explicit in issue |
| REQ-001 | Testing Expectations (service-level tests for each outcome) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 4 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-005 | Testing Expectations (service-level boundary-conversion tests) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 4 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-006 | Constraints + Testing Expectations (documented empty text only for `empty`) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 4 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-005 | Testing Expectations (MCP endpoint tests for `is_error`) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 4 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-009 | Documentation Impact (outcome and stage status vocabulary) | `docs/21_rag/rag_03_01_query_pipeline-overview.md` | 5 | AC-4 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact (outcome and stage status vocabulary) | `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | 5 | AC-4 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact (outcome and stage status vocabulary) | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | 5 | AC-4 | N/A | Explicit in issue |
| REQ-005 | Documentation Impact + Required Changes (service-boundary conversion) | `docs/21_rag/rag_05_04-error-handling-reference.md` | 5 | AC-4 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact (per-leg error counters) | `docs/21_rag/rag_05_04-error-handling-reference.md` | 5 | AC-4 | N/A | Explicit in issue |
| REQ-003 | Documentation Impact (type descriptions for the new fields and statuses) | `docs/21_rag/rag_04_dto-models-types.md` | 5 | AC-4 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact (outcome and stage status vocabulary) | `docs/21_rag/rag_04_dto-models-types.md` | 5 | AC-4 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact; repository evidence: `grep` for `rag_03_03`/`rag_03_05` task rows in `docs/00_index.md` returned zero matches; mapping row added | `docs/00_index.md` | 5 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-153418 -->
