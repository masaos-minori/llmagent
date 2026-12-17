## Goal
Remove the inert `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:53-54` of the `SimpleNamespace` fixture builder in `tests/rag/test_pipeline_refiner_fallback_counters.py` (REQ-001: delete the inert fixture kwargs; REQ-003: change nothing else).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the kwarg pair at the cited lines of this one file. Out of scope: every other file.

## Assumptions
- No `scripts/` code reads these attributes on a pipeline fixture: `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in the Plan's Step 3).
- Cited line numbers may drift; locate the pair by content (`embed_retry=3,` directly followed by `embed_workers=4,`).

## Design decisions
- Delete both kwargs together; keep every other kwarg and the surrounding builder unchanged.

## Alternatives considered
N/A: pure two-line deletion with one possible form.

## Implementation
### Target file
`tests/rag/test_pipeline_refiner_fallback_counters.py`

### Procedure
1. Open `tests/rag/test_pipeline_refiner_fallback_counters.py` and locate the pair at `:53-54`.
2. Delete the two lines `embed_retry=3,` and `embed_workers=4,`.

### Method
Plain text edit of the fixture keyword list; no other line changes.

### Details
- The builder returns `SimpleNamespace(**defaults)`; no test in this file reads `embed_retry` or `embed_workers` (the Plan's row evidence: the `rg` matches only the two kwarg lines).

## Compatibility considerations
N/A: test-only change; no public interface involved.

## Security considerations
N/A: no security-relevant change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -q` passes.
- `rg -n -e embed_retry -e embed_workers tests/rag/test_pipeline_refiner_fallback_counters.py` reports no match.
- `uv run ruff check tests/rag/test_pipeline_refiner_fallback_counters.py` is clean.

## Completion criteria
- The two kwargs are absent from `tests/rag/test_pipeline_refiner_fallback_counters.py` and the file's collected case count is unchanged.

## Out of Scope
- Ingestion raw-dict fixtures, the guard module `tests/rag/test_removed_rag_config_fields.py`, and any `scripts/` or `tools/` file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-145738 | 20261217-145738 | Files: tests/rag/test_pipeline_refiner_fallback_counters.py; stale check clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the Validation plan checks | Completed | 20261217-145739 | 20261217-145739 | ruff and gates clean; tests/rag 1104 passed, 1 unrelated pre-existing failure (ignored leftover scripts/rag/mcp); case count 1105 unchanged; full suite once at batch end |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261216-192753_testfix001_rag-fixture-namespace-residue.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-142844_testfix001_rag-fixture-namespace-residue.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-143757
- **Related target files**: `tests/rag/test_pipeline_refiner_fallback_counters.py`
