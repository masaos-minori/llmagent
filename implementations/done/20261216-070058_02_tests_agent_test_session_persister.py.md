## Goal

- Write the four read-failure tests first, then swap the fixture: a new `TestPersistSessionDiagnosticsReadFailure` (new) class (4 tests, REQ-006 a-d) authored red against the unmodified helpers, and the `db` fixture's StateStore patch (tests/agent/test_session_persister.py:78) changes from `side_effect=RuntimeError` to `return_value=_mock_store()` with a comment; all 38 existing tests keep byte-identical bodies (REQ-005, REQ-006).

## Scope

**Release unit**: labeling change with its fixture swap and failing-first tests

## Assumptions

- Verified at HEAD 146f02001 (749 lines), unchanged since e18fd3440: the `db` fixture is :73-80 (StateStore patch :78); `_mock_store()` is :238-244; the StoreClose class's `_persist()` helper wiring is :250-256; close pair `test_closes_store_when_a_query_raises_sqlite_error` :270-273 and `test_close_failure_is_logged_and_contained` :288-296; Containment class :147-173 (`test_store_failure_is_reported_and_does_not_escape` :164); ErrorText class :176-217 with `_FAIL` :179 / `_MASKED` :180 and `test_close_failure_log_is_masked` :220; RoundTrip `EXPECTED_KEYS` :304 and `test_stored_content_parses_with_orjson_and_preserves_keys` :335-350 (`set(parsed) == EXPECTED_KEYS` :350); deadline pair `test_spent_deadline_skips_both_read_groups_and_labels_the_summary` :509-525 (list assertion :525) and `test_live_deadline_reads_normally_and_labels_nothing` :533-548 (`"partial_sections" not in summary` :547); gate test :551-574 with the `wraps=` patches :561-570.
- The fixture swap is required by the Plan's source-study finding: with the fixture-wide raising patch, every fixture-based persist test would start storing `partial_sections == ["workflow_counts"]`, breaking the roundtrip key-set test, the store-failure `assert_called_once`, and the live-deadline no-label test; `return_value=_mock_store()` preserves the fixture's purpose (never constructing a real StateStore) via the function-scoped `MagicMock(spec=StateStore)` (Plan Design decision 2).
- New tests a-b inject through the fixture-provided mock: a-c patch `store.get_task_count` side effects or `patch.object(persister._diagnostic_store, "fetch", ...)` mirroring the existing `_persist()` wiring (:250-256); test (d) pre-saves a `kind="rag_query"` row with unparseable content through the fixture's in-memory DiagnosticStore and asserts `rag_query_count == 1`, `rag_stage_outcomes == []`, one entry-naming WARNING, and `"partial_sections" not in summary`.
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the four failing-first tests plus the fixture swap and the helper semantics) because the new tests are red against the unmodified helpers and the fixture swap is required for the existing suite to stay green under the new semantics; commit 2 (phase 3) is the two doc sentences. Phase 4 is the gate run.
- Verified at HEAD 146f02001: both code/test target files are unchanged since evidence revision e18fd3440 (git log shows no commits touching them), but 65 plan citation anchors were off at HEAD and were fixed during revalidation - the `_rag_summary()` body ends at :273 (not :278), its branches are :269-270 (inner payload) and :271-272 (outer read), the count line is :264, the gates are :209-210 and :257-258; in the test file the db fixture is :73-80 (StateStore patch :78), _mock_store is :238-244, the ErrorText class starts :176, test_close_failure_log_is_masked is :220, and the gate test starts :551.

## Design decisions

- Failures move from fixture-wide to explicit per-test injection (Plan Design decision 2): the comment added at the fixture states that a swallowed read failure is no longer invisible in the summary (REQ-005).
- Masking assertions mirror `TestPersistSessionDiagnosticsErrorText` (`_FAIL`/`_MASKED` pattern, :179-180): the new class asserts the type name plus masked text appears and SECRETVALUE and /opt/llm never appear (REQ-006 a, AC-2).
- The pinned behavior locks stay byte-identical: deadline pair (:509-525, :533-547), gate test (:551-574), close pair (:270-273, :288-296), `test_close_failure_log_is_masked` (:220-236), ErrorText masking tests (:176-217), roundtrip key-set tests (:299-377), containment tests (:147-175) (AC-5).

## Alternatives considered

- Keep the raising fixture and edit the three affected tests (rejected - violates byte-identical locks, Plan Design decision 2).
- Add a second fixture variant (rejected - doubles infrastructure for no semantic gain).

## Implementation

### Target file
`tests/agent/test_session_persister.py`

### Procedure

1. In commit 1 (Plan phase 1): write `TestPersistSessionDiagnosticsReadFailure` (new) with tests (a) `sqlite3.OperationalError` from `store.get_task_count` - stored summary has `partial_sections == ["workflow_counts"]`, `db.count() == 1`, the view "captured partially" warning names workflow_counts, caplog holds exactly one new WARNING with `OperationalError: <masked>` and no SECRETVALUE or /opt/llm; (b) same injection with `RuntimeError`; (c) `sqlite3.Error` from `persister._diagnostic_store.fetch` via `patch.object` - `partial_sections == ["rag_summary"]`, exactly one new WARNING; (d) malformed-payload case per Assumptions. Run the suite against the unmodified helpers and record the red shape (a-c fail on the missing label, d on the missing warning).
2. In commit 1 (Plan phase 2, same commit): flip the fixture patch line to `return_value=_mock_store()` with the explanatory comment; re-run the module - 42 collected, all green with the sibling helper edits landed.

