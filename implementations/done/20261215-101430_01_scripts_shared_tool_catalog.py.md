## Goal
Add `required_capability_or_none` (new) with the single `(OSError, tomllib.TOMLDecodeError)` fallback and a caller-supplied `warn` callable (`REQ-001`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: one new function and its imports in `scripts/shared/tool_catalog.py`. Not in scope: `load_tool_catalog` and `required_capability_for` behavior.

## Assumptions
- The starter's `logger` is `shared.logger.Logger` (a wrapper, not a `logging.Logger`), and the module docstring promises no logging, so the helper takes `warn: Callable[..., None]` and emits `warn("%s: tool catalog unavailable for %r: %s", context, server_key, exc)` (Plan Step 2).
- The helper calls `load_tool_catalog` through its own module global so tests patch `shared.tool_catalog.load_tool_catalog`.
- Corrected during execution: the helper's `config_dir` defaults to None, which resolves the production config directory, so a companion test must pass `config_dir` explicitly; without it the test reads the real `config/tool_catalog.toml` instead of the fixture.
- Corrected during execution: `tools/check_docstrings.py` splits the whole module docstring on the em-dash separator and requires exactly two parts, so the logging sentence was written parenthetical; a second em-dash in the docstring fails the gate (`empty description`).
- Overlap with the shared interruptible sleep Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_http_lifecycle_health_check.py`, and with the lifecycle snapshot Plan on `scripts/agent/http_lifecycle.py`, was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Signature `required_capability_or_none(server_key: str, *, warn: Callable[..., None], context: str, config_dir: str | Path | None = None) -> str | None` (new).
- No logging inside the module: update the docstring to say the module only calls what the caller supplies.

## Alternatives considered
Passing a `logging.Logger` was rejected: the starter's logger is not one. Returning `(value, error)` was rejected: it leaves the warn lines duplicated at both callers.

## Implementation
### Target file
`scripts/shared/tool_catalog.py`

### Procedure
1. Import `Callable` from `collections.abc`. 2. Add the function after `required_capability_for`: try `load_tool_catalog(config_dir)`, except `(OSError, tomllib.TOMLDecodeError)` call `warn` and return `None`, else return `required_capability_for(catalog, server_key)`. 3. Adjust the module docstring sentence about logging. 4. Add the companion tests.

### Method
Keep `from __future__ import annotations`; `tomllib` is already imported. Import nothing from `agent`, `mcp_servers`, `rag`, or `db`.

Execution note: `Callable[..., None]` accepts both the lifecycle manager's `logging.Logger.warning` and the starter's `shared.logger.Logger` (`__getattr__` returns `Any`), so no runtime check is needed. The production call keeps the lazy logging format; in the test ruff `UP031` rejects percent formatting, so the expected record is built with an f-string.

### Details
Companion tests exercise: value returned from a `tmp_path` catalog; absent entry returns `None` without `warn`; missing file and invalid TOML return `None` and call `warn` once with the exact format and `context`.

### Companion test files
- `tests/shared/test_tool_catalog.py`
  - Procedure: Add tests for the helper: value, absent entry, missing file, invalid TOML, asserting the `warn` call arguments with a recording callable.
  - Validation: `uv run pytest tests/shared/test_tool_catalog.py` passes.

## Compatibility considerations
N/A: a new function; no caller changes until the next documents.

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
- `required_capability_or_none` (new) exists with one handler of the catalog read (`REQ-001`).
- Warning format arguments match the legacy text when rendered (`REQ-004`).
- `lint-imports` still reports 10 kept, 0 broken.

## Out of Scope
- The third copy of the fallback in `scripts/agent/services/mcp_health.py` (`_load_catalog_for_gates`), recorded as Plan UNK-01 for a follow-up Issue.
- Catalog caching and per-retry re-read behavior, `HealthChecker` semantics, the D-6 fallback itself, and tool-discovery fail-closed enforcement (REQ-005).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `required_capability_or_none` (new) to `scripts/shared/tool_catalog.py` | Completed | 20261215-180249 | 20261215-180249 | executed 2026-12-15: helper added after required_capability_for with the single (OSError, tomllib.TOMLDecodeError) handler; Callable imported from collections.abc; the logging sentence is parenthetical because check_docstrings.py splits the whole module docstring on the em-dash |
| 2 | Add the helper tests in `tests/shared/test_tool_catalog.py` (companion) | Completed | 20261215-180249 | 20261215-180249 | 4 helper tests added (value, absent entry, missing file, invalid TOML) with a recording warn callable; tests/shared/test_tool_catalog.py 7 passed. Tests must pass config_dir explicitly or they read the real catalog |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-180249 | 20261215-180249 | fast and full gate runs Pass 2026-12-15 (ruff, mypy CI invocation, pyright, lint-imports 10 kept/0 broken, ast-grep, bandit, pre-commit, docs gates, pytest filtered full suite with --cov, diff-cover fail-under 90); the full run was executed once for the three-procedure unit landing as one commit |
| 4 | Update documentation: N/A, no document names the module's functions | Completed | 20261215-180249 | 20261215 | no document changed at verification time (Plan Documentation Impact N/A confirmed); the ADR-002 finding was then applied as a minimal batch correction extending the patch-enumeration with the two caller test files |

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
- **Requirement ID**: `REQ-001`, `REQ-004`, `REQ-005` (shared fallback helper)
- **Source issue**: issues/20261214-141004_mcprev004_share-capability-resolver.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095439_mcprev004_share-capability-resolver.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101430
- **Related target files**: `scripts/shared/tool_catalog.py`, `tests/shared/test_tool_catalog.py`
