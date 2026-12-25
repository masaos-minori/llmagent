## Goal
- Delete the eight defs that verify nothing, implement the one invariant no pin asserts, make the
  verification of two defs reachable, and strengthen the 11 weak-only defs whose production contract is
  already written.
- Record one policy rule that states what the remaining weak-verification population is and why it is
  accepted, so the next audit cycle can measure the same number.

## Priority
Medium

## Scope
- **In-Scope**: the four `tests/agent/test_wal_backup_security.py` simulation defs and the
  `TestBackupDirectoryExistence` class that holds three of them; the three
  `tests/db/test_create_schema.py` placeholder defs; `tests/integration/test_robustness_chaos.py::TestSqliteChaos::test_3c3_wal_checkpoint_degraded`;
  the real body of `tests/db/test_db_recovery.py::test_classify_error_health_invariant`; the ERROR-record
  assertion replacing `tests/agent/test_orchestrator_bg_failure_threshold.py:233`; the two swallowed-verification
  repairs in `tests/agent/commands/test_agent_cmd_session.py` and `tests/integration/test_rag_llm_integration.py`;
  the 11 strengthened assertions in `tests/rag/test_stage_lifecycle.py`, `tests/agent/services/test_config_reload.py`,
  `tests/mcp_servers/file/test_file_write_mcp_service.py`, and `tests/mcp_servers/file/test_file_delete_mcp_service.py`;
  one new bullet in `skills/python-test-and-fix/SKILL.md`.
- **Out-of-Scope**: any production-code behavior change; a new weak-assert checker in `tools/` and its
  `tools/TOOL_DESCRIPTIONS.md` entry; converting the 22 accepted pass-only `except` handlers; strengthening
  the 23 accepted bare-`is not None` defs; the `tests/agent/test_wal_backup_security.py` defs that simulate
  `os.path` functions rather than `assert True` (`test_real_path_used_for_backup` at `tests/agent/test_wal_backup_security.py:34`
  and `TestPathNormalization` at `tests/agent/test_wal_backup_security.py:47`); any edit to
  `rules/toolchain.md` or `pyproject.toml` (the frozen `taudit001` and `taudit003` Plans own those surfaces);
  re-pinning the WAL backup path, the checkpoint-failure log line, the ingester group-validation branches, or
  the `PREMATURE_EOF` raise, each already pinned elsewhere; `docs/*.md` files.
- **Dependencies**: None blocking. Sequenced after `taudit001` only for documentation hygiene: that Plan owns
  `rules/toolchain.md` section 6, which is why this Plan's policy bullet lands in the test-and-fix skill
  instead. No functional dependency, and either landing order is safe. Phase 1 re-verifies every citation at the
  then-current HEAD.

## Background
Counts and behavior measured at HEAD 76bc14192d71ad71f3da3b759d586f7adcca913e (2026-12-24). The cited test and
production files are byte-identical to the audit HEAD `004dfc136eef15424f006e74e96f8d3d1c1aecfb` (the commits
between them touch only `issues/`, `plans/`, `implementations/`, and `deploy/`), and
`uv run python tools/check_evidence_freshness.py check plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md`
reports no changed cited file.

- AST pass over `tests/**/test_*.py` (script /tmp/opencode/taudit002_classify.py): 17,008 `test_*` defs; 4
  defs whose sole assertion is `assert True`; 34 defs whose sole assertion is a bare `x is not None` with no
  failure message; 25 defs containing an `except` handler whose body is only `pass` (18 in the def's own flow,
  7 inside a `finally` body; script /tmp/opencode/taudit002_except.py).
  `rg -n -F "assert True" tests/ --glob 'test_*.py' | wc -l` reports 42 literal occurrences, and
  `rg -n -F "pass  # Placeholder" tests/db | wc -l` reports 3.
- The 4 sole-`assert True` defs are `tests/agent/test_orchestrator_bg_failure_threshold.py:219-233` (assert at
  `:233`) and `tests/agent/test_wal_backup_security.py:73`, `:80`, `:92`. The def
  `tests/agent/test_wal_backup_security.py:19-33` is not one of them: it holds `assert True  # Would raise error
  in real code` at `:30` and `assert False` at `:32`.
- Measured def spans (def line range, sole-assert line): `tests/rag/test_stage_lifecycle.py` 137-142 (142),
  145-154 (154), 157-162 (162), 200-205 (205), 241-246 (246), 249-254 (254); `tests/agent/services/test_config_reload.py`
  83-94 (94), 96-107 (107), 967-972 (972); `tests/mcp_servers/file/test_file_write_mcp_service.py:398-404` (404);
  `tests/mcp_servers/file/test_file_delete_mcp_service.py:396-403` (403).
- Counterpart pins, each run rather than read: `tests/rag/test_ingester.py`'s `TestGroupValidation` class
  (`tests/rag/ingestion/test_ingester.py:1291`, defs at `:1315`, `:1357`, `:1394`) ran as `14 passed in 0.64s`;
  `tests/agent/test_repl.py::TestWalBackupPathSecurity` (7 defs at the verification HEAD, including
  `test_rejects_symlink_that_resolves_outside_allowed_root` at `tests/agent/test_repl.py:1615`) together with
  `tests/agent/test_wal_checkpoint_manager.py::TestSqliteErrorLogText` (3 defs, including
  `test_passive_failure_line_carries_type_and_masked_message` at `tests/agent/test_wal_checkpoint_manager.py:421`)
  ran as `10 passed in 4.29s` (re-collected at `3a32eb083`: 7 + 3 = 10).
- Production facts the replacements depend on: `_classify_error` at `scripts/db/recovery_classification.py:56-75`
  returns `INVALID_FORMAT`, `CORRUPTION`, or `UNKNOWN` and delegates the code branch to the `sqlite_errorcode`
  map at `scripts/db/recovery_classification.py:28-32` (`5` and `6` to `LOCK_CONTENTION`, `8` to
  `PERMISSION_FAILURE`) and the text map at `:36-37` (citations re-measured at `3a32eb083`; plan-time `:26-31`
  started two lines early). The callback-failure log is the `logger.error` call at
  `scripts/agent/bg_task_monitor.py:205-208` (`"Failed to notify user of background task failure: %s"`).
  `ops.recover` at `scripts/agent/commands/cmd_session.py:301` passes the path to
  `SessionDbOps.recover_session` at `scripts/agent/commands/db_session_ops.py:105`, so the recorded call is
  `call('/path/to/backup.db', stop=<threading.Event object>)`. `LLMResponse` at `scripts/shared/types.py:81-87`
  has no `text` attribute, and the SSE accumulation contract is `content = "".join(content_parts)` at
  `scripts/shared/llm_sse_helpers.py:43-49`.
- Probe results (scratch scripts under /tmp/opencode/, scratch test copies created inside each target
  directory and unlinked after each probe, `git status --porcelain` clean after every probe):
  /tmp/opencode/taudit002_c05_probe.py shows the current fixture raises
  `LLMTransportError kind=PREMATURE_EOF phase=in_stream retryable=True` without a `[DONE]` sentinel, prints
  `AttributeError on resp.text: 'LLMResponse' object has no attribute 'text'`, and with
  `data: [DONE]` appended returns `message: {'role': 'assistant', 'content': ''}`.
  /tmp/opencode/probe_3c3.py ran the 3c3 def's body three times: `PRAGMA wal_checkpoint(PASSIVE)` on the
  read-only copy never raised and returned `[(0, 0, 0)]` each time.
  /tmp/opencode/taudit002_validate_asserts.py and /tmp/opencode/taudit002_validate_asserts2.py ran every
  replacement and strengthening body on scratch copies green (46, 87, 57, 21, 17, 92, 9, 111 passed per file),
  /tmp/opencode/taudit002_mutate_asserts.py then flipped each pinned value and every case failed as expected
  (`rc=1 FAILED-AS-EXPECTED` for all 14 cases), and /tmp/opencode/taudit002_validate_deletions.py ran the
  deletion spans: wal copy `(19,33)` plus `(70,101)` → `8 passed`, create_schema copy `(956,963) (964,969)
  (970,973)` → `91 passed`, chaos copy `(341,364)` → `13 passed`. All three copies also passed
  `uv run ruff check` and `uv run ruff format --check`.
- Baseline runs at this HEAD, all green: `tests/db/test_create_schema.py` 94, `tests/db/test_db_recovery.py`
  111, `tests/agent/test_wal_backup_security.py` 12, `tests/agent/test_orchestrator_bg_failure_threshold.py`
  17, `tests/agent/commands/test_agent_cmd_session.py` 92, `tests/rag/test_stage_lifecycle.py` 46,
  `tests/agent/services/test_config_reload.py` 87, `tests/mcp_servers/file/test_file_write_mcp_service.py` 57,
  `tests/mcp_servers/file/test_file_delete_mcp_service.py` 21, the two `tests/integration/` files 23 combined.
