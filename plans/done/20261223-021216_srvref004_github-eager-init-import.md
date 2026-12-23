## Goal
- Importing any `mcp_servers.github` submodule no longer runs `github_server`, so model and tool modules import without the server's secret and `python -m` executes the server module once.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/mcp_servers/github/__init__.py` (lazy `server` alias) and `tests/mcp_servers/test_config_isolation_import.py`.
- **Out-of-Scope**: Other packages' `__init__.py` files; the github docstring layout blocks (the srvref005 work); `scripts/mcp_servers/server.py`; a shared alias helper.
- **Dependencies**: N/A: none. The srvref005 docstring Plan edits the same `__init__.py` and waits for this one.

## Background
- `github/__init__.py` ends with `from . import github_server as server`; `git/__init__.py` exposes the same alias through `__getattr__`.
- `plans/done/20261023-115449_plan.md` made the other packages lazy and missed this one.

## Problem
- Importing `mcp_servers.github.github_models` without `MCP_GITHUB_AUTH_TOKEN` fails with `ValueError` (run at plan time), because the package import loads the server config.
- Under `python -m mcp_servers.github.github_server` runpy warns that the module is already in `sys.modules`, so the body runs twice.
- `test_a_server_module_executes_once_under_python_m` counts `importlib.import_module` calls and cannot see a `from . import` statement; the lazy-alias cases omit github.

## Reason for Change
The earlier change that made package imports side-effect free did not cover this package.

## Implementation Intent
Copy the lazy `__getattr__` alias of `mcp_servers/git/__init__.py` and extend the tests to see statement imports.

## Requirements
- `REQ-001`: `mcp_servers.github` exposes `server` through a lazy `__getattr__` alias, and `from mcp_servers.github import server` keeps working.
- `REQ-002`: Importing `mcp_servers.github.github_models` without the github token succeeds and does not put `github_server` in `sys.modules`.
- `REQ-003`: For every discovered server, importing the parent package of the server module does not import the server module, and a test asserts it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/__init__.py` | Modify: replace the eager `from . import github_server as server` with the `_ALIASES` and `__getattr__` form of `git/__init__.py`. | The eager import runs the server module on every submodule import. | REQ-001, REQ-002 / AC-1, AC-2 | `from . import github_server as server` is the last line of the file; `mcp_servers/git/__init__.py` has the lazy form (checked in Step 3). | `tests/mcp_servers/test_config_isolation_import.py` | Verified |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify: add the github lazy-alias case and a fresh-interpreter test that the parent package import leaves the server module unloaded. | The existing single-execution test cannot see a statement import. | REQ-002, REQ-003 / AC-2, AC-3, AC-4 | `test_lazy_aliases_resolve_to_the_submodules` parameters omit github; `_ONCE_RECORD` wraps only `importlib.import_module` (checked in Step 2). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/__init__.py` | The alias form to copy. | `__init__.py` target |
| `scripts/mcp_servers/server.py` | `_enforce_startup_posture_gate` falls back to `__main__` when the real name is not loaded. | REQ-001 |
| `tests/mcp_servers/_server_inventory.py` | Provides the server module list for the new test. | REQ-003 |
| `deploy/build_binaries.sh` | Launcher imports `mcp_servers.github.github_server` directly, not the alias. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `mcp_servers.github.server` resolves to `mcp_servers.github.github_server`.
- `AC-2` (REQ-002): In a fresh interpreter without `MCP_GITHUB_AUTH_TOKEN`, `import mcp_servers.github.github_models` succeeds and `mcp_servers.github.github_server` is not in `sys.modules`.
- `AC-3` (REQ-003): The new parametrized test passes for every server and fails for github when the eager import is restored.
- `AC-4` (REQ-003): `uv run pytest tests/mcp_servers tests/shared` passes.

## Tests
- `REQ-001`: add `("github", "server", "github_server")` to `test_lazy_aliases_resolve_to_the_submodules`.
- `REQ-002`: a fresh-interpreter test through `_run`, with `MCP_GITHUB_AUTH_TOKEN` removed from the environment, imports `github_models` and reports whether `github_server` is loaded.
- `REQ-003`: a test parametrized over `_ONCE_SERVERS` imports `target.rpartition('.')[0]` in a fresh interpreter and asserts `target not in sys.modules`.

## Documentation Impact
N/A: no `docs/*.md` change; only import side effects change.

## Assumptions
- No caller outside the repository relies on `github_server` being imported by the package; no `mcp_servers.github.server` user exists in `scripts/`, `tests/` or `deploy/`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/__init__.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A. Consumer scan: every test imports `from mcp_servers.github import github_server` (a submodule import, unaffected), and `build_binaries.sh` imports the module by its full name. A probe at plan time showed github is the only server whose parent package loads the server module, and that `github_models` imports without the token when the package body imports nothing. With the lazy alias the posture gate uses the running `__main__` instance, as for the other servers. Fallout check: no inventory, size gate or pinned count changes.

## Implementation steps
1. **Phase 1: Make the package import lazy**
   - [ ] Replace the eager import with the `_ALIASES` and `__getattr__` form, keeping the docstring unchanged, in `scripts/mcp_servers/github/__init__.py` (REQ-001, REQ-002)
2. **Phase 2: Extend the tests**
   - [ ] Add the three tests in `tests/mcp_servers/test_config_isolation_import.py` (REQ-001, REQ-002, REQ-003)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `ruff`, `mypy`, `lint-imports`, `uv run pytest tests/mcp_servers tests/shared` and the section 7 coverage check for `scripts/mcp_servers/github/__init__.py` (REQ-003)
   - [ ] Hand off the deploy of `scripts/mcp_servers/github/__init__.py` to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/test_config_isolation_import.py` | Unit (fresh interpreter) | `uv run pytest tests/mcp_servers/test_config_isolation_import.py -q` | All pass | Pass (42 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| `tests/mcp_servers`, `tests/shared` | Acceptance suite | `uv run pytest tests/mcp_servers tests/shared -n auto` | No new failure against `tools/known_test_failures_baseline.txt` | Pass (7021 passed, 4 skipped) |

## Risks
- **Risk**: A caller reads `mcp_servers.github.server` as an attribute without importing it → **Mitigation**: `__getattr__` resolves it on first access; AC-1 pins it.
- **Risk**: The new test passes vacuously → **Mitigation**: AC-3 requires checking it fails with the eager import restored.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Lazy github server alias | Completed | — | 20261223-155940 |  |
| 2 | Tests, gates and deploy hand-off | Completed | — | 20261223-155940 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-155752_1_scripts_mcp_servers_github___init__.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004349_srvref004_github-eager-init-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021216
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/mcp_servers/github/__init__.py`, `tests/mcp_servers/test_config_isolation_import.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: lazy alias | `scripts/mcp_servers/github/__init__.py` | 1, 2 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_import.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/mcp_servers/github/__init__.py` | 1, 2 | AC-1, AC-2 | `tests/mcp_servers/test_config_isolation_import.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria | `tests/mcp_servers/test_config_isolation_import.py` | 2 | AC-2, AC-3, AC-4 | `tests/mcp_servers/test_config_isolation_import.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: single-execution test | `tests/mcp_servers/test_config_isolation_import.py` | 2 | AC-2, AC-3, AC-4 | `tests/mcp_servers/test_config_isolation_import.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-155752 -->
