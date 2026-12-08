## Goal

Document the outcome vocabulary and the per-run outcome derivation (`REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

The pipeline overview page.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig`; the service boundary reads that one object. The startup-posture Plan (ragrem002) already added the lifespan gate and probes to the same server and service modules.
- Plan correction 2026-12-08: test rows no longer list themselves in Related Tests, so only three tests are companions (refiner counters of the augment procedure, service tests and endpoint tests of their code procedures); every other test file is its own procedure.
- Sequencing: the rerank-context-trust Plan (ragrem005) waits for this Plan; the contract-drift Plan (ragrem010) also waits and targets some of the same server and service files.
- Vocabulary decided by the Plan (D1 to D6) and used by every procedure of this Plan: `PipelineOutcome` StrEnum `success`, `empty`, `degraded`, `failure`; canonical stage statuses `success`, `degraded`, `skipped`, `disabled`, `failure` (the retired `fallback` status becomes `degraded`, or `disabled` for a configured disablement); `PipelineStageName.REFINER = "refiner"` replaces the literal `"Refiner"`; `StageResult` stays a `TypedDict` with `stage_name`, `status`, `elapsed_seconds`, `fallback_reason`; the shared `ctx._fallback_reason` slot is removed and each stage keeps its own reason; the per-run outcome is derived once in `pipeline.py` and exposed as `RagPipeline.last_outcome`.
- Written after the code procedures land so each statement matches the code.

## Design decisions

- Edit the statements named below; intent and constraints only, no code catalogs.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D6).

## Implementation
### Target file
`docs/21_rag/rag_03_01_query_pipeline-overview.md`

### Procedure
- Replace the `StageResult(stage_name="Refiner")` with `status="fallback"` statement (around lines 54-60) with the `refiner` stage name and the canonical statuses.
- Add the outcome definition: `success`, `empty` (a leg succeeded with zero hits), `degraded`, `failure`; DB-open failure is a failure, never an empty result.

### Method
- English text; `skills/DESIGN.md` docs content policy.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain rag`.

## Compatibility considerations

Documentation only.

## Security considerations

N/A: no new input handling.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The page matches the code and the checks pass.

## Out of Scope

- Rerank validation and context boundaries (ragrem005).
- Public tool names and input schemas; the documented empty-result text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-081816 | 20261209-081816 | Verified: the Refiner/fallback statement was at lines 54-56; the existing task-scope row already maps pipeline modification to this page. Done: refiner rows now read the refiner stage name with success/degraded, the per-run outcome section states the derivation order and the canonical statuses, and the DB-open paragraph records failure before raising. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261209-081816 | 20261209-081816 | check_docs_consistency.py --domain rag: no issues; run_validation_gates.py docs checkers pass. |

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
- **Requirement ID**: `REQ-009`
- **Source issue**: issues/20261125-093149_ragrem004_rag-pipeline-outcomes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-201136_ragrem004_rag-pipeline-outcomes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-153418
- **Related target files**: `docs/21_rag/rag_03_01_query_pipeline-overview.md`
