## Goal
Delete the redundant `cast(McpServerHealthState, ...)` in `_resolve_health_state` (`REQ-001`) and the unused `cast` import (`REQ-002`) with no behavior change (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: line `return cast(McpServerHealthState, registry.get_state(key))` and the `typing` import. Not in scope: the mypy redundant-casts warning, `McpServerHealthRegistry`, the `cfg` parameter, and the lifecycle getattr.

## Assumptions
- A scratch copy without the cast passed `MYPYPATH=scripts uv run mypy` with no issues (Plan Step 3); the annotation chain is `scripts/agent/context.py:361,387` to `scripts/shared/mcp_health.py:105`.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans was judged compatible; the `typing` import line is shared with the `cfg` typing Plan, so re-read it before editing (keep `Any` until that Plan removes it).
- `tests/agent/commands/test_cmd_mcp.py` stubs registries with `MagicMock`, and `cast` is a runtime no-op, so no test change is needed.

## Design decisions
- Return the typed registry value directly; keep the `UNAVAILABLE` fallback and the return annotation.
- Do not enable the mypy redundant-casts warning; that is a repository-wide policy outside this Plan.

## Alternatives considered
Keeping the cast was rejected: it hides a derivable type and no tool would ever remove it.

## Implementation
### Target file
`scripts/agent/services/mcp_status.py`

### Procedure
1. Change the last line of `_resolve_health_state` to `return registry.get_state(key)`. 2. Remove `cast` from `from typing import ...`. 3. Run mypy and ruff.

### Method
If mypy reports an error at that line after the edit, stop and report what `McpServerHealthRegistry.get_state()` declares; never restore the cast or add `# type: ignore`.

### Details
`rg -n "cast\(" scripts/agent/services/mcp_status.py` must return no match afterwards. `_resolve_health_state(ctx, key).value.upper()` at its caller must still yield the same string; `tests/agent/commands/test_cmd_mcp.py` covers each state (`:297,319,414,436`).

## Compatibility considerations
N/A: private function; the returned object is unchanged.

## Security considerations
N/A: no input handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy scripts/agent/services` and `uv run ruff check scripts/agent/services` (no `F401` for `cast`)
- `uv run pytest tests/agent/commands/test_cmd_mcp.py tests/agent/services`, then `uv run pytest tests/agent`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- `rg -n "cast\(" scripts/agent/services/mcp_status.py` returns no match and the import no longer names `cast` (`REQ-001`, `REQ-002`).
- mypy and ruff pass with no new suppression; the tests pass unchanged (`REQ-003`).

## Out of Scope
- Enabling the mypy redundant-casts warning or sweeping other casts.
- The `cfg: Any` parameter and the lifecycle getattr (separate Plans).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the cast and the unused `cast` import | Pending | — | — |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — |  |
| 3 | Update documentation: N/A, no document names the function | Pending | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003` (delete the cast and its import, no behavior change)
- **Source issue**: issues/20261214-141007_mcprev007_delete-redundant-health-cast.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094825_mcprev007_delete-redundant-health-cast.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101037
- **Related target files**: `scripts/agent/services/mcp_status.py`
