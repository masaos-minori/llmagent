# Delete the cicd service aggregation module and point the three consumers at the owning modules

## Priority
Medium

## Summary
`scripts/mcp_servers/cicd/cicd_service.py` (872 B, 33 lines) contains no code: it re-exports eight names from four sibling modules, and five of the eight have no consumer at all. The three real consumers use only three names, and the module that should be the aggregator's main customer - `cicd_server.py` - already bypasses it for six of the eight things it needs. Delete the module, retarget three import statements, and delete the `circular dependency` claims the split was justified by: a probe over the package's import graph shows no cycle exists, module-level or including function-local imports.

## Background
The module in full (`scripts/mcp_servers/cicd/cicd_service.py`, 872 B, 33 lines):

```python
"""scripts/mcp_servers/cicd/cicd_service.py

Aggregation module for the split cicd service modules.

Split layout:
  service_defs.py           — Constants, CiBackend protocol
  service_init.py           — build_service factory
  service_business.py       — CiCdService class
  service_github_actions.py — GitHubActionsBackend class
"""

from .cicd_service_business import CiCdService
from .cicd_service_defs import (
    _GH_API_VERSION,
    _GITHUB_API_BASE,
    _MAX_JOBS_FOR_LOGS,
    GITHUB_REPO_PARTS_COUNT,
    CiBackend,
)
from .cicd_service_github_actions import GitHubActionsBackend
from .cicd_service_init import build_service

__all__ = [
    "CiCdService", "CiBackend", "GitHubActionsBackend", "GITHUB_REPO_PARTS_COUNT",
    "_GITHUB_API_BASE", "_GH_API_VERSION", "_MAX_JOBS_FOR_LOGS", "build_service",
]
```
(`__all__` is laid out over 8 lines in the file; the block above is condensed for reading.)

Every consumer of the module (`rg -n "cicd_service import" scripts tests -g '!__pycache__'` - exactly three matches):

| consumer | line | names taken through the aggregator |
|---|---|---|
| `scripts/mcp_servers/cicd/cicd_server.py` | `:60` | `CiCdService`, `build_service` |
| `tests/mcp_servers/cicd/test_cicd_mcp_service.py` | `:31` | `CiCdService`, `GitHubActionsBackend` |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | `:124` | `CiCdService` (inside `_cicd_dispatch()`) |

The other five re-exported names have no consumer through this module. Each has a real consumer that imports the owning module directly:

| name | owning module | consumers that import the owner directly |
|---|---|---|
| `CiBackend` | `cicd_service_defs.py:33` | `cicd_service_business.py:32`, `cicd_service_guards.py:39`, `cicd_service_init.py:23`, `cicd_service_github_actions_composite.py:16` |
| `GITHUB_REPO_PARTS_COUNT` | `cicd_service_defs.py:19` | `cicd_service_github_actions.py:48` |
| `_GITHUB_API_BASE` | `cicd_service_defs.py:21` | `cicd_server.py:61`, `cicd_service_github_actions_job.py:47` |
| `_MAX_JOBS_FOR_LOGS` | `cicd_service_defs.py:25` | `cicd_service_github_actions_job.py:47` |
| `_GH_API_VERSION` | `cicd_service_defs.py:23` | none (used only inside `build_auth_headers()`, at `cicd_service_defs.py:79`) |
| `GitHubActionsBackend` | `cicd_service_github_actions.py:149` | `cicd_service_github_actions_composite.py:29,47` (function-local), `tests/.../test_service_github_actions_composite.py:23`, `tests/.../test_service_github_actions_error_edges.py:47` |

So the aggregator's only load-bearing content is `CiCdService` (3 uses), `build_service` (1 use), and `GitHubActionsBackend` (1 test use, which has two precedents importing the same class from its owning module).

The server itself shows the facade is not the intended surface. `cicd_server.py:60-70`:

```python
from mcp_servers.cicd.cicd_service import CiCdService, build_service
from mcp_servers.cicd.cicd_service_defs import _GITHUB_API_BASE, build_auth_headers
from mcp_servers.cicd.cicd_service_github_actions import (
    bind_call_identity,
    dispatch_reconciler,
)
from mcp_servers.cicd.cicd_service_guards import (
    ProbeOutcome,
    probe_check,
    validate_cicd_security,
)
```