- Re-anchored at HEAD `21f54e4f2` (2026-12-25): remote commits pulled since the freeze changed nine of this
  Plan's evidence files; re-verification at this HEAD moved `wal_checkpoint_manager.py` citations by +1
  (`165-173`, `331-344`, `347-360`), `cmd_session.py` `ops.recover` to `:301`, and the six
  `test_stage_lifecycle.py` defs to `136, 144, 156, 199, 240, 248`; the `test_create_schema.py` placeholder
  defs (`:956, :964, :970`) and the `test_db_recovery.py` def (`:684-686`) still match, and every baseline
  count above re-measured identical (263 collected across the four edited test modules). The remaining drifted
  files (`tests/eventbus/conftest.py`, `tests/eventbus/test_authz_generation_ttl.py`,
  `tests/eventbus/test_eventbus_db_migration.py`, `pyproject.toml`) carry no line citation in this Plan; the
  `pyproject.toml` `mypy.files` claim (`scripts/`, `tests/eventbus`, `tools`) still holds at `:131`.
  Step 8b: the detector's two overlap pairs are both judged compatible —
  `tests/agent/services/test_config_reload.py` (ctxasm001, whose Design records "only strengthens
  assertions, so the two are compatible") and `tests/db/test_create_schema.py` (ddlcheck001 Plan
  Design item 8: added classes after `:781` vs this Plan's def deletions at `:956-973`, disjoint).
- Gate state at this HEAD: `uv run ruff check tests/` → `All checks passed!`; `uv run ruff format --check tests/`
  → `798 files already formatted`; `uv run python tools/check_test_taxonomy.py` → `test taxonomy: no findings`;
  `uv run python tools/check_conftest_integrity.py` → `No findings.`; `uv run python tools/check_skill_size.py`
  → `OK - no new violations (12 baselined file(s) at or below their recorded size)`.
- Suite denominators at this HEAD: `uv run pytest tests/ --collect-only -q` → `20786 tests collected`;
  `-m repo_scan --collect-only -q` → `42/20786`; the documented filter `--collect-only -q` →
  `20625/20786 tests collected (161 deselected)`; the same filter ran at this HEAD as
  `20625 passed, 54 warnings in 295.75s` (`-p no:randomly` added), where it ran `20624 passed, 1 skipped` in
  326.91s at `10ae7d19cec1b2b408f9cbd5baf6b7e5378379d8`.

## Problem
Eight defs exist as verification-shaped text that cannot fail, and two defs hide their verification behind a
swallow.

- `tests/db/test_create_schema.py` holds three defs whose body is `pass  # Placeholder`: defs at `:956`, `:964`,
  `:970`, all three ran as `3 passed, 91 deselected` and assert nothing, while the behavior they name is pinned
  for real in `tests/rag/ingestion/test_ingester.py:1291-1394`.
- `tests/agent/test_wal_backup_security.py` holds four defs that patch `os.path.exists`, `os.makedirs`,
  `os.access`, or `os.path.realpath`, call no production function, and end in a trivial assertion:
  `TestBackupDirectoryExistence` at `:70` with defs at `:73`, `:80`, `:92`, and
  `TestSymlinkTargetValidation::test_symlink_in_db_path_is_detected` at `:19`. `rg -n "makedirs|mkdir" scripts/agent/wal_checkpoint_manager.py`
  reports no match, so the directory-creation branch they imitate does not exist; production instead checks
  `os.path.isdir` and `os.access` at `scripts/agent/wal_checkpoint_manager.py:347-360` and skips via
  `_is_db_path_allowed` at `scripts/agent/wal_checkpoint_manager.py:165-173` in `_backup_step` (def at
  `scripts/agent/wal_checkpoint_manager.py:318`; the path-rejection skip branch at `:331-344`).
- `tests/db/test_db_recovery.py::test_classify_error_health_invariant` (`:684-686`) names an invariant — the
  classifier never returns `DbCondition.HEALTHY` — and its body is `pass  # No assertion needed`. No other pin
  asserts that invariant.
- `tests/agent/test_orchestrator_bg_failure_threshold.py:219-233` builds a monitor whose `on_error` callback
  raises, calls it, and ends in `assert True` at `:233`. The contract it names is the ERROR log at
  `scripts/agent/bg_task_monitor.py:205-208`, and no pin in the repository asserts that line.
- `tests/agent/commands/test_agent_cmd_session.py:1588-1604` puts its only assertion at `:1602` inside a `try`
  whose `except Exception: pass` at `:1603-1604` swallows every failure; the assertion also names the wrong call
  shape, so it fails every run and the swallow hides that.
- `tests/integration/test_robustness_chaos.py:341-363` wraps the outcome it calls "expected" in
  `except sqlite3.OperationalError: pass` at `:359-360`, holds no assertion, and drives `sqlite3` directly; the
  probe measured no raise three times, so no assertion could replace the swallow.
- `tests/integration/test_rag_llm_integration.py:135-172` wraps its body in `except Exception: pass` at
  `:171-172`, and its sole assertion at `:170` reads `resp.text`, an attribute `LLMResponse` does not have,
  after a fixture that raises before the assertion is reached.
- 34 defs stand in front of a real production call with a bare `x is not None`; 11 of them already have the
  stronger contract written in the implementation this Plan names in `REQ-009` to `REQ-012`.

## Reason for Change
Defs that cannot fail are counted as coverage by every later coverage claim in this repository, and
`tools/check_test_taxonomy.py` has no rule that reports either shape
(`rg -n -i "placeholder|assert True|sole" tools/check_test_taxonomy.py` reports no match). The audit cycle that
produced the Issue cannot report a shrinking number until the population is defined by a written rule and the
measured weak defs are converted.

## Implementation Intent
Land the mechanically empty defs first, the reachable-verification repairs second, the strengthening batch
third, and the policy bullet last, because the bullet records the counts the earlier phases leave behind.
Deletion is the route for a def whose scenario production does not have, and only when the same production
behavior is pinned by a def this Plan ran. Every replacement or strengthened assertion is a value a production
module already produces, never a value the test invents, and each is proven by a local mutation.

## Requirements
- `REQ-001`: Delete `TestBackupDirectoryExistence` and its three defs from
  `tests/agent/test_wal_backup_security.py` (lines 70-101), leaving `TestBackupNameShape` and the retained defs
  of the module intact.
- `REQ-002`: Delete `TestSymlinkTargetValidation::test_symlink_in_db_path_is_detected` from the same module
  (lines 19-33), keeping `test_real_path_used_for_backup` at `:34` and `TestPathNormalization` at `:47`.
- `REQ-003`: Delete the three `pass  # Placeholder` defs from `tests/db/test_create_schema.py` (lines
  956-963, 964-969, 970-973).
- `REQ-004`: Delete `tests/integration/test_robustness_chaos.py::TestSqliteChaos::test_3c3_wal_checkpoint_degraded`
  (lines 341-364), including the `import os` at `:351` that only that def uses, and leave the module-level
  imports unchanged.
- `REQ-005`: Replace the body of `tests/db/test_db_recovery.py::test_classify_error_health_invariant` with an
  assertion over `_classify_error`'s mapping for six samples — a `sqlite3.DatabaseError`, an
  `sqlite3.OperationalError` carrying `sqlite_errorcode = 5`, a readonly-database `OperationalError`, a
  `file is not a database` `OperationalError`, a `ValueError`, and a `RuntimeError` — asserting the mapped set
  equals `{CORRUPTION, LOCK_CONTENTION, PERMISSION_FAILURE, INVALID_FORMAT, UNKNOWN}` and that neither
  `DbCondition.HEALTHY` nor `DbCondition.MISSING` is in it.
- `REQ-006`: Replace `assert True` at `tests/agent/test_orchestrator_bg_failure_threshold.py:233` with an
  assertion on the captured logging records of `logging.getLogger("agent.bg_task_monitor")`: one record at
  level `ERROR` whose message begins `Failed to notify user of background task failure` and names the callback
  exception class.
- `REQ-007`: Rewrite `tests/agent/commands/test_agent_cmd_session.py::TestCmdSessionRecover::test_recover_with_backup_path`
  with no `try/except` swallow, asserting `recover_session.assert_called_once_with("/path/to/backup.db", stop=ANY)`,
  the reported job read through the module's `_reported_job` helper at `:190` (`job.operation == "recover"`,
  `job.state is JobState.COMPLETED`), and `"recovered"` in the captured output; add `ANY` to the module's
  `unittest.mock` import line.
- `REQ-008`: Rewrite `tests/integration/test_rag_llm_integration.py::test_c05_llm_empty_stream_returns_empty_content`
  with no swallow, appending `b"data: [DONE]\n\n"` to the fixture's SSE body and asserting
  `resp.message["content"] == ""` and `resp.finish_reason is None`; drop the `# noqa: BLE001` that guarded the
  removed `except Exception`.
- `REQ-009`: Strengthen the six defs at `tests/rag/test_stage_lifecycle.py:136`, `:144`, `:156`, `:199`, `:240`,
  `:248` to assert the recorded stage-call values (`{call.args[1].query for call in mock_run_stage.call_args_list}`
  equals `{"test query"}` or the `{"previous turn"}` / `{""}` `history_context` variants),
  `isinstance(lifecycle.last_fetch_result, TwoStageFetchResult)`,
  `isinstance(lifecycle.last_search_diagnostics, SearchDiagnostics)`, and the identity
  `lifecycle.last_fetch_result.hits is result.reranked` on the awaited `run()` result; add
  `TwoStageFetchResult` to the `rag.models_data` import at `:23`.
- `REQ-010`: Strengthen the three defs at `tests/agent/services/test_config_reload.py:83`, `:96`, `:967` to
  assert `mock_apply.assert_called_once_with({"masked_fields": ["api_key", "token"]})`,
  `mock_apply.assert_called_once_with({})`, and `result is outcome`; for the `llm={"llm_url": ""}` case assert
  `isinstance(result, ConfigReloadOutcome)` and `result.stage is ReloadStage.COMMITTED` only, never the `applied`
  list.
- `REQ-011`: Strengthen `tests/mcp_servers/file/test_file_write_mcp_service.py::test_write_inside_allowed_dir_succeeds`
  (def at `:398-404`) to assert `result.applied is False`, `result.path == str(target)`, and
  `not target.exists()`.
- `REQ-012`: Strengthen `tests/mcp_servers/file/test_file_delete_mcp_service.py::test_delete_inside_allowed_dir_succeeds`
  (def at `:396-403`) to assert `result.deleted is False`, `result.path == str(target)`, and `target.exists()`.
