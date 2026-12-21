## Goal
Make `probe_endpoint` accept the list-shape embed reply the live host returns, so the benchmark probe no longer aborts (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only `tools/run_embed_workers_benchmark.py` and its companion test file change. The benchmark itself, its record, and the `embed_workers` value are not touched.

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- Procedure 03 (earlier `seq`) adds `embedding_from_payload`. The tool already imports from `shared` after its `sys.path` insert (lines 41-46), so a `# noqa: E402` import is the established pattern.

## Design decisions
- Keep the tool's own `orjson.loads` decode and its named abort reasons; only the candidate-vector step uses the shared normalizer.
- The probe checks the shape only (no dimension or element rules), as today.

## Alternatives considered
- Using `parse_http_json_value`: rejected, the probe has an `httpx.Response` but already maps `orjson.JSONDecodeError` to its own named reason; the existing decode stays.

## Implementation
### Target file
`tools/run_embed_workers_benchmark.py`

### Procedure
1. Add `from shared.vector_validation import embedding_from_payload  # noqa: E402` after the existing `shared.llm_client` import (line 46).
2. In `probe_endpoint` (line 185), replace line 208 `embedding = payload.get("embedding") if isinstance(payload, dict) else None` with `embedding = embedding_from_payload(payload)`.
3. Replace the guard at lines 209-212 with `if embedding is None:` keeping the message `probe response malformed: missing or empty 'embedding' field`.

### Method
- The decode at lines 205-208 (`orjson.loads`, `JSONDecodeError` to `body is not JSON`) is unchanged.

### Details
- The tool is a repository tool (not rsynced to `/opt/llm`), so no deploy impact.
- Update the function docstring only if it states the object-only shape (it does not today).

### Companion test files
- `tests/tools/test_run_embed_workers_benchmark.py`
  - Procedure: next to `_embed_ok` (line 44) add a helper returning `httpx.Response(200, json=[{"index": 0, "embedding": [[0.5] * EMBEDDING_DIMS]}])`; add a probe-passes case for it beside the existing probe tests (lines 48-89); keep `test_probe_aborts_on_a_malformed_response_payload` (line 89) and add a case for two objects that still aborts with the named reason.
  - Validation: `uv run pytest tests/tools/test_run_embed_workers_benchmark.py -q`.

## Compatibility considerations
- The object shape still passes; the list shape moves from abort to pass; non-JSON, HTTP error, and unreachable keep their reasons.

## Security considerations
N/A: the probe sends the same fixed request and reads one reply; no vector content is printed.

## Rollback considerations
N/A: revert the commit; the tool holds no state.

## Validation plan
- `uv run pytest tests/tools/test_run_embed_workers_benchmark.py -q`
- `uv run ruff check` and `uv run mypy` on the two files
- Live check is a Plan Phase 8 step, not part of this document.

## Completion criteria
- The probe passes for the object and list shapes and aborts with a named reason for connect failure, HTTP 501, non-JSON, and an unrecognized shape (AC-7).

## Out of Scope
- Running the benchmark, the `embed_workers` value, and `config/ingester.toml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-173728 | 20261221-173728 | Files: tools/run_embed_workers_benchmark.py, tests/tools/test_run_embed_workers_benchmark.py. Stale check clean (Step 2). |
| 2 | Add or update the companion tests per Validation plan | Completed | 20261221-173728 | 20261221-173728 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-173728 | 20261221-173728 |  |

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
- **Requirement ID**: `REQ-006` (benchmark probe reads both shapes)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `tools/run_embed_workers_benchmark.py`, `tests/tools/test_run_embed_workers_benchmark.py`