Six names come from the leaf modules, two come through the aggregator, and `build_auth_headers` - defined in the same `cicd_service_defs.py` whose four other exports the aggregator does re-export - is not re-exported at all. The split modules are also what the documentation names: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:76` points at `scripts/mcp_servers/cicd/cicd_service_guards.py`, `:85` points at `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, and `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:149` points at `cicd_service_guards.py`. No document mentions `cicd_service.py` (`rg -n "cicd_service\.py" docs registry` reports no match).

The stated justification for the layout no longer holds. Three places justify the split by a circular dependency:

- `cicd_service_defs.py:6` - "Extracted to break circular dependency between service_init and service_business."
- `cicd_service_init.py:10` - "Constants and CiBackend protocol live in service_defs.py to avoid circular imports."
- `cicd_service_business.py:64` - `# Import here to avoid circular dependency`, guarding a function-local `from .cicd_service_github_actions_composite import GitHubActionsCompositeBackend` inside `_parse_repo()`.

A probe over the package's `cicd*` modules (`/tmp/opencode/cicd_import_graph.py`, AST, level > 0 and `mcp_servers.cicd.*` imports, split by `col_offset == 0` for module level) reports:

```
module-level cycles: none
cycles including lazy edges: none
```

The relevant edges are one-directional: `cicd_service_init -> cicd_service_business` (`:22`), `cicd_service_business -> cicd_service_defs` (`:32`), `cicd_service_business -> cicd_service_guards` (`:35`), `cicd_service_business -> cicd_service_github_actions_composite` (function-local, `:65`), `cicd_service_github_actions_composite -> cicd_service_defs` (`:16`), and the composite's function-local `cicd_service_github_actions` / `cicd_service_github_actions_job` imports (`:29-31`, `:47`). No module imports `cicd_service.py` except `cicd_server.py:60`, so the aggregator is also not carrying a cycle.
(Explicit in code plus probe output, Confidence: High. The probe is a throwaway; re-running it is one command.)

History. `5c2678600 feat(mcp,memory,config): add CI/CD/SQLite/MDQ MCP servers, expand memory layer, split config` added the cicd server as one module (`scripts/mcp/cicd/service.py`, 455 lines). `db6069527 refactor: split mcp/cicd/service.py into defs + business + init` performed the split and created this module in the same commit, with the commit message stating "service.py rewritten as re-export stub" and the eight-name `__all__` already fixed at that point. Later commits only moved or reworded it: `7ffa728ac refactor: rename scripts/mcp to scripts/mcp_servers, add standalone launcher`, `ca6b7bfeb refactor: rename MCP server files to eliminate duplicate filenames`, `94e8887c9 chore: normalize scripts/ module docstring paths to scripts/-relative form`, `b5d7dedeb fix: D205 blank line between summary and description in docstrings`, `556df5e7f refactor: prefix cicd/github/shell modules with server name`, `c5db14c53 refactor: extract single-responsibility helpers in mcp_servers/cicd subsystem`, and `4806e979c fix(wfaudit012): case-insensitive shim matching with word boundaries` (`git log --follow --oneline -- scripts/mcp_servers/cicd/cicd_service.py`, 17 commits total). The module has never gained behavior, and its "Split layout" block still names the pre-`556df5e7f` files - `service_defs.py`, `service_init.py`, `service_business.py`, `service_github_actions.py` - none of which exist today.

