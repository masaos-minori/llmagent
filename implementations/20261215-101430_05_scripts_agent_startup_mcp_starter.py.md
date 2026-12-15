## Goal
Replace `McpServerStarter._resolve_required_capability` with a call to the shared helper using `context="Post-startup health check"` and remove the method and unused imports (`REQ-003`, `REQ-004`), adding a fallback test (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the call in `_readiness_failure`, the method, and the `tomllib` and catalog imports. Not in scope: the interruptible sleep edits of another Plan in this file.

## Assumptions
- The starter's `logger` is the `shared.logger.Logger` wrapper; `logger.warning` delegates to the stdlib logger and is passed as `warn`.
- `tests/agent/test_startup_mcp_starter.py:122-123` patches `starter_module.load_tool_catalog`; it must target `shared.tool_catalog.load_tool_catalog` afterwards; no test covers the starter's fallback today.
- Overlap with the shared interruptible sleep Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_http_lifecycle_health_check.py`, and with the lifecycle snapshot Plan on `scripts/agent/http_lifecycle.py`, was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Pass `warn=logger.warning` and keep the D-6 / REQ-005 reasoning as a comment at the call.
- Keep the per-attempt catalog read: no caching.

## Alternatives considered
Caching the catalog was rejected: it would change `/reload` visibility and is outside this Plan.

## Implementation
### Target file
`scripts/agent/startup_mcp_starter.py`

### Procedure
1. In `_readiness_failure` replace the call with `required_capability_or_none(server_key, warn=logger.warning, context="Post-startup health check")`. 2. Delete the method. 3. Remove `import tomllib` and the unused catalog imports. 4. Update the starter tests (companion).

### Method
Verify with ruff that the removed imports are unused. The fallback test patches `shared.tool_catalog.load_tool_catalog` with `FileNotFoundError`, serves a legacy `ready: true` health body, asserts `_verify_single_health` does not raise, and asserts the warning text in `caplog`.

### Details
`rg -n "_resolve_required_capability|TOMLDecodeError" scripts/agent/startup_mcp_starter.py` must return no match.

### Companion test files
- `tests/agent/test_startup_mcp_starter.py`
  - Procedure: Patch `shared.tool_catalog.load_tool_catalog` instead of `starter_module.load_tool_catalog` in the capability-proof test and add the unreadable-catalog fallback test.
  - Validation: `uv run pytest tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py` passes.

## Compatibility considerations
N/A: private method; startup readiness semantics are unchanged.

## Security considerations
N/A: no input handling; the warning text and the fail-open behavior are unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared/test_tool_catalog.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py`
- `uv run mypy scripts/agent scripts/shared` and `uv run ruff check scripts tests`
- `PYTHONPATH=scripts uv run lint-imports` (shared leaf contract), `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`
- `uv run pytest tests/agent tests/shared`

## Completion criteria
- No `_resolve_required_capability` or `TOMLDecodeError` remains in the file (`REQ-003`).
- The re-pointed capability test and the new fallback test pass (`REQ-005`).
- The warning text is `Post-startup health check: tool catalog unavailable for ...` (`REQ-004`).

## Out of Scope
- The third copy of the fallback in `scripts/agent/services/mcp_health.py` (`_load_catalog_for_gates`), recorded as Plan UNK-01 for a follow-up Issue.
- Catalog caching and per-retry re-read behavior, `HealthChecker` semantics, the D-6 fallback itself, and tool-discovery fail-closed enforcement (REQ-005).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Call the shared helper in `_readiness_failure` and delete the method and unused imports in `scripts/agent/startup_mcp_starter.py` | Pending | — | — |  |
| 2 | Re-point the catalog patch and add the fallback test in `tests/agent/test_startup_mcp_starter.py` (companion) | Pending | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — |  |
| 4 | Update documentation: N/A | Pending | — | — |  |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-005` (starter migration)
- **Source issue**: issues/20261214-141004_mcprev004_share-capability-resolver.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095439_mcprev004_share-capability-resolver.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101430
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`
