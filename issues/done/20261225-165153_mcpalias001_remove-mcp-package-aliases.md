# Remove test-only module aliases and unused startup names from the MCP server packages

## Priority
Low

## Summary
Remove the lazy `server`/`models`/`service`/`tools` aliases from seven MCP package `__init__.py` files, the unused `get_max_results_limit()`, and docstring references to module names that do not exist.

## Background
`scripts/mcp_servers/{git,github,cicd,shell,mdq,web_search,rag_pipeline}/__init__.py` each carry the same `_ALIASES` table and `__getattr__`. The lazy form was introduced so that importing a package runs no server code (`issues/done/20261223-004349_srvref004_github-eager-init-import.md`); that issue did not consider removing the aliases. No production code uses them: `rg -n "mcp_servers\.[a-z_]+\.(server|models|service|tools)\b" scripts deploy config` matches only `Dependency direction` docstring lines, and `app_module` values name the real modules.

## Problem
Seven copies of the same indirection give each module a second name used only by tests. `web_search_models.get_max_results_limit()` has no caller (`rg -n get_max_results_limit scripts tests`), although its docstring says `web_search_tools.py` uses it; the tool schema now comes from `build_input_schema()`.

## Reason for Change
The refactoring policy asks for removal of backward-compatibility remnants and unused code.

## Implementation Intent
Leave each package `__init__.py` with its docstring only, which keeps the property that importing a package runs no server code. Point tests at the real module names.

## Target Files or Areas
- `scripts/mcp_servers/git/__init__.py`
- `scripts/mcp_servers/github/__init__.py`
- `scripts/mcp_servers/cicd/__init__.py`
- `scripts/mcp_servers/shell/__init__.py`
- `scripts/mcp_servers/mdq/__init__.py`
- `scripts/mcp_servers/web_search/__init__.py`
- `scripts/mcp_servers/rag_pipeline/__init__.py`
- `scripts/mcp_servers/web_search/web_search_models.py`
- `scripts/mcp_servers/cicd/exception_handlers.py`, `scripts/mcp_servers/github/exception_handlers.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (docstring lines)
- `tests/mcp_servers`
- `tests/integration/test_shell_audit_correlation.py`

## Required Changes
- Delete `__all__`, `_ALIASES` and `__getattr__` from the seven packages.
- Replace alias imports and `patch()` target strings in tests with `<pkg>_server`, `<pkg>_models`, `<pkg>_service`, `<pkg>_tools`.
- Remove `test_lazy_aliases_resolve_to_the_submodules` and `test_unknown_package_attribute_raises`; keep every config-isolation and single-execution test.
- Delete `get_max_results_limit()` and its docstring.
- Correct the `Dependency direction` docstring lines that name `...models`, `...service` or `...server`.

## Constraints
Importing any MCP package or model module must still load no other server's config and must not execute a server module. `app_module` strings and launch commands do not change.

## Acceptance Criteria
- `rg -n "_ALIASES|get_max_results_limit" scripts tests` finds nothing.
- `tests/mcp_servers/test_config_isolation_import.py` passes with its isolation assertions unchanged.
- `uv run pytest tests/mcp_servers tests/integration/test_shell_audit_correlation.py` passes.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.
- `uv run python tools/check_mock_patch_targets.py` passes.

## Testing Expectations
Full `tests/mcp_servers/` run.

## Documentation Impact
Not required: `rg` finds no live document that names an alias path.

## Out of Scope
`mdq/__main__.py` (exempt entry point), `file/__init__.py`, and renaming any module.

## Dependencies
N/A: none. Test files overlap the unimplemented `plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md`; whichever lands second re-checks import names.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Change import spellings only in tests; do not change assertions other than removing the two alias tests.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165153
- **Related target files**: `scripts/mcp_servers/git/__init__.py`, `scripts/mcp_servers/github/__init__.py`, `scripts/mcp_servers/cicd/__init__.py`, `scripts/mcp_servers/shell/__init__.py`, `scripts/mcp_servers/mdq/__init__.py`, `scripts/mcp_servers/web_search/__init__.py`, `scripts/mcp_servers/rag_pipeline/__init__.py`, `scripts/mcp_servers/web_search/web_search_models.py`, `tests/mcp_servers`, `tests/integration/test_shell_audit_correlation.py`
