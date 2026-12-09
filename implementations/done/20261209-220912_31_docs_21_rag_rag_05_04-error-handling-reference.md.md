## Goal

Update the reader and sidecar contract pins in `docs/21_rag/rag_05_04-error-handling-reference.md` so they describe
the canonical envelope key set applied by both readers and the sidecar key set written after the alignment fixes
(REQ-006, REQ-009).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/21_rag/rag_05_04-error-handling-reference.md`: rewrite the unknown-key row of the artifact-validation table
  (`:77`), rewrite the `.error.json` sidecar sentence (`:87`) and move it out of the table body, and confirm the
  envelope rows (`:82`, `:84`) need no change.
- No other section of the document changes.

## Assumptions
- Rows 16 and 18 land first: the crawl reader gains the unknown-key rejection (row 16), and the error sidecar gains
  `artifact_type` (row 18). The document describes the resulting behavior.
- The unknown-key row at HEAD `70d4833ce` (`:77`) reads "Unknown key present beyond the required key set (chunk
  artifacts only; `schema_version`/`artifact_type`/`created_by` are exempted)" — both halves are stale after rows
  16 and 18: the rejection is no longer chunk-only, and the exemption set is the four-key `ENVELOPE_KEYS`
  (`scripts/rag/ingestion/pipeline_utils.py:34`), which includes `generation_id`.
- The sidecar sentence at `:87` ("The `.error.json` sidecar of a failed chunk writes `chunk_index` as an integer")
  is already accurate for the `chunk_index` type; the Step 3a re-verification confirmed the sidecar writes
  `chunk_index` as an `int` (pinned at `tests/rag/ingestion/test_ingester.py:1663-1674`), so what is missing is the
  `artifact_type` key that row 18 adds.
- Finding recorded by Step 3a re-verification: `:87` is a prose line inside the artifact-validation table, which
  spans `:70`-`:88` (the header is `| Error | Action |` at `:70-71`, the last row is the crawl cross-field rule at
  `:88`). A non-pipe line in the middle of a table ends the first table and starts a second one, so the sentence
  currently renders as body text between two tables. Moving it below `:88` fixes the rendering without changing any
  row, and it is in scope because the same sentence is being rewritten.
- `tools/check_docs_quality.py` does not flag this split (its table rules cover malformed rows, not a body line
  inside a table range), so the fix has to be made by the editor rather than by a gate.

## Design decisions
- State the exemption as the canonical envelope constant rather than as a three-name list, matching row 30's
  decision: the Plan's canonical-envelope design makes `ENVELOPE_KEYS` the single source, and a three-name prose
  list is exactly the shape that drifted.
- Keep one table row per error signature and move the sidecar sentence after the table: the table's two columns are
  error signature and exception class, and a sidecar fact is not an error signature.
- Preserve the `chunk_index` wording (integer) rather than dropping it: REQ-006's re-verification dropped the
  `chunk_index` *fix* because the behavior is already correct, and the pin remains worth stating.

## Alternatives considered
- Add a second table row for the crawl reader's unknown-key rejection instead of editing `:77` — rejected: after row
  16 the two readers share one rule, and two rows describing the same rule would read as two behaviors.
- Leave `:87` where it is and only change its wording — rejected: the sentence sits inside the table range and
  breaks it; editing it without moving it keeps a rendering defect in the section the Plan is updating.
- Move the sidecar fact into `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.py`-owning document — rejected:
  this document already owns the sidecar contract pin (the sentence exists here), and the frozen row names this file.

## Implementation
### Target file
`docs/21_rag/rag_05_04-error-handling-reference.md`
### Procedure
- Replace the row at `:77` with:
  `| Unknown key present beyond the required key set and the canonical envelope keys (\`ENVELOPE_KEYS\` in \`scripts/rag/ingestion/pipeline_utils.py\`: \`schema_version\`, \`artifact_type\`, \`created_by\`, \`generation_id\`) — both readers | \`ChunkFormatError\` |`
- Delete the sentence at `:87` from inside the table and re-add it after the last table row (`:88`) as:
  `The \`.error.json\` sidecar a failed chunk writes carries the canonical envelope keys, including \`artifact_type\`, and \`chunk_index\` as an integer.`
- Confirm the two envelope rows are unchanged and still accurate after the alignment: the envelope-validation row at
  `:82` and the `artifact_type` mismatch row at `:84`.
- Confirm the table from `:70` to its last row is contiguous after the move (`grep` for a line that starts without
  `|` between two `|` rows inside the range).
### Method
One table-row rewrite, one sentence relocation and rewrite, two verification checks.
### Details
- Keep the row on one physical line; the cell text may contain commas but not an unescaped `|`.
- Keep the exception class name in the second cell exactly `ChunkFormatError`, matching the other rows.
- Repo-relative paths only for the source reference (`scripts/rag/ingestion/pipeline_utils.py`).

## Compatibility considerations
- `docs/` change: `tools/run_validation_gates.py` selects `check_docs_quality.py` and `check_docs_structure.py`;
  `tools/check_docs_consistency.py --domain rag` covers the RAG documents' registered claims (AC-009).
- The document's front matter `related:` list (`:1-15`) is unchanged, and `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
  is referenced at `:93-95` for the per-field classification and is not edited by this row.
- The wording depends on rows 16 and 18 landing; documenting the crawl reader's rejection before row 16 would make
  the document describe behavior the code does not have.

## Security considerations
N/A: documentation-only change.

## Rollback considerations
Revert this file together with rows 16 and 18, which change the behavior the pins describe.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Structure | `uv run python tools/check_docs_structure.py docs/21_rag/rag_05_04-error-handling-reference.md` | All checks passed |
| Quality | `uv run python tools/check_docs_quality.py` | no finding for this file |
| Domain consistency | `uv run python tools/check_docs_consistency.py --domain rag` | no finding for this file |
| Stale wording removed | `grep -n "chunk artifacts only" docs/21_rag/rag_05_04-error-handling-reference.md` | no match |
| Table contiguity | `sed -n '70,90p' docs/21_rag/rag_05_04-error-handling-reference.md` | every line in the table range starts with `\|` |
| Behavior match | `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py tests/rag/ingestion/test_ingester.py` | the pins row 16 and row 18 added pass |

## Completion criteria
- The unknown-key row states the rejection for both readers and names the four canonical envelope keys (REQ-006,
  AC-009).
- The sidecar sentence names `artifact_type` and the integer `chunk_index`, and sits outside the table body.
- The artifact-validation table is contiguous, and the three docs checks pass on the file (AC-009).

## Out of Scope
- `scripts/rag/ingestion/pipeline_utils.py` (row 16) and `scripts/rag/ingestion/file_routing.py` (row 18): the
  document follows them.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (the canonical per-field classification table) and
  `docs/00_index.md` (read-only reference).
- `docs/21_rag/rag_04_dto-models-types.md` (row 30).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the unknown-key row | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |
| 2 | Move and rewrite the sidecar sentence | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |
| 3 | Confirm the envelope rows and table contiguity | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |
| 4 | Run the three docs checks | Completed | 20261210-015809 | 20261210-015809 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; procedure path corrected to scripts/mcp_servers/rag_pipeline/document_manager.py (no DocumentItem default there); all rag docs gates green; recorded pre-existing defect: generate_reference_table.py --check --type rag raises KeyError because MANIFESTS_BY_DOMAIN has no rag key (reproduced on clean tree) |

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
- **Requirement ID**: REQ-006 (canonical envelope key set, sidecar key set), REQ-009 (contract-pin documentation)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `docs/21_rag/rag_05_04-error-handling-reference.md`
