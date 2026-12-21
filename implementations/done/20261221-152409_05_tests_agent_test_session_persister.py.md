## Goal

Convert the finalize mocks and behavior locks in this test file to the marker API and add the re-entry suffix test, the compressed-shorter test, and the failure-path marker-not-recorded assertion (REQ-002, REQ-003, REQ-007; AC-1, AC-2, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 5 of `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`. One file is modified: this test file. Not a companion — it is named in `Related Tests` of two Plan rows (rows 1 and 3), so companion condition 2 fails and this row gets its own document.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `_memory_ctx` at `tests/agent/test_session_persister.py:613-624`, `test_converts_history_and_records_finalized_after_success` at `:628-641` (assertion `record_memory_finalized.assert_called_once_with(7, 2)` at `:641`), `test_skips_an_already_finalized_history` at `:680`, `test_a_grown_history_is_finalized_again` at `:690` (line numbers corrected in this cycle); confirmed.
- Existing asserted behavior is preserved where the contract is unchanged; only the finalize mocks and the record assertion move to the marker API (Plan Step 4).
- Post-freeze landing recorded in this cycle: the memrev004 Plan landed three cases in the same block (partial run, complete run, deadline callable); their `record_memory_finalized` assertions execute the renamed path and converted with the locks — the complete-run assertion becomes marker-based (high-water 2 on the fixture's first-finalize suffix rows). The AC-3 failure-path assertion already existed in the parametrized containment lock; converted by rename only.

## Design decisions

- New cases follow the file's existing `TestPersistSessionMemories` style (async test methods, mocked session, `AsyncMock` `on_session_stop`); the suffix fetch is mocked at the session delegation level (`memory_finalized_marker`, `fetch_messages_after`) so this module stays a unit test (Plan row 5).

## Alternatives considered

- N/A: test-only row.

## Implementation
### Target file
`tests/agent/test_session_persister.py`

### Procedure

- Adapt `_memory_ctx` (`:613-624`) and the finalize mocks to the renamed accessors (`memory_finalized_marker`, `record_memory_finalized_marker`) and a mocked suffix fetch returning rows with ids.
- Convert `test_skips_an_already_finalized_history` (`:680`) and `test_a_grown_history_is_finalized_again` (`:690`) to marker semantics.
- Add re-entry test: recorded marker 10, persisted rows 11-12 -> `on_session_stop` receives only those two rows, marker recorded as 12 (REQ-003, AC-1).
- Add compressed-shorter test: recorded marker 10, snapshot history shorter than 10 rows but persisted suffix non-empty -> finalization runs, new turns included (REQ-007, AC-2).
- Add the failure-path assertion: `on_session_stop` raising -> the marker is not recorded (AC-3).
- Convert `test_converts_history_and_records_finalized_after_success` (`:628`) to the suffix/marker contract (the `:641` record assertion becomes marker-based).

### Method

Fixture and lock conversion plus three new cases; run the converted locks green before adding the new cases.

### Details

- The persister implementation being locked is row 3's document; this document executes at plan Step 4 against it.

## Compatibility considerations

- No other test module references this file; the rename regression modules listed in document 01 run independently.

## Security considerations

- N/A: test-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Converted locks and new cases | `uv run pytest tests/agent/test_session_persister.py` | Re-entry suffix-only finalize; compressed-shorter finalize; marker recorded only on success (AC-1, AC-2, AC-3) |
| Gates | `uv run python tools/run_validation_gates.py` | No finding |

## Completion criteria

- The three failure-direction locks plus the two new cases pass with marker semantics (REQ-003, REQ-007, AC-1, AC-2, AC-3).

## Out of Scope

- The persister gate rework itself (row 3); the accessor rename (row 1); the real-DB cases for `fetch_messages_after` (row 6, document 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 4 | Convert mocks/locks to the marker API and add the re-entry, compressed-shorter, and failure-path cases per Procedure (REQ-003, REQ-007, AC-1, AC-2, AC-3) | Completed | 20261221-174500 | 20261221-180335 | Changed: `tests/agent/test_session_persister.py`; executed against row 3 (document 03); memrev004 cases converted too (see Assumptions) |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-174500 | 20261221-180335 | Gates Pass; 46 passed |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-007`
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-152409
- **Related target files**: `tests/agent/test_session_persister.py`
