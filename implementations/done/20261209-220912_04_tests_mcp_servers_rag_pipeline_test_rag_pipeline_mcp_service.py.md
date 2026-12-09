## Goal

Flip the hit fixtures in the service test module from plain dicts to `RagHit` dataclasses so they match
the narrowed converter (REQ-003), and confirm the service-boundary count-parameter pin that REQ-005
requires already exists and fails if the bound is removed (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`: dict hit fixtures at `:81-87`, `:151`,
  `:157`, `:204-217`, `:308` become `RawHit`/`MergedHit`/`RankedHit` instances.
- `TestHitToDict.test_dict_hit_returns_same_dict` (`:52-54`) is replaced by a pin that a dict input now
  raises `TypeError` — the removed branch must stay removed.
- Verification only: `test_invalid_limit_is_rejected` (`:570-575`) already pins the `limit` bound; it is
  not rewritten.

## Assumptions
- Rows 2 and 3 land first: the fixture flip is only required once `TwoStageFetchResult.hits` is
  `list[RagHit]` and `_hit_to_dict()` rejects dicts.
- The frozen row cites `:22`, `:202`, `:268`, `:296`, `:342`, `:376`, `:413`; the dict fixtures at HEAD
  `70d4833ce` are the lines listed in Scope. Frozen rows are not rewritten (Plan Freeze).
- The REQ-005 service-boundary pin already exists (`:570-575`, parametrized over `0`, `201`, `-1`, `"5"`,
  `2.5`, `True`), so this row adds no new count-parameter test.

## Design decisions
- Use the real dataclasses the pipeline emits (`RawHit`/`MergedHit`/`RankedHit` from `scripts/shared/types.py`)
  instead of hand-built dicts, so the fixtures exercise the same types mypy now enforces.
- Keep `test_invalid_limit_is_rejected` as-is and assert its message prefix only: the Plan records in its
  Blocker Log that `fmt_list_documents()` returns that message as a successful handler result
  (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:253-261`, `is_error=false`), and no frozen
  row owns that change.

## Alternatives considered
- Delete `test_dict_hit_returns_same_dict` outright — rejected: AC-003 requires that the removed dict
  branch cannot come back, which a positive `TypeError` pin expresses and a deletion does not.
- Extend the existing limit pin to assert `is_error=false` is fixed — rejected: out of this Plan's frozen
  scope (Blocker Log follow-up).

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
### Procedure
- Replace each dict fixture listed in Scope with the matching dataclass, keeping the asserted field values.
- Rewrite `test_dict_hit_returns_same_dict` as a `pytest.raises(TypeError, match="Unsupported hit type")`
  pin over a dict input.
- Leave `TestRunDebugPipeline` assertions on `merged_hits`/`reranked_hits` dict content unchanged: the
  capture layer still converts to dicts (row 3).
### Method
Fixture-type substitution plus one inverted assertion; no new test class.
### Details
- `:151` passes `[{"chunk_id": 1}]`/`[{"chunk_id": 2}]` into the debug closure — those arguments are
  declared `list[RagHit]` in `_make_capture_fn()`, so they must become dataclasses (`MergedHit`,
  `RankedHit`).
- `:185`, `:250`, `:265` already use dataclasses and are the pattern to copy.
- `:296-308` (`_pipeline(...)` helper and `test_returns_augmented_text`) uses
  `TwoStageFetchResult(hits=[{"chunk_id": "c1"}], ...)`; use `RawHit` there.

## Compatibility considerations
- Test-only file; no production contract changes. Assertions on serialized dict content stay identical,
  so the tool JSON contract remains pinned.

## Security considerations
N/A: test fixtures only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Service pins | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | all pins green after rows 2-3 land |
| Removed branch pinned | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py -k dict` | the `TypeError` pin passes |
| Type check | `uv run mypy tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | no `list[Any]` fixture warnings |
| Limit bound | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py -k invalid_limit` | pin passes, and fails if the `1..200` bound is removed |

## Completion criteria
- No hit fixture in the module is a plain dict (AC-003).
- The module fails if `_hit_to_dict()`'s dict passthrough is reintroduced.
- The existing `limit` bound pin passes unchanged (AC-005).

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (row 3) and `scripts/rag/models_data.py` (row 2).
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` schema pin (rows 9, 14).
- The `fmt_list_documents()` `is_error` contract (Plan Blocker Log follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Flip dict hit fixtures to `RagHit` dataclasses | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 2 | Invert the dict-passthrough test into a `TypeError` pin | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 3 | Verify the existing `limit` bound pin still passes | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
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
- **Requirement ID**: REQ-003 (narrow the hit type to the single execution mode), REQ-005 (reject invalid
  count parameters at the boundary)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
