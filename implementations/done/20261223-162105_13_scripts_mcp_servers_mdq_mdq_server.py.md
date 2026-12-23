## Goal
The mdq server class uses the declared constants (REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/mcp_servers/mdq/mdq_server.py`.
- Out of scope: Routes, posture and tool dispatch.

## Assumptions
- The mcpconv008 and mcpconv005 Plans and the srvref003, 006, 001, 009, 007 and 008 Plans are implemented, so every module is in its final shape for this change.
- The git command name `git` and the mdq capacity key `MDQ_STORE_KEY` are different concepts from the server key and stay.
- Server keys stay in the server modules and `server_key` is not resolved by the launcher: launcher keys keep coming from `server_name` as pinned.

## Design decisions
- Teach the launcher to resolve a constant-valued `own_config_file`, then use constants everywhere in Python; the leaf module of each package owns the file name.

## Alternatives considered
Rejected: constants that refer to the class attribute, because import-time posture builders run before the class definition.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_server.py`

### Procedure
Set `own_config_file` to `MDQ_CONFIG_FILE`, `server_key` to `MDQ_SERVER_KEY`, and pass the key constant to `build_tools_response`.

### Method
Edit the file.

### Details
- Import `MDQ_CONFIG_FILE` from `mcp_servers.mdq.startup_config` and `MDQ_SERVER_KEY` from `mcp_servers.mdq.mdq_security_validation` (extend the existing import lines).
- Class attributes `own_config_file = MDQ_CONFIG_FILE` and `server_key = MDQ_SERVER_KEY`; `build_tools_response(..., MDQ_SERVER_KEY, ...)` instead of `"mdq"`.

## Compatibility considerations
Discovered `own_config_file` and key are unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_launcher.py tests/mcp_servers/test_server_key_declaration.py -q -p no:randomly`: pass.
- `uv run pytest tests/mcp_servers/mdq -q -p no:randomly -n logical`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`, `AC-4`: no key or file-name literal in the server module.

## Out of Scope
- Routes, posture and tool dispatch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-163053 | 20261223-163053 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-163053 | 20261223-163053 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-163053 | 20261223-163053 | Implemented; tests pass |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-004347_srvref002_server-key-config-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024929_srvref002_server-key-config-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-162105
- **Related target files**: `scripts/mcp_servers/mdq/mdq_server.py`
