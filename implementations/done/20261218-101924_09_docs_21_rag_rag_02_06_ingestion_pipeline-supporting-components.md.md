## Goal

Add one intent-level sentence to `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` naming the single strict validation point and the failure-sidecar source, at the end of section `4.9.2` (REQ-007, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Corrected 20261218 during procedure generation (recorded in the plan's target row): the page today is `ETagManager` (`4.9`) + `config/ingester.toml` (`4.10`); it documents the freshness guard (`4.9.2`, `:62-80`) but contains no `FileRouter` sentence (`rg -i "filerouter|routing"` matches nothing), and the file is unchanged since the evidence revision `632771286`. The plan's frozen claim "the page documents FileRouter" was wrong; the row stays and the sentence is placed at the end of `4.9.2`, where stale-generation routing ("routed as a skip") is already discussed.
- `4.9.2` ends at `:80` before the `## 4.10` heading at `:82`.

## Design decisions
- Single sentence, intent-level: the strict chunk validation point is `read_chunk_json` reached through the run-scoped `ChunkReadCache`, and `FileRouter` writes the `.error.json` sidecar from that same cached read; no mechanics (keys, locks) documented here (owned by rag_02_07).

## Alternatives considered
- Move the row's content to rag_02_04 (which does document `FileRouter` routing statuses): rejected — rag_02_04's row (seq 08) already carries the stage-sequence edit; keeping one sentence here preserves the plan's frozen table and the sentence reads naturally after the skip-routing paragraph.

## Implementation
### Target file
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Procedure
- After the final paragraph of `4.9.2` (before the `## 4.10 Configuration` heading at `:82`), add one short paragraph (1-2 sentences): each ingested chunk file is validated once per run at the single strict point `read_chunk_json` (`scripts/rag/ingestion/pipeline_utils.py`), reached through the run-scoped `ChunkReadCache`; the failure sidecar written into `failed/` by `FileRouter` reuses that same read result.

### Method
- One additive edit; do not modify the ETagManager or configuration sections.

### Details
- No line-number or count claims are added; the sentence must match the shipped shape after seq 01-05 land.

## Compatibility considerations
- Doc-confirmation row: verification is prose review plus the stale-reference scan, not a test.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | prose + stale-reference scan | `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Green |

## Completion criteria
- `4.9.2` ends with the single-validation-point and sidecar-source sentence; the rest of the page is untouched (AC-6).

## Out of Scope
- Cache mechanics (rag_02_07, seq 10); routing-status prose (rag_02_04, seq 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-133411 | 20261218-133411 | Files: docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-133411 | 20261218-134631 | sentence added at end of 4.9.2; stale scan + gates green; row 3 closes with the end-of-batch full run |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation update |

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
- **Requirement ID**: `REQ-007` (single validation point and sidecar source sentence)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
