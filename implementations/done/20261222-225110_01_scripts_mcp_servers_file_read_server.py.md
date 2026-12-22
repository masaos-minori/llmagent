## Goal
- Declare `server_key` on `FileReadMCPServer` so every `MCPServer` subclass carries one (REQ-001: the only subclass missing it), and add the all-server declaration test as the companion (REQ-002), so a future server without a key fails CI.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one class attribute in `scripts/mcp_servers/file/read_server.py`; the companion test `tests/mcp_servers/test_server_key_declaration.py` (new).
- Not in scope: making the file-read server emit audit records; the launcher key derivation; any `server_key` value; the two other `"file_read"` literals in `read_server.py`; other servers.

## Assumptions
- The attribute is the module constant, not a literal. The launcher reads `server_key` only as an `ast` literal (`scripts/mcp_launcher.py:188`), so a constant falls back to the derived key `file-read`, which `tests/mcp_servers/test_mcp_launcher.py:16-27` pins. A literal `"file_read"` would change the launcher key and break that pin.
- Importing the ten server modules in a test is acceptable: `tests/mcp_servers/test_posture_gate_characterization.py` and `test_route_inventory.py` already do.
- Caveat (non-blocking `Needs confirmation`, Plan UNK-01): whether the new module needs a `pytestmark` taxonomy marker is unknown; `uv run python tools/check_test_taxonomy.py` decides in step 2 and the marker it names is added.
- Overlap judgment (`tools/check_plan_target_overlaps.py`, `scripts/mcp_servers/file/read_server.py` is also a row of the tool-annotation helper Plan): compatible. That Plan edits `_annotate_tool` and `list_tools` (lines 138-165) and uses the same constant `FILE_READ_SERVER_KEY`; this document edits the class body only.
- The test module takes its server list from `mcp_launcher.discover_server_metadata()`; the inventory helper of the mcpconv002 Plan may replace that later, with no ordering requirement.

## Design decisions
- `server_key = FILE_READ_SERVER_KEY`, placed beside `server_name`, mirrors `FileWriteMCPServer` and `FileDeleteMCPServer`; the constant already exists at `scripts/mcp_servers/file/read_server.py:50`.
- The check is a pure function of a class (`check_server_key(cls)` returning a list of problems), so the shipped servers and the synthetic negative classes go through the same code and no server module is modified to prove a failure.
- The rule enforced: `server_key` is a non-empty string, and `own_config_file == f"{server_key}_mcp_server.toml"`. Key and config stem agree for all ten servers today (Plan Background).

## Alternatives considered
- A literal `server_key = "file_read"`: rejected, it changes the launcher key from `file-read` to `file_read` and breaks the pinned `_EXPECTED_KEYS`.
- Checking by AST only (no imports): rejected, four servers set the key from a module constant that literal evaluation cannot read.
- Adding the rule to `tests/mcp_servers/test_mcp_launcher.py`: rejected, that file pins the launcher's own derived keys and must stay unchanged (AC-4).

## Implementation
### Target file
`scripts/mcp_servers/file/read_server.py`

### Procedure
1. In `FileReadMCPServer`, add `server_key = FILE_READ_SERVER_KEY` directly after `server_name = SERVER_NAME`.
2. Create the companion test (below).
3. Run the validation sequence.

### Method
- Class attribute only; no import, no function change. `MCPServer.run_http()` reads the attribute (`scripts/mcp_servers/server.py:455-456`) and, being non-empty, no longer takes the `audit_client_bootstrap_missing_server_key` branch (AC-2). `FILE_READ_SERVER_KEY` is defined at module level before the class (`:50`).

### Details
- Resulting class head:
  ```python
  class FileReadMCPServer(MCPServer):
      server_name = SERVER_NAME
      server_key = FILE_READ_SERVER_KEY
      server_version = "1.0.0"
  ```