### Method

- One new test class (4 tests) plus one fixture line change and one comment; zero edits to the 38 existing test bodies.

### Details

- Baseline 38 collected at HEAD (re-captured at execution time with `--collect-only`); expected 42 after this procedure.
- Test (d)'s assertion set pins the REQ-003 count semantics (`rag_query_count == 1` with `rag_stage_outcomes == []`), not the warning text.

## Compatibility considerations

- The fixture swap keeps tests that inject failures in their own bodies (StoreClose class, containment tests, ErrorText save-failure tests, `test_close_failure_log_is_masked`) unaffected - they patch inside the test (AC-5).

## Security considerations

- Test changes only; the masking assertions strengthen the no-secret guarantee (AC-2).

## Rollback considerations

- Commit 1 reverts as one unit (with the sibling helper changes).

## Validation plan

- `uv run pytest tests/agent/test_session_persister.py -q`: 42 collected, all pass (AC-6).
- `git diff -- tests/agent/test_session_persister.py`: only the fixture patch line, its comment, and the new class added; pinned tests untouched (AC-5).
- The failing-first record (red run output before the helper edits) is included in the completion report (AC-6).

## Completion criteria

- Read failures are covered by explicit per-test injection and the fixture no longer hides the swallow (REQ-005, REQ-006; AC-5, AC-6).

## Out of Scope

- the deadline pair, the gate test, the StoreClose/Containment/ErrorText/RoundTrip test bodies, and `_mock_store()` itself (reused unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Author the four failing-first tests and record the red shape | Completed | — | 2026-12-17 | REQ-006; commit 1; Plan step 1; failing-first per the Issue AI Implementation Instruction |
| 2 | Flip the db fixture patch to return_value=_mock_store() with the comment | Completed | — | 2026-12-17 | REQ-005; commit 1; Plan step 2 |
| 3 | Run the module at 42 collected with byte-identical existing bodies | Completed | — | 2026-12-17 | AC-5, AC-6 |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: issues/20261214-111829_sessrev005_report-summary-read-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191157_sessrev005_report-summary-read-failures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-070058
- **Related target files**: `tests/agent/test_session_persister.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 7998a0097: the test file is unchanged since evidence revision e18fd3440 (749 lines) - every quoted anchor held exactly (`db` fixture :74, StateStore patch :78, `_mock_store` :238, ErrorText class :176 with `_FAIL`/:179 `_MASKED`/:180, `test_close_failure_log_is_masked` :220, StoreClose :247, RoundTrip :299/:304/:350, deadline pair :509/:533, gate test :551). Baselines re-captured with `--collect-only`: 38 + 19 (`test_session_transition.py`), matching the Plan.
- Executed in commit ef15c648d: failing-first red run recorded before the helper edits - `test_operational_error_labels_workflow_counts_and_logs_once` and `test_runtime_error_labels_workflow_counts_and_logs_once` and `test_fetch_error_labels_rag_summary_and_logs_once` failed with `KeyError: 'partial_sections'`, `test_malformed_payload_counts_and_is_reported` failed on the missing WARNING; then the fixture patch flipped to `return_value=_mock_store()` with the explanatory comment and all 42 went green. Drift 1: test (d) sets `db.conn.row_factory = sqlite3.Row` - `_MemDb` defaults to tuple rows and `DiagnosticStore.fetch` `dict()`s real rows (`TypeError: object is not iterable`), a fixture limitation no existing test ever surfaced because persist never stored rag rows. Drift 2: test (d) pins the stored `rag_stage_outcomes` as `{"_redacted": True, "count": 0}` instead of the REQ-006 text `== []` - `DiagnosticStore.save` redacts list fields at write time (agent_09_01 storage posture), so the redaction descriptor is the persisted form of the helper's empty list (count 0 pins "no stage outcomes"). Drift 3 (outside this file, same commit): `tests/agent/test_repl_error_handling.py::test_repl_handles_diagnostic_save_error` depended on the silent swallow - its MagicMock `cfg.db` made the real `StateStore` construction fail incidentally, and under the new semantics the extra "captured partially" warning broke its `assert_called_once_with`; fixed by injecting a working `StateStore` mock explicitly in that test (the Plan's Predictable fallout check had not listed this file; same rationale as Plan Design decision 2).
- Gates in the commit: module suite 42 collected, all passed (AC-6); `git diff` over this file shows only the fixture patch line, its comment, and the new class - the 38 existing bodies byte-identical (AC-5); `session_transition.py` and `repl.py` absent from the commit diff; masking assertions assert `OperationalError: <masked>` / `RuntimeError: <masked>` present and `SECRETVALUE` and `/opt/llm` absent. Full gates Pass at base 7998a0097942ae1a4422d54a75b451fdf928771b (tests/agent 5783 = 5779 + 4 new tests; ruff/mypy/pre-commit/reference-drift green).
