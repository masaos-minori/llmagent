## Goal

Add regression guards that `HitDict` cannot be reintroduced in the rag-pipeline models module and that
`DocumentItem.title` accepts `None`, matching the existing symbol-absence guard pattern (REQ-002 delete
the dead type, REQ-004 nullable title).

## Scope
**Release unit**: N/A: not part of a release unit

- Add a `HitDict` symbol-absence guard to `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py`,
  alongside `test_rag_search_models_removed` (`:11-24`).
- Add a `DocumentItem.title` nullability guard in the same module.
- No production file changes here; row 1 owns them.

## Assumptions
- Row 1 (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`) lands first: the `HitDict` guard is
  written against the post-deletion module, and the title guard against the widened annotation.
- Frozen row 5 cites `test_mcp_rag_pipeline.py:9-25` as the guard pattern; at HEAD `70d4833ce` the guard
  function body is `:11-24`. Frozen rows are not rewritten (Plan Freeze).
- The module already imports the models module with `importlib` (`:14-20`), so no new import style is
  introduced.

## Design decisions
- Symbol absence is asserted with `hasattr(mod, "HitDict")` on the imported module, exactly as
  `RagSearchRequest`/`RagSearchResponse` are asserted at `:19-24`, so a reintroduction fails with the
  same style of message (AC-002).
- Title nullability is checked through `typing.get_type_hints(DocumentItem)["title"]` and a
  `NoneType in get_args(...)` assertion: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` uses
  `from __future__ import annotations`, so `DocumentItem.__annotations__` holds strings and only
  typing.get_type_hints resolves `str | None` into checkable objects.

## Alternatives considered
- Assert `DocumentItem.__annotations__["title"] == "str | None"` — rejected: it pins the source spelling
  rather than the resolved type and breaks on any equivalent formatting.
- Add the guards to `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` — rejected: row 4
  owns that file and it pins runtime serialization, not model shape; the removal-guard set lives here.

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py`
### Procedure
- Add `test_hit_dict_removed()` under the existing `# ── Model removal guard ──` block, importing the
  models module and asserting `not hasattr(mod, "HitDict")`.
- Add `test_document_item_title_is_nullable()` asserting `NoneType` is part of the resolved `title` type.
### Method
Two module-level guard tests; no fixture, no monkeypatching, no async.
### Details
- The absence guard must import the module once and reuse it for both assertions so a partial import
  failure cannot hide the `HitDict` check.
- `DocumentItem` is importable at module level
  (`from mcp_servers.rag_pipeline.rag_pipeline_models import DocumentItem`); the module already imports
  `rag_pipeline_server` at `:32`, so the package import path is proven in this test environment.

## Compatibility considerations
N/A: test-only file; it only tightens regression coverage.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New guards | `uv run pytest tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | both guards pass |
| Guard fails on reintroduction | re-add `HitDict` locally, run the same command, then revert | the guard fails (mutation check) |
| Suite isolation | `uv run pytest tests/mcp_servers/rag_pipeline/` | no new failure |

## Completion criteria
- The module fails if `HitDict` reappears in `rag_pipeline_models.py` (AC-002).
- The module fails if `DocumentItem.title` becomes non-nullable (AC-004).

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` (row 1).
- `tests/mcp_servers/rag_pipeline/test_document_manager.py` pins (row 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `HitDict` absence guard | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 2 | Add the nullable-title guard | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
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
- **Requirement ID**: REQ-002 (delete the dead `HitDict`), REQ-004 (nullable `DocumentItem.title`)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py`
