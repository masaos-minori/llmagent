# Eight defs that execute no verification, four defs whose assertion cannot detect a regression, and a population of weak-only assertions need a decision

## Priority
Medium

## Summary
Delete the seven defs that execute no verification and the one def that exercises `sqlite3` instead of
production code, implement the one invariant no pin asserts, make the verification of two defs reachable, and
record a policy decision for the 38 defs whose only verification is a trivial assertion: strengthen the 12 that
already have a written production contract, delete the 3 whose inline simulation describes a path production
does not have, and accept the remaining 23 with a reason.

## Background
A test-suite audit pass measured `tests/` at HEAD `004dfc136eef15424f006e74e96f8d3d1c1aecfb`. An AST walk
over `tests/**/test_*.py` (excluding `__pycache__`) counts 17,008 `test_*` defs; the looser
`rg -c "def test_" tests/ --glob 'test_*.py' | awk -F: '{s+=$NF} END {print s}'` reports 17,077 matching
lines. The AST pass counts a def as verification-weak when its only verification is a single `assert` and
the def contains no `with pytest.raises(...)`, no mock `assert_*` call, and no `call_args` read. Results:
4 defs whose sole assertion is `assert True`, 34 defs whose sole assertion is a bare `x is not None` with
no failure message, and 25 defs containing an `except` handler whose body is only `pass`.
`rg -n -F "assert True" tests/ --glob 'test_*.py' | wc -l` → 42 literal occurrences, which includes
occurrences inside defs that also assert elsewhere. The same pass reports that 7 of the 25 pass-only
handlers sit inside a `finally` body (teardown guards) and 18 sit in the def's own flow. An earlier report of
35 bare-`is not None` defs came from a text-matching variant: the extra def is
`tests/integration/test_rag_llm_integration.py::test_c05_llm_empty_stream_returns_empty_content` (line
135), whose sole assertion is the disjunction `resp.text == "" or resp.text is not None` (line 170).

## Problem
Eight defs are mechanically empty: they exist as comments, or as an `assert True` or a branch assertion after
an inline simulation that never calls production code.

- `tests/db/test_create_schema.py::test_non_contiguous_chunk_index_is_validated_by_ingester` (line 956),
  body `pass  # Placeholder — actual validation is tested in test_ingester.py` (line 962)
- `tests/db/test_create_schema.py::test_duplicate_chunk_index_is_validated_by_ingester` (line 964, body at
  line 968)
- `tests/db/test_create_schema.py::test_11_field_mismatch_rejected_by_ingester` (line 970, body at line
  972)
  All three ran (`uv run pytest tests/db/test_create_schema.py -k "validated_by_ingester or
  field_mismatch_rejected_by_ingester" -q` → `3 passed, 91 deselected`) and assert nothing. Their behavior
  is pinned for real in `tests/rag/ingestion/test_ingester.py::TestGroupValidation` (class at line 1291):
  `test_mismatched_field_rejects_group` (line 1315), `test_duplicate_chunk_index_rejects_group` (line
  1357), `test_non_contiguous_chunk_index_rejects_group` (line 1394); the class ran as
  `14 passed in 0.44s`.
- `tests/db/test_db_recovery.py::test_classify_error_health_invariant` (line 684), whose docstring names an
  invariant and whose body is `pass  # No assertion needed` (line 686). The classifier's other mappings are
  pinned in the same file (`test_classify_error_corruption_generic` at line 689 and its neighbors under the
  `# --- _classify_error() direct unit tests ---` header at line 638), but nothing asserts that
  `_classify_error` never returns `DbCondition.HEALTHY`.
- `tests/agent/test_wal_backup_security.py::TestBackupDirectoryExistence` (class at line 70) and its three
  defs `test_backup_directory_exists` (line 73), `test_backup_directory_creation_attempt` (line 80),
  `test_non_writable_directory_fails_gracefully` (line 92). Each patches `os.path.exists`, `os.makedirs`,
  or `os.access`, calls no production function, and ends in `assert True`. The scenario they describe is
  not the production one: `rg -n "makedirs|mkdir" scripts/agent/wal_checkpoint_manager.py` reports no
  match, and `backup_sync()` checks `if not os.path.isdir(backup_dir) or not os.access(backup_dir, os.W_OK)`
  at `scripts/agent/wal_checkpoint_manager.py:346-359` and records `wal_backup_dir_not_writable`. That
  branch is pinned by `tests/agent/test_repl.py::TestWalBackupPathSecurity::test_skipped_when_backup_dir_not_writable`
  (line 1673) and `::test_backup_allowed_when_allowed_root_unset` (line 1695), which ran as `2 passed`.
