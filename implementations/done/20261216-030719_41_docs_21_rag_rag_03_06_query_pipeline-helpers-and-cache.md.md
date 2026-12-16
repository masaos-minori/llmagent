## Goal

- Retitle the `7.4 PipelineRunResult` heading so it names `scripts/rag/stage.py`, and rewrite the sentence that attributes the field definitions to `scripts/rag/types.py`, leaving the result_source statement and the cross-references intact (REQ-009).

## Scope

**Release unit**: pipeline in-process types merged

## Assumptions

- Verified at HEAD 146f02001: `:68` is `### 7.4 PipelineRunResult (`scripts/rag/types.py`)` and `:70` reads "Its fields are defined by the dataclass in `scripts/rag/types.py` (summary in [rag_04_dto-models-types.md](rag_04_dto-models-types.md)); the result origin (result_source ...)".
- Verified at HEAD 146f02001: `:64` carries the sanitization-invariant paragraph the Frozen `piprev002` Plan rewrote, which this Plan leaves untouched (Plan row evidence).
- `Gated`: `plans/done/20261215-070915_piprev001_augment-stage-output-unread.md` phase 10 - that Plan's helper and cache documentation added the result-origin statement in this same section, which the rewrite must keep
- `Gated`: `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md` phase 8 - that Plan recorded the sanitization invariant at `:64`, directly above this section
- `Gated`: `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md` phases 5, 6 - those Plans rewrote the expansion-capability and vector-helper sections of this page
- `Gated`: `plans/done/20261215-090628_piprev006_delete-dead-utils-vocabulary.md` phase 3 - that Plan deleted the unconsumed vector helper entry from this page
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 5 - that Plan stated the `rrf_k` owner, default, and range in this page's documentation
- The `rag_04_dto-models-types.md` cross-link in `:70` stays: that page is retitled by seq 20 in the same commit, so the link text and target remain valid (Plan rows 20, 41).

## Design decisions

- Move the module name in the heading and in the field-definition sentence, and keep the result_source origin statement `piprev001` added: the Plan's row states that the wording must keep that statement, which is the section's behavioral claim (Plan row evidence, AC-5).
- Land both changes in commit 4, the commit that moves the dataclass, so the page never describes `scripts/rag/types.py` as the field definition site after that module is gone (Plan Release unit 4 reason).

## Alternatives considered

- Delete this section and let `rag_04_dto-models-types.md` be the only description: rejected - this page carries the result_source origin statement, which the DTO page does not duplicate, and the Plan names it as the wording to preserve (Plan row evidence).
- Repoint the heading to `scripts/rag/models_result.py`: rejected - `PipelineRunResult` moves to `scripts/rag/stage.py` (seq 36), while `SearchDiagnostics` stays declared in `models_result.py` (Plan rows 36, 37).
- Rewrite the whole section to describe the seven fields inline: rejected - the DTO page owns the field summary, and duplicating it here is an unrelated documentation change.

## Implementation

### Target file
`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Procedure

1. Re-locate the `### 7.4 PipelineRunResult` heading and its following paragraph by content, after `piprev001` phase 10, `piprev002` phase 8, `piprev005` phases 5 and 6, `piprev006` phase 3, and `piprev007` phase 5 landed (Plan Phase 1).
2. Change the heading's module to `scripts/rag/stage.py` (Plan Phase 5, REQ-009).
3. Rewrite the sentence so the dataclass that defines the fields is `scripts/rag/stage.py::PipelineRunResult`, keeping the result_source clause and the `rag_04_dto-models-types.md` link (Plan Phase 5, REQ-009, AC-5).
4. Leave `:64`'s sanitization-invariant paragraph and every other section of the page unchanged (Plan row responsibility).
5. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` (Plan Validation plan).

### Method

- One heading edit and one sentence rewrite in one section; no other section, link, or keyword changes.

### Details

- Five closed Plans touched this page before this Plan, so the section's position and wording must be re-read rather than assumed from the recorded `:68` and `:70` (Plan Phase 1 re-location rule).
- The Plan writes the reference as `scripts/rag/stage.py::PipelineRunResult`, the module-and-symbol form the page already uses for other declarations (Plan row evidence).

## Compatibility considerations

- The page's keywords section and its cross-links to `rag_04_dto-models-types.md` (seq 20) and the diagnostics documentation must describe the same module in the same commit (Plan rows 20, 41).

## Security considerations

- No security property; the edit keeps the pipeline documentation truthful about where the return type is declared.

## Rollback considerations

- Reverting commit 4 restores the heading and sentence together with `scripts/rag/types.py` (Plan Release unit 4 reason).

## Validation plan

- `rg -n "scripts/rag/types.py" docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` returns no match, and the `7.4` heading names `scripts/rag/stage.py` (AC-5, AC-7).
- The result_source origin sentence and the `rag_04_dto-models-types.md` cross-link are present in `git diff`'s unchanged context, and `:64`'s sanitization paragraph is untouched (Plan row evidence).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain rag` are green (Plan Validation plan).

## Completion criteria

- The helper and cache page attributes `PipelineRunResult` to `scripts/rag/stage.py` in both the heading and the field-definition sentence, with the origin statement and cross-links intact (REQ-009; AC-5, AC-7).

## Out of Scope

- the sanitization-invariant paragraph `piprev002` owns; the expansion and vector-helper sections `piprev005` and `piprev006` own; the `rrf_k` wording `piprev007` owns; the DTO page's sections (seq 20).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the `7.4` heading and paragraph after the five gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | REQ-009 evidence executed in piprev013 commits dceb572f1 |
| 2 | Retitle the heading to `scripts/rag/stage.py` | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-5, AC-7 executed in piprev013 commits dceb572f1 |
| 3 | Rewrite the field-definition sentence, keeping the origin statement and cross-link | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-5, AC-7 executed in piprev013 commits dceb572f1 |
| 4 | Run the docs quality and rag docs consistency gates | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-7 executed in piprev013 commits dceb572f1 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-009
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

## Execution Result (2026-12-16)
- Verification at HEAD 287ba4fb4: the `### 7.4 PipelineRunResult` heading measured at `:66` and its body sentence at `:68` (plan-cited `:68,70`), because piprev007 and piprev009 added the `RagScorer` and config sentences above it; piprev001's origin wording is present in the sentence the plan says to keep.
- Executed in Commit 4 (dceb572f1): the heading and the 'Its fields are defined by the dataclass in' citation both name `scripts/rag/stage.py`; the `result_source` sentence, the cross-references to the DTO and diagnostics pages, and the `augment_result` clause are unchanged.
- Gates: `check_docs_quality.py` and `check_docs_consistency.py --domain rag` clean.
