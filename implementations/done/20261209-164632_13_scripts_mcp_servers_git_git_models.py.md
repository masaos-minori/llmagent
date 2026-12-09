## Goal
Remove `audit_log_path` from the Git config layer and reject it by name (`REQ-001`, `REQ-002`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 3. Depends on row 1. The module imports only `shared.config_loader` and `shared.config_utils` today; one import from `shared.config_field_types` is added, an edge the Shell server already uses (`lint-imports` contract not expected to change; run it in this phase).
- Git never rejected unknown keys; this row adds only the removed-key check, not strictness for other keys (Plan D1).
- Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.

## Design decisions
- Call `reject_removed_keys` first in `GitConfig.from_dict`, so a stale file fails by name before any field is parsed.

## Alternatives considered
Declare the full Git key set and call `reject_unknown_keys`: rejected in Plan D1 (strictness change beyond this Issue).

## Implementation
### Target file
`scripts/mcp_servers/git/git_models.py`

### Procedure
1. Add `from shared.config_field_types import reject_removed_keys` (ruff `I` order: before `shared.config_loader`).
2. Delete the field `audit_log_path: str = ""` from `GitConfig`.
3. In `GitConfig.from_dict`, call `reject_removed_keys(d, ("audit_log_path",), section="git_mcp_server.toml")` as the first statement and delete `audit_log_path = get_str(d, "audit_log_path")` and the `audit_log_path=audit_log_path,` constructor argument.

### Method
- Locate the edits by symbol; plan-time lines were 54, 75, and 92. Use the section string the Git loader already uses for messages, or `"git_mcp_server.toml"` when it has none.

### Details
- The call is one of the three allow-listed sites of the removed-name test (row 43); keep the literal `"audit_log_path"`.
- `get_str` stays imported because `auth_token` still uses it.

## Compatibility considerations
A `git_mcp_server.toml` that still carries the key stops loading with a message naming it. The shipped file has no live key (only a historical note, removed in row 15), so shipped and deployed Git files load.

## Security considerations
The message names the key and never the value.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/mcp_servers/git/git_models.py` and `uv run ruff check scripts/mcp_servers/git/git_models.py`; `uv run mypy --no-namespace-packages scripts/mcp_servers/git/git_models.py` for a Python file
- Phase run after row 17: `uv run pytest tests/mcp_servers/git -v` and `PYTHONPATH=scripts uv run lint-imports`.

## Completion criteria
- `GitConfig` has no `audit_log_path`; loading a dictionary that contains it raises `ConfigFieldTypeError` naming it and saying it was removed.

## Out of Scope
`git_server.py` (row 14); `config/git_mcp_server.toml` (row 15); the Git tests (rows 16, 17).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the dataclass, `from_dict`, and the import | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |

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
- **Related target files**: `scripts/mcp_servers/git/git_models.py`