- `tests/agent/test_wal_backup_security.py::TestSymlinkTargetValidation::test_symlink_in_db_path_is_detected`
  (line 19): it computes `os.path.realpath` on a `MagicMock` string and then branches into
  `assert True  # Would raise error in real code` (line 30) or `assert False` (line 32). It calls no
  production function. The scenario is pinned against production by
  `tests/agent/test_repl.py::TestWalBackupPathSecurity::test_rejects_path_outside_allowed_root` (line 1593)
  and `::test_rejects_symlink_that_resolves_outside_allowed_root` (line 1615), whose production branch is
  `_is_db_path_allowed` at `scripts/agent/wal_checkpoint_manager.py:164-172` and the skip it drives in
  `_backup_step` at `scripts/agent/wal_checkpoint_manager.py:330-343`.
  This is also the only remaining `assert True` line in the file once the three defs above are gone
  (`rg -n -F "assert True" tests/agent/test_wal_backup_security.py` → lines 30, 78, 90, 99).

One def drives production code and then asserts nothing:

- `tests/agent/test_orchestrator_bg_failure_threshold.py::TestOnErrorCallbackExceptionHandling::test_exception_in_on_error_logged_not_propagated`
  (line 219) builds a `BgTaskMonitor` whose `on_error` callback raises, calls `monitor.on_task_done(task)`,
  and ends in `assert True` (line 233). The behavior it names is a real production contract:
  `_report_first_failure` catches the callback failure and logs `Failed to notify user of background task
  failure: %s` at `scripts/agent/bg_task_monitor.py:201-208`. No pin in the repository asserts that log line.

Three defs whose verification is unreachable or absent:

- `tests/agent/commands/test_agent_cmd_session.py::TestCmdSessionRecover::test_recover_with_backup_path`
  (line 1588): its only verification, `mock_svc.recover_session.assert_called_once_with(...)` (line 1602),
  sits inside a `try` whose `except Exception: pass` (lines 1603-1604) swallows every failure. The assertion
  is also wrong about the production call shape: `ops.recover(rest.strip() or None, stop=stop)` at
  `scripts/agent/commands/cmd_session.py:300` passes the path to `recover_session(backup_path, stop=stop)` at
  `scripts/agent/commands/db_session_ops.py:105`, so the recorded call is
  `call('/path/to/backup.db', stop=<threading.Event ...>)` and the one-argument assertion fails every run —
  measured by a temporary probe def that ran and printed that call args line. The neighbor
  `test_recover_success` (line 1572) runs the same command with no swallow and asserts on the reported job.
- `tests/integration/test_robustness_chaos.py::TestSqliteChaos::test_3c3_wal_checkpoint_degraded` (def spans
  lines 341-363): contains no assertion; the `except sqlite3.OperationalError: pass` (lines 359-360) swallows
  the outcome it calls "expected", the `import os` at line 351 is used only by that def, and the def exercises
  `sqlite3` directly rather than the production checkpoint path. Whether the read-only checkpoint raises at all
  is host-dependent, so no assertion could replace the swallow: `/tmp/opencode/probe_3c3.py` ran the def's body
  three times and `PRAGMA wal_checkpoint(PASSIVE)` on the read-only copy never raised and returned the row
  `(0, 0, 0)` each time. Production checkpoint-failure reporting is pinned with assertions by
  `tests/agent/test_wal_checkpoint_manager.py` (21 defs, e.g.
  `TestSqliteErrorLogText::test_passive_failure_line_carries_type_and_masked_message` at line 421), which ran
  and passed.
- `tests/integration/test_rag_llm_integration.py::test_c05_llm_empty_stream_returns_empty_content` (line
  135): the whole body is wrapped in `try:` (line 163) / `except Exception: pass` (lines 171-172). The
  fixture's SSE body ends at `message_stop` without a `[DONE]` sentinel, so `stream()` raises
  `LLMTransportError: PREMATURE_EOF` before the assertion is reached (`/tmp/opencode/taudit002_c05_probe.py`);
  that raising behavior is already pinned at
  `tests/shared/test_llm_sse_stream.py::TestStreamOnce::test_stream_ends_without_done_raises_premature_eof`
  region (lines 263-281). The assertion at line 170 is also broken code: it reads `resp.text`, and
  `LLMResponse` (`scripts/shared/types.py:81-87`) has no `text` field — the probe prints
  `AttributeError on resp.text: 'LLMResponse' object has no attribute 'text'`. With a `[DONE]` sentinel
  appended, the same probe returns `message: {'role': 'assistant', 'content': ''}`, which matches the
  contract at `scripts/shared/llm_sse_helpers.py:43-49` (`content = "".join(content_parts)`).

