## Goal

Drop the dead `isinstance` test and the `or ""` fallbacks in `scripts/rag/ingestion/embedding.py` while preserving the live empty-`normalized_content`-to-`None` mapping (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: `data = read_chunk_json(path)` with its `except ChunkFormatError` return at `:90-92`; `nc_raw = data.normalized_content` at `:94`; the mapping `normalized_content: str | None = (nc_raw if isinstance(nc_raw, str) and nc_raw else None)` at `:95-97`; `idx = data.chunk_index` at `:98`; `chunk_type: str = data.chunk_type or ""` at `:99`; `source_file: str = data.source_file or ""` at `:100`. File is 5282 B.
- The `isinstance(nc_raw, str)` half is dead: `_validate_nullable_str` (`pipeline_utils.py:146-154`) already guarantees `str | None`. The truthiness half is live behavior: an empty-string `normalized_content` must become `None` because the FTS triggers index `COALESCE(normalized_content, content)` (`scripts/db/schema_sql.py:60-72`) — an empty string would index nothing (plan Step 2 correction, re-confirmed 20261218).
- `chunk_type` and `source_file` arrive validated: `_validate_str` restricts `chunk_type` to a non-empty string and `_validate_str_or_empty` guarantees `source_file` is a string (may be empty), so both `or ""` fallbacks are no-ops (plan Assumptions).
- Landing order: the ingestrev001 batch `20261218-101924` edits the read statement at `:90` to take the injected reader (plan Dependencies); the ingestrev005 batch `20261218-111732` (seq 01 of that batch) adds the whitespace-only rejection beside these assignments; both are compatible with this row's statements in any landing order beyond the 001 dependency — re-anchor by variable name (plan Assumptions).

## Design decisions
- `normalized_content: str | None = data.normalized_content or None` (REQ-003): one expression that keeps the empty-to-`None` mapping and drops both the `nc_raw` temporary and the `isinstance` test — the plan's stated reduced form.
- `chunk_type: str = data.chunk_type` and `source_file: str = data.source_file`: the annotations stay (they document the local types); the fallbacks go.
- The empty-to-`None` behavior is pinned by a test written against the old code before the deletion and kept after (plan Risks mitigation; test owned by seq 05).

## Alternatives considered
- Deleting the mapping entirely (`normalized_content = data.normalized_content`): rejected — it would store `""` instead of `NULL` and silently break the FTS COALESCE fallback (plan Risks, second bullet).
- Keeping the `isinstance` test "for safety": rejected (UNK-01 recommendation taken) — it restates the reader's contract and would hide a future relaxation instead of exposing it.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure
- Replace `:94-97` with the single mapping statement per Design decisions; strip `or ""` at `:99` and `:100`.
- Do not touch the size check that produces `VALIDATION_FAILED`, the embedding call, the `EMBEDDING_FAILED` return, or the `PreparedChunk` construction.

### Method
- Plan Phase 2, third module; run `uv run mypy scripts` and `uv run pytest tests/rag/ingestion/test_ingester.py -q` after.

### Details
- `idx = data.chunk_index` stays as-is; this row does not touch it.

## Compatibility considerations
- The existing `TestEmbedAndStore` tests around `tests/rag/ingestion/test_ingester.py:275-330` (`test_writes_normalized_content`, `test_null_normalized_content_stored_as_null`) pass unmodified; the new empty-string case arrives from seq 05.
- mypy needs no new narrowing after the `isinstance` deletion (plan AC-8 and Risks: if narrowing were needed the Plan stops and reports).

## Security considerations
N/A: fallback deletion; stored-value behavior unchanged (empty stays mapped to `None`).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | added pinning test plus existing embed tests | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Green; new test passes before and after (AC-4) |
| Readback | fallbacks gone | `rg -n 'or ""' scripts/rag/ingestion/embedding.py`; `rg -n "isinstance\\(nc_raw" scripts/rag/ingestion/embedding.py` | No hits (AC-1) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check` | Green, no new narrowing (AC-8) |

## Completion criteria
- `embed_and_store` maps an empty `normalized_content` to `None` via `data.normalized_content or None`, reads `chunk_type` and `source_file` directly, and the pinning test passes against both the old and the new code (AC-1, AC-4).

## Out of Scope
- The whitespace-only rejection (ingestrev005 batch); the injected reader statement (ingestrev001 batch); the `VALIDATION_FAILED` size check; `ChunkFactory`'s private shim (ingestrev012); the sidecar behavior (seq 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-122647 | 20261218-122647 | Files: scripts/rag/ingestion/embedding.py; stale check clean; 3a: anchors verified |
| 2 | N/A: test owner is seq 05 | N/A | — | — | |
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
- **Requirement ID**: `REQ-003` (dead fallbacks dropped; live empty-to-`None` mapping kept)
- **Source issue**: issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120233
- **Related target files**: `scripts/rag/ingestion/embedding.py`