- `REQ-013`: Append one bullet to the `Core Testing Rules (Strictly Enforced for AI)` section of
  `skills/python-test-and-fix/SKILL.md` (section at `:18`, last existing bullet at `:27`) stating that a def
  whose verification sits behind a swallowing `except`, an `assert True`, or a bare `is not None` on a
  production-built value does not detect a regression, that deleting such a def requires a run-verified
  counterpart pin, and that the residual population (the bare-`is not None` defs and the pass-only `except`
  handlers remaining after this Plan, with their counts re-measured at the implementation HEAD) is accepted
  because each either delegates to an asserting helper, guards teardown, or has no written production contract.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_wal_backup_security.py` | Delete: remove `TestBackupDirectoryExistence` and its three defs, and `TestSymlinkTargetValidation::test_symlink_in_db_path_is_detected`. | Four defs patch `os.path` functions, call no production function, and end in `assert True`, imitating a directory-creation branch `scripts/agent/wal_checkpoint_manager.py` does not have. | REQ-001, REQ-002; AC-1, AC-2, AC-4, AC-12 | `tests/agent/test_wal_backup_security.py:19-33` `test_symlink_in_db_path_is_detected`, `:70-101` `TestBackupDirectoryExistence`, `:30` "Would raise error in real code", `scripts/agent/wal_checkpoint_manager.py:165-173` `_is_db_path_allowed`, `:347-360` isdir/access check (checked in Step 1, Step 3) | itself | Verified |
| `tests/db/test_create_schema.py` | Delete: remove the three `pass  # Placeholder` defs. | The three defs assert nothing while the behavior they name is already pinned by `TestGroupValidation` in the ingester module. | REQ-003; AC-1, AC-4, AC-12 | `tests/db/test_create_schema.py:956-963` `test_non_contiguous_chunk_index_is_validated_by_ingester`, `:964-969` `test_duplicate_chunk_index_is_validated_by_ingester`, `:970-973` `test_11_field_mismatch_rejected_by_ingester`, `tests/rag/ingestion/test_ingester.py:1291-1394` `TestGroupValidation` (checked in Step 1, Step 3) | itself | Verified |
| `tests/integration/test_robustness_chaos.py` | Delete: remove `TestSqliteChaos::test_3c3_wal_checkpoint_degraded` and the `import os` its body alone uses. | The def holds no assertion, swallows its own outcome, and drives `sqlite3`; the probe measured no raise three times, so nothing about this repository's code can be asserted. | REQ-004; AC-4, AC-6, AC-12 | `tests/integration/test_robustness_chaos.py:341-364` `test_3c3_wal_checkpoint_degraded`, `:359-360` `sqlite3` swallow, `tests/agent/test_wal_checkpoint_manager.py:421` `test_passive_failure_line_carries_type_and_masked_message` (checked in Step 1, Step 3) | itself | Verified |
| `tests/db/test_db_recovery.py` | Modify: implement `test_classify_error_health_invariant` as a mapping assertion over six exception samples. | The def names the never-`HEALTHY` invariant and asserts nothing; no other pin covers it, so deletion would lose coverage. | REQ-005; AC-5, AC-6, AC-7 | `tests/db/test_db_recovery.py:684-686` `pass  # No assertion needed`, `scripts/db/recovery_classification.py:56-75` `_classify_error`, `:28-32` errorcode map, `:36-37` text map (checked in Step 1, Step 3) | itself | Verified |
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | Modify: replace the `assert True` with an ERROR-record assertion on `agent.bg_task_monitor`'s logging. | The def names the callback-failure log contract and no pin in the repository asserts the line production emits. | REQ-006; AC-2, AC-6, AC-7 | `tests/agent/test_orchestrator_bg_failure_threshold.py:219-233` the def and `assert True`, `scripts/agent/bg_task_monitor.py:205-208` "Failed to notify user of background task failure: %s" (checked in Step 1, Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: rewrite `test_recover_with_backup_path` without the swallow and with the recorded call shape and reported job asserted. | The def's only assertion sits inside `except Exception: pass` and names the wrong call shape, so it fails every run unnoticed. | REQ-007; AC-6, AC-7 | `tests/agent/commands/test_agent_cmd_session.py:1588-1604` the def, `:190` `_reported_job`, `:34` `JobState` import, `scripts/agent/commands/cmd_session.py:301` `ops.recover`, `scripts/agent/commands/db_session_ops.py:105` `recover_session` (checked in Step 1, Step 3) | itself | Verified |
| `tests/integration/test_rag_llm_integration.py` | Modify: rewrite `test_c05_llm_empty_stream_returns_empty_content` with the `[DONE]` sentinel and an assertion on `message["content"]`. | The def swallows a `PREMATURE_EOF` raise and asserts a nonexistent `LLMResponse.text` attribute. | REQ-008; AC-6, AC-7 | `tests/integration/test_rag_llm_integration.py:135-172` `test_c05_llm_empty_stream_returns_empty_content`, `:170` nonexistent attribute, `:171-172` swallow, `scripts/shared/types.py:81-87` `LLMResponse`, `scripts/shared/llm_sse_helpers.py:43-49` `content_parts` (checked in Step 1, Step 3) | itself | Verified |
| `tests/rag/test_stage_lifecycle.py` | Modify: strengthen the six bare-`is not None` defs to assert the recorded call values and the staged result types. | Each def already drives the production stage call whose contract is written, so the trivial assertion discards a value the contract fixes. | REQ-009; AC-3, AC-7, AC-12 | `tests/rag/test_stage_lifecycle.py:136`, `:144`, `:156`, `:199`, `:240`, `:248` the six defs, `:23` `from rag.models_data import RagConfigImpl` (checked in Step 1, Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload.py` | Modify: strengthen the three bare-`is not None` defs to assert the forwarded request dict and the returned outcome identity. | `apply_config` forwards the request dict positionally and returns the injected outcome unchanged, which the current assertions discard. | REQ-010; AC-3, AC-7, AC-12 | `tests/agent/services/test_config_reload.py:83-94`, `:96-107`, `:967-972` the three defs (checked in Step 1, Step 3) | itself | Verified |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify: strengthen `test_write_inside_allowed_dir_succeeds` to assert the rejection result fields. | The service returns a rejection result with `applied is False` and an echoed path for a blocked write, and the def asserts only that a result exists. | REQ-011; AC-3, AC-7, AC-12 | `tests/mcp_servers/file/test_file_write_mcp_service.py:398-404` the def and its sole assertion (checked in Step 1, Step 3) | itself | Verified |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Modify: strengthen `test_delete_inside_allowed_dir_succeeds` to assert the rejection result fields. | The service returns `deleted is False` and the echoed path for a blocked delete, and the def asserts only that a result exists. | REQ-012; AC-3, AC-7, AC-12 | `tests/mcp_servers/file/test_file_delete_mcp_service.py:396-403` the def and its sole assertion (checked in Step 1, Step 3) | itself | Verified |
| `skills/python-test-and-fix/SKILL.md` | Add: one bullet to `Core Testing Rules (Strictly Enforced for AI)` recording the accepted weak-verification population and its reason. | The policy decision the Issue resolves has no home in the repository today, and `tools/toolchain` surfaces are owned by the frozen `taudit001` and `taudit003` Plans. | REQ-013; AC-8, AC-9 | `skills/python-test-and-fix/SKILL.md:18` section heading, `:27` last existing bullet, `:20-27` the eight existing rule bullets (checked in Step 4, Step 5) | `tests/tools/test_check_skill_size.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/recovery_classification.py` | Source of the mapping the health-invariant assertion enumerates: the errorcode map, the text map, and `_classify_error`. | REQ-005 |
| `scripts/agent/bg_task_monitor.py` | Source of the ERROR log text and the `_report_first_failure` path the strengthened def asserts. | REQ-006 |
| `scripts/agent/commands/cmd_session.py` | Shows the `ops.recover(rest.strip() or None, stop=stop)` call shape the repaired def must assert. | REQ-007 |
| `scripts/agent/commands/db_session_ops.py` | Shows `recover_session(backup_path, stop=stop)` and the reported-job registration. | REQ-007 |
| `scripts/agent/wal_checkpoint_manager.py` | Shows the branch the deleted defs imitate (`_is_db_path_allowed`, `_backup_step`, the isdir/access check) and the absence of `makedirs`. | REQ-001, REQ-002 |
| `scripts/shared/types.py` | Shows the `LLMResponse` fields the repaired c05 assertion must use instead of `text`. | REQ-008 |
| `scripts/shared/llm_sse_helpers.py` | Shows the `content = "".join(content_parts)` contract and the `[DONE]` sentinel requirement. | REQ-008 |
| `tests/agent/test_repl.py` | Holds the run-verified counterpart pins for the deleted WAL path and writable-directory branches. | REQ-001, REQ-002 |
| `tests/agent/test_wal_checkpoint_manager.py` | Holds the run-variant pin for the checkpoint-failure log text, the counterpart for the deleted chaos def. | REQ-004 |
| `tests/rag/ingestion/test_ingester.py` | Holds the counterpart pins for the three deleted placeholder defs. | REQ-003 |
| `tests/shared/test_llm_sse_stream.py` | Already pins the `PREMATURE_EOF` raise the c05 fixture currently swallows, at `:263-281`. | REQ-008 |
| `scripts/rag/models_data.py` and `scripts/rag/models_result.py` | Define the types the strengthened stage-lifecycle defs assert. `TwoStageFetchResult` is at `scripts/rag/models_data.py:84`. `SearchDiagnostics` is at `scripts/rag/models_result.py:35`. `tests/rag/test_stage_lifecycle.py:24` already imports `SearchDiagnostics`. | REQ-009 |
| `tools/check_test_taxonomy.py` | Defines the marker kinds and classified areas the strengthened and deleted defs must not disturb. | REQ-001 to REQ-012 |
| `tools/check_skill_size.py` | Measures the skill file the policy bullet grows; its baseline covers only over-limit files. | REQ-013 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`): `rg -n -F "pass  # Placeholder" tests/db | wc -l` reports 0 and
  `rg -n -F "No assertion needed" tests/ | wc -l` reports 0.