Weak-only assertions standing in front of a real production call are a third class: the 34 defs whose sole
assertion is a bare `x is not None` with no failure message. They pass for any non-`None` value and cannot fail
a regression that changes that value's content, and for each of the 11 this Issue selects the production
contract a stronger assertion would state is already written in the implementation:
`tests/rag/test_stage_lifecycle.py` lines 137, 145, 157, 200, 241, 249;
`tests/agent/services/test_config_reload.py` lines 83, 96, 967;
`tests/mcp_servers/file/test_file_write_mcp_service.py::test_write_inside_allowed_dir_succeeds` (line 398);
`tests/mcp_servers/file/test_file_delete_mcp_service.py::test_delete_inside_allowed_dir_succeeds` (line 396).
The accepted population includes a counter-case worth naming:
`tests/eventbus/test_eventbus_dlq_index.py::test_dlq_index_shape_present` (line 87) guards with `is not None`
and then calls `_assert_canonical_dlq_indexes` (line 62), which asserts the real shape, so the def verifies even
though its own assertion is trivial.

## Reason for Change
Empty defs occupy the name space of a pin, report as passing, and hide that the behavior is pinned only
elsewhere; defs that cannot fail are worse, because a reader counts them as coverage. `tools/check_test_taxonomy.py`
has no rule that reports either shape (`rg -n -i "placeholder|assert True|sole" tools/check_test_taxonomy.py`
reports no match). Weak-only assertions inflate the pass count without adding failure detection, which is
the metric every later coverage claim in this repository is built on.

## Implementation Intent
Handle the mechanically empty and unreachable defs first, separately from the weak-assert population:
- Delete the three `test_create_schema.py` placeholders (their behavior is pinned in
  `tests/rag/ingestion/test_ingester.py::TestGroupValidation`).
- Delete `TestBackupDirectoryExistence` and its three defs rather than rewriting them against
  `WalCheckpointManager.backup_sync()`: the branch is already pinned in `tests/agent/test_repl.py` and the defs
  describe an `os.makedirs` path production does not have.
- Implement `test_classify_error_health_invariant` as a real assertion over `_classify_error`'s mapping.
  This is preferred over deletion because no other pin covers the invariant.
- Strengthen `test_exception_in_on_error_logged_not_propagated` to assert the ERROR record
  `scripts/agent/bg_task_monitor.py` emits when the callback raises.
- Repair the two defs whose verification is unreachable: remove the swallow that hides the verification and
  assert the outcome production actually produces. `test_3c3_wal_checkpoint_degraded` is deleted instead: its
  probe measured no raise three times, so the def cannot assert anything about this repository's code.
- Then decide, as a policy, whether the weak-only population is strengthened file by file or treated as
  accepted style. A repeatable count is a prerequisite for that decision: today the number is only
  reachable through an ad hoc AST pass.

## Target Files or Areas
- `tests/db/test_create_schema.py`, `tests/db/test_db_recovery.py`
- `scripts/db/recovery_classification.py` (home of `_classify_error`, line 56, whose invariant the fourth
  def names)
- `tests/agent/test_wal_backup_security.py` (`TestBackupDirectoryExistence` at line 70 and
  `TestSymlinkTargetValidation::test_symlink_in_db_path_is_detected` at line 19)
- `tests/agent/test_orchestrator_bg_failure_threshold.py` (line 219)
- `tests/agent/commands/test_agent_cmd_session.py` (line 1588), `tests/integration/test_robustness_chaos.py`
  (line 341), `tests/integration/test_rag_llm_integration.py` (line 135)
- `scripts/agent/bg_task_monitor.py` (line 201-208, the log the strengthened def must assert)
- The weak-only population, led by `tests/agent/services/test_config_reload.py`,
  `tests/rag/test_stage_lifecycle.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`,
  `tests/mcp_servers/file/test_file_delete_mcp_service.py`,
  `tests/eventbus/test_eventbus_dlq_index.py`

## Required Changes
- Delete the three `tests/db/test_create_schema.py` placeholder defs (lines 956, 964, 970).
- Delete the four `tests/agent/test_wal_backup_security.py` defs that assert on an inline simulation: the
  `TestBackupDirectoryExistence` class (line 70) with its three defs (lines 73, 80, 92) and
  `TestSymlinkTargetValidation::test_symlink_in_db_path_is_detected` (line 19). Deletion is the chosen route,
  not a rewrite: the branches they imitate are pinned against production in `tests/agent/test_repl.py` and
  `tests/agent/test_wal_checkpoint_manager.py`, and the defs assume an `os.makedirs` path
  `scripts/agent/wal_checkpoint_manager.py` does not have.
