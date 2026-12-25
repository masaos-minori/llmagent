## Goal
Replace the stale "Not verified" labels in the ADR-008 Automated Tests rows for INV-08, INV-22 and INV-21 with the evidence that now exists (`REQ-001`: INV-08 row; `REQ-002`: INV-21 and INV-22 rows).

## Scope
**Release unit**: N/A: not part of a release unit
Phase 2 of the Plan; an evidence and wording edit that changes no decision, so it needs no approval and no ledger entry.

## Assumptions
- `tests/db/test_sqlite_helper.py::TestSessionVectorMode` exists with `test_session_default_loads_vec_when_enabled` and `test_session_default_skips_vec_when_disabled` (`rg -n "class TestSessionVectorMode" tests/db/test_sqlite_helper.py` finds it at line 822, checked in Step 3).
- `tests/db/test_session_vector_mode.py::TestEpisodicMemoryModel` exists with `test_no_store_declares_a_long_term_memory_table_besides_episodic` and `test_episodic_memory_has_no_user_facing_slash_command`; both pass (checked in Step 3).
- The Known Deviations bullets for SHARED-003 (line 315) already describe the state and stay unchanged, so `tools/check_known_deviation_sync.py` is unaffected.

## Design decisions
- State only what each cited test asserts; the INV-21 row keeps the owner's verification open under SHARED-003 instead of claiming closure.
- Keep the existing evidence in each row and add to it.

## Alternatives considered
N/A: documentation-only row with no design choice

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Procedure
1. Re-read the three table rows (`rg -n "INV-08 \(the never|INV-22 \(the EventBus|INV-21 \(the state-aware" docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
2. Edit the INV-08, INV-22 and INV-21 rows as below.

### Method
Exact-string replacement inside each row, leaving the pipe-separated columns intact.

### Details
- INV-08 row, 4th cell: replace `INV-08 (the never-load rule and the `rag` load; the `session` enablement condition is Not verified)` with `INV-08 (the never-load rule, the `rag` load, and the `session` enablement condition)`. Append to the evidence cell `, `tests/db/test_sqlite_helper.py::TestSessionVectorMode::test_session_default_loads_vec_when_enabled`, `tests/db/test_sqlite_helper.py::TestSessionVectorMode::test_session_default_skips_vec_when_disabled``.
- INV-22 row, first cell: replace `the Agent memory half of this invariant is Not verified (SHARED-003)` with `the Agent memory half is evidenced by the removed-name scan in `tests/tools/test_removed_memory_surface_scan.py::test_retired_names_are_absent_from_the_scan_roots`, and the absence of a memory JSONL file path itself stays unverified (SHARED-003)`.
- INV-21 row, invariant cell: replace `INV-21 (the state-aware retention half; the memory-model half remains Not verified under SHARED-003)` with `INV-21 (the state-aware retention half, and the memory-model half evidenced by the table-ownership and single-store tests below; the repository owner's verification stays open under SHARED-003)`. Append to the evidence cell `, `tests/db/test_session_vector_mode.py::TestEpisodicTableOwnership::test_no_other_store_declares_an_episodic_table`, `tests/db/test_session_vector_mode.py::TestEpisodicMemoryModel::test_no_store_declares_a_long_term_memory_table_besides_episodic`, `tests/db/test_session_vector_mode.py::TestEpisodicMemoryModel::test_episodic_memory_has_no_user_facing_slash_command``.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/check_adr_invariant_matrix.py` (cited test paths exist), `tools/check_adr_structure.py`, `tools/check_known_deviation_sync.py`.
- `uv run pytest tests/db/test_sqlite_helper.py tests/db/test_session_vector_mode.py -q` (the cited tests pass).
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No "Not verified" remains in the INV-08 row; the INV-22 and INV-21 rows state what is and is not evidenced.
- Every cited test id exists and passes.
- SHARED-003 is still described as open.

## Out of Scope
- The Known Deviations bullets, Decision text, and closing SHARED-003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the INV-08, INV-22 and INV-21 rows of the Automated Tests table | Completed | 20261225-103612 | 20261225-103612 | Files: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md. |
| 2 | Run the ADR checkers, the cited tests and the documentation gates | Completed | 20261225-103612 | 20261225-103612 | documentation-only: ADR checkers, run_validation_gates and 353 cited tests passed |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-101436_adramd001_reconcile-adr-wording-with.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-101926
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