- `AC-2` (`REQ-001`, `REQ-002`, `REQ-006`): `rg -n -F "assert True" tests/agent/test_wal_backup_security.py | wc -l`
  reports 0, and `rg -n -F "assert True" tests/ --glob 'test_*.py' | wc -l` reports 37 — five fewer than the 42
  measured at HEAD, the four wal lines `tests/agent/test_wal_backup_security.py:30`, `:78`, `:90`, `:99` and
  `tests/agent/test_orchestrator_bg_failure_threshold.py:233`.
- `AC-3` (`REQ-009`, `REQ-010`, `REQ-011`, `REQ-012`): the AST pass re-run at the implementation HEAD reports 0 defs whose sole
  assertion is `assert True` and 23 defs whose sole assertion is a bare `x is not None` (34 minus the 11 defs
  `REQ-009` to `REQ-012` strengthen), leaving the helper-delegating
  `tests/eventbus/test_eventbus_dlq_index.py:87` def among the 23.
- `AC-4` (`REQ-001` to `REQ-004`): collected-def counts move by the measured deltas —
  `tests/db/test_create_schema.py` 94 to 91, `tests/agent/test_wal_backup_security.py` 12 to 8,
  `tests/integration/test_robustness_chaos.py` 14 to 13 — and no other target file changes its count.
- `AC-5` (`REQ-005`): the health-invariant def's mapped set equals
  `{CORRUPTION, LOCK_CONTENTION, PERMISSION_FAILURE, INVALID_FORMAT, UNKNOWN}` and contains neither
  `DbCondition.HEALTHY` nor `DbCondition.MISSING`.
- `AC-6` (`REQ-004`, `REQ-007`, `REQ-008`): `test_recover_with_backup_path` and
  `test_c05_llm_empty_stream_returns_empty_content` assert their outcome with no `except Exception: pass` around
  the verification, and `uv run pytest tests/integration/test_robustness_chaos.py --collect-only -q` does not
  list `test_3c3_wal_checkpoint_degraded`.
- `AC-7` (`REQ-005`, `REQ-006`, `REQ-007`, `REQ-008`, `REQ-009`, `REQ-010`, `REQ-011`, `REQ-012`): each implemented, repaired, or strengthened def fails when the value it now
  asserts is mutated locally (uncommitted) and passes before and after the mutation run; every mutation is
  reverted with a `git checkout --` command before any commit.
- `AC-8` (`REQ-013`): the `Core Testing Rules` section carries one new bullet and
  `uv run python tools/check_skill_size.py` reports no finding and no new baselined entry for
  `skills/python-test-and-fix/SKILL.md`.
- `AC-9` (`REQ-013`): that bullet names the accepted population by a command re-run at the implementation HEAD,
  and the recorded pass-only-handler and bare-`is not None` counts equal the values that run prints.
- `AC-10` (`REQ-001` to `REQ-013`): `uv run ruff check tests/` reports `All checks passed!` and
  `uv run ruff format --check tests/` reports every file already formatted.
- `AC-11` (`REQ-001` to `REQ-012`): `uv run python tools/check_test_taxonomy.py` reports no finding
  attributable to this cycle — the full run at the implementation HEAD carries 3 pre-existing
  `unclassified-module` findings (`tests/agent/test_context_assembly.py`,
  `tests/agent/test_context_payload.py`, `tests/agent/test_reduction_state.py`; tracked by the
  ctxtax001 Plan and the taxyrule001 Issue, untouched by this cycle) — and
  `uv run python tools/check_conftest_integrity.py` reports no findings, and
  `git status --porcelain` after the cycle adds no path beyond the 12 target files to the entries
  the pre-implementation tree already carried (the working tree holds other Plans' uncommitted
  changes until the final commit sequence, so the check is the absence of new entries, not a clean
  tree).
- `AC-12` (`REQ-001` to `REQ-012`): each modified test module passes on its own, and the filtered full suite
  passes with no failure beyond the recorded baseline.
- `AC-13` (`REQ-001` to `REQ-013`): deletions and strengthenings land in separate commits, so a regression in
  either direction is attributable to one commit.

## Tests
- Deletions (`REQ-001` to `REQ-004`): run each counterpart pin first (`uv run pytest tests/rag/ingestion/test_ingester.py::TestGroupValidation -q`,
  `uv run pytest tests/agent/test_repl.py::TestWalBackupPathSecurity tests/agent/test_wal_checkpoint_manager.py::TestSqliteErrorLogText -q`),
  then the modified modules (`uv run pytest tests/agent/test_wal_backup_security.py tests/db/test_create_schema.py tests/integration/test_robustness_chaos.py -q`)
  and confirm `AC-4` and `AC-6`.
- Health invariant (`REQ-005`): `uv run pytest tests/db/test_db_recovery.py -q`, then the def by node id, then
  flip one pinned mapping value in `scripts/db/recovery_classification.py` and confirm the def fails
  (`AC-5`, `AC-7`).
- Log contract (`REQ-006`): `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q`, then mutate
  the message prefix at `scripts/agent/bg_task_monitor.py:206` and confirm the def fails (`AC-7`).
- Repairs (`REQ-007`, `REQ-008`): run each def by full node id, then mutate the asserted value (the recorded
  `stop=` keyword, or the appended `[DONE]` line) and confirm the def fails (`AC-6`, `AC-7`).
- Strengthenings (`REQ-009` to `REQ-012`): run each of the four modules, then run each def by node id after
  flipping the value it now asserts in the def's own fixture (the recorded query string, the forwarded request
  dict, the mocked outcome identity, the expected `path`), and confirm each fails (`AC-7`).
- Policy bullet (`REQ-013`): `uv run python tools/check_skill_size.py`, `uv run pytest tests/tools/test_check_skill_size.py -q`,
  and recreate the two plan-time AST scan scripts (the /tmp/opencode/taudit002_classify.py and
  /tmp/opencode/taudit002_except.py scratch copies no longer exist; Phase 1 rebuilds equivalents under
  /tmp/opencode/) to produce the counts the bullet records (`AC-8`, `AC-9`).
- Whole-suite gates (`REQ-001` to `REQ-013`): `uv run ruff check tests/`, `uv run ruff format --check tests/`,
  `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_conftest_integrity.py`,
  `uv run python tools/run_validation_gates.py`, and
  `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -p no:randomly`.
- Scratch-copy protocol (`AC-7`, `AC-11`): each mutation or probe copy is created inside the target file's own
  directory under a `test_*` name so the directory's conftest applies, and is unlinked before the commit;
  `git status --porcelain` is confirmed empty of scratch files after every probe.

## Documentation Impact
N/A: no `docs/*.md` file describes test-assertion policy for this scope. The adopted policy is one bullet in
`skills/python-test-and-fix/SKILL.md` (`REQ-013`), which is a `skills/` edit, not a `docs/` edit;
`rules/toolchain.md` is deliberately not the home because the frozen `taudit001` and `taudit003` Plans own its
section 6.

## Assumptions
- The deletion route is safe for each deleted def because this Plan ran its counterpart pin, not because of its
  name; `AC-4` and `AC-12` fail if the counterpart coverage turns out not to hold after the change.
- The strengthened assertions are contracts the production modules already honor: every replacement body was run
  green on a scratch copy at HEAD before the freeze, so no assertion invents a new value.
- The two `tests/integration/` modules carry no `integration` marker (only `pytest.mark.asyncio`), so they run in
  the documented filtered selection even though `-m integration` would deselect a def marked `integration`.
- The 4 / 34 / 25 counts come from a one-off AST pass, so every count quoted after the change is re-measured at
  the implementation HEAD; `AC-3` and `AC-9` are stated as re-measured values, and the suite denominators move
  under upstream commits, so the Validation plan rows state deltas.
- `tests/agent/test_wal_backup_security.py` and `tests/db/test_create_schema.py` keep their existing module-level
  imports: `os` stays used by the retained defs in the first file, and the chaos file's `import os` is a local
  import inside the deleted def at `tests/integration/test_robustness_chaos.py:351`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the 23 residual bare-`is not None` defs are debt to be paid down in a later cycle or permanently accepted style. | No issue, ADR, or test records an intended decision for the population; the count exists only in an ad hoc AST pass. | Adopted for this cycle: record the accepted population and its reason in the policy bullet (`REQ-013`), and let a later cycle strengthen a file only when a production contract is written for it. | False |
