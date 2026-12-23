## Goal
The mdq package declares its config file name once, in `startup_config.py` (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/mcp_servers/mdq/mdq_security_validation.py`.
- Out of scope: The posture checks.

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
`scripts/mcp_servers/mdq/mdq_security_validation.py`

### Procedure
Delete `MDQ_OWN_CONFIG_FILE` and use `MDQ_CONFIG_FILE` from `startup_config`.

### Method
Edit the file.

### Details
- Remove `MDQ_OWN_CONFIG_FILE = "mdq_mcp_server.toml"`; import `MDQ_CONFIG_FILE` from `mcp_servers.mdq.startup_config` (the module already imports `StartupConfig` from there).
- Replace both uses (`OWN_CONFIG_FILE_VIEW_KEY: ...` and `own_config_file=...` in `build_mdq_posture`) with `MDQ_CONFIG_FILE`.
- The key constant `MDQ_SERVER_KEY` stays here.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_security_validation.py`
  - Procedure: Import `MDQ_CONFIG_FILE` from `mcp_servers.mdq.startup_config` in place of `MDQ_OWN_CONFIG_FILE` and use it in the two assertions at the end of the config-view test.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_security_validation.py -q -p no:randomly`: pass.

## Compatibility considerations
The value is unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n MDQ_OWN_CONFIG_FILE scripts tests` returns nothing once all rows land.
- `uv run pytest tests/mcp_servers/mdq -q -p no:randomly -n logical`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: one literal of the file name in the package.

## Out of Scope
- The posture checks.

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-004347_srvref002_server-key-config-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024929_srvref002_server-key-config-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-162105
- **Related target files**: `scripts/mcp_servers/mdq/mdq_security_validation.py`, `tests/mcp_servers/mdq/test_mdq_security_validation.py`
