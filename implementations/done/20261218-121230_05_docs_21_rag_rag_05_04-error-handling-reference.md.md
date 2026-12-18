## Goal

Add the `.error.json` sidecar-write failure to the RagIngester failure table in `docs/21_rag/rag_05_04-error-handling-reference.md` as a reported, non-fatal outcome (REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `0ae160159`: partially superseded — the ingestrev004 (`e7bbc494e`) and ingestrev005 (`a1eb72837`) batches edited other rows/paragraphs of this page before this procedure; the anchors still hold: the sidecar key-set sentence at `:90` (part of the artifact-validation section, unchanged by this row); the RagIngester failure table (measured 20261218: the `Invalid fetched_at` row at `:134` and the `sqlite3.Error` row at `:135` are its last two rows) lists the embedding, retry-limit, `lang`, `fetched_at` and `sqlite3.Error` outcomes and carries no sidecar-write row today — the addition point the plan names.
- Cross-batch: the ingestrev004 batch `20261218-110544` (its `rag_05_04` row), the ingestrev005 batch `20261218-111732` (its `rag_05_04` row) and the ingestrev008 batch `20261218-120233` (read-back only, no edit) touch other rows or paragraphs of this page (plan Assumptions): compatible; re-anchor by table-row text.
- The row must state the behavior seq 01 implements and seq 02 tests: the `OSError` is caught, a `WARNING` is logged, the failure text lands on the per-file routing result and the journal's optional field, the file still moves, routing continues, and the exit status is unchanged (plan UNK-01: reported, non-fatal).

## Design decisions
- One table row in the RagIngester section: failure = the failed write of the failed chunk's `.error.json` sidecar (`OSError` during routing); action = `WARNING`; the failure text is reported on the per-file routing result and the journal's optional field; the file still moves to `failed/`; routing continues; exit status unchanged (REQ-008).
- The sidecar key-set sentence at `:90` stays untouched: it describes the sidecar's contents, not the write outcome.

## Alternatives considered
- Documenting the failure next to the `:90` key-set sentence: rejected — the plan names the ingestion failure table as the row's home because the outcome becomes observable behavior, and the table is where operators look for failure/action pairs.

## Implementation
### Target file
`docs/21_rag/rag_05_04-error-handling-reference.md`

### Procedure
- Add the row to the RagIngester table after the existing routing-adjacent rows (re-anchor by table text); leave the `:90` sentence, the ChunkFormatError guidance sections and every other section untouched.

### Method
- Plan Phase 4, after seq 01 lands (the table describes shipped behavior); run the docs gates.

### Details
- Row wording follows the table's existing `Error`/`Action` style; no line numbers, no method internals (docs content policy).

## Compatibility considerations
- `docs/21_rag/rag_05_02-execution-guide.md` is not edited: the row's exit-status clause matches its unchanged description (plan Documentation Impact).
- Consistent with seq 04's routing-result wording on the other page: same outcome, two audiences.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_05_04-error-handling-reference.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_05_04-error-handling-reference.md` | Pass (AC-6) |

## Completion criteria
- The RagIngester table carries the sidecar-write-failure row with its non-fatal action and reporting channels, and the `:90` key-set sentence is unchanged (REQ-008, AC-6).

## Out of Scope
- The sidecar key rules; every other table row; the routing-result and journal paragraphs (seq 04); `rag_05_02` (unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | RagIngester table gained the sidecar-write-failure row after the sqlite3.Error row 20261218; :90 key-set sentence untouched; docs gates green |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | RagIngester table gained the sidecar-write-failure row after the sqlite3.Error row 20261218; :90 key-set sentence untouched; docs gates green |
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
- **Requirement ID**: `REQ-008` (sidecar-write-failure row in the ingestion failure table)
- **Source issue**: issues/20261214-215053_ingestrev009_error-metadata-write-observability.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180831_ingestrev009_error-metadata-write-observability.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-121230
- **Related target files**: `docs/21_rag/rag_05_04-error-handling-reference.md`