| UNK-02 | Whether a residual pass-only `except` handler in a def's own flow (15 of the 22) should become `with pytest.raises(...)`. | The handlers are spread across 12 modules this Plan does not list, and no written contract states that a raise must surface. | Adopted for this cycle: accepted, with the `finally`-body versus def-flow split recorded in the bullet (`REQ-013`); each conversion needs its own Issue because it changes what a def asserts. | False |
| UNK-03 | Whether the policy needs a repeatable checker in `tools/` that reports sole-`assert True` and sole bare-`is not None` defs. | `tools/check_test_taxonomy.py` has no such rule (`rg -n -i "placeholder|assert True|sole" tools/check_test_taxonomy.py` reports no match), and no gate today reports either shape. | Adopted for this cycle: no new checker. A checker needs its own companion test module and a `tools/TOOL_DESCRIPTIONS.md` row, which is a separate increment; the owner asks for a gate if the bullet proves unenforceable. | False |
| UNK-04 | Whether the whole-suite denominators quoted here still hold when the change lands. | Upstream commits land between this freeze and implementation, and the selection total moves with each. | Adopted: Phase 1 re-measures the collect-only counts and the filtered run at the then-current HEAD, and every Validation plan row states a delta rather than an absolute total. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_wal_backup_security.py` | Delete | Low: one test module; its production counterpart pins live in `tests/agent/test_repl.py` and `tests/agent/test_wal_checkpoint_manager.py`. | 1 | Medium (1 author on this file, 2 on the counterpart modules) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/db/test_create_schema.py` | Delete | Low: removes 3 of 94 defs; the pinned behavior lives in the ingester module. | 5 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/integration/test_robustness_chaos.py` | Delete | Low: removes 1 of 14 defs; the module carries no `integration` marker (only `pytest.mark.asyncio`), so it runs in the filtered selection. | 2 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/db/test_db_recovery.py` | Modify | Low: one def gains an assertion; the file is not type-checked (`pyproject.toml` `mypy.files` covers `scripts/`, `tests/eventbus`, `tools`). | 7 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | Modify | Low: one def gains a log assertion; `scripts/agent/bg_task_monitor.py` is unchanged. | 4 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Medium: highest-churn target; the def stops swallowing, so a real regression in the recover command path becomes visible. | 20 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/integration/test_rag_llm_integration.py` | Modify | Low: one def gains a fixture sentinel and a corrected assertion; the module is allowlisted in `tools/check_suppression_justification.py` (entry at `:68`), so dropping its `# noqa: BLE001` is inert. | 4 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/rag/test_stage_lifecycle.py` | Modify | Low: six defs gain assertions on values the stage already records. | 8 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/agent/services/test_config_reload.py` | Modify | Low: three defs gain assertions on the forwarded request dict and the outcome identity. | 10 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify | Low: one def gains assertions on a rejection result. | 4 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Modify | Low: one def gains assertions on a rejection result. | 3 | Medium (2 authors) | not applicable: no `deploy/`, script, config, or schema file is touched |
| `skills/python-test-and-fix/SKILL.md` | Add | Medium: the skill is loaded by every test-and-fix cycle, so the bullet is read by future agents; it is 11942 B against a 20480 B ceiling and is not in the size baseline. | 1 | Medium (2 authors) | not applicable: `deploy/deploy.sh` copies no `skills/` file |

