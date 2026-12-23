## Goal
Importing any `mcp_servers.github` submodule no longer runs `github_server` (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/mcp_servers/github/__init__.py`.
- Out of scope: Other packages and the docstring layout (srvref005).

## Assumptions
- `mcp_servers/git/__init__.py` already has the lazy `_ALIASES` and `__getattr__` form and is the model.
- No caller uses `mcp_servers.github.server` in `scripts/`, `tests/` or `deploy/`; tests import `from mcp_servers.github import github_server`, a submodule import that stays unaffected.

## Design decisions
- Copy the lazy alias of the git package and make the tests able to see a statement import.

## Alternatives considered
N/A: the Plan names the git package form as the model.

## Implementation
### Target file
`scripts/mcp_servers/github/__init__.py`

### Procedure
Replace the eager `from . import github_server as server` with the `_ALIASES` and `__getattr__` form of `mcp_servers/git/__init__.py`, keeping the docstring unchanged.

### Method
Edit the file.

### Details
- Imports: `import importlib` and `from types import ModuleType` (the `from __future__ import annotations` line stays).
- `__all__ = ["server"]`; `_ALIASES = {"server": "github_server"}`.
- `def __getattr__(name: str) -> ModuleType`: look up `_ALIASES`, raise `AttributeError(f"module {__name__!r} has no attribute {name!r}")` when absent, otherwise `importlib.import_module(f"{__name__}.{target}")`, cache in `globals()[name]`, return it.
- Delete the last line `from . import github_server as server`.

### Companion test files
- `tests/mcp_servers/test_config_isolation_import.py`
  - Procedure: Add three tests: (1) the parameter `("github", "server", "github_server")` in `test_lazy_aliases_resolve_to_the_submodules`; (2) a fresh-interpreter test built with `isolated_subprocess_env` and `subprocess.run` (env without `MCP_GITHUB_AUTH_TOKEN`, with `PYTHONPATH` and `LLMAGENT_LOG_DIR`) that imports `mcp_servers.github.github_models` and prints whether `mcp_servers.github.github_server` is in `sys.modules`; assert success and not loaded; (3) a test parametrized over `_ONCE_SERVERS` that imports `target.rpartition('.')[0]` in a fresh interpreter (all tokens set as in `_run`) and asserts `target not in sys.modules`.
  - Validation: `uv run pytest tests/mcp_servers tests/shared -q -p no:randomly -n logical`: pass; test (3) fails for github when the eager import is restored.

## Compatibility considerations
The `server` attribute of the package keeps working through the alias; the posture gate uses the running `__main__` instance as for the other servers.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_config_isolation_import.py -q -p no:randomly`: pass.
- `uv run mypy scripts/mcp_servers/github/__init__.py`: no issue.
- `uv run lint-imports`: kept.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: `mcp_servers.github.server` resolves lazily and `github_models` imports without the token.

## Out of Scope
- Other packages and the docstring layout (srvref005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-155940 | 20261223-155940 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-155940 | 20261223-155940 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-155940 | 20261223-155940 | Implemented; tests pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-004349_srvref004_github-eager-init-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021216_srvref004_github-eager-init-import.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-155752
- **Related target files**: `scripts/mcp_servers/github/__init__.py`, `tests/mcp_servers/test_config_isolation_import.py`
