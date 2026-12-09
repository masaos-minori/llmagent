## Goal
Create the no-legacy-audit-file test: audited calls through the Shell, Git, GitHub, and File servers leave no `*audit*.log` file (`REQ-007`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 6; after the rename rows (14, 35, 37), because the drivers call `_emit_audit_event`.
- UNK-03 resolved here: all four servers can be driven in process with the stand-in writer. Each server appends through `append_event(audit_client(), ...)` and the shared fixture binds through `mcp_servers.dispatch.configure_audit_client` (`tests/conftest.py` `build_audit_fixture`; the emission tests of Shell, Git, GitHub, and File already do this). No server needs the config-and-import fallback.
- The new file must satisfy the test-taxonomy gate (`uv run python tools/check_test_taxonomy.py`); it imports the Shell server, so it needs `pytestmark = pytest.mark.usefixtures("firejail_on_path")` as `tests/mcp_servers/test_config_isolation_import.py` does.

## Design decisions
- One parametrized case per driver: bind a fresh `build_audit_fixture(service=<key>)` through `dispatch.configure_audit_client`, drive one audited call, then assert the fixture recorded at least one event and the log directory holds no `*audit*.log` file.
- The log directory is a temporary directory exported as `LLMAGENT_LOG_DIR` (the override `shared/logger.py` applies to `/opt/llm/logs/` paths); the test also sets the working directory to a temporary directory and asserts nothing named `*audit*.log` appears under it.

## Alternatives considered
Start real server subprocesses and restart them: rejected, it needs the network and a binary build; the Plan asks for an in-process proof (REQ-007).

## Implementation
### Target file
`tests/mcp_servers/test_no_legacy_audit_files.py` (new)

### Procedure
1. Create `tests/mcp_servers/test_no_legacy_audit_files.py` with a module docstring naming REQ-007 and AC-7.
2. Add a helper `_bind(service)` that builds the fixture, saves `dispatch.audit_client()`, binds the new client, and restores the previous one in a fixture finalizer.
3. Shell driver: `TestClient(shell_server.app, headers=MCP_TEST_AUTH_HEADERS)` with `monkeypatch.setattr(shell_server, "_service", fake_service)`; post the smallest `shell_run` call that `tests/mcp_servers/shell/test_shell_audit_emission.py` (`TestOutcomeClasses`) already asserts produces an event.
4. Git driver: call `git_server._emit_audit_event(...)` with the keyword arguments the Git emission test uses (`session_id`, `request_id`, `action`, `target`, `outcome`).
5. GitHub driver: build `GitHubService(gh=MagicMock(), cfg=GitHubConfig.from_dict({"allowed_repos": ["org/repo"]}))` as `tests/mcp_servers/github/test_service_repository.py` does and `await svc.create_branch(CreateBranchRequest(...))`.
6. File drivers: call `write_server._emit_audit_event(...)` and `delete_server._emit_audit_event(...)` with the arguments `tests/mcp_servers/file/test_call_tool_validation.py` uses.
7. Common assertion: `assert fixture.events` and `assert list(log_dir.rglob("*audit*.log")) == []` (and the same for the working directory).

### Method
- Read the four existing emission tests first and copy the smallest working call for each; do not invent new call shapes.
- Use `pytest.mark.parametrize` over a list of named driver callables so a failing server is named in the report.

### Details
- `tests/conftest.py` provides the stand-in writer (memory only, no file write), so the test can only fail through a real legacy file.
- The test never touches `/opt/llm`: the legacy files lived at absolute production paths, and this test asserts only that the configured log directory stays free of them.

## Compatibility considerations
New file; no production change.

## Security considerations
The test writes only under a temporary directory.

## Rollback considerations
N/A: delete the new file (single file) or revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_no_legacy_audit_files.py -v`
- `uv run python tools/check_test_taxonomy.py`
- `uv run ruff format --check tests/mcp_servers/test_no_legacy_audit_files.py` and `uv run ruff check tests/mcp_servers/test_no_legacy_audit_files.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/test_no_legacy_audit_files.py` for a Python file

## Completion criteria
- Each of the four servers has a driver case that records an event and leaves no `*audit*.log` file.

## Out of Scope
A restart of real servers; the production log directory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test module with the four driver cases | Completed | 20261210-010142 | 20261210-010142 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; 9 guard tests passed; tests/mcp_servers 4510 + tests/audit_store 519 passed; taxonomy/ruff/mypy clean |
| 2 | Run the taxonomy gate and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-010142 | 20261210-010142 | Closed 2026-12-10 in memo3 batch: Phase 6 landed; 9 guard tests passed; tests/mcp_servers 4510 + tests/audit_store 519 passed; taxonomy/ruff/mypy clean |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/mcp_servers/test_no_legacy_audit_files.py`
