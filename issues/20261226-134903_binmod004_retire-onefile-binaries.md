# Switch deployment to the module layout and retire the onefile builds

## Priority
High

## Summary
Switch `deploy/deploy.sh`, the service scripts, and the deployment documentation to the module build, the runtime venv, and the launcher stub; measure memory and build time on the deploy host; then remove the three onefile build scripts.

## Background
- Measured on the deploy host for the file-read MCP server (`Operationally observed` 2026-12-26: `du -sm /tmp/onefile_*`, `/proc/<pid>/smaps_rollup`): each onefile process puts a 263 MB extraction on `/tmp` (a 1.9 GB tmpfs; the host has 3.7 GB of RAM) and has about 41.6 MB of heap. The same server run from compiled modules on a plain interpreter used 59.5 MB Pss in total and no tmpfs.
- `config/agent.toml` defines ten subprocess MCP servers, each launched as `/opt/llm/bin/mcp_<server>` (`Explicit in code`); the agent and the Event Bus are further processes.
- Derived from the measurements, not measured end to end: at 263 MB per process, about seven onefile processes fill the 1.9 GB tmpfs, so the ten MCP servers cannot all run at once on this host. With the module layout, the twelve processes are estimated at 0.7 to 0.8 GB in total.
- The deploy scripts call the binaries through `LLMCTL_BIN` and `EVENTBUS_BIN`, and the documents and skills describe the onefile builds (`rg -l -i "onefile|nuitka" docs rules skills --glob '*.md'`: `rules/env.md`, `skills/deploy/SKILL.md`, `skills/deploy/workflow.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/01_overview/overview_02_files.md`).
- Tests that describe the onefile layout (`rg -l -i "onefile|gen_launcher|LAUNCHER_PY|build_llmctl|build_eventbus" tests`): `tests/tools/test_build_binaries_script.py`, `tests/deploy/test_uv_run_root_pinning.py`, `tests/agent/test_mcp_server_cmd_paths.py`.

## Problem
With the onefile layout, tmpfs use grows by about 263 MB per running service process, which exhausts the host's tmpfs before all configured services are running.

## Reason for Change
The tmpfs limit makes running all configured MCP servers at once unreliable on the deploy host now, and the build time of the onefile artifacts slows every deploy that touches `scripts/`.

## Implementation Intent
- Put issues/20261226-134900_binmod001_build-extension-modules.md, issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md, and issues/20261226-134902_binmod003_manage-module-artifacts.md into use in one deploy order: build the modules, provision the runtime venv, build the stub, swap the set, start the services.
- Keep the program names, `config/agent.toml`, and the validator rules unchanged.
- Measure on the deploy host with all services running, and only then retire the onefile scripts and their documentation.
- Keep the last onefile set on the host until the first module deployment is confirmed, as the rollback route of the cutover.

## Target Files or Areas
- `deploy/deploy.sh`, `deploy/setup_services.sh`, `deploy/start_agent.sh`, `deploy/init_db.sh`, `deploy/load_env.sh`, `deploy/dev_ctl.sh`
- `deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh` (removal)
- `tests/deploy/`, `tests/tools/test_build_binaries_script.py`, `tests/agent/test_mcp_server_cmd_paths.py`
- `rules/env.md`, `skills/deploy/SKILL.md`, `skills/deploy/workflow.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/01_overview/overview_02_files.md`, `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Use the module build, the runtime venv, the stub, and the module-set swap in `deploy/deploy.sh` and the service scripts.
- Measure and record on the deploy host: per-process Pss, total memory with all services running, tmpfs use, and cold and incremental build times.
- After the measurements are recorded and the user confirms, remove the onefile build scripts and their tests, and update the tests that describe the onefile layout.
- Update the deployment documentation and the deploy skill to the module layout.

## Constraints
- A deployment and any change under `/opt/llm` run only on the user's instruction.
- Databases are not recreated or deleted.
- `docs/` changes follow `skills/DESIGN.md` "Docs content policy — remove": no file trees, no port numbers, no implementation-location mappings.

## Acceptance Criteria
- A deployment that follows the documented order completes on the deploy host, and all configured services start.
- With all services running, no `/tmp/onefile_*` directory exists and starting the services does not change tmpfs use.
- The total memory of the agent, the ten MCP servers, and the Event Bus is measured, recorded, and lower than the same set under the onefile layout (or the onefile figure is recorded as unattainable because tmpfs is exhausted).
- The cold build time of all modules is measured, recorded, and lower than the Event Bus onefile build alone (1,410 s).
- `rg -n -i "onefile|nuitka" docs rules skills --glob '*.md'` finds no statement that production runs onefile binaries.
- `tests/deploy` passes and `uv run python tools/run_validation_gates.py` reports no `Fail`.

## Testing Expectations
- `tests/deploy` updated to the module layout; tests that pinned onefile behavior removed or rewritten.
- Manual: one deployment and the memory and build-time measurements on the deploy host.

## Documentation Impact
Deployment documents and the deploy skill: build order, runtime layout, failure behavior (missing runtime venv or module set), and the rollback route. No file trees or port numbers.

## Out of Scope
- Changing first-party behavior, `CommandValidator`, or `config/agent.toml`.
- Database migration.
- Reducing the Python heap (lazy imports, merging servers into one process).

## Dependencies
- Depends on issues/20261226-134900_binmod001_build-extension-modules.md, issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md, and issues/20261226-134902_binmod003_manage-module-artifacts.md.
- Depends on `issues/20261226-113129_flowfix003_deploy-completion-check.md` finishing first: it establishes the documented deploy order that this issue changes.

## Unresolved Questions
- `Needs confirmation`: the total memory with all services running (estimated at 0.7 to 0.8 GB from per-process measurements).
- `Needs confirmation`: what happens to the onefile files in `/opt/llm/bin` and to `/opt/llm/scripts` left on existing hosts after the cutover.
- `Needs confirmation`: whether the development flow (`deploy/dev_ctl.sh`, `LLMCTL_BIN`) needs more than pointing at the dispatcher.

## AI Implementation Instruction
- Do not run a deployment or change `/opt/llm` without the user's instruction.
- Remove the onefile scripts only after the measurements are recorded and the user has confirmed.
- Keep program names and configuration unchanged.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-134903
- **Related target files**: `deploy/deploy.sh`, `deploy/setup_services.sh`, `deploy/start_agent.sh`, `deploy/init_db.sh`, `deploy/load_env.sh`, `deploy/dev_ctl.sh`, `deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`, `tests/deploy/`, `tests/tools/test_build_binaries_script.py`, `tests/agent/test_mcp_server_cmd_paths.py`, `rules/env.md`, `skills/deploy/SKILL.md`, `skills/deploy/workflow.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/01_overview/overview_02_files.md`, `tools/TOOL_DESCRIPTIONS.md`
