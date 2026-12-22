# Require every MCP server to declare `server_key`, and fix `FileReadMCPServer`

## Priority
Medium

## Summary
`FileReadMCPServer` is the only `MCPServer` subclass that does not declare `server_key`, although the base class docstring requires it. Declare it the same way the sibling file servers do, add a test that every server declares it, and add the rule to the new-server checklist.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Explicit in code`: the `MCPServer` docstring (`scripts/mcp_servers/server.py`) says subclasses declare `server_name`, `server_version`, `server_key`, `http_host`, `http_port`, `app_module`, and `mcp_tools`. The default of `server_key` is the empty string.
- `Explicit in code`: nine of ten subclasses declare `server_key`. `scripts/mcp_servers/file/read_server.py` does not, although it defines `FILE_READ_SERVER_KEY = "file_read"` and uses it for startup validation. The `/v1/tools` annotation in the same file repeats the literal `"file_read"` instead of the constant.
- `Explicit in code`: `MCPServer.run_http()` binds the process audit client only when `server_key` is non-empty. Otherwise it logs `event=audit_client_bootstrap_missing_server_key` and leaves the audit boundary unbound (`scripts/mcp_servers/server.py`, the audit bootstrap block).
- `Explicit in code`: the `call_tool` docstring of `file/read_server.py` states that the server emits no audit record and that reads are audited only by the Agent-side `tool_exec` event. `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` says the same.
- `Explicit in code`: `scripts/mcp_launcher.py` `discover_server_metadata()` reads class attributes with `ast.literal_eval`. A module constant such as `FILE_DELETE_SERVER_KEY` is not a literal, so the launcher falls back to the key derived from `server_name` (`file-read`, `file-write`, `file-delete`, `rag-pipeline`, `web-search`). `tests/mcp_servers/test_mcp_launcher.py` pins those derived keys (`_EXPECTED_KEYS`). The servers that declare a string literal (`cicd`, `git`, `github`, `mdq`, `shell`) use that literal as the launcher key.
- `Explicit in code`: `shared/security/startup_flow.py::check_own_config_only` requires `own_config_file == f"{server_key}_mcp_server.toml"`, so the key is already tied to the config file name by the startup validation each server passes its own constant to.
- `Documentation only`: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` lists `own_config_file` but not `server_key`.

## Problem
A server that omits `server_key` starts with a warning and an unbound audit client, and no test or checklist item catches the omission. For a new server that does audit, the same omission would leave the audit boundary unbound, so side-effecting calls would be refused at the boundary.

## Reason for Change
The rule is already stated in the base class docstring but is neither checked nor in the checklist. The only current violation is a read-only server, so no incident is known; fixing it now removes a startup warning and keeps the rule enforceable. It is not time-sensitive.

## Implementation Intent
- Declare `server_key = FILE_READ_SERVER_KEY` in `FileReadMCPServer`, using the module constant the way `FileDeleteMCPServer` and `FileWriteMCPServer` do. Do not use a string literal: a literal would change the launcher key from `file-read` to `file_read` and break the pinned launcher keys.
- Add one test that imports or statically scans every `MCPServer` subclass and asserts a non-empty `server_key` whose value satisfies `own_config_file == f"{server_key}_mcp_server.toml"`.
- Add `server_key` to the new-server checklist next to `own_config_file`.
- Replace the repeated `"file_read"` literals in `file/read_server.py` with the existing constant only where it is the same value on the lines this change already touches. Do not widen the edit.

## Target Files or Areas
- `scripts/mcp_servers/file/read_server.py`
- `tests/mcp_servers/` (one new test module, or an addition to `tests/mcp_servers/test_mcp_server_base.py`)
- `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`

## Required Changes
- Add the `server_key` class attribute to `FileReadMCPServer`.
- Add the test described above.
- Add one checklist line for `server_key`.

## Constraints
- The launcher keys pinned by `tests/mcp_servers/test_mcp_launcher.py` must not change.
- No change to read-tool behavior, request validation, or the fact that file-read emits no audit record.
- Documentation is written in English.

## Acceptance Criteria
- `FileReadMCPServer.server_key` equals `"file_read"`.
- Starting the file-read server no longer logs `audit_client_bootstrap_missing_server_key`.
- The new test passes for all ten servers and fails for a synthetic subclass with an empty or mismatched `server_key`.
- `tests/mcp_servers/test_mcp_launcher.py` passes unchanged.
- The checklist names `server_key`.

## Testing Expectations
- Unit test for the all-server declaration check, including a negative case.
- Re-run `tests/mcp_servers/test_mcp_launcher.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, and the file-server audit tests (`tests/mcp_servers/file/test_file_server_audit_records.py`).
- `uv run python tools/run_validation_gates.py` for the changed files.

## Documentation Impact
Yes: one checklist line in `mcp_06_12`. The fact to record is the declaration boundary of a server (its routing and audit identity key).

## Out of Scope
- Making the file-read server emit audit records.
- Changing the launcher key derivation.
- Renaming any `server_key` value.

## Dependencies
- Related, same checklist file: issues/20261222-100233_mcpconv006_file-server-naming-docs.md. No ordering requirement; the edits are separate lines.
- Related, same test directory: issues/20261222-100229_mcpconv002_server-inventory-source.md.

## Unresolved Questions
- Needs confirmation: whether binding an audit client in a process that never appends has any startup cost or dependency. `build_audit_client()` constructs a `SocketWriter` from `resolve_socket_path()`; whether that connects eagerly or can raise at construction was not read. The implementer must check this before choosing between declaring the key and recording an explicit exemption.
- Decision needed if the check above shows a startup dependency: allow an empty `server_key` for servers that never audit, with a recorded reason, or require the key everywhere.

## AI Implementation Instruction
- Change only the files listed. Keep the edit to `read_server.py` to the one attribute, plus the constant substitution only if it is on a touched line.
- Do not use a string literal for `server_key`.
- Stop and report if `build_audit_client()` fails at construction without a Writer.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100228
- **Related target files**: `scripts/mcp_servers/file/read_server.py`, `tests/mcp_servers/test_mcp_server_base.py`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
