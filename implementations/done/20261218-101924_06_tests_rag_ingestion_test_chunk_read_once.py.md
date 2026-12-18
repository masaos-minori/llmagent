## Goal

Add `tests/rag/ingestion/test_chunk_read_once.py`: the counting regression tests that lock the one-parse-per-file guarantee (REQ-006, AC-1, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: no test counts parses today (`rg` over `tests/rag/ingestion` finds no parse-count assertion); fixtures to reuse are `_make_chunk_json` (`tests/rag/ingestion/test_rag_ingester.py:33`) and `_make_ingester` (`:69`), with `mock_http_client`-style embedding stubs where `ingest_all` reaches the embedding step.
- The cache counts only when `ChunkReadCache` calls `read_chunk_json` by module-global name (seq 01 design), so patching `rag.ingestion.pipeline_utils.read_chunk_json` with a delegating wrapper observes every parse.

## Design decisions
- Corrected 20261218 (adversarial verification): the constructor defaults bind `read_chunk_json` at module import, not at call time. The contract holds through the wiring: `RagIngester` injects the `ChunkReadCache` into every collaborator (seq 05) and the cache calls `read_chunk_json` by module-global name (seq 01), so one patch of `rag.ingestion.pipeline_utils.read_chunk_json` sees every parse in a run (REQ-006).
- The tests build a two-file, one-URL group through `RagIngester.ingest_all` (the real run path), not by calling stages directly — the guarantee is about a run.

## Alternatives considered
- Assert memo hit counts on `ChunkReadCache` internals: rejected — internal counters are not the contract; parse counting at the reader boundary is behavior-level.

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_read_once.py` (created 20261218 by this procedure)

### Procedure
- Test 1 (`test_each_chunk_file_parsed_once_per_run` (new)): two valid chunk files, one URL group; patch the reader with a counting delegate; run `ingest_all`; assert count == 2 (one parse per file) with the group still ingested successfully.
- Test 2 (`test_rejected_file_parsed_once_for_sidecar` (new)): one malformed chunk file; grouping rejection and the `.error.json` sidecar both need the result; assert the file is parsed exactly once and the rejection/sidecar assertions of REQ-005 still hold (reason `parse_failed`, sidecar exists).
- Test 3 (`test_edited_file_is_reread` (new)): read a file through the cache, change its content (`st_size`/`st_mtime_ns` identity), assert a re-parse; and assert a `clear()` forces a re-parse with unchanged content.

### Method
- Reuse `_make_chunk_json(...)`/`_make_ingester(tmp_path)` fixtures; monkeypatch `rag.ingestion.pipeline_utils.read_chunk_json` for the counting window; keep embedding stubbed so no network call runs.

### Details
- File stays small (three tests, < 150 lines); no new fixtures beyond the reused helpers; deterministic (no sleeps, no time dependence beyond identity assertions).

## Compatibility considerations
- The file must pass against both the pre-wiring state (seq 01 only would fail Test 1 by design — write the file together with seq 05 wiring, per the plan's phase order) and the final state.
- `tests/rag/ingestion` has no taxonomy classification requirement (plan target row).

## Security considerations
N/A: test-only, tmp_path fixtures.

## Rollback considerations
N/A: delete the file (new, no dependents).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_chunk_read_once.py` | the file itself | `uv run pytest tests/rag/ingestion/test_chunk_read_once.py -q` | 3 tests green |
| Suite integration | full ingestion directory | `uv run pytest tests/rag/ingestion -q` | 568 collected (565 baseline + 3 new), green once seq 07 re-points the alias caller |

## Completion criteria
- The three assertions hold against the wired implementation, and each fails when the cache is bypassed (mutation witness: temporarily bypassing the memo must flip Test 1/Test 2 counts).

## Out of Scope
- Cache internals unit assertions (seq 01's validation runs through this file); sidecar content schema tests (owned by `test_file_routing.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-133133 | 20261218-133133 | Files: tests/rag/ingestion/test_chunk_read_once.py (new) |
| 2 | Add the three counting tests per Validation plan | Completed | — | 20261218-133133 | 3 tests green; all three plan mutations witnessed: no-memoize flips Test 1, identity-key drop flips Test 3, error-memo removal flips Test 2 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-133133 | 20261218-134631 | gates green incl. (new)-marker removal; row 3 closes with the end-of-batch full run |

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
- **Requirement ID**: `REQ-006` (counting regression tests); `REQ-001` (the guarantee under test)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `tests/rag/ingestion/test_chunk_read_once.py`