- Implement `tests/db/test_db_recovery.py::test_classify_error_health_invariant` as a real assertion over
  `_classify_error`'s mapping, including the `sqlite_errorcode` branch that yields
  `DbCondition.LOCK_CONTENTION`.
- Replace the `assert True` at `tests/agent/test_orchestrator_bg_failure_threshold.py:233` with an assertion on
  the ERROR record production emits when the `on_error` callback raises.
- Repair the two defs whose verification is unreachable: `test_recover_with_backup_path` (assert the recorded
  call shape and the reported job, with no `try/except` swallow) and
  `test_c05_llm_empty_stream_returns_empty_content` (append the `[DONE]` sentinel the SSE parser requires and
  assert the empty `message["content"]` instead of the nonexistent `resp.text`).
- Delete `test_3c3_wal_checkpoint_degraded` (lines 341-363): its probe measured no raise three times, its
  environment makes a deterministic assertion impossible, and it drives `sqlite3`, not this repository's code.
- Strengthen the 11 weak-only defs named in Problem: assert the value or shape the production contract
  promises, not merely that the value exists.
- Record the policy decision for the accepted population as one rule in
  `skills/python-test-and-fix/SKILL.md`'s `Core Testing Rules` section: a def whose verification sits behind a
  swallowing `except`, an `assert True`, or a bare `is not None` on a production-built value does not detect a
  regression, and deleting such a def requires a run counterpart pin. The 22 remaining pass-only `except`
  handlers (15 in a def's own flow, 7 in a `finally` teardown body) and the 23 remaining bare-`is not None`
  defs are accepted by that rule, with the reason recorded in the same bullet.

## Constraints
- Deleting a def is only safe when the same production behavior is pinned elsewhere; re-verify each
  counterpart pin by running it, not by reading its name.
- A strengthened assertion must be the assertion the production contract actually promises; do not invent a
  value that only the current implementation happens to produce.
- The suite-wide counts come from a one-off AST pass, so re-measure before reporting progress.
- No production-code behavior change in this issue. A test-side defect found while repairing a def (for
  example the missing `text` attribute read at `tests/integration/test_rag_llm_integration.py:170`) is fixed
  in the test; a defect that turns out to be production behavior becomes a separate finding.

## Acceptance Criteria
- `rg -n -F "pass  # Placeholder" tests/db | wc -l` reports 0 and
  `rg -n -F "No assertion needed" tests/ | wc -l` reports 0.
- `rg -n -F "assert True" tests/agent/test_wal_backup_security.py | wc -l` reports 0.
- `rg -n -F "assert True" tests/ --glob 'test_*.py' | wc -l` reports 5 fewer than the 42 measured here: the
  four lines in `tests/agent/test_wal_backup_security.py` (30, 78, 90, 99) and the line at
  `tests/agent/test_orchestrator_bg_failure_threshold.py:233`.
- The AST pass re-run at the HEAD the change lands on reports 0 defs whose sole assertion is
  `assert True` and 23 defs whose sole assertion is a bare `x is not None` (34 minus the 11 defs the policy
  selects here, leaving the helper-delegating `tests/eventbus/test_eventbus_dlq_index.py` def among them).
  Every remaining number must be re-measured at that HEAD, not carried from this document.
- Collected-def counts move by the measured deltas: `tests/db/test_create_schema.py` 94 to 91,
  `tests/agent/test_wal_backup_security.py` 12 to 8, `tests/integration/test_robustness_chaos.py` 14 to 13,
  and no other file changes its count.
- `test_recover_with_backup_path` and `test_c05_llm_empty_stream_returns_empty_content` assert their outcome
  with no `except Exception: pass` around the verification, and
  `tests/integration/test_robustness_chaos.py::TestSqliteChaos::test_3c3_wal_checkpoint_degraded` no longer
  exists (`uv run pytest tests/integration/test_robustness_chaos.py --collect-only -q` does not list it).
- Each repaired, implemented, or strengthened def fails when the value it now asserts is mutated locally
  (uncommitted) and passes before and after the mutation run; every mutation is reverted before the commit.
- The `Core Testing Rules` section of `skills/python-test-and-fix/SKILL.md` carries one new bullet recording
  the accepted population and its reason, and `uv run python tools/check_skill_size.py` reports no finding.
- `uv run python tools/check_test_taxonomy.py` reports no findings, and the full filtered run passes.

## Testing Expectations
- Targeted: `uv run pytest tests/db/test_create_schema.py tests/db/test_db_recovery.py
  tests/rag/ingestion/test_ingester.py -q`, plus each repaired def by full node id.
- For each strengthened def: run it alone and confirm it still passes; then mutate the value it asserts
  (locally, not committed) and confirm it fails.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"`.
- Lint: `uv run ruff check tests/` and `uv run ruff format --check tests/`.

## Documentation Impact
No production documentation change. The weak-assert policy is adopted (Unresolved Questions), so it is recorded
as one bullet with its reason in the test-and-fix skill's rules (`skills/python-test-and-fix/SKILL.md`, the
`Core Testing Rules` section at line 18). `rules/toolchain.md` is deliberately not the home: the frozen
`taudit001` and `taudit003` Plans already edit its section 6. That is a `skills/` edit, not a `docs/` edit.