- Verify `rg -n "server_key" scripts/mcp_servers/file/read_server.py` shows the constant in the class body (AC-1) and `FileReadMCPServer.server_key == "file_read"`.
- Read-only calls are not audit-required (`scripts/mcp_servers/dispatch.py:610-615`) and `SocketWriter` connects on demand, so declaring the key does not make the read server fail a call or emit a record.

### Companion test files
- `tests/mcp_servers/test_server_key_declaration.py` (new)
  - Procedure: define `check_server_key(cls) -> list[str]`; parametrize one test over `discover_server_metadata()` that imports each class from `ServerMeta.module` and `ServerMeta.class_name` and asserts the problem list is empty, with the server key in the parameter id; add two negative tests on synthetic `MCPServer` subclasses, one with an empty `server_key` and one whose `own_config_file` does not match, each asserting a non-empty problem list; add the taxonomy marker only if `tools/check_test_taxonomy.py` names one.
  - Validation: `uv run pytest tests/mcp_servers/test_server_key_declaration.py -q` passes for all ten servers, and the two negative cases demonstrate the failure modes (AC-3).

## Compatibility considerations
- No public contract changes: the launcher key stays `file-read`, `/v1/tools` still reports `file_read`, and the config file name is unchanged. The audit client is now built for the read server at start-up but is never required for a read-only call.

## Security considerations
- No new input, secret, or permission. The read server still writes no audit record. The attribute only names the identity the audit client would stamp as `service`.

## Rollback considerations
- Revert the commit: removing the attribute restores the previous bootstrap branch; the test module is deleted with it.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_server_key_declaration.py` | Unit: ten discovered servers plus two negative cases | `uv run pytest tests/mcp_servers/test_server_key_declaration.py -q` | All pass |
| `tests/mcp_servers/test_mcp_launcher.py` | Existing pins, unchanged | `uv run pytest tests/mcp_servers/test_mcp_launcher.py -q` | Launcher keys unchanged |
| `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/file/test_file_server_audit_records.py` | Characterization, unchanged | `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/file/test_file_server_audit_records.py -q` | Green without edit |
| Static and repository gates | ruff, mypy, taxonomy, diff-cover | `uv run python tools/run_validation_gates.py` | Pass; diff-cover at or above 90 |

## Completion criteria
- `FileReadMCPServer.server_key == "file_read"` and the class body uses `FILE_READ_SERVER_KEY` (AC-1).
- The new test passes for ten servers and fails for both synthetic cases (AC-3); `test_mcp_launcher.py` passes unchanged (AC-4).
- No file other than the target and its companion changes.

## Out of Scope
- Audit emission by the read server; the launcher; the `server_key` values; the two other `"file_read"` literals in `read_server.py`; other servers; the checklist line (its own document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `server_key = FILE_READ_SERVER_KEY` to `FileReadMCPServer` | Completed | 20261222-225339 | 20261222-225440 | Files: scripts/mcp_servers/file/read_server.py, tests/mcp_servers/test_server_key_declaration.py, docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md |
| 2 | Create the companion test with two negative cases; add the taxonomy marker if the check names one | Completed | 20261222-232352 | 20261222-232352 | Plan UNK-01: the marker is decided by `tools/check_test_taxonomy.py` tests/mcp_servers/test_server_key_declaration.py: 14 passed; launcher/posture/audit tests 53 passed unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the unchanged launcher and audit tests | Completed | 20261222-232352 | 20261222-232352 | ruff, mypy, gates pass; full suite 20362 passed, 3 failed (mdq, also fail at HEAD per compare_test_baseline --at-ref HEAD); diff-cover pass; detect_stale_references gate flags the (new) test now that it exists (expected after implementation) |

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
- **Requirement ID**: REQ-001 (declare the key on the one subclass missing it), REQ-002 (test that every server declares a key tied to its config file name), REQ-004 (launcher keys and audit behavior unchanged)
- **Source issue**: issues/20261222-100228_mcpconv001_server-key-declaration.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-220740_mcpconv001_server-key-declaration.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-225110
- **Related target files**: `scripts/mcp_servers/file/read_server.py`, `tests/mcp_servers/test_server_key_declaration.py`
