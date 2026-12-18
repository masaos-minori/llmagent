## Goal

Pin the dormant entry-point state with a new unit-test module `tests/rag/ingestion/test_ingester_entry_capacity.py`: `main()` passes no tracker and `_process_url_groups` forwards none (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 (implementation pass; `scripts/rag/ingestion/ingester.py` changed since the evidence revision `632771286` — re-anchored live): `main()` at `scripts/rag/ingestion/ingester.py:631-656` calls `ingester.ingest_all(args.force)` at `:651` (one positional argument, no `capacity` keyword), closes the ingester in a `finally` at `:652-653`, and returns `summary.exit_code()`; `_process_url_groups` (`:604`) calls `self.ingest_url_group(doc_mgr, db, doc_store, url, paths, force)` at `:620` with no `capacity` argument; no test asserts these call arguments today — `tests/rag/ingestion/test_ingestion_summary.py` exercises `main()` only for its exit code through `_main_exit_code` (`:69-77`) (plan row corrected during the 20261218 planning re-verification).
- Fixture convention: neighboring modules import shared helpers from `tests.rag.ingestion.test_ingester` (the pattern stated in `tests/rag/ingestion/test_ingestion_summary.py:9-10,22-26`); this module follows it for the ingester fixture and imports `ChunkGeneration` from `scripts/rag/ingestion/chunk_grouping.py` (`:29`) for the grouping key.
- Landing order: this row lands first (plan Phase 1), green against the current code (the tests pin the existing state; they are the tripwire, not a red-first test).

## Design decisions
- `test_main_passes_no_capacity_tracker_to_ingest_all` (new): patch `sys.argv` with `["ingester.py"]`, replace `rag.ingestion.ingester.RagIngester` with a `MagicMock` class whose instance records the call and returns a summary double with `exit_code()` 0; assert `ingest_all` called once, the call carries exactly the `force` positional argument, `"capacity"` is absent from the keyword arguments, `close()` was called, and `main()` returns 0 (the plan Tests design, taken). The assertion is `kwargs.get("capacity") is None` plus the positional-argument count, so an explicit `capacity=None` call stays accepted as the same state (plan Tests note).
- `test_process_url_groups_forwards_no_capacity` (new): build a real ingester with the `_make_ingester` helper, patch `RagIngester.ingest_url_group` with a spy returning a result double, run `_process_url_groups` over a one-group `url_groups` dict keyed by one `ChunkGeneration` (all fields placeholders) with `force=False`, and assert the single call carries no `capacity` argument (positional or keyword).
- New file lives in the `tests/rag/ingestion` unit-test area; no subprocess, no DB write beyond fixtures already used by the helpers.

## Alternatives considered
- Asserting via `test_ingestion_summary.py`'s existing main-exit tests: rejected — those tests assert exit codes through a stand-in and would not detect a tracker argument; a dedicated module makes the tripwire explicit (the plan names a new file).

## Implementation
### Target file
`tests/rag/ingestion/test_ingester_entry_capacity.py`

### Procedure
- Create the module with the two tests per Design decisions; module docstring names the plan REQ-004 purpose (entry-point dormancy tripwire) and cross-links `tests/rag/ingestion/test_ingestion_summary.py` as the exit-code precedent.

### Method
- Plan Phase 1; run green against the current code, then run mutation (1): make `main()` pass a tracker object to `ingest_all` and record that the entry-point test fails; restore the code (plan Tests evidence).

### Details
- Mutation (2) — deleting the `capacity is None` short-circuit in `_capacity_refuses_write` and watching an existing no-tracker `ingest_all()` test fail — is run at plan Phase 4, recorded against seq 01's Validation plan (the entry-point test deliberately does not cover it, per AC-5).

## Compatibility considerations
- The tests pin call shape, not guard behavior: the guard, its refusal tests (`test_rag_ingester.py`, `test_ingestion_summary.py`) and INV-23 stay green unmodified (REQ-005).
- Suite delta: 2 new tests recorded against the directory baseline (563 collected at 20261218).

## Security considerations
N/A: test-only change (spies and tmp fixtures).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester_entry_capacity.py` | unit with spies | `uv run pytest tests/rag/ingestion/test_ingester_entry_capacity.py -q` | Green; fails when `main()` passes a tracker (AC-5) |
| Mutation (1) | plan Tests section | flip `main()` and restore | Entry-point test witnessed failing; recorded |
| Existing suites | unchanged tests | `uv run pytest tests/rag/ingestion tests/integration/test_capacity_policy_invariant.py -q` | Green, unmodified (REQ-005) |

## Completion criteria
- Both entry-point tests pass and together pin `main()` and `_process_url_groups` as tracker-free; mutation (1) is witnessed failing and recorded (AC-5).

## Out of Scope
- The docstrings (seq 01); the owner comment (seq 02); the docs (seq 03/04); mutation (2) execution (plan Phase 4, recorded by seq 01); the wiring decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 (mutation 1 recorded) |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — | implemented and validated 20261218 (mutation 1 recorded) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 (mutation 1 recorded) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 03/04 |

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
- **Requirement ID**: `REQ-004` (entry-point tests pin the dormant state)
- **Source issue**: issues/20261214-215050_ingestrev006_capacity-guard-inactive-production.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180311_ingestrev006_capacity-guard-inactive-production.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-113112
- **Related target files**: `tests/rag/ingestion/test_ingester_entry_capacity.py`
