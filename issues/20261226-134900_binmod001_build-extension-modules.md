# Build the first-party packages as Nuitka extension modules

## Priority
Medium

## Summary
Add a build that compiles each first-party package under `scripts/` into one Nuitka extension module (`--module`), plus one entry dispatcher that replaces the three generated launchers. Third-party packages are not compiled. The new build runs beside the current onefile builds; production does not change in this issue.

## Background
- The production artifacts are Nuitka onefile binaries: `deploy/build_binaries.sh` builds the agent and a ten-server MCP multi-main artifact, and `deploy/build_eventbus_binary.sh` and `deploy/build_llmctl_binary.sh` build two more (`Explicit in code`: `--onefile` in each script's Nuitka arguments).
- Each onefile build compiles every third-party pure-Python module it follows into C. A Nuitka report without C compilation counted 1,439 compiled modules for one artifact holding all four programs, of which 484 are first-party (`Operationally observed` 2026-12-26: `nuitka --onefile --generate-c-only --report=...` with the four launchers as `--main`, slim build venv).
- One onefile build measured: the Event Bus took 1,410 s (`Operationally observed` 2026-12-26, `deploy/build_eventbus_binary.sh`). The other three artifacts are built the same way (`Strongly implied by code`).
- Prototype on the deploy host (`Operationally observed` 2026-12-26; cold, `CCACHE_DISABLE=1`, `--jobs=4`): `nuitka --module scripts/<pkg> --include-package=<pkg>` built all seven packages (`agent`, `audit_store`, `db`, `eventbus`, `mcp_servers`, `rag`, `shared`) in 497 s in total, about 35 MB of `.so`. With only the `.so` files and the build venv on `sys.path` (no `scripts/`), `agent.repl`, `eventbus.app`, `db.schema_gate`, `db.create_schema`, `audit_store.writer_main`, `rag.pipeline`, and `shared.toml_get` imported, and the file-read MCP server started and answered HTTP requests.
- Alternatives measured on `scripts/shared` (71 modules) and rejected: Cython 3.3.2 could not parse 6 of 68 modules (PEP 695 generics and PEP 758 `except A, B:`; 31 of 463 first-party modules overall); mypyc 2.1.0 rejected 6 of 71 modules, and 14 of the 65 it compiled failed to import (for example `@runtime_checkable` on a compiled Protocol). Nuitka `--module` compiled and imported all 71.
- The launcher code exists only as generated text (`Explicit in code`): `gen_launcher` in `deploy/build_binaries.sh` (MCP: `ConfigLoader.restrict_to(<config>)`, then `<Server>().run_http()`; agent: `agent.repl.main`), a heredoc in `deploy/build_eventbus_binary.sh` (`eventbus.app._main`), and the `LAUNCHER_PY` heredoc of `deploy/build_llmctl_binary.sh` with 14 module entries (`awk '/<<.?LAUNCHER_PY/,/^LAUNCHER_PY/' deploy/build_llmctl_binary.sh | grep -cE '^\s+"[a-z_]+\.[a-z_.]+":'`).

## Problem
Each onefile build recompiles all followed third-party code, so every deploy that touches `scripts/` pays for compiling code that did not change, and the launcher dispatch logic lives in shell heredocs that no unit test imports.

## Reason for Change
This build is the prerequisite of the runtime layout in issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md and of the cutover in issues/20261226-134903_binmod004_retire-onefile-binaries.md, which removes the per-process tmpfs extraction. Build time alone is not time-critical.

## Implementation Intent
- One extension module per first-party top-level package, built with Nuitka `--module` and `--include-package`, from the slim build venv (runtime dependencies plus the `build` group, exact sync), as the current build scripts prepare it.
- Third-party packages are neither followed nor compiled; the runtime venv of issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md provides them.
- One entry dispatcher, written as first-party Python code with unit tests, maps an invoked program name (`agent`, `mcp_<server>`, `eventbus`, `llmctl`) to the behavior of today's launchers: for an MCP name, the config restriction is applied before the server module is imported; `llmctl <module> [args]` keeps its dispatch and `ConfigLoader.restrict_to` handling. It becomes the single source of the name-to-entry table that the three scripts generate today.
- The dispatcher's location must respect the `.importlinter` layer contracts; a new top-level package above the existing layers is the expected shape (decided in the Plan).
- The build records per-package build info (source commit, dirty flag, checksum), as `tools/manage_binaries.py write-info` does for a binary, so issues/20261226-134902_binmod003_manage-module-artifacts.md can judge freshness per package.
- Packages build independently, so a change rebuilds only the affected packages.

## Target Files or Areas
- A new module build script under `deploy/` (name decided in the Plan)
- A new entry dispatcher package under `scripts/` (name decided in the Plan)
- `.importlinter`
- New tests under `tests/` for the build script and the dispatcher
- `pyproject.toml`: Unknown (only if tooling must list the new package)

## Required Changes
- Add the module build script: one `--module` build per package into a staging directory, per-package build info, and a smoke check that imports every entry target from the staged `.so` files with the repository `scripts/` off `sys.path`.
- Add the entry dispatcher with the name table held today by the three generated launchers.
- Register the dispatcher package in `.importlinter`.
- Add tests: every MCP name of the `ENTRIES` table in `deploy/build_binaries.sh` and of `config/agent.toml` maps to its server, every `llmctl` module of today's table dispatches, and the build script runs against a stubbed `uv`/Nuitka.

## Constraints
- First-party source keeps its Python 3.14 syntax; no rewrite to suit a compiler.
- Use the Nuitka version pinned in the `build` group of `pyproject.toml`.
- Build from the slim build venv, never from the development venv: `uv run` does not remove extra packages (observed 2026-12-26, a report run on a venv that `uv run` had re-synced with the dev group included `mypy` and `pygments`).
- The deploy host has 3.7 GB of RAM (`Operationally observed`, `free -m`); parallel package builds must fit in it.

## Acceptance Criteria
- The build script produces one `.so` per first-party package in a staging directory and exits 0.
- Its smoke check imports every entry target of the dispatcher table with the repository `scripts/` absent from `sys.path`.
- A cold build of all packages on the deploy host completes, and the build output records its wall time (prototype: 497 s).
- After a change in one package, a rebuild compiles only that package.
- The dispatcher tests pass and cover every program name in use today.
- `uv run python tools/run_validation_gates.py` reports no `Fail` (ruff, mypy, and lint-imports included).

## Testing Expectations
- Unit tests for the dispatcher: the name table, an unknown name, `llmctl` argument handling, and the config restriction applied before the server import.
- Script tests with a stubbed `uv`/Nuitka in the style of `tests/tools/test_build_binaries_script.py`.
- Manual: one real build on the deploy host, including the smoke check.

## Documentation Impact
None in this issue. The deployment documents change in issues/20261226-134903_binmod004_retire-onefile-binaries.md when the build is put into use.

## Out of Scope
- Production: the onefile build scripts, `deploy/deploy.sh`, and the running services stay as they are.
- The launcher stub and the runtime venv (issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md); artifact placement, swap, and freshness (issues/20261226-134902_binmod003_manage-module-artifacts.md).
- Compiling third-party packages; Cython or mypyc builds.

## Dependencies
- Blocks issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md, issues/20261226-134902_binmod003_manage-module-artifacts.md, and issues/20261226-134903_binmod004_retire-onefile-binaries.md.
- `issues/20261226-113129_flowfix003_deploy-completion-check.md` completes a deployment of the current onefile layout; it does not block this issue.

## Unresolved Questions
- `Needs confirmation`: the name and location of the entry dispatcher package, and whether `llmctl` keeps its `llmctl <module> [args]` form.
- `Needs confirmation`: whether the pydantic models and FastAPI routes of every MCP server behave the same when compiled as modules; the prototype started one server only.
- `Needs confirmation`: build time with a warm ccache and with more than four jobs.

## AI Implementation Instruction
- Do not change the onefile build scripts, `deploy/deploy.sh`, or anything under `/opt/llm`.
- Read the three generated launchers before writing the dispatcher table, and keep its behavior identical to them.
- Do not rewrite first-party source to suit the compiler; if a module fails to compile, stop and report it.
- Report the open question about the dispatcher package before choosing its name.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-134900
- **Related target files**: a new module build script under `deploy/`, a new entry dispatcher package under `scripts/`, `.importlinter`, new tests under `tests/`
