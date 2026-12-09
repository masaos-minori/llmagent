## Goal

Correct the contract pins in `docs/21_rag/rag_04_dto-models-types.md`: the `TwoStageFetchResult` heading and
element-type claim, the canonical artifact-envelope note, and the `DocumentItem.title` type (REQ-001, REQ-004,
REQ-006, REQ-009).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/21_rag/rag_04_dto-models-types.md`: rewrite the `#### TwoStageFetchResult` heading and note (`:65-68`),
  rewrite the matching constraint bullet in `### Constraints Regarding Persistence, Search, and Compatibility`
  (`:82`), extend the envelope bullet in `### Key Fields for Design` (`:46`), and add one short
  `## rag_pipeline_models.py` section for the `DocumentItem` type pin.
- No other section of the document is edited, and no other document changes.

## Assumptions
- Rows 1-5 land first: the document must describe the post-change source. `TwoStageFetchResult.hits` is narrowed to
  `list[RagHit]` (REQ-003) and `DocumentItem.title` becomes `str | None` (REQ-004) before this document is
  rewritten, and the canonical envelope key set is `ENVELOPE_KEYS` in `scripts/rag/ingestion/pipeline_utils.py:34`.
- The HTTP-mode claim is stale in two places at HEAD `70d4833ce`: the note at `:66-68` ("`hits`'s element type
  differs by mode — `list[RagHit]` when in-process, `dict` when in HTTP mode") and the constraint bullet at `:82`
  ("The element type of `TwoStageFetchResult.hits` differs depending on the execution mode (`RagHit` vs `dict`)").
  HTTP mode is gone: `rag_query_service_url` is a removed key that `scripts/shared/config_validator.py:116` rejects
  at config load.
- The frozen row cites `:64`, `:67`, and `:81`; at HEAD the heading is at `:65`, the note spans `:66-68`, and the
  constraint bullet is at `:82`. The frozen row is not rewritten (Plan Freeze); the symbols are re-verified by name
  here, and the line drift is recorded in the Plan's Background and Risks.
- Finding recorded by Step 3a re-verification: this document has no section for
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` (its `##` sections at HEAD are `models_data.py`
  `:21`, `models_result.py` `:84`, `types.py` `:93`, `models_config.py` `:103`), and `DocumentItem` appears in no
  document in `docs/`. `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` documents the server that owns the DTO but is
  not a frozen row of this Plan. The in-scope response is the small section below; whether the DTO family should be
  documented under `docs/22_mcp` instead is a follow-up documentation-ownership question.
- `docs/00_index.md` maps the "RAG types / repository / LLM utils" task row to this document for REQ-001, REQ-004,
  and REQ-006 (read-only reference row of the Plan).
- The document is well inside `tools/check_docs_structure.py`'s `MAX_SIZE` of 65536 (`:41`).

## Design decisions
- Replace the mode-dependent claim with a plain statement of the element type instead of narrating the removed
  mode: the document is a contract pin, and a pin that explains a mode that no longer configures is the drift this
  Plan is fixing. The heading loses "HTTP" for the same reason.
- Name the envelope keys through the source constant (`ENVELOPE_KEYS` in
  `scripts/rag/ingestion/pipeline_utils.py`) rather than restating the four names as prose: the Plan's
  canonical-envelope design makes the constant the single source, and a checker (row 23) compares the writer and
  reader key sets against it.
- Add a two-bullet `## rag_pipeline_models.py` section rather than a stray bullet inside the `models_data.py`
  constraints list: that list speaks about `ChunkDocument` and `normalized_content`, and a `DocumentItem` note
  inside it would read as a `ChunkDocument` claim. The section stays short (the DTO family, the nullable `title`
  pin, the `minimum: 1`/`maximum: 200` count bounds that rows 9-10 pin).
- Keep the `ChunkDocument.title` bullet at `:43-46` unchanged: it describes JSON-input conversion (`title or ""`)
  at the reader boundary, which REQ-004 does not change.

## Alternatives considered
- Delete the `TwoStageFetchResult` section because HTTP mode is gone — rejected: the dataclass still exists in
  `scripts/rag/models_data.py` and is used by the in-process query pipeline; only the mode claim is wrong.
- Document `DocumentItem.title` in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` — rejected for this row: that
  file is not a frozen row, and editing a non-target file is out of scope; the frozen row names this document.
- Record the envelope note only in `docs/21_rag/rag_05_04-error-handling-reference.md` (row 31) — rejected: REQ-009
  requires the contract-pin doc for the DTO to state the envelope the readers validate, and the DTO doc is where a
  reader of `ChunkDocument.generation_id` (`:46`) looks.

## Implementation
### Target file
`docs/21_rag/rag_04_dto-models-types.md`
### Procedure
- Change the heading at `:65` from `#### TwoStageFetchResult — Result of HTTP RAG service call` to
  `#### TwoStageFetchResult — Result of the two-stage fetch`, and replace the note at `:66-68` with:
  `See \`TwoStageFetchResult\` in \`scripts/rag/models_data.py\` for exact fields. \`hits\` is
  \`list[RagHit]\`; the HTTP-mode variant of the element type was removed with the removed
  \`rag_query_service_url\` key, which \`scripts/shared/config_validator.py\` rejects at config load.`