## Design
- Deletion-vs-rewrite decision (the Issue's resolved questions). For the WAL defs: rewrite against
  `WalCheckpointManager.backup_sync()` or delete. Chosen: delete. `rg -n "makedirs|mkdir" scripts/agent/wal_checkpoint_manager.py`
  reports no match, so the defs assert a shape production cannot have; the production branches they name are
  pinned in `tests/agent/test_repl.py:1578` (`TestWalBackupPathSecurity`, 7 defs at `:1593-1735`, ran green
  with `TestSqliteErrorLogText`, 3 defs, 10 collected together) and `tests/agent/test_wal_checkpoint_manager.py` (21 defs). Rewriting would duplicate
  those pins. For the three create_schema placeholders: rewrite against the ingester or delete. Chosen: delete;
  `tests/rag/ingestion/test_ingester.py:1291-1394` already holds the three real pins (`14 passed in 0.64s`). For
  `test_classify_error_health_invariant`: delete or implement. Chosen: implement, because no other pin asserts
  the never-`HEALTHY` invariant. For `test_3c3_wal_checkpoint_degraded`: keep with a docstring or delete. Chosen:
  delete — /tmp/opencode/probe_3c3.py ran the def's body three times and
  `PRAGMA wal_checkpoint(PASSIVE)` on the read-only copy returned `[(0, 0, 0)]` without raising every time, so a
  keep-with-docstring def would still assert nothing while collecting a passing result.
- Deletion spans are measured line ranges, not name searches: `(19, 33)` and `(70, 101)` in
  `tests/agent/test_wal_backup_security.py` (a copy ran `8 passed`), `(956, 963)`, `(964, 969)`, `(970, 973)` in
  `tests/db/test_create_schema.py` (a copy ran `91 passed`), and `(341, 364)` in
  `tests/integration/test_robustness_chaos.py` (a copy ran `13 passed`). Each copy also passed
  `uv run ruff check` and `uv run ruff format --check`, which is why the spans include the blank separator line
  after each removed def.
- Health-invariant body (`REQ-005`). Six samples are chosen to cover each mapping arm, not to re-pin the arms
  `tests/db/test_db_recovery.py:689` and its neighbors already pin: `sqlite3.DatabaseError("some corruption
  error")` → `CORRUPTION`; `sqlite3.OperationalError("database is locked")` with `sqlite_errorcode = 5` assigned
  → `LOCK_CONTENTION` (attribute assignment on an `OperationalError` is allowed and `scripts/db/recovery_classification.py:44-46`
  reads `getattr(e, "sqlite_errorcode", None)`); `OperationalError("attempt to write a readonly database")` →
  `PERMISSION_FAILURE` via the text map at `:37`; `OperationalError("file is not a database")` → `INVALID_FORMAT`;
  `ValueError` and `RuntimeError` → `UNKNOWN`. The assertion is a set equality plus two absence checks, so a new
  `DbCondition.HEALTHY` return fails the def. Validated green on a scratch copy and made to fail by flipping one
  mapping entry.
- Log-contract body (`REQ-006`). The def captures records from `logging.getLogger("agent.bg_task_monitor")`
  (the module's logger name — `scripts/agent/bg_task_monitor.py:22` builds it through `shared.logger.Logger`,
  which calls `logging.getLogger(name)` and sets `propagate = False`, so pytest's `caplog` root handler cannot
  see these records and the def must attach its own capturing handler to the named logger; `logging` is already
  imported at `tests/agent/test_orchestrator_bg_failure_threshold.py:6`)
  and asserts that exactly one record has level `ERROR`, its message starts with
  `Failed to notify user of background task failure`, and its formatted text contains the callback's exception
  class name. Asserting a rendered message is weaker than asserting a value, so the def also keeps the existing
  "no propagation" behavior check by calling `monitor.on_task_done` outside any `try`.
- Recover repair (`REQ-007`). The swallow is removed and the def asserts what production records: the recorded
  call `call('/path/to/backup.db', stop=<threading.Event object>)` becomes
  `recover_session.assert_called_once_with("/path/to/backup.db", stop=ANY)` (matching any `threading.Event`
  instance), the reported job is read through the module's own `_reported_job` helper at `:190` with
  `job.operation == "recover"` and `job.state is JobState.COMPLETED` (`JobState` is already imported at `:34`),
  and `"recovered"` appears in the captured output — the same shape the passing neighbor `test_recover_success`
  at `:1572` asserts. `ANY` is added to the module's `from unittest.mock import AsyncMock, MagicMock, patch`
  line. The probe record list is the evidence; the assertion names the shape, not the `Event` identity.
- c05 repair (`REQ-008`). The fixture body appends `b"data: [DONE]\n\n"` so `stream()` terminates, and the def
  asserts `resp.message["content"] == ""` and `resp.finish_reason is None` instead of `resp.text`. The swallowed
  `PREMATURE_EOF` path stays pinned where it already is, at `tests/shared/test_llm_sse_stream.py:263-281`; this
  def tests the empty-content contract at `scripts/shared/llm_sse_helpers.py:43-49`. The removed
  `# noqa: BLE001` is inert because `tools/check_suppression_justification.py` already allowlists the file.
- Strengthening batch (`REQ-009` to `REQ-012`). Each replacement asserts a value the production call already
  produced in the probe: the recorded `query` and `history_context` argument values from
  `mock_run_stage.call_args_list`; `isinstance` on `lifecycle.last_fetch_result` and
  `lifecycle.last_search_diagnostics` and the identity `lifecycle.last_fetch_result.hits is result.reranked`;
  `assert_called_once_with` on the forwarded request dict (`{"masked_fields": ["api_key", "token"]}`, `{}`) and
  `result is outcome`; the `applied is False` / `deleted is False`, `path == str(target)`, and target-existence
  pair for the two MCP rejection results. For `llm={"llm_url": ""}` the def asserts only
  `isinstance(result, ConfigReloadOutcome)` and `result.stage is ReloadStage.COMMITTED`: the probe shows
  `ConfigReloadOutcome(applied=['runtime_tools'], stage=ReloadStage.COMMITTED)` while
  `ctx.cfg.llm.llm_url` is unchanged, and pinning the `applied` list there would freeze an implementation detail
  rather than a contract.
- Mutation check policy (`AC-7`). Each new or rewritten assertion is proven by one local mutation, applied to a
  scratch copy inside the same directory for the test-side values (/tmp/opencode/taudit002_mutate_asserts.py
  ran all 14 cases and each failed with `rc=1 FAILED-AS-EXPECTED`) and to the production line for the two
  production-side values (`scripts/db/recovery_classification.py`'s errorcode map, `scripts/agent/bg_task_monitor.py:206`),
  reverted with `git checkout -- scripts/db/recovery_classification.py` or
  `git checkout -- scripts/agent/bg_task_monitor.py`. An assertion that cannot be made to fail is reported as a
  finding, not relaxed.
- Consumer scan: not triggered. No symbol, column, table, shared constant, public API, or mocked method is
  removed, renamed, or changed, and no production module is edited. `tools/scan_change_consumers.py` is not
  required; the only removal is test defs, whose names appear in no other file
  (`rg -n "test_3c3_wal_checkpoint_degraded|test_backup_directory_exists|test_non_contiguous_chunk_index_is_validated_by_ingester" tests/`
  reports the definitions only). Measured for the record: `tools/known_test_failures_baseline.txt` (7 lines)
  names none of the 12 target files, so no baseline entry goes stale.
- Predictable fallout check:
  - Test taxonomy baseline: `not affected`. `tools/test_taxonomy_baseline.txt:166` records a module path, not a
    count, and `tools/check_test_taxonomy.py` reports `test taxonomy: no findings` before and after; only adding
    a marker trips its findings, and this Plan adds no marker.
  - Module size: `not affected`. `tools/check_module_size.py` scans `scripts/` and its baseline holds no `tests/`
    entry; deleting 8 test defs shrinks test modules only.
  - Skill size: `not affected` in the gate's sense. `skills/python-test-and-fix/SKILL.md` is 11942 B against the
    20480 B ceiling and is not in `tools/check_skill_size.py`'s baseline, which records only over-limit files, and
    `tests/tools/test_check_skill_size.py` holds no exact-size pin for it (the live check is the `repo_scan` def
    at `tests/tools/test_check_skill_size.py:287`). `AC-8` re-runs the checker after the bullet lands.
  - Pinned counts: `not affected`. No test asserts a def count, a file's collected total, or the size of the
    baseline or allowlist files; `tools/check_compat_shims.py` tolerates a missing manifest path, so the
    `tools/compat_exceptions.toml:96` `create-schema-absence-test` entry is unaffected by the deleted defs.
  - Tool inventory and generated blocks: `not affected`. No `tools/*.py` and no generated-reference documentation
    domain changes.
- Commit split (`AC-13`): one commit for the deletions (Phases 2), one for the implementations and repairs
  (Phase 3), one for the strengthening batch (Phase 4), one for the skill bullet (Phase 5). Deletions and
  strengthenings are never in the same commit, which is what the Issue's instruction requires for attribution.

## Implementation steps
1. **Phase 1: Preparation — re-verify every citation and counterpart pin at the then-current HEAD**
   - [x] Read the eight empty or unreachable defs and the eleven weak defs in full, and record any citation that
      moved since this Plan's evidence revision (`REQ-001` to `REQ-012`; `tests/agent/test_wal_backup_security.py`,
      `tests/db/test_create_schema.py`, `tests/integration/test_robustness_chaos.py`, `tests/db/test_db_recovery.py`,
      `tests/agent/test_orchestrator_bg_failure_threshold.py`, `tests/agent/commands/test_agent_cmd_session.py`,
      `tests/integration/test_rag_llm_integration.py`, `tests/rag/test_stage_lifecycle.py`,
      `tests/agent/services/test_config_reload.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`,
      `tests/mcp_servers/file/test_file_delete_mcp_service.py`).
   - [x] Run the counterpart pins named in Reference Files and confirm each passes before deleting anything
      (`REQ-001` to `REQ-004`; `tests/agent/test_repl.py`, `tests/agent/test_wal_checkpoint_manager.py`,
      `tests/rag/ingestion/test_ingester.py`, `tests/shared/test_llm_sse_stream.py`).
   - [x] Re-run the AST pass, the pass-only-handler pass, and the three collect-only counts, and record the
      denominators the Validation plan rows will use (`REQ-013`; `skills/python-test-and-fix/SKILL.md`).
2. **Phase 2: Deletions**
   - [x] Delete `TestBackupDirectoryExistence` and `test_symlink_in_db_path_is_detected` from
      `tests/agent/test_wal_backup_security.py` at the measured spans `(19, 33)` and `(70, 101)` (`REQ-001`,
      `REQ-002`; `AC-1`, `AC-2`, `AC-4`).
   - [x] Delete the three placeholder defs from `tests/db/test_create_schema.py` at the measured spans
      `(956, 963)`, `(964, 969)`, `(970, 973)` (`REQ-003`; `AC-1`, `AC-4`).
   - [x] Delete `test_3c3_wal_checkpoint_degraded` and its local `import os` from
      `tests/integration/test_robustness_chaos.py` at the measured span `(341, 364)` (`REQ-004`; `AC-4`, `AC-6`).
   - [x] Run the three modified modules and confirm the collected counts match `AC-4`, then commit the deletions
      alone (`AC-4`, `AC-13`).
3. **Phase 3: Implement and repair**
   - [x] Implement the six-sample mapping assertion in `tests/db/test_db_recovery.py::test_classify_error_health_invariant`
      (`REQ-005`; `AC-5`).
   - [x] Replace `assert True` at `tests/agent/test_orchestrator_bg_failure_threshold.py:233` with the
      ERROR-record assertion (`REQ-006`; `AC-2`, `AC-7`).
   - [x] Rewrite `tests/agent/commands/test_agent_cmd_session.py::TestCmdSessionRecover::test_recover_with_backup_path`
      without the swallow, add `ANY` to its `unittest.mock` import, and assert the recorded call, the reported job,
      and the output word (`REQ-007`; `AC-6`, `AC-7`).
   - [x] Rewrite `tests/integration/test_rag_llm_integration.py::test_c05_llm_empty_stream_returns_empty_content`
      with the `[DONE]` sentinel and the `message["content"]` assertion, and drop the `# noqa: BLE001` with the
      removed `except Exception` (`REQ-008`; `AC-6`, `AC-7`).
   - [x] Run each of the four defs by full node id, apply each named mutation, confirm each def fails under it,
      revert each mutation with the `git checkout --` command in Design, and commit this batch alone (`AC-7`,
      `AC-13`).
4. **Phase 4: Strengthening batch**
   - [x] Replace the six trivial assertions in `tests/rag/test_stage_lifecycle.py` and add `TwoStageFetchResult`
      to its `rag.models_data` import (`REQ-009`; `AC-3`, `AC-7`).
   - [x] Replace the three trivial assertions in `tests/agent/services/test_config_reload.py` (`REQ-010`; `AC-3`,
      `AC-7`).
   - [x] Replace the trivial assertion in `tests/mcp_servers/file/test_file_write_mcp_service.py` and the one in
      `tests/mcp_servers/file/test_file_delete_mcp_service.py` (`REQ-011`, `REQ-012`; `AC-3`, `AC-7`).
   - [x] Run the four modules, mutate each new asserted value on a scratch copy, confirm each def fails, unlink
      every scratch copy, and commit the batch alone (`AC-7`, `AC-11`, `AC-13`).
5. **Phase 5: Policy bullet**
   - [x] Append one bullet to `skills/python-test-and-fix/SKILL.md` after the last existing rule bullet at `:27`,
      stating the shape test, the run-verified-counterpart-pin requirement for deletion, and the accepted
      population with the counts the Phase 1 and Phase 6 passes print at this HEAD (`REQ-013`; `AC-8`, `AC-9`).
   - [x] Run `uv run python tools/check_skill_size.py` and `uv run pytest tests/tools/test_check_skill_size.py -q`,
      and confirm no finding and no new baselined entry (`AC-8`).
6. **Phase 6: Verification and gate run**
   - [x] Run `uv run ruff check tests/`, `uv run ruff format --check tests/`,
      `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_conftest_integrity.py`, and
      `git status --porcelain`, and confirm `AC-10`, `AC-11` (3 pre-existing taxonomy findings
      excepted; no new entries beyond the 12 target files), and a tree carrying no scratch files.
   - [x] Run the deployment and script gate check `uv run python tools/run_validation_gates.py` (no `deploy/`,
      script, config, or schema file changes, so the deployment row is N/A), then the filtered full suite named in
      the Validation plan, and confirm no failure beyond the recorded baseline (`AC-12`).
   - [x] Recreate and run the two AST scan scripts (the plan-time /tmp/opencode/taudit002_classify.py and
         /tmp/opencode/taudit002_except.py scratch copies no longer exist) and record the
         sole-`assert True` and bare-`is not None` counts, the pass-only-handler split, and the before-and-after
         collected counts in this Plan's change summary (`AC-3`, `AC-4`, `AC-9`).

### Release units
**Unit**: accepted-population counts | **Phases**: 2, 3, 4, 5 | **Reason**: the counts the Phase 5 bullet records exist only after Phases 2 to 4 land — the 22 residual pass-only handlers require the chaos deletion and both swallow removals, and the 23 residual bare-`is not None` defs require the eleven strengthenings — so the bullet cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_wal_backup_security.py` | Unit | `uv run pytest tests/agent/test_wal_backup_security.py -q` | every retained def passes; 8 collected | 12 collected and `12 passed` at HEAD 76bc14192d71ad71f3da3b759d586f7adcca913e (the three deleted-file modules together ran `35 passed in 1.60s`); a copy with both spans deleted ran `8 passed` |
| `tests/db/test_create_schema.py` | Unit | `uv run pytest tests/db/test_create_schema.py -q` | every retained def passes; 91 collected | 94 collected and `94 passed` at HEAD; a copy with the three spans deleted ran `91 passed` |
| `tests/integration/test_robustness_chaos.py` | Unit | `uv run pytest tests/integration/test_robustness_chaos.py -q` | every retained def passes; 13 collected; the deleted def is absent from `--collect-only` | 14 collected and 9 collected in the sibling module, with `tests/agent/test_wal_backup_security.py` ran as `35 passed in 1.60s` at HEAD; a copy with `(341,364)` deleted ran `13 passed` |
| `tests/db/test_db_recovery.py` | Unit | `uv run pytest tests/db/test_db_recovery.py -q` | all defs pass; the invariant def asserts the five-condition set | 111 collected and `111 passed` at HEAD; the replacement body ran green and failed under a mapping mutation |
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | Unit | `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q` | 17 defs pass; the strengthened def fails when the log message prefix is mutated | 17 collected and `17 passed` at HEAD; the replacement body ran green on a scratch copy |
| `tests/agent/commands/test_agent_cmd_session.py` | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` | 92 defs pass; the repaired def asserts the recorded call with no swallow | 92 collected and `92 passed` at HEAD; the probe printed `call('/path/to/backup.db', stop=<threading.Event ...>)` with `call_count 1` |
| `tests/integration/test_rag_llm_integration.py` | Unit | `uv run pytest tests/integration/test_rag_llm_integration.py -q` | 9 defs pass; the repaired def asserts an empty `message["content"]` | 9 collected and `9 passed` at HEAD; the probe raised `LLMTransportError kind=PREMATURE_EOF` without `[DONE]` and returned `content: ''` with it |
| `tests/rag/test_stage_lifecycle.py` | Unit | `uv run pytest tests/rag/test_stage_lifecycle.py -q` | 46 defs pass; six assertions fail under their named mutation | 46 collected and `46 passed` at HEAD; the strengthened copy ran `46 passed` and each mutation failed as expected |
| `tests/agent/services/test_config_reload.py` | Unit | `uv run pytest tests/agent/services/test_config_reload.py -q` | 87 defs pass; three assertions fail under their named mutation | 87 collected and `87 passed` at HEAD; the strengthened copy ran `87 passed` |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Unit | `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py -q` | 57 defs pass; the strengthened assertion fails under its named mutation | 57 collected and `57 passed` at HEAD; the strengthened copy ran `57 passed` |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Unit | `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py -q` | 21 defs pass; the strengthened assertion fails under its named mutation | 21 collected and `21 passed` at HEAD; the strengthened copy ran `21 passed`, its mutation run reported `1 failed, 20 deselected` |
| `skills/python-test-and-fix/SKILL.md` | Static gate | `uv run python tools/check_skill_size.py`; `uv run pytest tests/tools/test_check_skill_size.py -q` | `OK - no new violations`; the module passes | skill checker `OK - no new violations (12 baselined file(s) at or below their recorded size)`; the file is 11942 B and unbaselined |
| counterpart pins | Unit | `uv run pytest tests/rag/ingestion/test_ingester.py::TestGroupValidation -q`; `uv run pytest tests/agent/test_repl.py::TestWalBackupPathSecurity tests/agent/test_wal_checkpoint_manager.py::TestSqliteErrorLogText -q` | every pin passes before and after the deletions | `14 passed in 0.64s` and `10 passed in 4.29s` at HEAD |
| lint and test gates | Static gate | `uv run ruff check tests/`; `uv run ruff format --check tests/`; `uv run python tools/check_test_taxonomy.py`; `uv run python tools/check_conftest_integrity.py` | `All checks passed!`; every file formatted; no taxonomy finding attributable to this cycle (3 pre-existing `unclassified-module` findings in `tests/agent/` excepted, see AC-11); `No findings.` | ruff/format/taxonomy/conftest rows: `All checks passed!`, `798 files already formatted`, `test taxonomy: no findings`, `No findings.` at the plan-time HEAD; the taxonomy run at the procedure-pass HEAD reports the 3 pre-existing findings only |
| selection counts | Selection | `uv run pytest tests/ --collect-only -q`; `uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan" --collect-only -q` | total falls by exactly 8 from the pre-change count at the same HEAD | `20786 tests collected` and `20625/20786 tests collected (161 deselected)` at HEAD |
| full suite | Regression | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -p no:randomly` | no new failure | the selection ran `20625 passed, 54 warnings in 295.75s (0:04:55)` at HEAD 76bc14192d71ad71f3da3b759d586f7adcca913e, where `--collect-only` reports `20625/20786 tests collected (161 deselected)`; the same selection ran `20624 passed, 1 skipped` in 326.91s at `10ae7d19cec1b2b408f9cbd5baf6b7e5378379d8` |
| diff coverage | Coverage gate | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | skipped: this Plan changes no `scripts/` Python file | Not run at plan time: `rules/toolchain.md` section 7 skips `--cov` and `diff-cover` when no `scripts/` file changed |

## Risks
- **Risk**: a deleted def turns out to be the only pin of something → **Mitigation**: every deletion has a
  counterpart pin this Plan ran (`AC-4`, Validation plan counterpart-pin row), the deletions land alone in one
  commit (`AC-13`), and Phase 1 re-runs each pin at the implementation HEAD before anything is removed.
- **Risk**: a strengthened assertion freezes an implementation detail rather than a contract (for example the
  `applied` list of a `ConfigReloadOutcome`) → **Mitigation**: Design excludes that value, every replacement body
  was run green at HEAD before the freeze, and `AC-7` requires each to fail under a named mutation, so an
  assertion that is neither contract-backed nor discriminating is reported instead of landed.
- **Risk**: removing the swallow in `test_recover_with_backup_path` surfaces a real defect in the recover command
  path rather than a test bug → **Mitigation**: the probe already recorded the passing call shape and output block
  (`recover completed`, `recovered`), so the def is expected to pass; if it does not, the failure is a production
  finding recorded in the Blocker Log and filed as a separate Issue, not a re-added swallow — the Issue's
  Constraints forbid fixing it in this Plan.
- **Risk**: the log-message assertion is brittle to a wording change in `scripts/agent/bg_task_monitor.py` →
  **Mitigation**: the def asserts the prefix and the exception class name rather than the whole rendered line, and
  the mutation run proves the prefix is the pinned part; a wording change is exactly the change the pin is meant to
  notice.
- **Risk**: the suite denominator and the recorded counts move under upstream commits between this freeze and
  implementation → **Mitigation**: `UNK-04`, Phase 1 and Phase 6 re-measure, and `AC-3`, `AC-4`, `AC-9` are stated
  as re-measured values or deltas.
- **Risk**: mutating production files during the mutation check leaves a changed file committed → **Mitigation**:
  only two production lines are mutated (`scripts/db/recovery_classification.py`'s errorcode map and
  `scripts/agent/bg_task_monitor.py:206`), each reverted with the named `git checkout --` command, and `AC-11`
  requires `git status --porcelain` to list only the 12 target files.

## Execution Status

### Verification Record
Adversarial verification pass at `3a32eb083` (2026-12-25), one day after freeze:

- All test-file line citations re-checked against the tree: every citation in Problem, REQ, the target
  table, and Design is exact — `test_wal_backup_security.py` (`:19/:30/:32/:34/:47/:70/:73/:78/:80/:90/:92/:99`),
  `test_create_schema.py` (`:956/:964/:970`), `test_robustness_chaos.py` (`:341/:351/:359/:360`; def span
  `341-363`, deletion span `(341, 364)` includes the trailing blank line), `test_db_recovery.py`
  (`:684/:686/:689`), `test_orchestrator_bg_failure_threshold.py` (`:6/:219/:233`),
  `test_agent_cmd_session.py` (`:34/:190/:1572/:1588/:1602/:1603/:1604`; the `unittest.mock` import line at
  `:15`), `test_rag_llm_integration.py` (`:135/:170/:171/:172`; the `# noqa: BLE001` sits on the `except`
  line at `:171`), `test_stage_lifecycle.py` (`:23/:136/:144/:156/:199/:240/:248`), `test_config_reload.py`
  (`:83/:96/:967`), the two MCP service modules (`:398/:404`, `:396/:403`).
