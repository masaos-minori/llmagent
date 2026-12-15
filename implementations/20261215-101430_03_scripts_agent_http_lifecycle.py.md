## Goal
Replace `HttpServerLifecycleManager._resolve_required_capability` with a call to the shared helper using `context="Lifecycle"`, remove the method and the imports it leaves unused (`REQ-002`, `REQ-004`), and re-point the lifecycle tests (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the poll-setup call at the `required_capability=` argument, the method, and the `tomllib` and catalog imports. Not in scope: the dict snapshot accessor edits of another Plan in this file.

## Assumptions
- The warning text must stay `Lifecycle: tool catalog unavailable for %r: %s`; the helper formats `%s: ...` with `context="Lifecycle"`.
- Tests patch `hl_module.load_tool_catalog` at `tests/agent/test_http_lifecycle_health_check.py:647,651,657` and the method at `:563`; after the change they patch `shared.tool_catalog.load_tool_catalog` and the helper name on `hl_module`.
- Overlap with the shared interruptible sleep Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_http_lifecycle_health_check.py`, and with the lifecycle snapshot Plan on `scripts/agent/http_lifecycle.py`, was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Pass `warn=logger.warning` and keep the D-6 / REQ-005 reasoning as a call-site comment.
- Import only `required_capability_or_none` from `shared.tool_catalog`.

## Alternatives considered
Keeping a thin wrapper method was rejected: the Issue and Plan ask for both methods deleted and AC-1 forbids the name.

## Implementation
### Target file
`scripts/agent/http_lifecycle.py`

### Procedure
1. In the poll setup replace `self._resolve_required_capability(server_key)` with `required_capability_or_none(server_key, warn=logger.warning, context="Lifecycle")`. 2. Delete the method. 3. Remove `import tomllib` and the unused catalog imports. 4. Re-point the tests (companion).

### Method
Check with ruff that `tomllib`, `load_tool_catalog`, and `required_capability_for` are unused before removing them.

### Details
`rg -n "_resolve_required_capability|TOMLDecodeError" scripts/agent/http_lifecycle.py` must return no match.

### Companion test files
- `tests/agent/test_http_lifecycle_health_check.py`
  - Procedure: Patch `hl_module.required_capability_or_none` at the poll test, patch `shared.tool_catalog.load_tool_catalog` in the unreadable-catalog test and assert `Lifecycle: tool catalog unavailable` in `caplog` through the poll-setup path; drop the three direct method calls (their behaviors are covered by the shared helper tests).
  - Validation: `uv run pytest tests/agent/test_http_lifecycle_health_check.py` passes.

## Compatibility considerations
N/A: private method; the resolved value reaching the poll is unchanged.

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
- No `_resolve_required_capability` or `TOMLDecodeError` remains in the file (`REQ-002`).
- The three direct tests are replaced by helper tests and the poll-receives-the-capability test patches the helper (`REQ-005`).
- The warning text is unchanged (`REQ-004`).

## Out of Scope
- The third copy of the fallback in `scripts/agent/services/mcp_health.py` (`_load_catalog_for_gates`), recorded as Plan UNK-01 for a follow-up Issue.
- Catalog caching and per-retry re-read behavior, `HealthChecker` semantics, the D-6 fallback itself, and tool-discovery fail-closed enforcement (REQ-005).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Call the shared helper at the poll setup and delete the method and unused imports in `scripts/agent/http_lifecycle.py` | Pending | — | — |  |
| 2 | Re-point the patches and replace the three direct calls in `tests/agent/test_http_lifecycle_health_check.py` (companion) | Pending | — | — |  |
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
- **Requirement ID**: `REQ-002`, `REQ-004`, `REQ-005` (lifecycle manager migration)
- **Source issue**: issues/20261214-141004_mcprev004_share-capability-resolver.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095439_mcprev004_share-capability-resolver.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101430
- **Related target files**: `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle_health_check.py`
