## Goal
- Make `server_key` a checked part of every MCP server: declare it on `FileReadMCPServer` (the only subclass missing it), add one test that every discovered server declares a non-empty key tied to its config file name, and name the rule in the new-server checklist.

## Priority
Medium

## Scope
- **In-Scope**: the `server_key` class attribute of `FileReadMCPServer` in `scripts/mcp_servers/file/read_server.py`; one new test module under `tests/mcp_servers/` with a negative case; one checklist line in `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`.
- **Out-of-Scope**: making the file-read server emit audit records; changing the launcher key derivation; renaming any `server_key` value; replacing the two other `"file_read"` literals in `read_server.py` (they are not on a line this change touches); all other servers' code.
- **Dependencies**: N/A: none. Same checklist file as the mcpconv003 and mcpconv006 Plans and same test directory as the mcpconv002 Plan; the edits are separate lines or separate files, so no ordering is required.

## Background
Verified at current source (Step 2):
- `MCPServer` (`scripts/mcp_servers/server.py`) documents `server_key` as a required subclass attribute with default `""`. Nine of ten subclasses declare it; `FileReadMCPServer` (`scripts/mcp_servers/file/read_server.py:193-202`, `server_name` at `:196`, `own_config_file` at `:199`) does not, although `FILE_READ_SERVER_KEY = "file_read"` exists at `:50` (checked in Step 2).
- The only runtime use of `self.server_key` is the audit bootstrap: `if self.server_key: configure_audit_client(build_audit_client(self.server_key))`, else the warning `event=audit_client_bootstrap_missing_server_key` (`scripts/mcp_servers/server.py:455-462`) (checked in Step 2).
- Issue Unknown resolved by evidence: `build_audit_client()` (`scripts/mcp_servers/server.py:191-216`) only constructs `AuditClient(SocketWriter(resolve_socket_path()), ...)`; `SocketWriter.__init__` stores the path and sets `_sock = None` (`scripts/audit_store/socket_writer.py:43-59`, class docstring "Connect on demand"), so construction never connects and cannot fail without a Writer (checked in Step 2).
- Declaring the key does not give file-read an audit boundary it uses: `audit_client_available()` is read only by `shell_server.py:179`; `dispatch` refuses with `AuditUnavailableError` only when `side_effecting and not audit_client_available()` and "a read-only call is not audit-required" (`scripts/mcp_servers/dispatch.py:610-615`); file-read has read tools only (checked in Step 2).
- Launcher keys: `discover_server_metadata()` reads class attributes with `ast.literal_eval` and falls back to `server_name.removesuffix("-mcp")` (`scripts/mcp_launcher.py:44-56`, `:172-199`). `server_key = FILE_READ_SERVER_KEY` is a name, not a literal, so the key stays `file-read`; the file-write, file-delete, rag-pipeline, and web-search servers already behave this way, and `tests/mcp_servers/test_mcp_launcher.py:16-27` (`_EXPECTED_KEYS`) pins `file-read` (checked in Step 2). A string literal would change it to `file_read` and break that pin.
- Key and config file name agree for all ten servers today: `own_config_file = "<key>_mcp_server.toml"` (`read_server.py:199`, `write_server.py:307`, `delete_server.py:308`, `git_server.py:602`, `github_server.py:367`, `cicd_server.py:483`, `shell_server.py:440`, `mdq_server.py:572`, `web_search_server.py:441`, `rag_pipeline_server.py:355`) against keys `file_read`, `file_write`, `file_delete`, `git`, `github`, `cicd`, `shell`, `mdq`, `web_search`, `rag_pipeline` (checked in Step 2).
- The checklist (`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:17`) lists `own_config_file` and no `server_key` line (checked in Step 2).
- The Issue's Documentation line about `call_tool` of file-read emitting no audit record is unchanged by this Plan.
- Path A: 3 target rows, no interface or schema change.