- Replace the constraint bullet at `:82` with:
  `- The element type of \`TwoStageFetchResult.hits\` is \`RagHit\`; there is no second execution mode.`
- Extend the envelope bullet at `:46` so both artifact types state the canonical envelope, for example:
  `- \`ChunkDocument.generation_id\` (default \`""\`) carries the generation id read from the validated artifact
  envelope; both canonical readers validate the same four envelope keys declared as \`ENVELOPE_KEYS\` in
  \`scripts/rag/ingestion/pipeline_utils.py\` (\`schema_version\`, \`artifact_type\`, \`created_by\`,
  \`generation_id\`), and \`CrawlDocument\` has no envelope-derived field (its envelope is validated and not mapped).`
- Add one section after `## models_config.py` (`:103`) and before `## Keywords` (`:109`):

  ```
  ## rag_pipeline_models.py (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`)

  DTOs of the RAG pipeline MCP server, returned to tool callers rather than stored.

  - `DocumentItem.title` is `str | None`: the `documents.title` column is nullable and
    `scripts/rag/ingestion/document_manager.py` passes the stored value through without a default.
  - `RagPipelineConfig` carries only validated count parameters; the `rag_list_documents` tool schema states
    `minimum: 1` and `maximum: 200`, and an out-of-range value is rejected with a named-key `ValueError`.
  ```
- Add `rag pipeline DTO` to the `## Keywords` list if the list's existing shape is topic phrases; otherwise leave
  Keywords unchanged.
### Method
Three text replacements, one two-bullet section, one optional keyword line.
### Details
- Do not cite `issues/`, `plans/`, or `implementations/` `done/` paths, `REQ-NNN` identifiers, `**Resolved**:`
  bullets, or a `Traceability` heading in the document: `check_docs_quality.py` rejects those change-history forms
  in active documents (`docs/00_governance/governance_04_documentation-checks.md:41`).
- Keep the new section's `##` heading in the file's existing shape, `## <module>.py (\`<repo-relative path>\`)`, so
  the document's per-module structure stays uniform.
- Every module path inside the document stays repo-relative.

## Compatibility considerations
- `docs/` change: `tools/run_validation_gates.py` selects `check_docs_quality.py` and `check_docs_structure.py`, and
  `tools/check_docs_consistency.py --domain rag` covers the RAG docs' registered claims.
- The `TwoStageFetchResult` heading is referenced by document tables only through the file link, not by heading
  text; no cross-reference update is needed (verify with `grep -rn "TwoStageFetchResult" docs/` after the edit).
- `tools/check_docs_consistency.py`'s config-key checks read other RAG docs; this file's added `rag_query_service_url`
  mention names a removed key that `scripts/shared/config_validator.py` rejects, which is the state the checker
  expects.

## Security considerations
N/A: documentation-only change.

## Rollback considerations
Revert this file together with the source rows the pins describe (rows 1-5, 8): reverting the document alone would
re-introduce the contradiction the Plan exists to remove.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Structure | `uv run python tools/check_docs_structure.py docs/21_rag/rag_04_dto-models-types.md` | All checks passed |
| Quality | `uv run python tools/check_docs_quality.py` | no finding for this file |
| Domain consistency | `uv run python tools/check_docs_consistency.py --domain rag` | no finding for this file |
| Stale claim removed | `grep -n "in HTTP mode\|HTTP RAG service call\|RagHit\` vs \`dict" docs/21_rag/rag_04_dto-models-types.md` | no match |
| Pin present | `grep -n "DocumentItem.title" docs/21_rag/rag_04_dto-models-types.md` | one match naming `str \| None` |
| Cross-reference scan | `grep -rn "TwoStageFetchResult" docs/` | only this file names the heading |

## Completion criteria
- The document no longer states a mode-dependent `hits` element type in either place, and the heading matches the
  in-process-only behavior (AC-009).
- The canonical four-key envelope is stated once, sourced from `ENVELOPE_KEYS`.
- `DocumentItem.title` is documented as `str | None` with its source path (REQ-004, AC-009).
- `check_docs_structure.py`, `check_docs_quality.py`, and `check_docs_consistency.py --domain rag` pass on the file.

## Out of Scope
- `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` (not a frozen row; see Assumptions for the follow-up question).
- `docs/21_rag/rag_05_04-error-handling-reference.md` (row 31) and `docs/00_index.md` (read-only reference).
- `scripts/rag/models_data.py` and `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` (rows 1 and 8): the
  document follows them, never the reverse.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the TwoStageFetchResult heading and note | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |
| 2 | Rewrite the matching constraint bullet | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |
| 3 | Extend the envelope bullet | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |
| 4 | Add the rag_pipeline_models.py section | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |
| 5 | Run the three docs checks | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |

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
- **Requirement ID**: REQ-001 (stale doc claims), REQ-004 (`DocumentItem.title`), REQ-006 (canonical envelope),
  REQ-009 (contract-pin documentation)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`
