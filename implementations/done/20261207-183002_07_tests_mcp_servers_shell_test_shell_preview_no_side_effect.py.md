## Goal
Assert that a preview call produces no side effect: no process, no `setrlimit`, no audit event, and no dedup acquisition, lease, or overlay write (REQ-005, REQ-014).

## Scope
**Release unit**: preview parity

One new test file that patches the four boundaries the preview path must not reach. It asserts call counts, not results, so it is the coverage source for the no-side-effect rule alongside the parity file.

## Assumptions
- The subprocess boundary is the single creation point in `scripts/mcp_servers/shell/subprocess_runner.py`, so patching `asyncio.create_subprocess_exec` there is the patch that a preview cannot bypass (plan Risk mitigation).
- The limit boundary is `set_resource_limits()` in `scripts/mcp_servers/shell/shell_service_static_helpers.py` (`:420-435`), which is the only `resource.setrlimit` call site in the shell package; after plan row 2 it calls the pure computation internally, so the patch target stays the same name. Corrected citation, 2026-12-09.
- The audit boundary is the process-wide client the fixture binds (`build_audit_fixture`, `tests/conftest.py:603`, used by `tests/mcp_servers/shell/test_shell_server_endpoints.py:43-56` with `service="shell"`); the assertion target is that no append happens, which is what the preview path reaches through `scripts/mcp_servers/dispatch.py:565`. Corrected citations, 2026-12-09.
- **Step 3a decision (2026-12-09, user decision)**: the audit assertion is judged at the preview path, that is the service handler reached through the dispatch route, not at the FastAPI route. The route's per-call guard appends one record for every authenticated call including a preview (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` item 9, `scripts/mcp_servers/shell/shell_server.py`), and `scripts/mcp_servers/dispatch.py` appends nothing itself (`:115-116`), so AC-3 is satisfied at the path boundary with no production change and item 9 is not rewritten. The boundary must still be bound for a side-effecting tool before the preview branch is reached (`scripts/mcp_servers/dispatch.py:553-558`), so the file binds the fixture even though nothing appends.
- The dedup boundary is the store the shared fixture injects through the dispatch seam and the gate in `scripts/mcp_servers/dedup_gate.py`; the preview branch takes no acquisition at all, so an isolated dedup fixture is enough to show the ledger stays empty, as the existing route case does with `isolated_dedup` (`tests/mcp_servers/conftest.py:137`, used by `tests/mcp_servers/shell/test_shell_server_endpoints.py:147-226` at `:152`). Corrected citation, 2026-12-09. The fixture builds `DedupStore` directly and injects it, so it is not reached through `open_dedup_store`; the patched names are the ones the dispatcher itself looks up (`mcp_servers.dispatch._acquire_dedup`, `_LeaseHeartbeat`, `_finalize_dedup`, `_idem_store`, `_duplicate_cache`) as `tools/check_mock_patch_targets.py` requires. The case also asserts the recorded mode is `preview`, so the four call-count assertions are not vacuous. The autouse `_emulate_dedup_bootstrap` (`tests/mcp_servers/conftest.py:60-106`) is what injects the store config and the declared preview capability, without which `dry_run` resolves to `applied` and the case would run on the wrong branch. Recorded 2026-12-09.
- **Step 3a correction (2026-12-09)**: this file does not exist yet, so it is still a new-file creation; the existing no-subprocess case asserts only process creation (`tests/mcp_servers/shell/test_shell_mcp_service.py:814-821`), and the limit, audit, and dedup boundaries are still unasserted for a preview, so this row is still needed.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so a marker is only checked for citation; this file carries `pytestmark = pytest.mark.contract` with the source issue named in the module docstring, as `tests/mcp_servers/shell/test_shell_mcp_service.py:56` does. Corrected citation, 2026-12-09.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed (plan Tests). New cases add to that count. Re-baselined 2026-12-09: 262 passed, 279 with this file's 5 cases (row 6 adds 12).
- **Corrected 2026-12-09**: no case here starts a real subprocess, but this file constructs a real `ShellService`, whose construction resolves the sandbox backend through `init_sandbox()` and needs the `firejail` binary, so the file carries the autouse `_firejail_present` fixture that `tests/mcp_servers/shell/test_shell_mcp_service.py:77-84` uses. The `shutil.which` shim in `tests/conftest.py:356-364` keeps import-time collection green on CI; the `firejail_on_path` fixture (`tests/conftest.py:368`) is not used because no case spawns a child interpreter.

## Design decisions
- Assert the absence of each call rather than the shape of the result, so a preview that reports the right plan but reaches a side-effect boundary still fails (AC-3).
- One case per boundary, plus one case that runs a full preview through the dispatch route so the four assertions are made on the same call, which is the shape the plan names as the guard against a future path outside the patched name (plan Risk).
- The audit assertion reads the recorded event list from the fixture, not a log line, so the test does not depend on the formatter.

