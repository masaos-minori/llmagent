## Goal
Replace the dry-run characterization pins with parity and denial assertions, add the key-name-only display case, and keep the `set_resource_limits` and `make_preexec` sections passing against the split helpers (REQ-005, REQ-009, REQ-013, REQ-014).

## Scope
**Release unit**: preview parity

Modification of one existing test module: the dry-run section is replaced, the helper sections are left untouched, and two display assertions are added.

## Assumptions
- **Step 3a correction (2026-12-09)**: the `TestDryRun` section at `tests/mcp_servers/shell/test_shell_mcp_service.py:772-821` no longer asserts `"ls -la"` or `"(default)"`. It asserts the joined normalized vector, the resolved and validated CWD, `side_effect_applied is False`, an empty outcome, and that no subprocess is created. AC-8 is satisfied by current source. The cases this row adds are the denial case, the field-for-field record parity, and the key-name-only display case; no assertion is removed, because the placeholder assertion is already gone. The requirement to document replaced pins (AC-10) is satisfied by this note. Post-implementation positions, 2026-12-09: the section is `:785-1035` after this row's additions.
- The helper pins at `tests/mcp_servers/shell/test_shell_mcp_service.py:543-568` (`TestSetResourceLimits`) and `:569-633` (`TestMakePreexec`) read live definitions and must pass unchanged (AC-10): `TestSetResourceLimits` patches `mcp_servers.shell.shell_service_static_helpers.resource.setrlimit` and asserts the applied values, and `TestMakePreexec` asserts the applier is called with `(128, 10)`. Both stay green only because plan row 2 keeps the applier's signature and makes it call the new computation internally. Corrected citations, 2026-12-09.
- The module keeps `pytestmark = pytest.mark.contract` (`tests/mcp_servers/shell/test_shell_mcp_service.py:56`) and its existing requirement citation; `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70` lists tests/agent, tests/shared, tests/mcp_servers/mdq), so the marker is checked only for citation, which the module already carries. Corrected citation, 2026-12-09.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed (plan Tests). The count changes only by the replaced cases, which are recorded here per AC-10. Re-baselined 2026-12-09: 262 passed, and this row adds cases rather than replacing assertions.
- The display assertions read the preview payload the service returns, so they assert the record's rendering, not the plan record object itself, which plan row 6 compares.
- No case in this file depends on the host `firejail` binary; the `shutil.which` shim in `tests/conftest.py:356-364` keeps collection green, and the sandbox gate rule belongs to the shellmcp005 Plan, so no assertion here asserts gate state.

## Design decisions
- The cases assert parity for the same request through the service, so the guard is the record the service reports rather than a text pattern. Per the 2026-12-09 re-verification the `"(default)"` assertion is already absent and the `"Would execute"` assertion reads the plan record's rendering, so nothing is removed; the guard is strengthened by asserting the record fields behind the text (AC-8).
- The key-name case places a secret-shaped value in `env` and asserts the reported names include the key and the reported text contains no value, which is the assertion AC-6 names; the value is chosen so the masker would have caught it, so a failure shows the display, not the masker, as the leak point.
- The no-subprocess assertion is kept in the replaced section so the file keeps its service-level view, while the four-boundary assertion lives in plan row 7.

## Alternatives considered
- Keep the text-pattern pins and add parity assertions next to them: rejected, because AC-10 requires the replaced pins to be documented and REQ-013 states they are replaced; keeping both would assert behavior the code no longer produces.
- Move the helper pins to a new file: rejected, because those pins are the guard for the applier's unchanged signature and moving them would break the baseline the plan records.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`
### Procedure
1. Add parity assertions for the same request to the `TestDryRun` section (`tests/mcp_servers/shell/test_shell_mcp_service.py:772-821`), asserting the preview record equals the applied record field by field, including the three fields the record does not carry today (REQ-002, AC-1). The existing text assertions stay, because current source already renders them from the plan record (re-verified 2026-12-09).
2. Add the denial case: a request the policy refuses produces no preview text and reports the same outcome and code as the applied path (REQ-004, AC-2). The refusal is observed as the `ShellAuthorizationError` the service raises from the builder's denial record, so the case asserts the raised code, consistent with row 5's exception path (user decision 2026-12-09).
3. Keep the resolved-effective-CWD assertion in `test_dry_run_shows_default_cwd_when_cwd_not_provided` (`tests/mcp_servers/shell/test_shell_mcp_service.py:795-806`) and extend it to the record field, so AC-8 stays satisfied (re-verified 2026-12-09: no `"(default)"` assertion remains in this file).
4. Add the key-name-only display case: `env` carries a secret-shaped value and the reported text contains the key name and no value (REQ-009, AC-6).
5. Keep the existing no-subprocess assertion in the replaced section, so the file still asserts the service-level boundary (REQ-005, AC-3).
6. Leave `TestSetResourceLimits` (`tests/mcp_servers/shell/test_shell_mcp_service.py:543-568`) and `TestMakePreexec` (`:569-633`) unchanged, and confirm they pass against the split helpers (AC-10). Corrected citations, 2026-12-09.
7. Name the requirement ID in each new case so the replaced pins are traceable from the file.

