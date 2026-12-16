## Goal

- Split `scripts/rag/ingestion/file_routing.py:23` so `IngestionFailureReason` comes from `rag.enums` and `ChunkFormatError` stays on the `rag.exceptions` line (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:23` is `from rag.exceptions import ChunkFormatError, IngestionFailureReason`, the first line of the rag import block, above the multi-line `from rag.ingestion.pipeline_utils import (` block at `:24` that lists `ARTIFACT_TYPE_CHUNK` and `ENVELOPE_SCHEMA_VERSION`.
- the split rule for this unit: `rag.enums` sorts before `rag.exceptions` under isort (`pyproject.toml:110`), so the new line is the first rag import in the block
- `FileRouter` and `RoutingResult` / `RoutingStatus` are this module's own vocabulary and are untouched by this Plan (Plan row evidence).

## Design decisions

- Apply the same split shape as seq 27 so the five split files read identically after commit 3, which is what makes the unit reviewable as one mechanical move (Plan Design decision 3).
- Keep the `pipeline_utils` multi-line import untouched: it names no moved declaration (Plan row evidence).

## Alternatives considered

- Fold the new import into the `pipeline_utils` parenthesised block: rejected - they are different modules, and isort keeps them as separate statements.
- Skip this file and rely on the routing tests: rejected - commit 3's `mypy scripts` gate would report the unresolved name.

## Implementation

### Target file
`scripts/rag/ingestion/file_routing.py`

### Procedure

1. Re-locate the rag import block by content (Plan Phase 1).
2. Insert `from rag.enums import IngestionFailureReason` above `:23` and rewrite `:23` as `from rag.exceptions import ChunkFormatError` (Plan Phase 4, REQ-007).
3. Leave the `pipeline_utils` block and every routing constant unchanged (Plan row responsibility).
4. Run `uv run ruff check scripts/rag/ingestion`, `uv run mypy scripts`, and `uv run pytest tests/rag/ingestion/test_ingester.py -q` - the routing paths are covered there (Plan Phase 4 gate list).

### Method

- One line added and one two-name line reduced to one name; no body edits.

### Details

- `tools/check_docstrings_baseline.txt` holds a `rag/ingestion/file_routing.py` row in the rag block; this commit changes no first docstring line, so the row stays valid (Plan row evidence).
- `RoutingStatus` values are the routing vocabulary, distinct from the failure-reason vocabulary the enum carries; the Plan keeps both untouched (Plan row evidence).

## Compatibility considerations

- `FileRouter`, `RoutingResult`, and `RoutingStatus` are imported by `tests/rag/ingestion/test_ingester.py` (seq 33) and by `ingester.py` (seq 29); their import lines are unchanged by this edit.

## Security considerations

- No behavior change in the routing decision or its recorded outcomes.

## Rollback considerations

- Reverting commit 3 restores the single two-name import line (Plan Release unit 3 reason).

## Validation plan

- `rg -n "^from rag\.enums import IngestionFailureReason" scripts/rag/ingestion/file_routing.py` returns one match, and `rag.exceptions`'s line lists only `ChunkFormatError` (AC-4).
- `uv run ruff check scripts/rag/ingestion` reports no isort finding, and `uv run mypy scripts` reports the Phase 1 baseline error state (Plan Phase 1 baselines, AC-4).

## Completion criteria

- The routing module imports the enum from `rag.enums` and keeps `ChunkFormatError` on the `rag.exceptions` line, with no change to routing behavior (REQ-007; AC-4).

## Out of Scope

- the routing rules and envelope constants; `tools/check_docstrings_baseline.txt` rows for the ingestion modules (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the rag import block | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Split the import so the enum comes from `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run ruff, mypy, and the ingestion tests | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4 executed in piprev013 commits d583ba334 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `scripts/rag/ingestion/file_routing.py`

## Execution Result (2026-12-16)
- Verified at `:23` as cited and executed in Commit 3 (d583ba334) with the same pair split; tests pass unchanged.