## Out of Scope
- Any change to production code behavior.
- Adding a new checker for weak assertions, unless the owner decides the policy needs one.
- Converting the 22 pass-only `except` handlers the pass measured outside the three defs named here (15 in a
  def's own flow, 7 inside a `finally` teardown body). They are covered by the recorded policy, not by this
  cycle's edits.
- Strengthening the 23 accepted weak-only defs, and strengthening assertions in files the decision does not
  select. The `tests/agent/test_wal_backup_security.py` rewrite option is out once deletion is chosen, and so
  is that file's stdlib-simulation material that does not assert `assert True`:
  `TestSymlinkTargetValidation::test_real_path_used_for_backup` (line 34) and `TestPathNormalization` (line 47),
  which assert on `os.path.realpath`, `os.path.abspath`, and `os.path.normpath` rather than on this
  repository's code.
- Re-pinning the WAL backup directory and path branches, which `tests/agent/test_repl.py::TestWalBackupPathSecurity`
  (3 defs) and `tests/agent/test_wal_checkpoint_manager.py` (21 defs) already pin.
- Re-pinning the `PREMATURE_EOF` raise path, which `tests/shared/test_llm_sse_stream.py:263-281` already
  pins.

## Dependencies
Depends on no other issue for correctness. Its documentation home is chosen so it does not collide with the
frozen `taudit001` and `taudit003` Plans, which own `rules/toolchain.md` section 6.

## Unresolved Questions
- Is `test_classify_error_health_invariant` implemented as a real pin or deleted? Resolved as the
  recommended option: implemented. No counterpart pin asserts the invariant today, so deletion loses coverage.
- Are the three `TestBackupDirectoryExistence` defs deleted or rewritten against
  `WalCheckpointManager.backup_sync()`? Resolved as the recommended option: deleted. The `wal_backup_dir_not_writable`
  branch is pinned against production in `tests/agent/test_repl.py`, so a rewrite would duplicate an existing
  pin, and the defs assume a directory-creation path production does not have.
- Is `test_3c3_wal_checkpoint_degraded` deleted, or kept with a docstring that states no outcome is asserted?
  Resolved as the recommended option: deleted. The probe measured no raise in three runs of the def's body, so
  a keep-with-docstring def would still be a def that asserts nothing while collecting a passing result.
- Is the weak-assert population a debt to be paid down, or accepted style? Resolved as the recommended option:
  a mixed policy — strengthen the 12 defs whose production contract is already written, accept the rest with the
  reason recorded in the skill bullet. The 4 / 34 / 25 counts must be re-measured by the Plan at the
  implementation HEAD before they are quoted in any report.
- Whether a repeatable weak-assert checker belongs in `tools/`. Resolved as the recommended option for this
  cycle: no new checker. A checker of its own would need a companion test module and a
  `tools/TOOL_DESCRIPTIONS.md` entry, which is a separate increment; the policy bullet is the only enforcement
  until the owner asks for a gate.

## AI Implementation Instruction
Re-verify each named def and each claimed counterpart pin by reading the def at HEAD before deleting
anything, and run each counterpart pin. Keep deletions and strengthenings in separate commits so a
regression is attributable. Never replace a weak assertion with a mock call that asserts only that a mock
was called; asserting the value of a recorded call argument is a different thing and is allowed. Never
remove a `try/except` swallow without first confirming what the wrapped call actually does at HEAD.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111433
- **Related target files**: `tests/db/test_create_schema.py`, `tests/db/test_db_recovery.py`, `scripts/db/recovery_classification.py`, `tests/agent/test_wal_backup_security.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`, `scripts/agent/bg_task_monitor.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/integration/test_robustness_chaos.py`, `tests/integration/test_rag_llm_integration.py`, `tests/agent/services/test_config_reload.py`, `tests/rag/test_stage_lifecycle.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/eventbus/test_eventbus_dlq_index.py`, `skills/python-test-and-fix/SKILL.md`
