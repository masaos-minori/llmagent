## Goal

Narrow `TwoStageFetchResult.hits` from `list[Any]` to `list[RagHit]` and delete the stale two-mode
comment so the DTO states the single execution mode that exists at HEAD (REQ-003 narrow the hit type).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/rag/models_data.py:104`: replace `hits: list[Any]  # list[RagHit] in-process; list[dict] HTTP mode`
  with `hits: list[RagHit]` and no mode comment.
- Add the type import needed by that annotation and drop `from typing import Any` if it becomes unused
  (`:104` is its only use in the module).

## Assumptions
- HTTP mode is gone: `rag_query_service_url` is a removed key rejected at config load, so no code path
  assigns dicts to `hits`.
- The single producer is `scripts/rag/stage_lifecycle.py:132`, which passes `ctx.reranked`, already a
  `list[RagHit]` (Plan Reference Files).
- `Any` is used nowhere else in `models_data.py` (verified by `rg Any scripts/rag/models_data.py`: the
  import at `:10` and the annotation at `:104` only), so removing the import cannot break another field.
- The frozen row cites `models_data.py:102`; the annotation is at `:104` at HEAD `70d4833ce`. Frozen rows
  are not rewritten; the symbol is re-verified by name here.

## Design decisions
- Import `RagHit` under `if TYPE_CHECKING:` rather than at runtime: the module has
  `from __future__ import annotations`, and `scripts/rag/models_result.py:15` already uses that pattern
  for `shared.types`, keeping the DTO module free of a runtime dependency.
- `list[RagHit]` (the union alias at `scripts/shared/types.py:157`) rather than one concrete hit class:
  the producer emits `RankedHit`, but the union is the contract `scripts/rag/repository.py` and the
  rerank stage already share.

## Alternatives considered
- Keep `list[Any]` and only fix the comment — rejected: REQ-003 exists precisely to make mypy enforce
  the single mode.
- Import `RagHit` at module runtime — rejected: unnecessary at runtime and it adds coupling to a DTO
  leaf module for no type-checking gain.

## Implementation
### Target file
`scripts/rag/models_data.py`
### Procedure
- Add `if TYPE_CHECKING:` block with `from shared.types import RagHit`.
- Replace the `hits` annotation and delete its trailing mode comment.
- Remove `from typing import Any` once `rg Any` confirms no remaining use.
### Method
Annotation narrowing; no runtime behavior change.
### Details
- Consumers verified by the Plan's consumer scan: `scripts/rag/diagnostics.py:59` reads only
  `len(fetch.hits)`; `scripts/rag/stage_lifecycle.py` and `scripts/rag/pipeline.py` produce the value.
- `min_score_applied` and `max_chunks_per_doc` (`:105-106`) are unchanged.

## Compatibility considerations
- Type-level only: mypy may surface new findings at any consumer that assigned dicts to `hits`; the
  recorded consumers do not.
- No persistence, wire, or config format change.

## Security considerations
N/A: annotation and comment change only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Type flow | `uv run mypy scripts/rag/models_data.py scripts/rag/stage_lifecycle.py` | narrowing passes |
| Producer pins stay green | `uv run pytest tests/rag/test_stage_lifecycle.py` | `:186` pin green (Plan Reference Files) |
| Service pins | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | green after the row 4 fixture flip |
| Lint | `uv run ruff check scripts/rag/models_data.py` | no unused import |

## Completion criteria
- `TwoStageFetchResult.hits` is `list[RagHit]` and the module states no execution-mode alternative
  (AC-003).
- mypy passes on the recorded consumers and `tests/rag/test_stage_lifecycle.py` stays green.

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` `_hits_to_dicts()` narrowing (row 3) and the
  test fixture flip (row 4).
- `scripts/rag/diagnostics.py` and `scripts/rag/stage_lifecycle.py` are read-only references.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Narrow `hits` and fix the comment; adjust imports | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 2 | Run mypy and the producer/service pin runs per Validation plan | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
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
- **Requirement ID**: REQ-003 (narrow the hit type to the single execution mode)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/rag/models_data.py`
