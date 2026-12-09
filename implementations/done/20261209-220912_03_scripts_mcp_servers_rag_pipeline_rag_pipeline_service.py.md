## Goal

Narrow the service hit-serialization path to `RagHit` only — remove the dict branch that existed for
the deleted HTTP mode — and make `last_fetch_result` state `TwoStageFetchResult` instead of `Any`
(REQ-003 narrow the hit type, REQ-001 stale comments must match behavior).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:48`: `last_fetch_result: Any  # TwoStageFetchResult`
  in the `RagPipelineLike` protocol becomes `last_fetch_result: TwoStageFetchResult`.
- `:53-59` `_hit_to_dict()` and `:62-66` `_hits_to_dicts()`: drop the `dict[str, Any]` half of the input
  unions and the `isinstance(hit, dict)` passthrough.
- `:166-171` `_build_selected_hits()` parameter becomes `TwoStageFetchResult | None`.
- `:221-222` `run_debug_pipeline()`: pass the already-converted capture lists straight to
  `RagDebugResponse` instead of re-running `_hits_to_dicts()` over dicts.
- Docstring wording at `:54` ("supports dataclass and dict inputs") and `:65` ("dataclass or dict").

## Assumptions
- The dict branch is unreachable in production: `last_fetch_result.hits` comes from
  `scripts/rag/stage_lifecycle.py:132` (`ctx.reranked`, a `list[RagHit]`), and the only dict callers are
  test fixtures (row 4 flips them).
- `PipelineCapture` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:212-217`) keeps
  `list[dict[str, Any]]`: `_make_capture_fn()` converts at capture time (`:160-161`), so the capture dict
  is genuinely dict-typed and stays untouched (that file is row 1's target).
- Importing `rag.models_data` into `mcp_servers.rag_pipeline` is contract-legal: this module already
  imports `rag.enums` (`:18`) and `rag.exceptions` (`:19`), and `.importlinter` forbids only
  `mcp_servers.mdq` from importing `rag`.

## Design decisions
- Keep the `dataclasses.is_dataclass` guard and the `TypeError` fallback in `_hit_to_dict()`: the type
  narrowing removes the *dict* alternative, not the defensive rejection of an untyped caller, and
  `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:56-61` already pins that `TypeError`.
- Convert hits to dicts once, at the debug-capture boundary, and hand the capture lists to the response
  model unchanged: `RagDebugResponse.merged_hits`/`reranked_hits` are `list[dict[str, Any]]`, so a second
  conversion pass is dead code that only typechecks because of the dict branch being removed.

## Alternatives considered
- Retype `PipelineCapture.merged`/`reranked` to `list[RagHit]` and convert at the response boundary —
  rejected for this Plan: it edits `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, which is
  frozen row 1's target and carries none of that responsibility; proposing it there would be an
  additional-target-file discovery (Step 3), not a row 3 edit.
- Keep `_hits_to_dicts()` and type it `Sequence[Any]` — rejected: it preserves exactly the untyped mode
  split REQ-003 removes.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`
### Procedure
- Add `from rag.models_data import TwoStageFetchResult` to the existing `rag.*` module-level imports.
- Narrow the four sites listed in Scope, in order: protocol attribute, `_hit_to_dict`, `_hits_to_dicts`,
  `_build_selected_hits`, then the two `run_debug_pipeline()` calls.
- Rewrite the two docstrings so they describe one input type.
### Method
Type narrowing plus removal of two redundant conversion calls; no observable output change for a normal
pipeline run or a debug run.
### Details
- `captured` is built as `dict[str, list]` and cast to `PipelineCapture` at `:164`; `captured.get("merged", [])`
  and `captured.get("reranked", [])` are therefore already `list[dict[str, Any]]` at `:221-222`.
- `_hit_to_dict()` keeps returning `dict[str, Any]`, and `selected_hits`/`merged_hits`/`reranked_hits`
  response shapes are unchanged, so the tool JSON contract does not move.
- `Any` stays imported (`:14`): `dict[str, Any]` remains in the response annotations.

## Compatibility considerations
- MCP tool and debug-response payload shapes are byte-identical; only the accepted Python input types
  narrow, so any future caller passing hit dicts must convert them itself.
- `scripts/rag/diagnostics.py` and `scripts/rag/stage_lifecycle.py` are read-only references (Plan
  Reference Files) and are not touched.

## Security considerations
N/A: type narrowing and comment text only; no input validation is removed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Type flow | `uv run mypy scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | no dict/RagHit mismatch remains |
| Service regression | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | green after the row 4 fixture flip |
| Pipeline regression | `uv run pytest tests/rag/test_stage_lifecycle.py tests/rag/test_rag_pipeline.py` | unchanged behavior |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | the new `rag.models_data` import is permitted |

## Completion criteria
- `_hits_to_dicts()` and `_hit_to_dict()` accept `RagHit` only, and mypy reports no `Any`-typed hit path
  (AC-003).
- A debug run returns the same hit dicts as before (capture conversion happens once).
- No docstring in this module describes two execution modes (AC-001).

## Out of Scope
- `scripts/rag/models_data.py` (row 2) and the test fixture flip (row 4).
- `fmt_list_documents()` returning its out-of-range `limit` message as a successful handler result —
  recorded unresolved in the Plan's Blocker Log and owned by no frozen row.
- `PipelineCapture` retype (see Alternatives considered).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Narrow the protocol attribute, hit converters, and `_build_selected_hits` | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 2 | Remove the redundant `_hits_to_dicts()` calls in `run_debug_pipeline()` and fix the two docstrings | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 3 | Confirm the flipped service pins pass | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |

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
- **Requirement ID**: REQ-003 (narrow the hit type to the single execution mode), REQ-001 (stale comments
  and docstrings match signatures and behavior)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`