## Alternatives considered
- Assert no side effect only through the existing no-subprocess case in `tests/mcp_servers/shell/test_shell_mcp_service.py:814-821`: rejected, because that case covers only process creation, and the audit and dedup boundaries are unasserted today (plan Repository Evidence).
- Assert the empty ledger through the store file itself: rejected, because the shared fixture is the call-boundary pattern and the store path is not the assertion target.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` (new at plan time; created 2026-12-09 by this procedure, so its citations are checkable)
### Procedure
1. Patch `asyncio.create_subprocess_exec` at the shell subprocess boundary (`scripts/mcp_servers/shell/subprocess_runner.py:78`) and assert it is not called during a preview (REQ-005, AC-3). Corrected citation, 2026-12-09.
2. Patch `resource.setrlimit` through `mcp_servers.shell.shell_service_static_helpers.resource.setrlimit` and assert it is not called, including the path where the effective limits are computed without applying them (AC-3).
3. Bind the shared audit fixture to the shell server key and assert the recorded event list stays empty during a preview, so no audit event is appended (REQ-005, AC-3).
4. Use the isolated dedup fixture and assert no acquisition, lease, heartbeat, finalization, or overlay write occurs for a preview call (REQ-005, AC-3).
5. Add one full-call case that runs a preview through the dispatch route with all four patches active at once, so the four assertions hold on the same call (AC-3).
6. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
One new contract test module over the four patch boundaries; no new fixture beyond the shared audit and dedup fixtures, no store schema, no real subprocess.

### Details
- The file asserts no `setrlimit` call, not that a limit is enforceable; the parent observes only the exit result, so enforceability is outside what this file can prove (UNK-01).
- The audit assertion is independent of the shell redaction module, because the preview path emits no event at all (plan Assumptions, frozen shellmcp003 Plan).
- Applied 2026-12-09: the compute-without-apply case reads the computation through `mcp_servers.shell.shell_execution_plan.compute_effective_limits` as a spy that delegates to the real function, so the case shows the values are decided on the preview path while `resource.setrlimit` is never called. The mode is asserted to be `preview` on the route cases so the call-count assertions cannot be satisfied by a call that never reached the branch.
- Post-implementation positions, 2026-12-09: `TestNoSideEffectDuringPreview` at `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py:109`; the five cases are at `:113` (process), `:124` (limits), `:152` (audit), `:165` (dedup), `:204` (full call on the dispatch route). The audit fixture is at `:53`, the `which` fixture at `:69`, the service fixture at `:79`; the helpers are read from `tests/mcp_servers/shell/test_shell_mcp_service.py` (`_make_executable` `:134`, `_make_service` `:116`) as plan row 6's file does.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row's path is named only in its own Related Tests cell, so it carries its own document and no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_mcp_service.py:814-821` keeps its own no-subprocess assertion; this file adds the boundaries that case does not cover, so both stay passing. Corrected citation, 2026-12-09.
- The file depends on plan rows 1 and 2 landing in plan order, because the computation it asserts is not reached on the preview path.
- It is part of the preview-parity unit with the plan builder and the service branch, so it cannot be validated before the service consumes the plan (plan Release units).

## Security considerations
- The no-audit-append assertion is what keeps a preview out of the persisted record; the no-environment-value rule is asserted by plan row 9, not here (REQ-009, AC-6).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`, `uv run mypy tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline, re-baselined 2026-12-09 to 262 passed (plan Validation plan).
- `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`, which reads the plan-builder module through this file (AC-11).
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- During a preview call no process is created, no `setrlimit` call is made, no audit event is appended, and no dedup acquisition, lease, or overlay write occurs (AC-3).
- The plan-builder module reaches the 90% coverage threshold through this file and the parity file.

## Out of Scope
- The stage-parity and denial-parity assertions, which plan row 6 writes.
- The key-name display assertions, which plan row 9 writes.
- The execution-mode and `side_effect_applied` vocabulary statement, which `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-183400 | 20261209-183400 | New test file; depends on plan rows 1 and 2. Applied 2026-12-09. File: tests/mcp_servers/shell/test_shell_preview_no_side_effect.py (new, 5 cases). User decision 2026-12-09: the audit assertion is judged at the preview path (service handler through the dispatch route), not at the FastAPI route, whose per-call guard appends one record for every authenticated call including a preview; dispatch.py appends nothing itself, so no production change is needed and docs item 9 is not rewritten. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-183400 | 20261209-183400 | This row is the test row. 5 passed; tests/mcp_servers/shell 279 passed against the 262 baseline. The route cases assert execution_mode is 'preview', so the call-count assertions are not vacuous. check_mock_patch_targets passes with the patched names read from mcp_servers.dispatch, where the dispatcher looks them up. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-183400 | 20261209-195000 | Coverage source for the plan-builder module, AC-11. ruff check/format, check_mock_patch_targets, check_test_taxonomy, check_docstrings, check_module_size, run_validation_gates pass; mypy reports only the pre-existing tests/conftest.py:364 finding. Coverage and the full-suite run are pending at end of batch (AC-11). Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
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
- **Requirement ID**: REQ-005, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`
