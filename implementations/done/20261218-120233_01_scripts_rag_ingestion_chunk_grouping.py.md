## Goal

Delete the unreachable empty-url branch of `ChunkGroupingStrategy.group`: read `url = data.url` and go straight to the invalid-url check (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: `group` at `:67` (docstring at `:72-77` already names `validation_failed` only for urls that fail validation); the dead branch is `url: str = data.url or ""` at `:93` with `if not url:` and its warning and `VALIDATION_FAILED` rejection at `:94-101`; the live invalid-url check follows at `:103-112`; the reader call `data = read_chunk_json(path)` and its `except ChunkFormatError` branch precede it. File is 4338 B.
- The reader rejects an empty url before this point: `_validate_str` (`scripts/rag/ingestion/pipeline_utils.py:130-136`) raises `ChunkFormatError` on a missing, non-string or empty value, so the branch can never fire; `tests/rag/ingestion/test_chunk_grouping.py` pins it (`test_empty_url_reports_parse_failed` `:206`, `test_empty_url_logs_warning` `:254`) and stays unmodified (plan REQ-001/REQ-006).
- Landing order (plan Dependencies): the ingestrev001 batch `20261218-101924` edits this file's read statement to take the injected reader; this row lands after that row and re-anchors by branch text. The ingestrev004 batch `20261218-110544` (seq 02 of that batch) rewrites the adjacent invalid-url condition to use its new predicate helper; the two edits touch different statements — compatible in any landing order beyond the 001 dependency (plan Assumptions).

## Design decisions
- Replace `url: str = data.url or ""` with `url = data.url`: `ChunkDocument.url` is a non-empty `str` by the reader's contract, so the annotation and fallback are both dead weight (plan Assumptions: removing the fallback does not change a value).
- Delete the whole `if not url:` block including its warning and `continue`: the warning text "url field missing" describes a state the reader already turned into `parse_failed` one statement above (plan Problem: unreachable branches read as live requirements).
- The docstring keeps its current wording: it already states `validation_failed` only for urls that fail validation (REQ-001), so no docstring edit is needed here.

## Alternatives considered
- Keeping the branch as a runtime guard against hand-edited artifacts: rejected by the plan (UNK-01 recommendation taken): the reader is the single boundary and rejects such artifacts as `parse_failed`; no downstream defense.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_grouping.py`

### Procedure
- Delete `:93`'s `or ""` (keep the single assignment `url = data.url`) and the `if not url:` block (`:94-101`).
- Leave the invalid-url check (`:103-112`), its warning and its `VALIDATION_FAILED` rejection in place; leave the parse-error branch and the group key building untouched.

### Method
- Plan Phase 2, first module of the four deletions; run `uv run mypy scripts` and `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` immediately after.

### Details
- `VALIDATION_FAILED` stays in use in this file via the invalid-url rejection, matching the plan Out-of-Scope note that the enum value remains produced by the size check in `embedding.py` and this check.

## Compatibility considerations
- The existing grouping tests pass unmodified (plan Validation plan row): the empty-url behavior they pin is the reader's `parse_failed`, unchanged by this deletion.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` already lists only producible reasons and is read back, not edited (plan Documentation Impact).

## Security considerations
N/A: dead-branch deletion; reachable rejection paths untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_grouping.py` | existing characterization | `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` | Green, unmodified (AC-2) |
| Readback | dead branch gone | `rg -n 'or ""' scripts/rag/ingestion/chunk_grouping.py`; `rg -n "url field missing" scripts/rag/ingestion` | No hits (AC-1) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check` | Green (AC-8) |

## Completion criteria
- The empty-url branch is gone, grouping reads `url = data.url` and rejects only invalid urls with `validation_failed`, and the empty-url tests still report `parse_failed` unmodified (AC-1, AC-2).

## Out of Scope
- The invalid-url condition's helper rewrite (ingestrev004 batch); the injected reader statement (ingestrev001 batch); `read_chunk_json` and its `_validate_*` helpers; the sidecar behavior (seq 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-122647 | 20261218-122647 | Files: scripts/rag/ingestion/chunk_grouping.py; stale check clean; 3a: anchors verified |
| 2 | N/A: test owner is `tests/rag/ingestion/test_chunk_grouping.py` (unmodified) | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-122647 | 20261218-122647 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 06 |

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
- **Requirement ID**: `REQ-001` (delete the unreachable empty-url branch)
- **Source issue**: issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120233
- **Related target files**: `scripts/rag/ingestion/chunk_grouping.py`
