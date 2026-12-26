## Goal
- Build each first-party package under `scripts/` as one Nuitka extension module, compiling no third-party code, so that a rebuild compiles only the first-party packages that changed.
- Add one tested entry dispatcher package, which binmod004 puts in place of the three generated launchers, that maps every program name in use today (`agent`, `eventbus`, the ten `mcp_<server>`, `llmctl`) to the same behavior.
- Production is unchanged: the onefile builds and `deploy/deploy.sh` stay as they are until the cutover (binmod004).

## Priority
Medium

## Scope
- **In-Scope**: the entry dispatcher package `scripts/entrypoints/` (program table, `llmctl` table, dispatch and import check); its registration in `.importlinter`; the module build script `deploy/build_modules.sh` (one `--module` build per package from the slim build venv, per-package build info, incremental skip, smoke check, wall-time report); tests for both.
- **Out-of-Scope**: the onefile build scripts (`deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`), `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm`; the launcher stub and the runtime venv (binmod002); placement, swap, rollback, and freshness of the module set (binmod003); compiling third-party packages; Cython or mypyc builds.
- **Dependencies**: no Plan or Issue blocks this Plan. It blocks binmod002, binmod003, and binmod004, whose Plans record that dependency. flowfix003 (complete one binary-only deployment) changes the onefile deploy order and does not block this Plan.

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
This build is the prerequisite of the runtime layout of binmod002 (launcher stub and runtime venv) and of the cutover of binmod004, which removes the per-process tmpfs extraction of the onefile binaries. Build time alone is not time-critical.

## Implementation Intent
- One extension module per first-party top-level package, built with Nuitka `--module` and `--include-package` from the slim build venv (runtime dependencies plus the `build` group, exact sync), as the existing build scripts prepare it. Third-party packages are neither followed nor compiled; the runtime venv of binmod002 provides them.
- One entry dispatcher package, plain first-party Python with unit tests, holds the name-to-entry table that the three build scripts generate today, with identical behavior. It is the top import layer: it imports the other packages and nothing imports it.
- The build records per-package build info through the existing `tools/manage_binaries.py write-info`, and a per-package source stamp that lets an unchanged package be skipped.
- Packages build independently; the smoke check runs the dispatcher's import check against the staged modules with the repository `scripts/` off `sys.path`.

