## Goal
The launcher resolves a constant-valued `own_config_file` without importing a server module (REQ-001, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/mcp_launcher.py`.
- Out of scope: Launch order, `--list`, binary launcher table.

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
`scripts/mcp_launcher.py`

### Procedure
Generalize `_resolve_server_name_literal` to take the class attribute name (new name `_resolve_class_attr_literal` (new)) and apply it to `own_config_file`.

### Method
Edit the file.

### Details
- Rename `_resolve_server_name_literal(node, path, cache)` to `_resolve_class_attr_literal(node, attr, path, cache)` (new); the loop looks for the class assignment whose target id equals `attr` and whose value is a `Name`, otherwise the body is unchanged (same-file constants, `mcp_servers.*` import bindings, seen set).
- `discover_server_metadata`: `name = _resolve_class_attr_literal(node, "server_name", path, cache)` when the literal attribute is missing; for `config_file` do the same with `"own_config_file"` when `attrs.get("own_config_file")` is not a string, before the `isinstance` skip.
- Update the docstrings that name the old function; `server_key` is still read as a literal only.

### Companion test files
- `tests/mcp_servers/test_mcp_launcher.py`
  - Procedure: Add `test_static_scan_resolves_imported_constant_own_config_file` (new): a synthetic `cfgmod/models.py` with `CFG_OWN_CONFIG_FILE: str = "cfg_mcp_server.toml"` and `cfgmod/cfg_server.py` that imports it and sets `own_config_file = CFG_OWN_CONFIG_FILE` with a literal `server_name`; assert the registry entry's `own_config_file` equals the literal. Run it before the launcher change to confirm it fails.
  - Validation: `uv run pytest tests/mcp_servers/test_mcp_launcher.py tests/mcp_servers/test_server_key_declaration.py -q -p no:randomly`: pass. The new test fails on the unchanged launcher.

## Compatibility considerations
Discovery results are unchanged; only a non-literal `own_config_file` is newly resolved.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_launcher.py tests/mcp_servers/test_server_key_declaration.py -q -p no:randomly`: pass.
- `uv run python scripts/mcp_launcher.py --list`: same ten keys as before the change.
- `uv run mypy scripts/mcp_launcher.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: the new test passes and the ten keys and `own_config_file` values are unchanged.

## Out of Scope
- Launch order, `--list`, binary launcher table.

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-004347_srvref002_server-key-config-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024929_srvref002_server-key-config-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-162105
- **Related target files**: `scripts/mcp_launcher.py`, `tests/mcp_servers/test_mcp_launcher.py`