Bookkeeping entries tied to the file:
- `tools/check_docstrings_baseline.txt:116` - `mcp_servers/cicd/cicd_service.py<TAB>empty description`. All eleven other cicd modules have their own `missing separator` entries (`:114-124`), so this line is not shared.
- `registry/manifests/invariant_coverage.yaml:114` lists `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, which uses the aggregator only as an import path (`:124`); the test file's own name does not change, so the registry entry is unaffected.
- No entry in `docs/`, `registry/`, `config/`, or `tools/TOOL_DESCRIPTIONS.md` names `cicd_service.py`.
(Explicit in code, Confidence: High.)

### 2 KB consolidation judgment for `scripts/mcp_servers/cicd`

`stat -c "%s %n" scripts/mcp_servers/cicd/*.py` sizes below 2048 B: `__init__.py` 624, `cicd_service.py` 872, `cicd_credential.py` 1060, `cicd_service_init.py` 1395. Next size up is `exception_handlers.py` 2425, so those four are the only candidates.

- `cicd_service.py` (872 B) - consolidate by deletion. It defines no symbol of its own; merging means removing a level of indirection rather than moving code. This issue.
- `cicd_service_init.py` (1395 B) - **not merged.** `build_service()` is the composition root: it resolves the credential (`:30`), warns about the unauthenticated rate limit (`:31-34`), and assembles `GitHubActionsCompositeBackend` (`:35-43`). It has a dedicated consumer that bypasses the aggregator already (`tests/mcp_servers/cicd/test_cicd_lifecycle.py:28` imports `cicd_service_init` directly), a documented injection contract (`:4-8`: "The HTTP client is injected by the caller (the server's lifespan owns it), so this factory never creates one and has no shutdown path of its own"), and its behavior is locked by `test_cicd_lifecycle.py:97,119,131,144`, which asserts client injection, the no-token warning, and config-token precedence. Folding it into `cicd_service_business.py` (7828 B) would put a factory in the dispatch-handler module and force an import change in the lifecycle test, for no reduction in the number of facts a reader must hold. The 32768 B gate (`tools/check_module_size.py:43`) is not a driver: both files are far below it and `tools/check_module_size_baseline.txt` is 0 bytes.
- `cicd_credential.py` (1060 B) - **not merged.** `resolve_effective_credential()` has two production consumers in different layers (`cicd_server.py:48` for the security posture at `:145,222`, and `cicd_service_init.py:19` for construction), and its precedence matrix is locked by its own module, `tests/mcp_servers/cicd/test_cicd_credential.py:14` (`"Credential matrix for scripts/mcp_servers/cicd/cicd_credential.py (REQ-001, AC-1)"` at `:3`). Merging it into either consumer would make the credential rule reachable from only one of them.
- `__init__.py` (624 B) - **not merged.** Its lazy `__getattr__` alias (`_ALIASES = {"server": "cicd_server"}`, `__getattr__` docstring "Import a submodule alias on first access so importing the package runs no server code.") is a config-isolation mechanism, the same shape as `scripts/mcp_servers/file/__init__.py:4-5`. It is a package entry point, not a consolidation candidate.

## Problem
The aggregator gives one fact two homes. `CiCdService` is importable from `cicd_service_business.py` and from `cicd_service.py`; `GitHubActionsBackend` from `cicd_service_github_actions.py` and from `cicd_service.py`; `build_service` from `cicd_service_init.py` and from `cicd_service.py`. Nothing enforces which one a contributor should use, and today both are used: the server takes `CiCdService` through the aggregator (`:60`) while taking `_GITHUB_API_BASE` from the leaf (`:61`), and two test modules take `GitHubActionsBackend` from the leaf (`test_service_github_actions_composite.py:23`, `test_service_github_actions_error_edges.py:47`) while a third takes it through the aggregator (`test_cicd_mcp_service.py:31`). A rename inside the package therefore has two paths to fix, and half-fixing produces no error - the aggregator keeps both old names importable.

Five of the eight re-exports are dead weight that reads like an API. `_GH_API_VERSION`, `_GITHUB_API_BASE`, `_MAX_JOBS_FOR_LOGS`, `GITHUB_REPO_PARTS_COUNT`, and `CiBackend` are listed in `__all__` with no consumer importing them from there, which advertises the private constants of `cicd_service_defs.py` as a package surface. The same constants are used by four sibling modules through direct imports, so the surface the aggregator advertises is not the one the package uses.

The module also documents itself with names that do not exist. Its "Split layout" block lists `service_defs.py`, `service_init.py`, `service_business.py`, and `service_github_actions.py`; the files are `cicd_service_defs.py`, `cicd_service_init.py`, `cicd_service_business.py`, and `cicd_service_github_actions.py` since `556df5e7f`. A reader following the docstring cannot find the modules it names.

Worse, the layout claim is paired with a false structural claim. `cicd_service_defs.py:6` and `cicd_service_init.py:10` both say the constants and the protocol were extracted "to avoid circular" imports between `service_init` and `service_business`, and `cicd_service_business.py:64` guards an import with `# Import here to avoid circular dependency`. The probe above shows no cycle in the package at either level. That matters beyond wording: `cicd_service_business.py:64`'s comment is the reason a reader would leave a function-local import in place rather than hoisting it, and `cicd_service_business.py` is a module this batch's other items do not otherwise explain.

Finally, the aggregator's own sibling carries a wrong import contract: `cicd_service_business.py:12` states `Import from here:  from mcp_servers.cicd.cicd_service_business import CiCdService, GitHubActionsBackend`, but `cicd_service_business.py` neither defines nor imports `GitHubActionsBackend` (its only `GitHubActionsBackend` occurrence is that docstring line; the class lives at `cicd_service_github_actions.py:149`). With the aggregator deleted, that line becomes the natural place a reader would look for the class, and it would be wrong.

## Reason for Change
This batch reviews the MCP server startup path for places where one fact has several owners, and this is the purest case in `scripts/mcp_servers/cicd`: a module whose entire content is other modules' names. The repository's own stated rule for a split-package import surface is the opposite shape - `scripts/eventbus/README.md:21` "**Rule**: Import each operation from its owning layer module. Do not add re-export stubs." - and `scripts/shared/security/__init__.py:4` records the same decision for a shared package ("import each submodule by its full dotted path; nothing is re-exported here"). The cicd aggregator is the remaining re-export stub in this server family, and `tools/check_compat_shims.py:47` already treats "backward compatibility layer/stub/re-export" as a pattern to catch, so leaving it in place keeps a shape the tooling is written to flag.

## Implementation Intent
1. Retarget the three consumers to the owning modules:
   - `cicd_server.py:60` -> `from mcp_servers.cicd.cicd_service_business import CiCdService` and `from mcp_servers.cicd.cicd_service_init import build_service`. Both leaf paths are already proven in production or tests: `cicd_service_init.py` is imported directly by `tests/mcp_servers/cicd/test_cicd_lifecycle.py:28`, and `CiCdService` is imported directly by nothing today but is what the aggregator itself imports at `cicd_service.py:13`.
   - `tests/mcp_servers/cicd/test_cicd_mcp_service.py:31` -> `cicd_service_business` for `CiCdService`, `cicd_service_github_actions` for `GitHubActionsBackend` (matching `test_service_github_actions_error_edges.py:47`).
   - `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:124` -> `cicd_service_business` for `CiCdService` (matching how `_github_dispatch()` at `:133` imports `GitHubService` from `github_service_dispatch.py`, a leaf).
2. Delete `scripts/mcp_servers/cicd/cicd_service.py` and delete `tools/check_docstrings_baseline.txt:116` in the same commit.
3. Fix the two docstrings that describe the removed layout:
   - `cicd_service_business.py:12` -> `Import from here: from mcp_servers.cicd.cicd_service_business import CiCdService` only. Add the true home of `GitHubActionsBackend` (`cicd_service_github_actions.py`) as a pointer, not as an import line.
   - `cicd_service_defs.py:3-6` - state what the module owns (constants, `CiBackend` protocol, `build_auth_headers`) and drop the circular-dependency claim, or replace it with the actual reason if the owner supplies one (`不明`, see Open questions).
   - `cicd_service_init.py:10` - same treatment.
4. In `cicd_service_github_actions.py`, keep `_GH_API_VERSION`, `_GITHUB_API_BASE`, `_MAX_JOBS_FOR_LOGS`, `GITHUB_REPO_PARTS_COUNT` private to `cicd_service_defs.py` as they are today: nothing becomes public because the aggregator disappears.
5. Keep `cicd_service_business.py:65`'s function-local import and the composite's function-local imports (`cicd_service_github_actions_composite.py:29-31`, `:47`) exactly as they are; this issue removes the comment's false justification (`:64`), not the import placement. Hoisting them is a separate decision with startup-cost consequences (see Out of scope).

Alternative if the owner wants to keep a facade: keep `cicd_service.py` and reduce it to the two names production actually imports (`CiCdService`, `build_service`), dropping the five dead re-exports and the `__all__` entries for them. Record which option was taken; do not leave the eight-name `__all__` in place.

## Target Files or Areas
- `scripts/mcp_servers/cicd/cicd_service.py` (deleted, or reduced under the alternative)
- `scripts/mcp_servers/cicd/cicd_server.py` (`:60`)
- `scripts/mcp_servers/cicd/cicd_service_business.py` (`:12` docstring, `:64` comment)
- `scripts/mcp_servers/cicd/cicd_service_defs.py` (`:3-6` docstring)
- `scripts/mcp_servers/cicd/cicd_service_init.py` (`:10` docstring)
- `tests/mcp_servers/cicd/test_cicd_mcp_service.py` (`:31`)
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` (`:124`)
- `tools/check_docstrings_baseline.txt` (`:116`)

## Required Changes
- `rg -n "cicd_service import" scripts tests -g '!__pycache__'` reports no match, and `scripts/mcp_servers/cicd/cicd_service.py` does not exist.
- `rg -n "circular" scripts/mcp_servers/cicd` reports no match unless the owner supplies a real dependency the probe missed, in which case the surviving claim must name the two modules and the edge.
- `cicd_service_business.py`'s docstring no longer advertises `GitHubActionsBackend` as importable from it.
- `tools/check_docstrings_baseline.txt` has no line for `mcp_servers/cicd/cicd_service.py`, and no new baseline line is added.

## Constraints
- No behavior change. `CiCdService`, `build_service`, `GitHubActionsBackend`, and the constants keep their current definitions, signatures, and module of definition; only import paths change.
- Import order inside each edited module must stay ruff-isort-clean: `cicd_server.py` orders `mcp_servers.cicd.*` imports alphabetically (`cicd_credential` `:48`, `cicd_models` `:49`, `cicd_service` `:60`, `cicd_service_defs` `:61`, `cicd_service_github_actions` `:62`, `cicd_service_guards` `:66`, `cicd_tools` `:71`, `exception_handlers` `:72`). Replacing `:60` with two imports must keep `cicd_service_business` and `cicd_service_init` in that alphabetical run, or `uv run ruff check scripts` reports `I001`.
- Do not change `scripts/mcp_servers/cicd/__init__.py` (`_ALIASES`, `__getattr__`): the package import stays free of server code, and `cicd_server.py` is reached through the `server` alias by the launcher.
- Do not touch the cicd exception handlers or the `cast(...)` in the cicd server's app wiring while editing this package: they belong to `issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`-adjacent handler work and `issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md` (`cicd_server.py:238` is one of the ten cast sites). Keep them in separate commits so a routing regression is separable from an import regression.
- Docstring and baseline edits must be one commit. `tools/check_docstrings.py` currently fails on pre-existing stale baseline entries (`tools/check_docstrings_baseline.txt:13-15`, `:219-232`), so verify this issue's own entry is gone rather than expecting the whole checker to be green; a new stale entry for `cicd_service.py` would be a new failure on top of the known ones.
- Keep `cicd_service_defs.py`'s security note intact: `build_auth_headers()` (`:72`) documents at `:75` that you "NEVER pass the return value to any logger - it contains the Bearer token." That is the reason the token-carrying headers are not re-exported anywhere; do not widen that function's reach while removing the aggregator. `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` and `test_cicd_mcp_service.py:703,717` lock token handling.
- `tests/mcp_servers/cicd/test_cicd_server_endpoints.py:16` states that coverage of `(CiCdService, CicdConfig, GitHubActionsBackend)` is owned by `test_cicd_mcp_service.py`; keep that split intact - only change the import line, not which module tests what.

## Acceptance Criteria
- `rg -n "cicd_service import" scripts tests -g '!__pycache__'` reports no match; `rg -n "cicd_service_business|cicd_service_init" scripts/mcp_servers/cicd/cicd_server.py` reports the two new imports.
- `rg -c "circular" scripts/mcp_servers/cicd` reports 0, or only a claim that names a real edge.
- `uv run pytest tests/mcp_servers/cicd` is green with no test body edited (imports only).
- `uv run ruff check scripts` and `uv run mypy scripts` are clean, with no new suppression and no removed suppression (compare against the pre-change count; `c5db14c53` dropped four `type: ignore` suppressions in this package, so a new one here is a regression).
- `uv run python tools/check_module_size.py` reports ALL OK; `uv run python tools/check_docstrings.py` reports no finding whose path is `mcp_servers/cicd/*` other than the pre-existing `missing separator` entries listed in Background.
- `PYTHONPATH=scripts uv run lint-imports` stays 10 kept / 0 broken. The new edges are `mcp_servers.cicd.cicd_server -> mcp_servers.cicd.cicd_service_business` and `... -> mcp_servers.cicd.cicd_service_init`, both inside the `cicd` sub-package; `.importlinter` carries no `mcp_servers`-internal contract for `cicd` (its `mcp_servers` contracts are cross-package, e.g. `mcp_servers-no-agent`), so nothing breaks, and nothing protects these edges either - which is why the import lines must be checked by the acceptance grep above rather than by the linter.
- `uv run python /tmp/opencode/cicd_import_graph.py`-equivalent probe (re-run or re-derived) still reports `module-level cycles: none`.

## Testing Expectations
- Run `uv run pytest tests/mcp_servers/cicd -q` before editing to record the baseline count, then after each import retarget. The four modules that lock this package's behavior are `test_cicd_mcp_service.py` (guards, backend HTTP, `__repr__` masking), `test_cicd_lifecycle.py` (client injection, credential precedence), `test_cicd_credential.py` (precedence matrix), and `test_service_github_actions_composite.py` (delegation routing); none of them should need a body change.
- Run `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` explicitly: it is registered in `registry/manifests/invariant_coverage.yaml:114` and it builds the cicd dispatch table through the import being removed (`:124`), so it is the test that fails first if the retarget is wrong.
- Run `uv run python -c "import mcp_servers.cicd.cicd_server"` with `PYTHONPATH=scripts` to confirm importing the server still reaches the service layer through the new paths, and `uv run python -c "import mcp_servers.cicd"` to confirm the package import still runs no server code (the `__init__.py:13-19` `__getattr__` contract).
- Then `uv run pytest tests/mcp_servers`, then full `uv run pytest`.
- No new test is needed: no test asserts that the aggregator exists, and adding one would test the removed module's existence rather than behavior. If the owner chooses the alternative (keep a two-name facade), add one test that the facade exports exactly what production imports, so the facade cannot silently regain a wide `__all__`.

## Documentation Impact
None required. `rg -n "cicd_service\.py" docs registry` reports no match, and the three documents that describe this package's internals already name the leaf modules (`mcp_04_03:76,85`, `mcp_05_01:149`), so deleting the aggregator brings the code closer to the documents rather than away from them. If a `docs/22_mcp/` file is edited anyway (for example to record where `GitHubActionsBackend` lives), run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for each edited document (`rules/tool-gates.md`), and run `uv run python tools/run_validation_gates.py` before finishing because `scripts/`, `tests/`, and `tools/` all change.

## Out of Scope
- Removing the function-local imports in `cicd_service_business.py:65`, `cicd_service_init.py:35`, and `cicd_service_github_actions_composite.py:29-31,47`. The probe shows they are not cycle guards, but hoisting them changes when `GitHubActionsCompositeBackend` and the two backends are constructed at import time, which interacts with config isolation (`file/__init__.py:4-5` rationale) and startup cost. That is a separate decision with its own risk profile.
- Whether `cicd_service_defs.py` should be renamed or merged with `cicd_models.py` (20262 B, already far above the 2 KB trigger). Constants and the `CiBackend` protocol are its stated content (`:4-6`) and four modules import them.
- The 2 KB candidates judged above: `cicd_service_init.py` (1395 B), `cicd_credential.py` (1060 B), `__init__.py` (624 B). Reasons are recorded in Background; a later issue may disagree, but the recorded reasons should be addressed, not re-derived.
- Whether `cicd_service_business.py` should also become the only place the cicd server names the service class. `cicd_server.py` uses `CiCdService` for typing as well as construction - the module-level `_service: CiCdService | None = None` at `:101` and `def _require_service() -> CiCdService` at `:255`, with construction happening once through the factory at `:220` - so the direct `CiCdService` import is load-bearing and this issue keeps it; whether it should come from `cicd_service_business` (this issue's choice) or from a package-level surface is the open design question.
- Renaming any `cicd_*` module, and the general question of whether the `cicd_` module prefix (`556df5e7f`) should be shortened now that the package name carries it.
- The cicd server's `cast(...)` at `cicd_server.py:238` and its exception-handler registration (`exception_handlers.py`, `cicd_server.py:72`).

## Dependencies
- Edits `scripts/mcp_servers/cicd/cicd_server.py` (`:60`), which `mcpsrvrev011` also edits (the `cast(_FastAPIApp, app)` at `cicd_server.py:238`) and `mcpsrvrev015` also edits (the `/opt/llm/logs/cicd-mcp.log` literal at `cicd_server.py:94`). Run the three sequentially and in separate commits; a startup failure caused by a missing import must not be entangled with an auth-middleware or logging change in the same module.
- `tools/check_docstrings_baseline.txt` is edited by `mcpsrvrev005` (`:159`), `mcpsrvrev006` (`:150`), `mcpsrvrev007` (`:160-163`), `mcpsrvrev016` (`:126,135`), and this issue (`:116`). Each removes distinct lines, so the commits must not be squashed together: a partial revert of one item would restore a module while leaving its baseline line deleted, which `check_docstrings.py` reports as a new finding.
- Touches `cicd_service_business.py`, `cicd_service_defs.py`, and `cicd_service_init.py`; no other item in this batch edits them.
- Independent of `mcpsrvrev016` (the `file/` formatter modules) and `mcpsrvrev014` (the mdq index modules).
- Deleting the module requires no registry, config, or docs change (see Documentation Impact), so it has no ordering dependency on this batch's docs items.

## Unresolved Questions
- Needs confirmation: whether `cicd_service.py` is an intentional stable import surface for the cicd service layer that the owner wants to keep. Its docstring calls it an "Aggregation module", but production bypasses it for six of eight names and no document or registry entry names it (`不明` intended import surface; the repository's written rule for the eventbus package, `scripts/eventbus/README.md:21`, says the opposite).
- Needs confirmation: the real reason `cicd_service_defs.py` exists, if any. The probe finds no cycle, and the constants plus `CiBackend` could live in `cicd_service_business.py` or `cicd_models.py`. If the answer is "it is the shared vocabulary leaf so the four backend modules do not import each other", write that instead of the circular-dependency claim (`不明` intended reason).
- Needs confirmation: whether the five dead re-exports were reserved for a future consumer (for example a second CI backend implementing `CiBackend`, which `cicd_service_defs.py:33-36` invites: "Implement this Protocol to add support for GitLab CI, Jenkins, etc."). If so, `CiBackend` arguably belongs in a documented extension surface rather than in a pass-through module (`不明` whether an external extension path is planned).
- Needs confirmation: whether `tools/check_docstrings_baseline.txt:116`'s `empty description` finding for this module indicates the module docstring shape is itself the problem worth fixing (the same checker reports `missing separator` for the other eleven cicd modules), i.e. whether a broader docstring-shape task should absorb this line rather than having it deleted with the file (`不明` intended baseline policy).
- Needs confirmation: whether `tests/mcp_servers/cicd/test_cicd_mcp_service.py:2`'s docstring - "Unit tests for mcp/cicd/service.py: CiCdService guards and GitHubActionsBackend." - should be corrected in the same commit. It names a path (`mcp/cicd/service.py`) that has not existed since `ca6b7bfeb`/`556df5e7f`, and it is the only test docstring in the package pointing at the aggregator-era layout (`不明` whether stale test docstrings are fixed by the same issue that changes the import).

## AI Implementation Instruction
Retarget `cicd_server.py:60` to `cicd_service_business` and `cicd_service_init`, retarget `test_cicd_mcp_service.py:31` to `cicd_service_business` and `cicd_service_github_actions`, retarget `test_tool_server_layer_consistency.py:124` to `cicd_service_business`, then delete `cicd_service.py` together with `tools/check_docstrings_baseline.txt:116`. Correct `cicd_service_business.py:12` and the two "circular dependency" docstring claims (`cicd_service_defs.py:6`, `cicd_service_init.py:10`) and the `:64` comment. Change no test body and no function definition; if any test body must change, stop and report, because that means the retarget altered behavior.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174017
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/cicd/cicd_service_business.py`, `scripts/mcp_servers/cicd/cicd_service_defs.py`, `scripts/mcp_servers/cicd/cicd_service_init.py`, `tests/mcp_servers/cicd/test_cicd_mcp_service.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tools/check_docstrings_baseline.txt`
