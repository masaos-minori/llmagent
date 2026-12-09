## Goal
Remove `audit_log_path` from the GitHub config layer, reject it by name, and reword the `GitHubAuditError` docstring (`REQ-001`, `REQ-002`, `REQ-005`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4. Depends on row 1. `GitHubConfig.from_dict` rejects no key today and reads only the keys it declares (checked in Step 3a); this row adds only the removed-key check.
- `GitHubService` and the posture code still read `cfg.audit_log_path` until rows 19 and the tests land. Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.
- `GitHubAuditError` and `GitHubAppliedAuditError` are live contract types and stay (Plan D5); only the docstring that names the key changes.

## Design decisions
- `reject_removed_keys` is the first statement of `from_dict`, so a stale file fails by name before any field is parsed (Plan D1).

## Alternatives considered
Declare the full GitHub key set and reject the rest: rejected in Plan D1 (strictness change beyond this Issue).

## Implementation
### Target file
`scripts/mcp_servers/github/github_models_config.py`

### Procedure
1. Add `from shared.config_field_types import reject_removed_keys` (ruff `I` order: before `shared.config_loader`).
2. Delete the field `audit_log_path: str = ""` from `GitHubConfig` (line 86 at plan time).
3. In `GitHubConfig.from_dict`, call `reject_removed_keys(d, ("audit_log_path",), section="github_mcp_server.toml")` first, and delete `audit_log_path=get_str(d, "audit_log_path"),` (line 117 at plan time).
4. Reword the `GitHubAuditError` docstring (line 209 at plan time) to `Raised when an audit append is refused by the audit client.`

### Method
- Locate edits by symbol. `get_str` stays imported because `auth_token` and `llm_url` still use it; confirm with `rg -n "get_str\(" scripts/mcp_servers/github/github_models_config.py` before touching the import.

### Details
- The `reject_removed_keys` call is one of the three allow-listed sites of the removed-name test (row 43).
- The error classes keep their names, bases, and call sites.

## Compatibility considerations
A `github_mcp_server.toml` that still carries the key stops loading with a message naming it; the shipped file loses the key in row 23 and the deployed one is replaced by `deploy/deploy.sh` first.

## Security considerations
The message names the key and never the value.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/mcp_servers/github/github_models_config.py` and `uv run ruff check scripts/mcp_servers/github/github_models_config.py`; `uv run mypy --no-namespace-packages scripts/mcp_servers/github/github_models_config.py` for a Python file
- Phase run after row 34's companion lands (row 32/33 close it): `uv run pytest tests/mcp_servers/github tests/shared/test_security_posture_contract.py tests/tools/test_generate_reference_table.py -v`

## Completion criteria
- `GitHubConfig` has no `audit_log_path`; loading a dictionary that contains it raises `ConfigFieldTypeError` naming it and saying it was removed; the error classes are unchanged.

## Out of Scope
The posture code (row 19), the shipped TOML (row 23), and the GitHub tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the dataclass, `from_dict`, the import, and the docstring | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/mcp_servers/github/github_models_config.py`
