## Goal
Type `McpStatusService._probe_single_server_with_interpretation`'s `cfg` parameter as `McpServerConfig` (`REQ-001`), drop the `Any` import that becomes unused (`REQ-002`), and change no behavior (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the annotation, a `TYPE_CHECKING` import of `McpServerConfig`, and the `typing` import line. Not in scope: any attribute read, the return value, log strings, the cast, the lifecycle getattr, or the uninterpreted probe.

## Assumptions
- A scratch copy of the file with the annotation, the `TYPE_CHECKING` import, and `from typing import TYPE_CHECKING` passed `MYPYPATH=scripts uv run mypy` with no issues (Plan Step 3), so no `cfg.*` read needs a change.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans was judged compatible (distinct functions); the `typing` import line is shared with the redundant-cast Plan, so re-read it before editing: after both land it reads `from typing import TYPE_CHECKING`.
- `is_disabled` is a `@property` of `McpServerConfig` (`scripts/shared/mcp_config.py:129-132`), settling the Issue's open question.

## Design decisions
- Use the concrete class under `TYPE_CHECKING`; annotations are postponed by `from __future__ import annotations`, so no runtime import is added.
- No Protocol and no suppression: a Protocol would add an abstraction with one implementation.

## Alternatives considered
A Protocol for the config was rejected: the concrete class is already the caller's type.

## Implementation
### Target file
`scripts/agent/services/mcp_status.py`

### Procedure
1. Add `from shared.mcp_config import McpServerConfig` inside the existing `if TYPE_CHECKING:` block. 2. Change `cfg: Any,` to `cfg: McpServerConfig,` in `_probe_single_server_with_interpretation`. 3. Remove `Any` from `from typing import ...` (keep `TYPE_CHECKING`, and `cast` if the cast Plan has not landed). 4. Run mypy and ruff.

### Method
Edit only the signature line, the `TYPE_CHECKING` block, and the `typing` import. If mypy reports an error at a `cfg.*` read, stop and report the read and the declared field instead of changing it or adding `# type: ignore`.

### Details
Reads that mypy now checks: `cfg.auth_token`, `cfg.url`, `cfg.auth_headers()`, `cfg.transport`, `cfg.startup_mode`, `cfg.role`, `cfg.is_disabled`. `rg -n "cfg: Any" scripts/agent/services/mcp_status.py` must return no match. Static proof (scratch only): rename `cfg.role` to `cfg.roe` in a copy and confirm mypy reports the missing attribute.

## Compatibility considerations
N/A: private method; the caller `probe_all` already passes `McpServerConfig` values from `dict[str, McpServerConfig]`.

## Security considerations
N/A: annotation-only change, no input handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy scripts/agent/services` and `uv run ruff check scripts/agent/services` (no unused `Any`)
- `uv run pytest tests/agent/services/test_agent_mcp_status.py tests/agent/commands/test_cmd_mcp.py`, then `uv run pytest tests/agent`
- `rg -c "type: ignore" scripts/agent/services/mcp_status.py` reports no match
- `PYTHONPATH=scripts uv run lint-imports` and `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- `rg -n "cfg: Any" scripts/agent/services/mcp_status.py` returns no match (`REQ-001`).
- ruff is clean with no unused `Any` import (`REQ-002`).
- mypy passes with no new suppression and the tests pass unchanged (`REQ-003`).

## Out of Scope
- Deleting `_get_http_status`, the cast, and the lifecycle getattr (separate Plans).
- `McpServerConfig` fields or validation.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Annotate `cfg`, add the `TYPE_CHECKING` import, and drop `Any` from the `typing` import | Pending | — | — |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — |  |
| 3 | Update documentation: N/A, no document names the parameter | Pending | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003` (type the parameter, drop the unused import, no behavior change)
- **Source issue**: issues/20261214-141003_mcprev003_type-status-probe-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094824_mcprev003_type-status-probe-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101022
- **Related target files**: `scripts/agent/services/mcp_status.py`
