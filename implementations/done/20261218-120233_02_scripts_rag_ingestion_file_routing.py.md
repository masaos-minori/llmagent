## Goal

Delete the `or ""` fallbacks and the always-true sidecar guards in `scripts/rag/ingestion/file_routing.py`, keeping the live `source_file` conditional (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: the move-failure handler initializes `chunk_url = ""` at `:147` and sets `chunk_url = chunk_data.url or ""` at `:150` inside the `try` whose `except ChunkFormatError` keeps the empty value; `write_error_metadata` at `:268` returns the envelope-only sidecar for an unreadable payload (`:280-294`) before building the readable-payload metadata dict (`:296-302`), then `url = chunk_data.url or ""` with `if url:` at `:304-306`, `chunk_index_raw = chunk_data.chunk_index` with `if chunk_index_raw is not None:` at `:308-310`, and the live `source_file = chunk_data.source_file or ""` with `if source_file:` at `:312-314`. File is 11584 B; `radon` shows `FileRouter.route` C (14) (not touched) and `write_error_metadata` B (7) (shrinks).
- Both guards are always true on the readable path: `chunk_data` there comes only from `read_chunk_json`, whose `_validate_str` rejects an empty `url` (`pipeline_utils.py:130-136`) and `_validate_int_non_negative` returns an `int` (`:167-175`); `source_file` may be empty (`_validate_str_or_empty` `:138-144`), so its conditional stays (plan REQ-002).
- Sidecar behavior is pinned by tests that stay unmodified: `tests/rag/ingestion/test_file_routing.py` (`test_chunk_index_is_an_int` `:66`, the `source_file=""` omission via `_metadata(tmp_path, source_file="")` `:73`, and the key-set assertions) and the `tests/rag/ingestion/test_ingestion_summary.py` sidecar tests (plan Assumptions).
- Landing order: the ingestrev001 batch `20261218-101924` edits this file's two `read_chunk_json` statements to take the injected reader; this row lands after that row and re-anchors by statement text.

## Design decisions
- Move-failure handler: replace `chunk_data.url or ""` with `chunk_data.url`; keep the `chunk_url = ""` pre-initialization — it covers the `ChunkFormatError` path where no payload was parsed (plan Out-of-Scope boundary: the unreadable case stays).
- `write_error_metadata`: set `metadata["url"] = chunk_data.url` and `metadata["chunk_index"] = chunk_data.chunk_index` unconditionally on the readable path (the guards can never be false there); delete the `chunk_index_raw` name (REQ-002); keep `source_file = chunk_data.source_file` assigned and the `if source_file:` conditional — an empty `source_file` is valid and is omitted (UNK-02 recommendation taken: unconditional keys for a readable payload; no partial payload type exists).
- The method docstring's key rules ("payload-derived keys ... present only when the payload can be parsed") stay accurate: the envelope-only branch already returns before this code.

## Alternatives considered
- Keeping the `url`/`chunk_index` conditionals for a hypothetical readable-but-partial payload: rejected (UNK-02 taken) — no such payload type exists and the guards invite drift against the reader's contract.

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`

### Procedure
- Replace the three `or ""` fallbacks (`:150`, `:304`, `:312` with the plain attribute reads) and replace the two guarded assignments (`:304-310`) with unconditional `metadata["url"]` and `metadata["chunk_index"]` writes; keep `if source_file:` (`:313-314`).
- Do not touch `route`, the move-failure `try`/`except` shape, the envelope-only sidecar branch, or the docstring key rules.

### Method
- Plan Phase 2, second module; run `uv run mypy scripts` and `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py -q` after.

### Details
- The sidecar of a readable payload keeps exactly the same keys and values: envelope keys always, `url` and `chunk_index` always, `source_file` only when non-empty (REQ-002, AC-3).

## Compatibility considerations
- `tests/rag/ingestion/test_ingestion_summary.py` passes unmodified (plan Validation plan row).
- No new name: the `chunk_index_raw` name disappears (AC-1 readback with the `or ""` scan; `vulture` reports nothing new).

## Security considerations
N/A: dead-guard deletion; sidecar contents unchanged for readable payloads.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | existing sidecar tests | `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py -q` | Green, unmodified (AC-3) |
| Readback | fallbacks and the old name gone | `rg -n 'or ""' scripts/rag/ingestion/file_routing.py`; `rg -n "_raw" scripts/rag/ingestion/file_routing.py` | No hits (AC-1) |
| Complexity | radon | `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n B` | `route` still C (14); `write_error_metadata` at or below B (7) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check` | Green (AC-8) |

## Completion criteria
- The sidecar of a readable payload carries the same keys and values as before with `url`/`chunk_index` set unconditionally and `source_file` still conditional; no `or ""` fallback and no `chunk_index_raw` name remains in the file (AC-1, AC-3).

## Out of Scope
- `read_chunk_json` and its validators; the grouping branch (seq 01); the `normalized_content` mapping (seq 03); the unreadable-payload sidecar shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-122647 | 20261218-122647 | Files: scripts/rag/ingestion/file_routing.py; stale check clean; 3a: anchors verified |
| 2 | N/A: test owners are `tests/rag/ingestion/test_file_routing.py` and `tests/rag/ingestion/test_ingestion_summary.py` (unmodified) | N/A | — | — | |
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
- **Requirement ID**: `REQ-002` (dead fallbacks and guards deleted; live `source_file` conditional kept)
- **Source issue**: issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120233
- **Related target files**: `scripts/rag/ingestion/file_routing.py`