## Requirements
- `REQ-001`: A dispatcher package `entrypoints` maps every program name in use today to the behavior of today's generated launchers: `agent` runs `agent.repl.main`; `eventbus` runs `eventbus.app._main`; each `mcp_<server>` applies `ConfigLoader.restrict_to(<its config>)` before importing its server module, then runs `<Server>().run_http()`; `llmctl <module> [args]` keeps its 14-entry table, its per-entry config restriction, `--list`, `--check-imports`, and its exit codes.
- `REQ-002`: The dispatcher exposes one entry function taking the program name and its arguments and returning an exit code, and an import check that imports every entry target of both tables; an unknown program name exits 2 with a message on stderr.
- `REQ-003`: `.importlinter` lists `entrypoints` as a root package, and a forbidden contract keeps every other first-party package from importing it.
- `REQ-004`: `deploy/build_modules.sh` builds each first-party package found under `scripts/` as a Nuitka extension module into a staging directory, from the slim build venv, writes each module's build info with `tools/manage_binaries.py write-info`, and prints the build's wall time.
- `REQ-005`: The build skips a package whose source tree is unchanged and clean since its recorded build, rebuilds it when the tree changed or is dirty, and rebuilds every package with `--force`.
- `REQ-006`: After building, the script runs the dispatcher's import check from the staged modules in an isolated interpreter with the repository `scripts/` absent from `sys.path`, and exits non-zero when it fails.
- `REQ-007`: Changed lines under `scripts/` reach the diff-cover threshold of `rules/toolchain.md` section 7 (90%).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/entrypoints/__init__.py` | Create the new package `entrypoints` (new package directory `scripts/entrypoints/`) with its module docstring only. | The dispatcher needs its own top-level package above every existing layer. | `REQ-001`, `REQ-003` / `AC-1`, `AC-5` | Seven packages under `scripts/` today (`for d in scripts/*/; do [ -f $d/__init__.py ]`); `[tool.setuptools.packages.find] where = ["scripts"]` in `pyproject.toml` picks up a new package; no `scripts/entrypoints` exists (checked in Step 3) | `tests/entrypoints/test_entrypoints_dispatch.py` | Verified |
| `scripts/entrypoints/programs.py` | Create the program table for `agent`, `eventbus`, and the ten `mcp_<server>` names with the function that runs one entry. | Holds the behavior that `gen_launcher` of `deploy/build_binaries.sh` and the heredoc of `deploy/build_eventbus_binary.sh` generate today. | `REQ-001` / `AC-1`, `AC-2` | `gen_launcher` and `ConfigLoader.restrict_to("${cfg}")` then `${cls}().run_http()` in `deploy/build_binaries.sh`; ten `ENTRIES` rows `module:name:Class:config`; `from ${MODULE} import _main` with `MODULE="eventbus.app"` in `deploy/build_eventbus_binary.sh`; `def main() -> None` in `scripts/agent/repl.py`; `def run_http(self) -> None` in `scripts/mcp_servers/server.py`; all ten classes found in their modules (checked in Step 3) | `tests/entrypoints/test_entrypoints_programs.py` | Verified |
| `scripts/entrypoints/llmctl.py` | Create the `llmctl` command table with its config restrictions, `--list`, `--check-imports`, and exit codes. | Holds the behavior of the `LAUNCHER_PY` heredoc of `deploy/build_llmctl_binary.sh`. | `REQ-001` / `AC-1`, `AC-3` | `LAUNCHER_PY` heredoc in `deploy/build_llmctl_binary.sh`: 14 entries, six restricted entries: `_restrict("audit_writer.toml")` for `audit_store.writer_main`, `_restrict("agent.toml")` for `db.schema_gate` and `db.archive_dir`, `_restrict("crawler.toml")`, `_restrict("chunk_splitter.toml")`, and `_restrict("ingester.toml")` for the three `rag.ingestion` modules (checked again in Step 3a of plan-to-implementation-procedure), `main()` with `--list`, `--check-imports`, unknown module exit 2; entry functions `main`/`cli_main` found in the 14 modules (checked in Step 3) | `tests/entrypoints/test_entrypoints_llmctl.py` | Verified |
| `scripts/entrypoints/dispatch.py` | Create the single entry function (program name plus arguments to exit code) and the import check over both tables. | The launcher stub of binmod002 and the build smoke check need one callable entry and one import check. | `REQ-002` / `AC-3`, `AC-4` | No such module exists; `_check_imports` of the `LAUNCHER_PY` heredoc in `deploy/build_llmctl_binary.sh` is the existing import-check pattern (checked in Step 3) | `tests/entrypoints/test_entrypoints_dispatch.py` | Verified |
| `tests/entrypoints/test_entrypoints_programs.py` | Create tests that the program table matches the `ENTRIES` rows of `deploy/build_binaries.sh` and the commands of `config/agent.toml`, and that the config restriction precedes the server import. | Pins `REQ-001` for the program names while the generated launchers still exist. | `REQ-001` / `AC-1`, `AC-2` | Ten `ENTRIES` rows in `deploy/build_binaries.sh`; `cmd = ["/opt/llm/bin/mcp_<server>"]` rows in `config/agent.toml`; no test module of this name exists (`rg --files tests`) (checked in Step 3) | itself | Verified |
| `tests/entrypoints/test_entrypoints_llmctl.py` | Create tests that the `llmctl` table matches the `LAUNCHER_PY` table and that `--list`, `--check-imports`, an unknown module, and argument passing behave as today. | Pins `REQ-001` for `llmctl`. | `REQ-001` / `AC-1`, `AC-3` | 14 entries of the `LAUNCHER_PY` heredoc in `deploy/build_llmctl_binary.sh` (`awk` count 14) (checked in Step 3) | itself | Verified |
| `tests/entrypoints/test_entrypoints_dispatch.py` | Create tests for the entry function (known names, unknown name exit 2) and the import check. | Pins `REQ-002`. | `REQ-002` / `AC-3`, `AC-4` | `tests/` is outside the classified taxonomy areas (`tests/agent`, `tests/shared`) of `tools/check_test_taxonomy.py`, so no marker is required (checked in Step 3) | itself | Verified |
| `.importlinter` | Add `entrypoints` to `root_packages` and add a forbidden contract that no other root package imports `entrypoints`. | The dispatcher imports every layer, so it must be declared as the top layer. | `REQ-003` / `AC-5` | `root_packages` lists the seven packages; ten contracts, `PYTHONPATH=scripts uv run lint-imports`: `Contracts: 10 kept, 0 broken` (checked in Step 3) | `tests/entrypoints/test_entrypoints_dispatch.py` | Verified |
| `deploy/build_modules.sh` | Create the module build script: slim venv sync, one `--module` build per package into a staging directory, `write-info`, source stamps with incremental skip and `--force`, smoke check, wall time. | No script builds extension modules today. | `REQ-004`, `REQ-005`, `REQ-006` / `AC-6`, `AC-7`, `AC-8` | Slim venv block `uv sync --frozen --no-dev --group build` and `export UV_NO_DEV` in `deploy/build_binaries.sh`; `write_info(binary, module, repo)` in `tools/manage_binaries.py` writes `<binary>.build-info.json` without a name check; `nuitka[onefile]==4.2.2` in the `build` group of `pyproject.toml` (checked in Step 3) | `tests/deploy/test_build_modules_script.py` | Verified |
| `tests/deploy/test_build_modules_script.py` | Create script tests that run `deploy/build_modules.sh` against a stubbed `uv` and Nuitka. | Pins `REQ-004` to `REQ-006` without a real build. | `REQ-004`, `REQ-005`, `REQ-006` / `AC-6`, `AC-7`, `AC-8` | Stub pattern `_STUB_UV` and `_run_build` in `tests/tools/test_build_binaries_script.py`; `tests/deploy` is in the mypy `files` of `pyproject.toml` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/build_binaries.sh` | `ENTRIES`, `gen_launcher`, the slim venv block, Nuitka command resolution, and ccache handling are the behavior and patterns to mirror; it stays unchanged. | `scripts/entrypoints/programs.py`, `deploy/build_modules.sh` |
| `deploy/build_eventbus_binary.sh` | The Event Bus launcher (`eventbus.app._main`); stays unchanged. | `scripts/entrypoints/programs.py` |
| `deploy/build_llmctl_binary.sh` | The `LAUNCHER_PY` table and `main()` behavior to reproduce; stays unchanged. | `scripts/entrypoints/llmctl.py` |
| `tools/manage_binaries.py` | `write-info` is called per module; the tool stays unchanged here (binmod003 extends it). | `deploy/build_modules.sh` |
| `config/agent.toml` | The `mcp_<server>` commands the program table must cover. | `tests/entrypoints/test_entrypoints_programs.py` |
| `scripts/shared/config_loader.py` | `ConfigLoader.restrict_to` semantics used before each server import. | `scripts/entrypoints/programs.py`, `scripts/entrypoints/llmctl.py` |
| `tests/tools/test_build_binaries_script.py` | The stubbed `uv`/Nuitka pattern for script tests. | `tests/deploy/test_build_modules_script.py` |
| `pyproject.toml` | Nuitka pin of the `build` group, package discovery, mypy `files`; not changed. | `deploy/build_modules.sh`, `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The dispatcher tests pass and cover every program name in use today: `agent`, `eventbus`, the ten `mcp_<server>` names of the `ENTRIES` rows in `deploy/build_binaries.sh` (equal to the `/opt/llm/bin/mcp_<server>` commands of `config/agent.toml`), and the 14 `llmctl` modules of `deploy/build_llmctl_binary.sh`; each table is compared with its source by the tests.
- `AC-2` (`REQ-001`): For each `mcp_<server>` name and each restricted `llmctl` module, a test shows that `ConfigLoader.restrict_to` is called with the expected config before the target module is imported.
- `AC-3` (`REQ-001`, `REQ-002`): `llmctl` tests show `--list`, `-h`, and `--help` print the sorted table (exit 0 with an argument, 2 without), `--check-imports` prints `llmctl: N modules import cleanly`, an unknown module exits 2, a handler returning `None` exits 0, and the module receives `sys.argv` without the program name.
- `AC-4` (`REQ-002`): The entry function returns the target's exit code for a known program name and exits 2 with a stderr message for an unknown one; the import check imports every target of both tables in the development tree.
- `AC-5` (`REQ-003`): `PYTHONPATH=scripts uv run lint-imports` keeps every contract, including the new one that forbids the other seven root packages from importing `entrypoints`.
- `AC-6` (`REQ-004`): The script tests show one build per package found under `scripts/`, outputs only in the staging directory, one build info file per module, and a wall-time line; one real cold build on the deploy host produces one `.so` per package (eight) and exits 0, and its wall time is recorded in the Plan's Execution Status notes (prototype of seven packages: 497 s).
- `AC-7` (`REQ-005`): The script tests show that a second run builds nothing, a change in one package rebuilds only that package, a dirty tree rebuilds, and `--force` rebuilds all; on the deploy host, a rebuild after editing one package compiles only that package.
- `AC-8` (`REQ-006`): A script test shows a failing import makes the script exit non-zero; on the deploy host the smoke check passes, and it asserts every imported first-party package was loaded from the staging directory, not from the repository `scripts/`.
- `AC-9` (`REQ-007`): `diff-cover` on changed `scripts/` lines reports at least 90%, `uv run python tools/run_validation_gates.py` reports no `Fail`, and the full test suite shows no new failure against `tools/known_test_failures_baseline.txt`.

## Tests
- `REQ-001`: `tests/entrypoints/test_entrypoints_programs.py` parses the `ENTRIES` rows of `deploy/build_binaries.sh` and the `cmd` rows of `config/agent.toml` and compares them with the program table; it runs one MCP entry with `ConfigLoader.restrict_to` and the server class replaced by recorders and checks the order (restrict, import, `run_http`); it runs `agent` and `eventbus` with their targets replaced.
- `REQ-001`: `tests/entrypoints/test_entrypoints_llmctl.py` parses the `LAUNCHER_PY` table of `deploy/build_llmctl_binary.sh` and compares it with the `llmctl` table, including the restricted configs; it covers `--list`/`-h`/`--help` with and without an argument, `--check-imports`, an unknown module, a `None` handler result, an integer result, and argument passing.
- `REQ-002`, `REQ-003`: `tests/entrypoints/test_entrypoints_dispatch.py` covers a known name, an unknown name (exit 2, stderr), and the import check (all targets import in the development tree; a failing target is reported with its name and a non-zero result).
- `REQ-004` to `REQ-006`: `tests/deploy/test_build_modules_script.py` runs `deploy/build_modules.sh` with stubbed `uv` and Nuitka (the `_STUB_UV` pattern of `tests/tools/test_build_binaries_script.py`) on a temporary package tree: one build per package, staging-only output, build info written, wall-time line, skip of unchanged packages, rebuild of a changed or dirty package, `--force`, a failing build stops with non-zero, a failing smoke import exits non-zero, a package loaded from outside the staging directory fails the smoke check, the slim venv sync runs before Nuitka is resolved, and a staging path under `/opt/llm` is refused.
- Manual (`REQ-004` to `REQ-006`): one real cold build and one incremental rebuild on the deploy host.

## Documentation Impact
N/A: the Issue states no document changes here; the deployment document (`docs/00_index.md` task table: "Deployment / env setup") is updated by binmod004 when the module build is put into use. The new script carries its usage in its header comment, as the existing build scripts do.

## Assumptions
- `entrypoints` is built and staged as a module like the other packages, so the staged set holds eight modules; binmod002's stub calls its entry function.
- Packages are built one after another, each with `--jobs` (default: CPU threads, overridable), because the deploy host has 3.7 GB of RAM and the prototype ran each package alone.
- The per-package source stamp is the git tree id of `scripts/<pkg>` at `HEAD` plus a dirty flag from `git status --porcelain -- scripts/<pkg>`; a dirty package always rebuilds. The Nuitka version and the `uv.lock` hash are part of the stamp, so a toolchain change rebuilds everything.
- `tools/manage_binaries.py write-info` accepts a `.so` path and any module name without change (`write_info(binary, module, repo)` does no name check).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The dispatcher package name and location (proposed: `scripts/entrypoints/`) and the `llmctl` form (proposed: unchanged `llmctl <module> [args]`). The Issue says to report this question before choosing. | The user's confirmation of the proposed name and form. | Resolved 2026-12-26: the user confirmed `scripts/entrypoints/` and the unchanged `llmctl <module> [args]` form; Design D1 and D3 record the decision. | False |
| UNK-02 | Whether the pydantic models and FastAPI routes of all ten MCP servers behave the same when compiled as modules; the prototype started only the file-read server. | A start of each server from the staged modules. | The smoke check of this Plan proves the imports only; binmod002 starts each server through the stub and binmod004 measures before cutover. | False |
| UNK-03 | Build time with a warm ccache and with more than four jobs. | Measurements on the deploy host. | Record both in the Phase 4 manual build (cold, then incremental) in the Execution Status notes. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/entrypoints/__init__.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `scripts/entrypoints/programs.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `scripts/entrypoints/llmctl.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `scripts/entrypoints/dispatch.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/entrypoints/test_entrypoints_programs.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/entrypoints/test_entrypoints_llmctl.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/entrypoints/test_entrypoints_dispatch.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `.importlinter` | Modify | Medium | 3 | High (100% single author) | not applicable (not deployed) |
| `deploy/build_modules.sh` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/deploy/test_build_modules_script.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |

## Design
Analyses (Path B, `skills/issue-to-plan/workflow-path-b.md`), each run on the worktree at the evidence revision:
- Architecture: `.importlinter` declares seven root packages and ten contracts, all kept (`PYTHONPATH=scripts uv run lint-imports`: `Contracts: 10 kept, 0 broken`). No first-party module imports a dispatcher today; the three launchers are generated text outside `scripts/`. `grimp`, `pyan3`, and `pydeps` were not run: the new package has no importers, so its import graph is its own table (Tool availability guard: not needed).
- Dependency graphing: the entry targets are 2 program functions (`agent.repl.main`, `eventbus.app._main`), 10 server classes, all found by `rg "^class <Class>\b"` in their `ENTRIES` modules, 1 shared method (`MCPServer.run_http` in `scripts/mcp_servers/server.py`), and 14 `llmctl` handlers (`main` or `cli_main`, found in each module). No existing file must change to make them callable: "these 10 files change", all new except `.importlinter`.
- Historical: churn over 30 days (`git log --name-only --since=30.days`): `.importlinter` 3, `deploy/build_binaries.sh` 5 (reference only), `tests/tools/test_build_binaries_script.py` 2 (reference only); every other target is new.
- Operational: the change adds no service, port, or database access; `ss` and `fuser` checks do not apply. `pip-audit` does not apply: no dependency changes, Nuitka stays at the pinned 4.2.2.
- Persisted schema check: does not apply.

Predictable fallout check (Step 3):
- Module size gate (32,768 B): the four new modules hold tables and short functions, far below the gate; no baseline row moves.
- Skill size ceilings: no skill file changes.
- Pinned counts: no test counts root packages or contracts (`rg "root_packages" tests tools` finds only `tests/audit_store/test_package_contract.py`, which checks that `audit_store` is listed, a membership check); no test enumerates `deploy/*.sh` (`_PRODUCTION_FILES` of `tests/deploy/test_uv_run_root_pinning.py` names four service scripts, not the build scripts).
- Tool inventory: no `tools/*.py` is added, so `tools/TOOL_DESCRIPTIONS.md` does not change.
- Generated blocks: no reference table covers `scripts/entrypoints` or `deploy/build_modules.sh`.
- Consumer scan: no persisted schema, public API, or shared constant changes and no symbol is removed or renamed, so `tools/scan_change_consumers.py` has no input.

Decision entries (`skills/python-design/workflow.md` Step 4, applied narrowly):
- **D1. A new top-level package `entrypoints` above every layer.** Alternatives: a module inside `shared` (rejected: `shared` is the leaf layer, contract `shared-is-leaf`, and the dispatcher imports every package); a module inside `agent` (rejected: the Event Bus and `llmctl` would then load through `agent`, and `mcp_servers-no-agent` forbids the reverse direction only, so the layering would hide the dependency). Compatibility: no existing caller; adds a root package and one contract. Reversibility: easy, a new package with no importers. Status: confirmed by the user 2026-12-26 (`UNK-01`).
- **D2. The tables hold dotted names, not imported objects.** The dispatcher imports only the target of the program it runs, after the config restriction. Alternatives: import every target at module load (rejected: each process would load all servers, raising memory, the goal of the change, and `restrict_to` must run before the server module is imported). Compatibility: same order as the generated launchers. Reversibility: easy.
- **D3. `llmctl` keeps the `llmctl <module> [args]` form and its exit codes.** Alternatives: one program name per module (rejected for this Plan: changes `deploy/init_db.sh`, `deploy/setup_services.sh`, `deploy/start_agent.sh`, and `deploy/load_env.sh`, which call `llmctl` (`rg -l "llmctl " deploy/*.sh`) and are out of scope). Compatibility: none. Reversibility: easy. Status: confirmed by the user 2026-12-26 (`UNK-01`).
- **D4. Entry function contract.** One function takes the program name and the remaining arguments and returns an `int`; it sets `sys.argv` to what today's launcher gives the target (`[program, *args]` for programs; `[module, *args]` for `llmctl`, as the heredoc's `sys.argv[1:]`), converts a `None` result to 0, and leaves an exception from the target unhandled, as today. The import check returns the list of failed targets; an empty list is success. No `Protocol` or base class is added.
- **D5. Build script contract.** Arguments: package names (default: every directory under `scripts/` with an `__init__.py`), `--force`; environment: the existing `BUILD_VENV`/`UV_PROJECT_ENVIRONMENT`, `UV_NO_DEV`, ccache, and `NUTKA_JOBS` conventions of `deploy/build_binaries.sh`, and a staging directory (default under the build cache, never `/opt/llm`). Per package it writes `<pkg>.<abi>.so`, `<pkg>.<abi>.so.build-info.json` via `write-info`, and a source stamp file (D6). It deletes nothing outside the staging directory and replaces a module only after its build succeeded (Nuitka writes to a per-package temporary output directory first).
- **D6. Freshness stamp.** Stamp = git tree id of `scripts/<pkg>` at `HEAD` + `uv.lock` sha256 + Nuitka version; a dirty `scripts/<pkg>` (`git status --porcelain`) never matches. Alternative: content hash of the working tree (rejected: duplicates what `tools/manage_binaries.py` derives from git and leaves the stale-detection rules in two places; binmod003 owns freshness of the deployed set).
- **D7. Smoke check isolation.** The build venv carries the editable install of the project, whose `.pth` adds the repository `scripts/` to `sys.path` (`Operationally observed` 2026-12-26: `__editable__.llmagent-0.1.0.pth` in `~/.cache/llmagent-build-venv` contains `/home/masaos/llmagent/scripts`). The smoke check therefore runs the venv interpreter with `-I`, removes every `sys.path` entry that resolves to the repository `scripts/`, prepends the staging directory, runs the import check, and asserts that each first-party top-level package's `__file__` lies in the staging directory.
- Error paths: a failed package build stops the script with non-zero and leaves the previous module of that package in place; a failed smoke import names the target and exits non-zero; a missing Nuitka or `uv` exits non-zero before any build, as the existing scripts do.

## Implementation steps
1. **Phase 1: Dispatcher package and its tests**
   - [ ] Create the package and its docstring (`REQ-001`, `REQ-003`; `scripts/entrypoints/__init__.py`).
   - [ ] Create the program table and its runner with the order restrict, import, run (`REQ-001`; `scripts/entrypoints/programs.py`).
   - [ ] Create the `llmctl` table and its argument handling (`REQ-001`; `scripts/entrypoints/llmctl.py`).
   - [ ] Create the entry function and the import check (`REQ-002`; `scripts/entrypoints/dispatch.py`).
   - [ ] Write the table, order, and behavior tests (`REQ-001`, `REQ-002`; `tests/entrypoints/test_entrypoints_programs.py`, `tests/entrypoints/test_entrypoints_llmctl.py`, `tests/entrypoints/test_entrypoints_dispatch.py`).
   - [ ] Run `uv run pytest tests/entrypoints -q`, `uv run ruff check scripts/entrypoints tests/entrypoints`, and `uv run mypy` (`REQ-001`, `REQ-002`).
2. **Phase 2: Import layer contract**
   - [ ] Add `entrypoints` to `root_packages` and add the contract that forbids the other seven root packages from importing it (`REQ-003`; `.importlinter`).
   - [ ] Run `PYTHONPATH=scripts uv run lint-imports` and confirm every contract is kept (`REQ-003`).
3. **Phase 3: Module build script and its tests**
   - [ ] Create the build script per Design D5 to D7 (`REQ-004`, `REQ-005`, `REQ-006`; `deploy/build_modules.sh`).
   - [ ] Write the stubbed script tests (`REQ-004`, `REQ-005`, `REQ-006`; `tests/deploy/test_build_modules_script.py`).
   - [ ] Run the new script tests with `uv run pytest tests/deploy -q` and a `bash -n` syntax check of the new script (`shellcheck` is not installed on this host) (`REQ-004`).
4. **Phase 4: Verification on the deploy host**
   - [ ] Run one cold build of all packages with `bash deploy/build_modules.sh --force`, record the wall time and the module count in the Execution Status notes, and confirm the smoke check passed (`REQ-004`, `REQ-006`; `deploy/build_modules.sh`).
   - [ ] Run the script again unchanged, then after an uncommitted edit to one file of one package (reverted afterwards), and record that only that package rebuilt and the warm-ccache time (`REQ-005`, `UNK-03`; `deploy/build_modules.sh`).
   - [ ] Run `uv run python tools/run_validation_gates.py`, the full test suite against `tools/known_test_failures_baseline.txt`, and `diff-cover` per `rules/toolchain.md` section 7 (`REQ-007`).
   - [ ] Hand off to `skills/deploy/SKILL.md` only after the change is committed and pushed, and only on the user's decision (approval gate): no installed artifact changes, because the onefile builds do not import `entrypoints` and `deploy/deploy.sh` does not copy `deploy/build_modules.sh` (`REQ-004`; `deploy/build_modules.sh`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/entrypoints/programs.py`, `scripts/entrypoints/llmctl.py`, `scripts/entrypoints/dispatch.py` (`AC-1` to `AC-4`) | Unit | `uv run pytest tests/entrypoints -q` | All pass | Run 2026-12-26: rc 4, `ERROR: file or directory not found: tests/entrypoints` (created by this Plan) |
| `.importlinter` (`AC-5`) | Static | `PYTHONPATH=scripts uv run lint-imports` | Every contract kept, one more than the baseline | Run 2026-12-26: `Contracts: 10 kept, 0 broken.` |
| `deploy/build_modules.sh` (`AC-6` to `AC-8`) | Unit (stubbed `uv`/Nuitka) | `uv run pytest tests/deploy/test_build_modules_script.py -q`; `bash -n deploy/build_modules.sh` | All pass; syntax OK | Run 2026-12-26: `deploy/build_modules.sh` does not exist (created by this Plan) |
| `deploy/build_modules.sh` (`AC-6`, `AC-7`, `AC-8`) | Manual on the deploy host | `bash deploy/build_modules.sh --force`, then `bash deploy/build_modules.sh` unchanged and after a one-file edit | Eight `.so` in staging, exit 0, wall time printed, smoke check passes; incremental run rebuilds one package | Not run on host at plan time: the script does not exist; the prototype of seven packages took 497 s cold (`CCACHE_DISABLE=1`, `--jobs=4`); hand off to the implementer in Phase 4 |
| changed `scripts/` lines (`AC-9`) | Coverage | `rules/toolchain.md` section 7 commands, then `diff-cover coverage.xml --compare-branch=origin/master --fail-under=90` | At least 90% | Run 2026-12-26 without `--fail-under`: total 98%; diff-cover "No lines with coverage information in this diff." |
| whole repository (`AC-9`) | Gates | `uv run python tools/run_validation_gates.py` | No `Fail` | Run 2026-12-26: rc 0, "changed files: 0", "No gates selected for these changed files." |
| whole repository (`AC-9`) | Full suite | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan and not benchmark" -q` | No new failure against `tools/known_test_failures_baseline.txt` | Run 2026-12-26: 20942 passed, rc 0; ruff `All checks passed!`; mypy `Success: no issues found in 710 source files` |

## Risks
- **Risk**: The dispatcher tables drift from the generated launchers while both exist (until binmod004). → **Mitigation**: the tests parse `deploy/build_binaries.sh`, `deploy/build_llmctl_binary.sh`, and `config/agent.toml` and compare, so a change to one side without the other fails the suite.
- **Risk**: The smoke check passes by importing the repository source through the editable `.pth` of the build venv, not the staged modules (Design D7). → **Mitigation**: drop the repository `scripts/` from `sys.path` and assert each package's `__file__` lies in the staging directory; a script test covers a stub that loads from the wrong place.
- **Risk**: A first-party module fails to compile or import as a module (the prototype built all seven packages; the Issue forbids rewriting source to suit the compiler). → **Mitigation**: the build stops with non-zero and names the package; the implementer stops and reports instead of changing source (Issue AI Implementation Instruction).
- **Risk**: Compiled pydantic models or FastAPI routes behave differently from the source (`UNK-02`). → **Mitigation**: out of reach of an import check; binmod002 and binmod004 start every server before cutover, and production stays on onefile until then.
- **Risk**: Memory exhaustion on the 3.7 GB deploy host during a build. → **Mitigation**: packages build one at a time; `NUTKA_JOBS` lowers C parallelism; the prototype built `agent` (largest, 163 s) alone at `--jobs=4` without failure.
- **Risk**: `uv run` without `UV_NO_DEV` re-syncs the build venv with the dev group, and extra packages change what Nuitka sees (Issue Constraint). → **Mitigation**: the script exports `UV_NO_DEV=1` and runs the same exact `uv sync --frozen --no-dev --group build` as the existing build scripts; a script test asserts the sync runs before Nuitka is resolved.
- **Risk**: The stamp skips a package whose build inputs changed outside `scripts/<pkg>` (for example `uv.lock` or the Nuitka version). → **Mitigation**: both are part of the stamp (Design D6); `--force` rebuilds all.
- **Risk**: The build writes into a directory read by production. → **Mitigation**: the staging directory defaults to the build cache, the script refuses a staging path under `/opt/llm`, and binmod003 owns placement.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the dispatcher package and its tests | Completed | — | 20261226-171136 |  |
| 2 | Register `entrypoints` in the import layer contract | Completed | — | 20261226-171136 |  |
| 3 | Create the module build script and its tests | Completed | — | 20261226-171136 |  |
| 4 | Verify on the deploy host (cold and incremental build, gates) and hand off deploy | Completed | 20261226-171211 | 20261226-171211 | cold 509 s (CCACHE_DISABLE=1), 8 modules, smoke pass; audit_store-only change: built 2 (incl. untracked entrypoints), skipped 6, 36 s; gates, full suite, diff-cover pass; no deploy step (no installed artifact changes) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-150619_01_scripts_entrypoints___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150619_02_scripts_entrypoints_programs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150619_03_scripts_entrypoints_llmctl.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150619_04_scripts_entrypoints_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150619_07_tests_entrypoints_test_entrypoints_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150619_08_.importlinter.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-150619_09_deploy_build_modules.sh.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-134900_binmod001_build-extension-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-141259
- **Evidence revision**: a4e424f9abdcf598ac12b326dac87e99ae310f38
- **Related target files**: `scripts/entrypoints/__init__.py`, `scripts/entrypoints/programs.py`, `scripts/entrypoints/llmctl.py`, `scripts/entrypoints/dispatch.py`, `tests/entrypoints/test_entrypoints_programs.py`, `tests/entrypoints/test_entrypoints_llmctl.py`, `tests/entrypoints/test_entrypoints_dispatch.py`, `.importlinter`, `deploy/build_modules.sh`, `tests/deploy/test_build_modules_script.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `deploy/build_binaries.sh` `gen_launcher`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh` `LAUNCHER_PY` | `scripts/entrypoints/__init__.py` | 1 | AC-1, AC-5 | `tests/entrypoints/test_entrypoints_dispatch.py` | Confirmed by repository evidence |
| REQ-003 | Issue Target Files or Areas (`.importlinter`) | `scripts/entrypoints/__init__.py` | 1 | AC-1, AC-5 | `tests/entrypoints/test_entrypoints_dispatch.py` | Explicit in issue |
| REQ-001 | Issue Required Changes; `deploy/build_binaries.sh` `gen_launcher`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh` `LAUNCHER_PY` | `scripts/entrypoints/programs.py` | 1 | AC-1, AC-2 | `tests/entrypoints/test_entrypoints_programs.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; `deploy/build_binaries.sh` `gen_launcher`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh` `LAUNCHER_PY` | `scripts/entrypoints/llmctl.py` | 1 | AC-1, AC-3 | `tests/entrypoints/test_entrypoints_llmctl.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Acceptance Criteria (smoke check over every entry target) | `scripts/entrypoints/dispatch.py` | 1 | AC-3, AC-4 | `tests/entrypoints/test_entrypoints_dispatch.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes; `deploy/build_binaries.sh` `gen_launcher`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh` `LAUNCHER_PY` | `tests/entrypoints/test_entrypoints_programs.py` | 1 | AC-1, AC-2 | `tests/entrypoints/test_entrypoints_programs.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; `deploy/build_binaries.sh` `gen_launcher`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh` `LAUNCHER_PY` | `tests/entrypoints/test_entrypoints_llmctl.py` | 1 | AC-1, AC-3 | `tests/entrypoints/test_entrypoints_llmctl.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Acceptance Criteria (smoke check over every entry target) | `tests/entrypoints/test_entrypoints_dispatch.py` | 1 | AC-3, AC-4 | `tests/entrypoints/test_entrypoints_dispatch.py` | Derived from confirmed evidence |
| REQ-003 | Issue Target Files or Areas (`.importlinter`) | `.importlinter` | 2 | AC-5 | `tests/entrypoints/test_entrypoints_dispatch.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Constraints (pinned Nuitka, slim build venv) | `deploy/build_modules.sh` | 3, 4 | AC-6, AC-7, AC-8 | `tests/deploy/test_build_modules_script.py` | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria (one-package change rebuilds only that package) | `deploy/build_modules.sh` | 3, 4 | AC-6, AC-7, AC-8 | `tests/deploy/test_build_modules_script.py` | Explicit in issue |
| REQ-006 | Issue Acceptance Criteria (smoke check with `scripts/` off `sys.path`) | `deploy/build_modules.sh` | 3, 4 | AC-6, AC-7, AC-8 | `tests/deploy/test_build_modules_script.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Constraints (pinned Nuitka, slim build venv) | `tests/deploy/test_build_modules_script.py` | 3 | AC-6, AC-7, AC-8 | `tests/deploy/test_build_modules_script.py` | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria (one-package change rebuilds only that package) | `tests/deploy/test_build_modules_script.py` | 3 | AC-6, AC-7, AC-8 | `tests/deploy/test_build_modules_script.py` | Explicit in issue |
| REQ-006 | Issue Acceptance Criteria (smoke check with `scripts/` off `sys.path`) | `tests/deploy/test_build_modules_script.py` | 3 | AC-6, AC-7, AC-8 | `tests/deploy/test_build_modules_script.py` | Explicit in issue |
| REQ-007 | `rules/toolchain.md` section 7; Issue Acceptance Criteria (`run_validation_gates` no `Fail`) | N/A: verification only, no file row | 4 | AC-9 | Validation plan: coverage, gates, and full-suite rows | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-150619 -->
