# Implementation procedure: scripts/rag/ingestion/chunk_splitter.py

## Goal
- Remove the private _map_failure_class and call the shared `map_failure_class` from `pipeline_utils.py`, moving the existing classification point to its single shared home (REQ-001, AC-1).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 1 with the enums and pipeline_utils rows).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — `scripts/rag/ingestion/chunk_splitter.py:117` (private mapper def) and `:262` (its call, FileOutcome(path, "failed", reason=_map_failure_class(e))) verified unchanged at revision bca66ea45e6a; no test imports the private symbol (row evidence, re-verified by `rg _map_failure_class` hitting only this module).
- Depends on the sibling document `implementations/20261222-202326_02_scripts_rag_ingestion_pipeline_utils.py.md` landing first (the shared mapper is defined there).
- Size-gate posture: this module is 31248 B against the 32768 B gate (Plan Design predictable fallout check; re-verified) — this change deletes ~11 lines net, adding headroom.

## Design decisions
- Straight substitution, no local wrapper: reason=_map_failure_class(e) becomes `reason=map_failure_class(e)`; the branches are byte-equivalent for the three existing mappings (REQ-001), and the httpx branch is inert here (the chunk split path raises no httpx errors).

## Alternatives considered
- Keep the private mapper as a thin delegate to the shared one: rejected — a wrapper keeps a second name to keep green for no contract (the row says remove).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
- Delete _map_failure_class (`:117-127`) including its docstring.
- In the failure path at `:262`, call `map_failure_class(e)` instead.
- Extend the module's existing `from rag.ingestion.pipeline_utils import (...)` line with `map_failure_class`; drop `IngestionFailureReason` and exception-type imports only if they become unused after the deletion (ruff gate enforces either way — verify remaining uses of `ChunkFormatError`, `PipelineValidationError`, `IngestionFailureReason` elsewhere in the module first).

### Method
- Deletion plus one call-site substitution; the classification behavior of the failed-outcome path is unchanged for every exception type that reaches `:262`.

### Details
- The failure dict/counter semantics around `:262` (`FileOutcome(..., reason=...)`) stay as-is; only the producing function changes.

### Companion test files
- None: the row's Related Tests file is not a Plan row; its existing failure-reason pins prove the mapping unchanged without modification (AC-1 component).

## Compatibility considerations
- No test imports the private symbol (verified), so removal is invisible to tests; existing reason-value pins in `test_chunk_splitter.py` must stay green unmodified.

## Security considerations
- N/A: relocation of an existing classification function.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` (Plan Phase 5 targeted set; pins green unchanged).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence.

## Completion criteria
- _map_failure_class no longer exists in the repo; the failure path classifies through the shared mapper with unchanged reason outcomes (AC-1 component).

## Out of Scope
- The mapper body itself (pipeline_utils row); other chunk_splitter behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the private mapper and call the shared one | Completed | 20261223-074900 | 20261223-074900 | Deleted the private mapper (def+docstring+body); import map_failure_class from pipeline_utils; call site now reason=map_failure_class(e); rg confirms the private name is gone from the repo |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074900 | 20261223-074900 | ruff/mypy clean; test_chunk_splitter green unmodified; module size 30838 B (under the 32768 gate after removal); gates Pass |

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
- **Requirement ID**: `REQ-001` (classification point moves to the shared mapper)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`