- All 11 module collect counts re-measured identical: 12, 94, 14, 111, 17, 92, 9, 46, 87, 57, 21. Counterpart
  pins re-collected: `TestGroupValidation` 14, `TestWalBackupPathSecurity` + `TestSqliteErrorLogText` 10,
  `test_wal_checkpoint_manager.py` 21 defs.
- Population counts unchanged: `assert True` 42 literal occurrences under `tests/ --glob 'test_*.py'`,
  3 `pass  # Placeholder` defs, 1 `No assertion needed`, and `check_test_taxonomy.py` still reports no
  placeholder/sole rule. Suite denominators at `3a32eb083`: 20664 total, `42/20664` repo_scan,
  `20503/20664 (161 deselected)` filtered; the Validation plan rows state deltas, so no row needs updating.
- Production citations: `_classify_error` `:56-75` (file ends at 75), `getattr` `:44-46`, text map `:36-37`
  exact; errorcode map corrected `:26-31` to `:28-32` (the plan-time range started two lines early, in the
  comment block). `bg_task_monitor.py` `logger.error` `:205-208` exact. `wal_checkpoint_manager.py`:
  `makedirs|mkdir` still no match; `_is_db_path_allowed` `:165`, isdir/access `:347-360` exact; `_backup_step`
  citation clarified — the def is at `:318`, the cited `:331-344` is the path-rejection skip branch inside it.
- Two factual corrections landed inline: `TestWalBackupPathSecurity` holds 7 defs (`:1593-1735`), not 3
  (the 7 + 3 = 10 counterpart total is unchanged and still matches the plan-time run); the Reference Files
  row for the strengthened-def types pointed at a nonexistent `tests/rag/models_data.py` — `TwoStageFetchResult`
  is in `scripts/rag/models_data.py:84` and `SearchDiagnostics` in `scripts/rag/models_result.py:35`, already
  imported by `tests/rag/test_stage_lifecycle.py:24`. `REQ-009`'s field names verified against
  `scripts/rag/stage_lifecycle.py:161-162` and the module's existing `result.fetch_result.hits == result.reranked`
  pin at `tests/rag/test_stage_lifecycle.py:214`.
- `REQ-006` capture mechanism clarified in Design: `scripts/agent/bg_task_monitor.py:22` builds its logger
  through `shared.logger.Logger`, which sets `propagate = False` (`scripts/shared/logger.py`), so pytest's
  `caplog` root handler cannot see the records; the def must attach its own handler to
  `logging.getLogger("agent.bg_task_monitor")`. `tests/conftest.py` redirects the log file via
  `LLMAGENT_LOG_DIR`, and the module is already imported by the 17 passing defs, so no guard risk.
- Tool-name and entry-line corrections: the suppression allowlist lives in `tools/check_suppression_justification.py`
  (entry at `:68`), not `tools/check_suppression_allowlist`; the `create-schema-absence-test` compat entry id is
  at `tools/compat_exceptions.toml:96`. `pyproject.toml:131` mypy files, `tools/test_taxonomy_baseline.txt:166`
  (module path), `known_test_failures_baseline.txt` (7 lines), and `SKILL.md` (`:18` heading, `:27` last
  bullet, 11942 B) all verified exact.