## Problem
A server that omits `server_key` starts with a warning and an unbound audit client, and neither a test nor the checklist catches the omission; for a future auditing server the same omission would leave the boundary unbound and refuse its side-effecting calls.

## Reason for Change
The rule is stated in the base class docstring but unchecked; the one violation is read-only, so no incident is known. Fixing it removes a startup warning and makes the rule enforceable. Not time-sensitive.

## Implementation Intent
- Add `server_key = FILE_READ_SERVER_KEY` to `FileReadMCPServer`, next to `server_name`, using the module constant like `FileWriteMCPServer` and `FileDeleteMCPServer`.
- Add one test module that takes the server list from `mcp_launcher.discover_server_metadata()` (import-free discovery), imports each discovered class by `ServerMeta.module` and `ServerMeta.class_name`, and asserts `server_key` is non-empty and `own_config_file == f"{server_key}_mcp_server.toml"`. Importing is needed because four keys are module constants that AST literal evaluation cannot read; the other cross-server tests already import these modules.
- A negative test runs the same check function on synthetic `MCPServer` subclasses with an empty key and with a mismatched config file name.
- Add one checklist line for `server_key` directly after the `own_config_file` line.

## Requirements
- `REQ-001`: `FileReadMCPServer.server_key` equals `"file_read"`, declared through `FILE_READ_SERVER_KEY`, and starting the server no longer logs `audit_client_bootstrap_missing_server_key`.
- `REQ-002`: A test asserts every discovered `MCPServer` subclass declares a non-empty `server_key` with `own_config_file == f"{server_key}_mcp_server.toml"`, and fails for a synthetic subclass with an empty or mismatched key.
- `REQ-003`: The new-server checklist names `server_key`.
- `REQ-004`: Launcher keys (`tests/mcp_servers/test_mcp_launcher.py`), file-read tool behavior, request validation, and the absence of a file-read audit record do not change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_server.py` | Modify: add the `server_key = FILE_READ_SERVER_KEY` class attribute to `FileReadMCPServer` | The class is the only `MCPServer` subclass without `server_key` | REQ-001; REQ-004; AC-1; AC-4 | `FileReadMCPServer` at `scripts/mcp_servers/file/read_server.py:193`; constant at `:50`; bootstrap branch at `scripts/mcp_servers/server.py:455-462` (checked in Step 2) | `tests/mcp_servers/test_server_key_declaration.py`, `tests/mcp_servers/test_mcp_launcher.py` | Verified |
| `tests/mcp_servers/test_server_key_declaration.py` | Create: new test module with the all-server declaration check and two synthetic negative cases | New file: no test checks the declaration today | REQ-002; AC-3 | New file; discovery API at `scripts/mcp_launcher.py:159` (`ServerMeta` fields `key`, `module`, `class_name`, `own_config_file`, `http_port` at `:34-41`); `own_config_file` rule at `scripts/mcp_servers/server.py:278` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify: add one checklist line declaring `server_key` after the `own_config_file` line | The checklist lists `own_config_file` but not `server_key` | REQ-003; AC-5 | Checklist line `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:17` (checked in Step 2) | N/A: documentation-only row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | `MCPServer.server_key` default, the audit bootstrap branch, and `build_audit_client()` | REQ-001 |
| `scripts/mcp_launcher.py` | `discover_server_metadata()` is the inventory source of the new test and derives the launcher key | REQ-002; REQ-004 |
| `scripts/audit_store/socket_writer.py` | Shows `SocketWriter` connects on demand, so declaring the key adds no startup dependency | REQ-001 |
| `scripts/mcp_servers/dispatch.py` | Shows a read-only call is not audit-required, so the bound client does not change file-read behavior | REQ-004 |
| `tests/mcp_servers/test_mcp_launcher.py` | Pins the derived launcher keys that must not change | REQ-004 |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Characterizes the server classes and must stay green | REQ-004 |
| `tests/mcp_servers/file/test_file_server_audit_records.py` | File-server audit tests that must stay green | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `FileReadMCPServer.server_key == "file_read"`, and `rg -n "server_key" scripts/mcp_servers/file/read_server.py` shows the constant, not a literal, in the class body.
- AC-2 (REQ-001): `run_http()` of the file-read server no longer takes the `audit_client_bootstrap_missing_server_key` branch (the attribute is non-empty).
- AC-3 (REQ-002): the new test passes for all ten discovered servers and fails for a synthetic subclass with an empty key and for one with a mismatched `own_config_file`.
- AC-4 (REQ-004): `tests/mcp_servers/test_mcp_launcher.py` passes unchanged.
- AC-5 (REQ-003): the checklist names `server_key` once, next to `own_config_file`.

## Tests
- REQ-002: `tests/mcp_servers/test_server_key_declaration.py` parametrized over `discover_server_metadata()`; a negative case per failure mode on synthetic subclasses (the check is a function of a class, so no server module is modified).
- REQ-001, REQ-004: `tests/mcp_servers/test_mcp_launcher.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/file/test_file_server_audit_records.py`.
- The new module carries a `pytestmark` marker only if `tools/check_test_taxonomy.py` requires one for its kind; the check runs in the validation gates.
- diff-cover: baseline recorded as `N/A: no scripts/ line differs from master at plan time`; the one changed `scripts/` line is a class attribute executed at import, which the new test and the existing launcher tests import (`rules/toolchain.md` section 7, threshold 90).

## Documentation Impact
Yes (REQ-003): the new-server checklist, found through the MCP row of `docs/00_index.md` "Document References by Task". Record that `server_key` is the routing and audit identity key of a server and must match `own_config_file`. Do not state any port or value list.

## Assumptions
- A string literal for `server_key` is not used, so the launcher key stays `file-read` (evidence: `scripts/mcp_launcher.py:44-56` and `tests/mcp_servers/test_mcp_launcher.py:16-27`).
- Importing the ten server modules in a test is acceptable: `test_posture_gate_characterization.py` and `test_route_inventory.py` already import them.
- The test takes its server list from `discover_server_metadata()` directly. If the mcpconv002 inventory helper lands first, the test may switch to it, but nothing here requires that order.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the new module needs a `pytestmark` taxonomy marker | `tools/check_test_taxonomy.py` rules for a plain unit module were not read in full | Run `uv run python tools/check_test_taxonomy.py` in the implementation cycle and add the marker it names | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_server.py` | Modify | Low: one class attribute; read by the launcher scan (unchanged result) and the audit bootstrap of this server only | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/test_server_key_declaration.py` | Create | Low: new test only | N/A | N/A | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify | Low: one checklist line | N/A | N/A | not applicable (rsynced) |

## Design
- Path A direct verification (3 rows). The key attribute and the checklist line are one-liners; the test is one small module.
- Import edges: `read_server.py` adds none (the constant is in the same module). The test imports `mcp_launcher` and the server modules, as `tests/mcp_servers/test_mcp_launcher.py` and `test_posture_gate_characterization.py` do.
- Consumer scan: `server_key` is read by `MCPServer.run_http()` only (`scripts/mcp_servers/server.py:455-456`); `mcp_launcher.py` reads it by AST. No other reader; nothing is renamed or removed.
- Predictable fallout check: module size of `read_server.py` gains one line, far below the 32768 B gate; no tool is added or removed; no `skills/` or `rules/` file gains text; no pinned count covers the server attribute list; `docs/22_mcp/` is not a generated-reference domain. Not affected.
- Post-freeze overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported no overlap with another Frozen Plan at freeze time.

## Implementation steps
1. **Phase 1: Declare the key**
   - [ ] Add `server_key = FILE_READ_SERVER_KEY` to `FileReadMCPServer` (REQ-001; `scripts/mcp_servers/file/read_server.py`).
2. **Phase 2: Enforce the rule**
   - [ ] Add the all-server declaration test and its two negative cases (REQ-002; `tests/mcp_servers/test_server_key_declaration.py`).
3. **Phase 3: Document the rule**
   - [ ] Add the `server_key` checklist line (REQ-003; `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the Tests set and the fast gates (REQ-004; `scripts/mcp_servers/file/read_server.py`, `tests/mcp_servers/test_server_key_declaration.py`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_server_key_declaration.py` | Unit: ten discovered servers plus two negative cases | `uv run pytest tests/mcp_servers/test_server_key_declaration.py -q` | Passes for all ten; negative cases fail the check as designed |
| `tests/mcp_servers/test_mcp_launcher.py` | Unit (existing pins, unchanged) | `uv run pytest tests/mcp_servers/test_mcp_launcher.py -q` | Launcher keys unchanged |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Characterization (unchanged) | `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/file/test_file_server_audit_records.py -q` | Green without edit |
| `scripts/mcp_servers/file/read_server.py` | Static checks | `uv run python tools/run_validation_gates.py` | ruff, mypy, test taxonomy, docs gates pass; diff-cover reaches `--fail-under=90` |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Documentation gates | `uv run python tools/run_validation_gates.py` | Docs structure and content-policy gates pass |

## Risks
- **Risk**: a future server declares its key through a name the test cannot import, or its module fails to import in the test environment → **Mitigation**: the test imports modules the other cross-server tests already import, and its failure message names the server.
- **Risk**: declaring the key changes file-read startup (an audit client is built) → **Mitigation**: the client is built lazily (`SocketWriter` connects on demand) and read-only calls are not audit-required; `rg audit_client_available` shows only the shell server reads readiness (checked in Step 2).
- **Risk**: using a literal key by mistake changes the launcher key from `file-read` to `file_read` → **Mitigation**: the Plan states the constant form, and `tests/mcp_servers/test_mcp_launcher.py` pins the derived keys.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Declare `server_key` on `FileReadMCPServer` | Completed | — | 20261222-232400 |  |
| 2 | Add the all-server `server_key` declaration test | Completed | — | 20261222-232400 |  |
| 3 | Add the `server_key` checklist line | Completed | — | 20261222-232400 |  |
| 4 | Deploy hand-off and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-225110_01_scripts_mcp_servers_file_read_server.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-225110_03_docs_22_mcp_mcp_06_12_new-mcp-server-addition-checklist.md.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-100228_mcpconv001_server-key-declaration.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-220740
- **Evidence revision**: 067f039f3b83a91d6845ebb0598a493863cdf546
- **Related target files**: `scripts/mcp_servers/file/read_server.py`, `tests/mcp_servers/test_server_key_declaration.py`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `FileReadMCPServer` lacks the attribute at `scripts/mcp_servers/file/read_server.py:193-202`; bootstrap branch at `scripts/mcp_servers/server.py:455-462` | `scripts/mcp_servers/file/read_server.py` | 1, 4 | AC-1, AC-4 | `tests/mcp_servers/test_server_key_declaration.py`, `tests/mcp_servers/test_mcp_launcher.py` | Confirmed by repository evidence |
| REQ-004 | Constraints; launcher pin at `tests/mcp_servers/test_mcp_launcher.py:16-27`; read-only call not audit-required at `scripts/mcp_servers/dispatch.py:610-615` | `scripts/mcp_servers/file/read_server.py` | 1, 4 | AC-1, AC-4 | `tests/mcp_servers/test_server_key_declaration.py`, `tests/mcp_servers/test_mcp_launcher.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (test) and Acceptance Criteria; discovery API at `scripts/mcp_launcher.py:159` | `tests/mcp_servers/test_server_key_declaration.py` | 2, 4 | AC-3 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (checklist line); checklist at `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:17` | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | 3, 4 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-225110 -->
