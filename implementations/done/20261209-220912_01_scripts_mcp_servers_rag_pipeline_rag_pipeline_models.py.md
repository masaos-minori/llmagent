## Goal

Delete the dead `HitDict` TypedDict together with its stale HTTP-mode comment blocks, and type
`DocumentItem.title` as `str | None` so the model matches the nullable `documents.title` column
(REQ-002 delete the dead type, REQ-004 nullable title, REQ-001 stale comments must match behavior).

## Scope
**Release unit**: N/A: not part of a release unit

- Delete the `# ── Hit dict type for response models ──` header, the four-line HTTP-mode comment
  block, the `HitDict` class body, and the trailing `# Note: Response models use dict[str, Any] ...`
  block (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:171-192`).
- Change `DocumentItem.title` from `str` to `str | None` (`:202`).
- Nothing else in the module changes. The frozen row's `build_rag_cfg_adapter` coverage-claim item is
  dropped: the function was deleted by `4916c0180` and does not exist at HEAD `70d4833ce` (Plan
  REQ-001 correction).

## Assumptions
- `HitDict` has no consumer: `rg HitDict` over `scripts/` and `tests/` at HEAD `70d4833ce` returns
  nothing outside `plans/` prose, which matches the Plan's Assumptions bullet.
- `documents.title` is nullable (`scripts/db/schema_sql.py:24`, `title TEXT` without `NOT NULL`), so a
  `None` title can reach `DocumentItem` through `document_manager._to_document_item()`.
- Frozen row 1 cites `rag_pipeline_models.py:197-211` and `:221-229`; at HEAD the block is `:171-192`
  and `DocumentItem` is `:198-206`. Frozen rows are not rewritten (Plan Freeze); the symbols are
  re-verified by name here (recorded in the Plan's Risks).
- `TypedDict` stays imported and used by `DocumentItem` and `PipelineCapture` after the deletion, so no
  import line changes.

## Design decisions
- Nullability lives in the model, not in the writer: `scripts/mcp_servers/rag_pipeline/document_manager.py:83`
  passes `row["title"]` through unvalidated, so widening `DocumentItem.title` is the only place the DB
  null can be expressed without inventing a default (REQ-004, AC-004).
- No replacement typed hit model: the response models keep `dict[str, Any]` hit lists, and REQ-003
  narrows the producer side instead (row 2, row 3).

## Alternatives considered
- Replace `HitDict` with a strict hit TypedDict — rejected: no consumer needs one, and it would
  duplicate the `RagHit` dataclasses that REQ-003 narrows toward.
- Keep `title: str` and coerce `""` in `_to_document_item()` — rejected: it hides a DB null and fails
  AC-004.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
### Procedure
- Delete `:171` section header, `:174-177` comment block, `:178-188` `HitDict` class, and `:191-192`
  trailing note as one contiguous removal.
- Retype `DocumentItem.title` to `str | None` and leave the remaining fields untouched.
- Confirm no other symbol in the module references `HitDict` before removing the block.
### Method
Text and annotation change only; no runtime behavior, no signature, and no response-shape change.
### Details
- `DocumentItem` is consumed only by `scripts/mcp_servers/rag_pipeline/document_manager.py` (import at
  `:19`, return type at `:60`, builder at `:79-89`); `rag_pipeline_service.py:265-267` renders
  `url`/`lang`/`chunk_count` and never reads `title`, so widening the type breaks no formatting path.
- The `# ── Document list item type ──` header at `:195` stays.

## Compatibility considerations
- `DocumentItem.title` widens: any future consumer that treats the value as `str` must handle `None`.
  The only consumer at HEAD formats no title, so no caller migration is required.
- Removing `HitDict` is a public-symbol removal from a module imported by `document_manager.py`; the
  consumer scan found no import of it.

## Security considerations
N/A: type and comment change only; no input handling, path, or network behavior changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Model guard | `uv run pytest tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | `HitDict` absence and nullable-title guards pass (row 5) |
| Type flow | `uv run mypy scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py scripts/mcp_servers/rag_pipeline/document_manager.py` | no null-type mismatch |
| Dead-code | `uv run vulture scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | `HitDict` no longer reported |
| Lint/format | `uv run ruff format --check scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`; `uv run ruff check scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | clean, no unused `TypedDict` import |

## Completion criteria
- `HitDict` is absent from the module and `vulture` no longer reports it (AC-002).
- `DocumentItem.title` is `str | None` and mypy reports no mismatch against the DB-backed builder.
- No HTTP-mode wording remains in the module (AC-001).

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/document_manager.py` (row 8) and `rag_pipeline_service.py` (row 3).
- The `fmt_list_documents()` out-of-range-`limit` error contract recorded in the Plan's Blocker Log.
- Guard-test additions, which are row 5.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `HitDict` with its comment blocks and retype `DocumentItem.title` | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 2 | Confirm the row 5 guard pins pass after the deletion | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |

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
- **Requirement ID**: REQ-001 (stale comments and docstrings match signatures and behavior), REQ-002
  (delete the dead `HitDict`), REQ-004 (nullable `DocumentItem.title`)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
