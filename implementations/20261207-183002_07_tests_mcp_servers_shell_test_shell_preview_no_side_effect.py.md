## Goal
Assert that a preview call produces no side effect: no process, no `setrlimit`, no audit event, and no dedup acquisition, lease, or overlay write (REQ-005, REQ-014).

## Scope
**Release unit**: preview parity

One new test file that patches the four boundaries the preview path must not reach. It asserts call counts, not results, so it is the coverage source for the no-side-effect rule alongside the parity file.

## Assumptions
- The subprocess boundary is the single creation point in `scripts/mcp_servers/shell/subprocess_runner.py`, so patching `asyncio.create_subprocess_exec` there is the patch that a preview cannot bypass (plan Risk mitigation).
- The limit boundary is `set_resource_limits()` in `scripts/mcp_servers/shell/shell_service_static_helpers.py` (`:201-223`), which is the only `resource.setrlimit` call site in the shell package; after plan row 2 it calls the pure computation internally, so the patch target stays the same name.
- The audit boundary is the process-wide client the fixture binds (`build_audit_fixture`, `tests/conftest.py:588`, used by `tests/mcp_servers/shell/test_shell_server_endpoints.py:35-47` with `service="shell"`); the assertion target is that no append happens, which is what the preview path reaches through `scripts/mcp_servers/dispatch.py:511-529`.
- The dedup boundary is the store opened through `open_dedup_store` (`scripts/shared/mcp_dedup.py`) and the gate in `scripts/mcp_servers/dedup_gate.py`; the preview branch takes no acquisition at all, so an isolated dedup fixture is enough to show the ledger stays empty, as the existing route case does with `isolated_dedup` (`tests/mcp_servers/shell/test_shell_server_endpoints.py:129-216`).
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so a marker is only checked for citation; this file carries `pytestmark = pytest.mark.contract` with the source issue named in the module docstring, as `tests/mcp_servers/shell/test_shell_mcp_service.py:39` does.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed (plan Tests). New cases add to that count.
- No case here depends on the host `firejail` binary: the `shutil.which` shim in `tests/conftest.py:356-364` keeps import-time collection green on CI, and no patched boundary is reached, so the `firejail_on_path` fixture (`tests/conftest.py:368`) is not used.

## Design decisions
- Assert the absence of each call rather than the shape of the result, so a preview that reports the right plan but reaches a side-effect boundary still fails (AC-3).
- One case per boundary, plus one case that runs a full preview through the dispatch route so the four assertions are made on the same call, which is the shape the plan names as the guard against a future path outside the patched name (plan Risk).
- The audit assertion reads the recorded event list from the fixture, not a log line, so the test does not depend on the formatter.

## Alternatives considered
- Assert no side effect only through the existing no-subprocess case in `tests/mcp_servers/shell/test_shell_mcp_service.py:780-800`: rejected, because that case covers only process creation, and the audit and dedup boundaries are unasserted today (plan Repository Evidence).
- Assert the empty ledger through the store file itself: rejected, because the shared fixture is the call-boundary pattern and the store path is not the assertion target.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` (new)
### Procedure
1. Patch `asyncio.create_subprocess_exec` at the shell subprocess boundary and assert it is not called during a preview (REQ-005, AC-3).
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
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row's path is named only in its own Related Tests cell, so it carries its own document and no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_mcp_service.py:780-800` keeps its own no-subprocess assertion; this file adds the boundaries that case does not cover, so both stay passing.
- The file depends on plan rows 1 and 2 landing in plan order, because the computation it asserts is not reached on the preview path.
- It is part of the preview-parity unit with the plan builder and the service branch, so it cannot be validated before the service consumes the plan (plan Release units).

## Security considerations
- The no-audit-append assertion is what keeps a preview out of the persisted record; the no-environment-value rule is asserted by plan row 9, not here (REQ-009, AC-6).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`, `uv run mypy tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline (plan Validation plan).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | New test file; depends on plan rows 1 and 2. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Coverage source for the plan-builder module, AC-11. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 13 and 14. |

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