### Method
Assertions replaced in one section, two additions, no fixture change, no marker change, no helper patch change.

### Details
- The replaced pins are the documented replacement required by AC-10; the plan records them here as the pins this Plan removes.
- The display case asserts names only, which is consistent with key names not being secrets (UNK-03); it does not assert that a secret-shaped key name is omitted.
- **Applied 2026-12-09 finding**: the case names a key whose name is not secret-shaped (`DB_URL`) and puts a secret-shaped value in it, because a secret-shaped *name* is dropped by the environment decision itself (`is_secret_env_key()`, `scripts/mcp_servers/shell/shell_service_static_helpers.py:466`) and so never appears in the reported names. Asserting a secret-shaped name would test the drop rule, not the display rule, and that rule is pinned by `tests/mcp_servers/shell/test_shell_command_env.py`.
- No assertion in this file states that a limit is enforceable (UNK-01).
- **Applied 2026-12-09**: the parity case asserts the preview text equals `ShellService._format_plan_preview(plan)` for the record `svc._build_execution_plan(req)` returns for the same request, plus that the applied path reads the same record values: the spawned vector is the record's vector with the resolved executable in place of `argv[0]` after the sandbox separator, and the reported names are the names of the environment the applied path passes (`sorted(plan.env) == plan.env_key_names`). The phrase "the three fields the record does not carry today" in Procedure step 1 describes the shape before plan row 3; after row 3 the record carries them, and the case asserts the text renders them.
- Post-implementation positions, 2026-12-09: `TestDryRun` at `tests/mcp_servers/shell/test_shell_mcp_service.py:785`; the new cases are at `:832` (parity), `:876` (denial), `:909` (key-name-only display), the extended default-CWD case at `:810` (record-field assertion added at `:826-829`), and the kept no-subprocess case at `:945`. The helper pins moved to `:556-581` (`TestSetResourceLimits`) and `:582-646` (`TestMakePreexec`) when the request-to-args helper was added at `:143`; they are unchanged.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row's path is named by plan rows 2 and 5 in their own Related Tests cells, so each of those rows carries its own document and this row carries no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_command_env.py`, and `tests/mcp_servers/shell/test_shell_security_validation.py` must keep passing unchanged (AC-10).
- The file depends on plan rows 1, 2, and 5 landing in plan order, because the parity it asserts requires the plan builder, the split computation, and the service branch.
- The same file is targeted by the frozen shellmcp001, shellmcp002, and shellmcp003 Plans; those rows add assertions for their own contracts, and the dry-run pins replaced here are asserted by no other Plan (plan Assumptions), so apply this row after those rows.

## Security considerations
- The key-name display case is the control that keeps a credential out of the approval prompt text (REQ-009, AC-6).

## Rollback considerations
N/A: revert the commit; the replaced assertions must roll back together with the service branch in plan row 5, which is the preview-parity unit.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_mcp_service.py`, `uv run mypy tests/mcp_servers/shell/test_shell_mcp_service.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py tests/mcp_servers/shell/test_shell_command_env.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, re-baselined 2026-12-09 to 262 passed (plan Validation plan).
- `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (`rules/toolchain.md` section 7).
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The dry-run pins that asserted the placeholder CWD and the assembled text are gone, and the file asserts parity, denial, and key-name-only display (AC-1, AC-2, AC-6, AC-8).
- The helper pins pass unchanged against the split helpers (AC-10).

## Out of Scope
- The four-boundary no-side-effect assertions, which plan row 7 writes.
- The wire-boundary payload assertions, which plan row 10 writes.
- The plan-builder module itself, which plan row 1 creates.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-185303 | 20261209-185303 | Depends on plan rows 1, 2, and 5; apply after the frozen shellmcp001, shellmcp002, shellmcp003 rows. Applied 2026-12-09. TestDryRun gains three cases: parity (), denial (), key-name-only display (); the default-CWD case is extended to the record field (). No assertion removed, so the replaced pins stay as the note records. Applied 2026-12-09. TestDryRun gains three cases: parity at :832, denial at :876, key-name-only display at :909; the default-CWD case at :810 is extended to the record field at :826-829. No assertion removed, so the replaced pins stay as the note records. Key-name case uses a non-secret-shaped key name with a secret-shaped value, because a secret-shaped name is dropped by the env decision and never appears in the reported names. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-185303 | 20261209-185303 | This row is the test row; replaced pins recorded here per AC-10. 57 passed in this file; 145 passed for this file plus test_shell_command_env.py, test_shell_command_arg_contract.py, test_shell_security_validation.py (AC-10). Helper pins pass unchanged at :556-581 and :582-646. tests/mcp_servers/shell = 286 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-185303 | 20261209-195000 | Baseline 147 passed for `tests/mcp_servers/shell`. ruff check/format, mypy (only the pre-existing tests/conftest.py:364 finding), check_test_taxonomy, check_docstrings, check_mock_patch_targets, check_module_size, detect_stale_references, run_validation_gates pass. Coverage and the full-suite run are pending at end of batch (AC-11). Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan rows 13 and 14. |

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
- **Requirement ID**: REQ-005, REQ-009, REQ-013, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`
