# Implementation procedure: scripts/rag/ingestion/pipeline_utils.py

## Goal
- Add public `map_failure_class` (new) to `pipeline_utils.py` as the single exception-to-reason classification point, with the existing branches plus the httpx branch, so every catch point shares one mapper (REQ-001, AC-1).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 1 with the enums row).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — all code evidence rows `unchanged` at revision bca66ea45e6a; `rules/coding.md` changed only in its Store-connections row (unrelated); size-gate headroom verified against source: `pipeline_utils.py` is 21335 B against the 32768 B gate (`tools/check_module_size.py`), comfortable for one function.
- `pipeline_utils.py` is already imported by `embedding.py`, `file_routing.py`, and `chunk_splitter.py` (row evidence, verified); adding `import httpx` at module level is inside the `rag` layer and allowed by the importlinter contracts (`include_external_packages = True`, Plan Design architecture analysis).

## Design decisions
- Signature mirrors the private mapper it replaces: `map_failure_class(exc: BaseException) -> IngestionFailureReason` — the shared home is this module precisely because all three classification consumers already import it (Plan Design single-shared-mapper route; the Issue's AI instruction).
- Branch order: `OSError` -> `STORAGE_FAILED`, `ChunkFormatError` -> `PARSE_FAILED`, `PipelineValidationError` -> `VALIDATION_FAILED`, `httpx.HTTPStatusError` and `httpx.RequestError` -> `EMBEDDING_FAILED`, fallback `UNEXPECTED_FAILURE` (REQ-001 order). The httpx branch sits before the fallback; httpx exceptions are not OSError subclasses so branch order relative to the others is not load-bearing — placement keeps failure-order readability.
- Public name `map_failure_class` (new) (no underscore): the module is the shared classification home, and its public surface is the contract for the three consumers (row 2 responsibility).
- Failed-entry shape (REQ-002 carrier): one uniform 3-tuple alias `FailedEntry = tuple[Path, str, str | None]` defined here, used by all catch-point producers and the routing consumer; a mixed 2-tuple/3-tuple union was rejected because every construction site is inside the target rows (or their companion tests), so no caller needs the old 2-tuple shape preserved.

## Alternatives considered
- Keep a private copy per module: rejected — that is the current defect shape (three vocabularies drifting); the Plan names one shared mapper as the fix.
- `httpx.HTTPError` base class instead of the two named subclasses: considered — the Plan REQ-001 pins the two named classes; keeping the explicit pair documents which failures map to `EMBEDDING_FAILED`.

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`

### Procedure
- Add `import httpx` to the module imports; add `from rag.enums import IngestionFailureReason`, `from rag.exceptions import ChunkFormatError, PipelineValidationError` (verify which of these the module already imports before extending), and `from pathlib import Path`.
- Add the shared failed-entry alias `FailedEntry = tuple[Path, str, str | None]` (path, typed reason, optional exception text) with a short comment naming its consumers (`embedding.py` prepare, `file_routing.py` route, `ingester.py` failure drains) — this is the shape REQ-002 requires to carry `detail` from catch points to routing.
- Add `map_failure_class(exc: BaseException) -> IngestionFailureReason` beside the other public helpers, body per the REQ-001 branch order above, with a docstring stating it is the single classification point for ingestion catch points and naming the httpx branch (fetch/embed transport failures map to `EMBEDDING_FAILED`).

### Method
- Pure function, no logging; the copy comes from `chunk_splitter.py:117-127` (`_map_failure_class`, removed in the sibling row) with the httpx branch added — branch bodies byte-comparable to the private mapper for the three existing branches (REQ-001 "existing branches preserved").

### Details
- The `rag.exceptions` import must not create a cycle: `chunk_splitter.py` already imports both exception types and this module (Plan Design dependency scan).

### Companion test files
- None: the row's Related Tests file is not a Plan row; its call-site coverage is validated by the chunk_splitter sibling document and this document's Validation plan.

## Compatibility considerations
- New public name in a shared module: `tests/rag/test_removed_utils_names.py` style kept-name checks are unaffected (addition, not removal).
- `validate_envelope`/`ENVELOPE_SCHEMA_VERSION` untouched (additive `detail` key needs no envelope version bump, Plan Design persisted-schema check).

## Security considerations
- Single mapper prevents catch-point drift where an unclassified exception could smuggle message text into a typed field (REQ-001 is the defect class this closes).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_ingester.py -q` (call-site coverage; Plan Phase 5 targeted set).
- `uv run lint-imports` (Plan Phase 5; the new httpx external import must keep contracts green), `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence.

## Completion criteria
- The mapper exists with all five mapped branches plus fallback; `chunk_splitter.py` calls it (sibling row) with the three existing branches' outcomes unchanged (AC-1 component).

## Out of Scope
- Catch-point rewiring (embedding.py, file_routing.py sibling rows); the enum member (row 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add map_failure_class with the httpx branch | Completed | 20261223-074900 | 20261223-074900 | Added httpx import, rag.enums/rag.exceptions extension, FailedEntry alias with consumer comment, and map_failure_class with the httpx branch before the fallback |
| 2 | Run the validation sequence (`rules/toolchain.md`) incl. `uv run lint-imports` | Completed | 20261223-074900 | 20261223-074900 | lint-imports 10 kept 0 broken; ruff/mypy clean; targeted pytest 195 passed; gates Pass |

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
- **Requirement ID**: `REQ-001` (single shared mapper incl. httpx branch)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`
