## Goal
Remove `audit_log_path` from the Shell config layer and reject it by name (`REQ-001`, `REQ-002`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 2. Depends on row 1 (`reject_removed_keys`) and row 3 (field removed from `ShellPolicy`). This file is also a target of the open Shell procedure batches (shellmcp005, shellmcp006; UNK-01 of the Plan; shellmcp004 landed earlier). Order update (2026-12-10, owner instruction `memo3.md`): this Plan runs before those batches. Re-read the file first and locate each edit by symbol or text, not by the line numbers cited here. The shared rows of shellmcp005/006 must be revalidated against this file when those batches run.
- `ConfigFieldTypeError` and `reject_unknown_keys` are already imported from `shared.config_field_types` in this module (checked in Step 3a). Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.

## Design decisions
- `reject_removed_keys` runs before `reject_unknown_keys` so the removed-key message wins over the generic unknown-key message (Plan D2).
- The key leaves both `_SHELL_CONFIG_KEYS` and `_EMPTY_ALLOWED_KEYS`; it is rejected by name, not silently ignored.

## Alternatives considered
Keep the key in the declared key set and reject it by value: rejected, the key is deleted from the contract, so it must not be declared.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`

### Procedure
1. Extend the import from `shared.config_field_types` with `reject_removed_keys` (alphabetical order, as ruff `I` requires).
2. Remove `"audit_log_path"` from `_SHELL_CONFIG_KEYS` and from `_EMPTY_ALLOWED_KEYS`; adjust the comment above `_EMPTY_ALLOWED_KEYS` that names "the optional audit path and token" to name only the token.
3. In the `ShellConfig` dataclass, delete the field `audit_log_path: str = ""`.
4. In `ShellConfig.from_dict`, call `reject_removed_keys(d, ("audit_log_path",), section=section)` immediately before `reject_unknown_keys(d, _SHELL_CONFIG_KEYS, section=section)` and delete the `audit_log_path=_read_str(d, "audit_log_path", section, "")` argument.
5. In `load_shell_policy`, delete the `audit_log_path=cfg.audit_log_path` argument.

### Method
- Locate each edit by symbol (`_SHELL_CONFIG_KEYS`, `_EMPTY_ALLOWED_KEYS`, `ShellConfig`, `from_dict`, `load_shell_policy`); plan-time lines were 148, 163, 241, 268, 302.

### Details
- The `reject_removed_keys` call is one of the three sites the removed-name test (row 43) allow-lists; keep the literal `"audit_log_path"` in that call.
- After the edit `rg -n audit_log_path scripts/mcp_servers/shell/shell_models.py` finds only that call.
- Do not touch `shell_service.py`: the Shell audit-writer-events work already removed its `_audit_log_path` attribute (reference row of the Plan).

## Compatibility considerations
A `shell_mcp_server.toml` that still carries `audit_log_path` stops loading with an error that names the key (Plan Risk 1). The shipped file loses the key in row 5; the deployed one is replaced by `deploy/deploy.sh` before the Agent is started.

## Security considerations
The error names the key and never its value (a path); the test in row 8 pins this.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/mcp_servers/shell/shell_models.py` and `uv run ruff check scripts/mcp_servers/shell/shell_models.py`; `uv run mypy --no-namespace-packages scripts/mcp_servers/shell/shell_models.py` for a Python file
- The targeted run after the phase (row 12): `uv run pytest tests/shared/protocols/test_shell_policy.py tests/mcp_servers/shell tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -v`.

## Completion criteria
- `ShellConfig` and `ShellPolicy` have no `audit_log_path`; the key is in neither key set.
- `ShellConfig.from_dict` raises `ConfigFieldTypeError` naming `audit_log_path` and saying it was removed.

## Out of Scope
`config/shell_mcp_server.toml` (row 5); the Shell tests (rows 7 to 12); any Shell execution, preview, or isolation behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the key sets, the dataclass, `from_dict`, and `load_shell_policy` | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`
