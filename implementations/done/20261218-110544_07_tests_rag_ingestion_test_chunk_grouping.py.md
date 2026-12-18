## Goal

Pin the empty-path `file://` rejection at the grouping layer in `tests/rag/ingestion/test_chunk_grouping.py` (REQ-002, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; `test_invalid_url_reports_validation_failed` sits at `:216` (shape: `_write_chunk(tmp_path, name, _payload(url=...))`, `_group(ChunkGroupingStrategy(), [path])`, assertion on `rejected == [(name, IngestionFailureReason.VALIDATION_FAILED)]`) and `test_file_url_is_accepted` at `:224` (`file:///data/doc.md`, asserts `rejected == []` and one group); the file already carries a warning-capture pattern (`_capture_warnings()` feeding `chunk_grouping_module.logger` in `TestSkipWarnings`, `:233`-area).
- Landing order: after seq 02 replaces the grouping operand with `is_local_file_url` (new) — the empty-path rejection only exists once that row lands (plan Phase 2 pairs the production change with this test).
- Before the change, a `file://` artifact is accepted (today's prefix test is true for it); this row is the regression pin for the plan's only behavior change (`UNK-02` decision).

## Design decisions
- New test `test_empty_path_file_url_reports_validation_failed` (new) placed directly after `test_invalid_url_reports_validation_failed`, mirroring its shape with `url="file://"` and asserting the `(name, IngestionFailureReason.VALIDATION_FAILED)` rejection (plan Tests section, name taken) plus the existing `invalid url ... skipping` WARNING through the file's warning-capture pattern.
- `test_file_url_is_accepted` (`:224`) stays as-is: it is the positive half of AC-2 and needs no edit.

## Alternatives considered
- Parametrizing one test over both url shapes: rejected — the two cases sit under different existing test-class narratives (validation failure vs acceptance); mirroring the neighbors keeps the file's structure and failure messages readable.

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_grouping.py`

### Procedure
- Add `test_empty_path_file_url_reports_validation_failed` (new) after `:222`: write a chunk artifact with `_payload(url="file://")`, group it, assert `rejected == [("name.json", IngestionFailureReason.VALIDATION_FAILED)]` and `groups == {}`, and capture the per-file WARNING with the existing `_capture_warnings()` pattern to pin the warning text's `invalid url` prefix.

### Method
- Plan Phase 2, committed with seq 02 (the behavior change and its pin land together).

### Details
- The empty-path case stays distinguishable from `test_empty_url_reports_parse_failed` (`:206`): an empty string url is rejected earlier by `read_chunk_json` as `PARSE_FAILED`; `file://` is a well-formed non-empty string that reaches the url validity check.

## Compatibility considerations
- No fixture or helper changes; `_payload`, `_write_chunk` and `_group` accept the new case unchanged.

## Security considerations
N/A: test-only change (tmp_path artifacts).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_chunk_grouping.py` | unit over artifact fixtures + warning capture | `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` | Green; empty path rejected with warning (AC-2) |
| Suite delta | directory run | `uv run pytest tests/rag -q` | Green with the recorded count delta (1 added) |

## Completion criteria
- A `file://` artifact is rejected with `VALIDATION_FAILED` and the existing warning, and `file:///data/doc.md` is still accepted (AC-2).

## Out of Scope
- The grouping change itself (seq 02); the rule and its unit tests (seq 01/06); the freshness suite (unchanged, reference only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — | tests landed 20261218 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |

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
- **Requirement ID**: `REQ-002` (grouping decision pinned); `REQ-005` (empty-path grouping test)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `tests/rag/ingestion/test_chunk_grouping.py`