- The plan-time scratch scripts (/tmp/opencode/taudit002_classify.py, `taudit002_except.py`,
  `taudit002_validate_asserts*.py`, `taudit002_mutate_asserts.py`, `taudit002_validate_deletions.py`,
  `taudit002_c05_probe.py`, `probe_3c3.py`) no longer exist; the Tests section and Phase 6 now say to recreate
  the two scan scripts, and Phase 1 re-runs every counterpart pin and replacement body regardless.

No blocking factors found. The plan remains valid as frozen, with the corrections above.

Addendum (2026-12-25, procedure-document pass at `3a32eb083`):

- The three target files upstream commit `1350d356b` (ctxasm001) touched were re-verified def by
  def: every cited def and line is intact at the cited numbers —
  `tests/agent/commands/test_agent_cmd_session.py` (`:15` mock import, `:34` `JobState`, `:190`
  `_reported_job`, `:1572` `test_recover_success`, `:1588` `test_recover_with_backup_path` with the
  swallow; the upstream change is a 1:1 fixture keyword swap at `:152`),
  `tests/agent/services/test_config_reload.py` (`:83-94`, `:96-107`, `:967-972` the three defs; every
  upstream hunk sits at `:989` and later), and
  `tests/agent/test_orchestrator_bg_failure_threshold.py` (`:219-233` the def, `assert True` at
  `:233`; the upstream change is a 1:1 fixture keyword swap at `:22`).
- Citation-checker cleanup: the bare `test_taxonomy_baseline.txt:166` reference in the
  tool-name-corrections bullet above was completed to the full path `tools/test_taxonomy_baseline.txt:166`,
  and the Reference Files row for the strengthened-def types now carries full paths. The residual
  checker line `absent scripts/rag/models_data.py:84 symbol=SearchDiagnostics` is a false symbol
  pairing: verified directly that `scripts/rag/models_data.py:84` is `class TwoStageFetchResult` and
  `scripts/rag/models_result.py:35` is `class SearchDiagnostics`, exactly as cited.
- AC-11 corrected (two stale claims): the full `check_test_taxonomy.py` run at the implementation
  HEAD reports 3 pre-existing `unclassified-module` findings in `tests/agent/` (ctxasm001-era files,
  tracked by the ctxtax001 Plan and the taxyrule001 Issue), so the criterion is now "no finding
  attributable to this cycle"; and the working tree carries other Plans' uncommitted changes until
  the final commit sequence, so the tree check is "no new entries beyond the 12 target files", not a
  clean tree.
- Freshness at the procedure pass: evidence revision `21f54e4f2` → 3 changed target files (all
  re-verified above), 5 uncommitted entries (all non-target: `pyproject.toml`, `rules/toolchain.md`,
  `tests/eventbus/test_eventbus_route_registry.py`, `tests/tools/test_check_skill_size.py`,
  `tools/TOOL_DESCRIPTIONS.md`), 45 unchanged, 0 unrecorded.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: re-verify citations and counterpart pins | Completed | — | 20261225-153601 |  |
| 2 | Phase 2: deletions in `tests/agent/test_wal_backup_security.py`, `tests/db/test_create_schema.py`, `tests/integration/test_robustness_chaos.py` | Completed | — | 20261225-153601 |  |
| 3 | Phase 3: implement and repair in `tests/db/test_db_recovery.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/integration/test_rag_llm_integration.py` | Completed | 20261225-145140 | 20261225-154027 | Members 04-07: db_recovery six-sample mapping (111 passed), orchestrator ERROR-record assertion (17 passed), cmd_session recover_with_backup_path rewrite (92 passed), rag_llm c05 rewrite (9 passed); AC-7 mutation checks failed as expected |
| 4 | Phase 4: strengthen `tests/rag/test_stage_lifecycle.py`, `tests/agent/services/test_config_reload.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Completed | — | 20261225-153601 |  |
| 5 | Phase 5: policy bullet in `skills/python-test-and-fix/SKILL.md` | Completed | — | 20261225-153601 |  |
| 6 | Phase 6: gates, mutation record, full run | Completed | 20261225-145140 | 20261225-154027 | ruff tests/ clean; taxonomy: 3 pre-existing upstream findings (taxyrule001), changed files clean; conftest: no findings; no scratch files; final counts 0/30/36/37; filtered suite 20474 passed, 10 pre-existing baseline failures |

### Change Summary

- Final re-measured counts (frozen scan scripts, full `tests/` tree, 778 files scanned,
  16843 `test_*` defs): sole-assert-True defs 4 -> 0; sole-bare-is-not-None defs 41 -> 30;
  pass-only handler defs 39 -> 36 (def-flow 35, finally-body 1); literal `assert True`
  occurrences 42 -> 37. The policy bullet in `skills/python-test-and-fix/SKILL.md` records
  the re-measured values, per `AC-9`.
- Scan divergence from plan-time counts: the Plan's Background reported 34
  sole-bare-is-not-None and 25 pass-only handler defs, measured by the lost original
  script over a 582-file scope. The frozen reconstructions cover the full `tests/` tree
  and report a larger population; the divergence is documented in both scripts'
  docstrings, and the implementation records re-measured values and repair deltas instead
  of the plan-time absolutes.
- Batch suite: filtered full suite 20474 passed, 10 failed (all pre-existing baseline:
  7 `tests/deploy/`, 3 `tests/agent/test_tool_runner.py` database_unavailable), 1 skipped,
  299.96s. Gates: all Pass except `check_test_taxonomy` — 3 pre-existing unclassified-module
  findings from upstream `1350d356b` (tracked by the taxyrule001 Issue); changed files
  report no findings.
- `AC-13` deviation: the per-phase commit split was superseded by a single commit sequence
  at cycle end (git-commit-and-sync); no commits were made during implementation.

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-132147_01_tests_agent_test_wal_backup_security.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261225-132147_02_tests_db_test_create_schema.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261225-132147_03_tests_integration_test_robustness_chaos.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261225-132147_04_tests_db_test_db_recovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-132147_05_tests_agent_test_orchestrator_bg_failure_threshold.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-132147_06_tests_agent_commands_test_agent_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-132147_07_tests_integration_test_rag_llm_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-132147_08_tests_rag_test_stage_lifecycle.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261225-132147_09_tests_agent_services_test_config_reload.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261225-132147_10_tests_mcp_servers_file_test_file_write_mcp_service.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261225-132147_11_tests_mcp_servers_file_test_file_delete_mcp_service.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261225-132147_12_skills_python-test-and-fix_SKILL.md.md | 1,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-195327
- **Evidence revision**: 21f54e4f224acbdbebdf848c89b6f589aa289c3a
- **Related target files**: `tests/agent/test_wal_backup_security.py`, `tests/db/test_create_schema.py`, `tests/integration/test_robustness_chaos.py`, `tests/db/test_db_recovery.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/integration/test_rag_llm_integration.py`, `tests/rag/test_stage_lifecycle.py`, `tests/agent/services/test_config_reload.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `skills/python-test-and-fix/SKILL.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem (second bullet); Required Changes (second bullet); Unresolved Questions | `tests/agent/test_wal_backup_security.py` | 1, 2 | AC-1, AC-2, AC-4, AC-12 | `tests/agent/test_wal_backup_security.py` | Explicit in issue |
| REQ-002 | Problem (second bullet); Required Changes (second bullet) | `tests/agent/test_wal_backup_security.py` | 1, 2 | AC-2, AC-4, AC-12 | `tests/agent/test_wal_backup_security.py` | Explicit in issue |
| REQ-003 | Problem (first bullet); Required Changes (first bullet) | `tests/db/test_create_schema.py` | 1, 2 | AC-1, AC-4, AC-12 | `tests/db/test_create_schema.py` | Explicit in issue |
| REQ-004 | Problem (sixth bullet); Required Changes (sixth bullet); Unresolved Questions | `tests/integration/test_robustness_chaos.py` | 1, 2 | AC-4, AC-6, AC-12 | `tests/integration/test_robustness_chaos.py` | Explicit in issue |
| REQ-005 | Problem (third bullet); Required Changes (third bullet); Unresolved Questions | `tests/db/test_db_recovery.py` | 1, 3 | AC-5, AC-6, AC-7, AC-12 | `tests/db/test_db_recovery.py` | Explicit in issue |
| REQ-006 | Problem (fourth bullet); Required Changes (fourth bullet) | `tests/agent/test_orchestrator_bg_failure_threshold.py` | 1, 3 | AC-2, AC-6, AC-7, AC-12 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Explicit in issue |
| REQ-007 | Problem (fifth bullet); Required Changes (fifth bullet) | `tests/agent/commands/test_agent_cmd_session.py` | 1, 3 | AC-6, AC-7, AC-12 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-008 | Problem (seventh bullet); Required Changes (fifth bullet) | `tests/integration/test_rag_llm_integration.py` | 1, 3 | AC-6, AC-7, AC-12 | `tests/integration/test_rag_llm_integration.py` | Explicit in issue |
| REQ-009 | Problem (eighth bullet); Required Changes (seventh bullet) | `tests/rag/test_stage_lifecycle.py` | 1, 4 | AC-3, AC-7, AC-12 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-010 | Problem (eighth bullet); Required Changes (seventh bullet) | `tests/agent/services/test_config_reload.py` | 1, 4 | AC-3, AC-7, AC-12 | `tests/agent/services/test_config_reload.py` | Explicit in issue |
| REQ-011 | Problem (eighth bullet); Required Changes (seventh bullet) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | 1, 4 | AC-3, AC-7, AC-12 | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Explicit in issue |
| REQ-012 | Problem (eighth bullet); Required Changes (seventh bullet) | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | 1, 4 | AC-3, AC-7, AC-12 | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Explicit in issue |
| REQ-013 | Required Changes (eighth bullet); Unresolved Questions; Out of Scope | `skills/python-test-and-fix/SKILL.md` | 3, 5, 6 | AC-8, AC-9, AC-11 | `tests/tools/test_check_skill_size.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-132147 -->
