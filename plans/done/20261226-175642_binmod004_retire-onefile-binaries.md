## Goal
- Deploy the module build, the runtime venv, and the launcher stub as the production layout, then retire the onefile builds.

## Priority
High

## Scope
- **In-Scope**: the deploy and service scripts, the staged-set check, deployment documents and skills, and, after confirmation, removal of the onefile builds.
- **Out-of-Scope**: running a deployment; the measurements themselves (they need a deployment the user runs); files left on existing hosts; first-party behavior, `CommandValidator`, `config/agent.toml`; database migration.
- **Dependencies**: binmod001, binmod002, and binmod003 are implemented.
  - **Depends on**: issues/20261226-113129_flowfix003_deploy-completion-check.md | phase all | it establishes the documented deploy order that this Plan changes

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
- Switch in one commit (Phases 1 to 3); the onefile scripts stay in the repository until Phase 4.
- Phase 4 starts only after the user has deployed, recorded the measurements, and confirmed.
- The cutover's rollback is `rollback --modules`, which restores the files `bin` held before the first swap.

## Requirements
- `REQ-001`: `check --modules --stage-dir` reports a staged module or stub that is missing, altered, or stale against the given revision, before any write.
- `REQ-002`: `deploy/deploy.sh` checks the stage, provisions the runtime venv, swaps the set, and records the revision, in that order; a failed step leaves the deployed set unchanged.
- `REQ-003`: The service scripts work with the module layout, name the module build commands, and keep program names and configuration.
- `REQ-004`: The documents, rules, and skills describe the module layout: build order, runtime layout, failure behavior, rollback.
- `REQ-005`: After the user confirms the recorded measurements, the onefile build scripts and their tests are removed and nothing reads them.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure - many target rows across scripts, tests, and documents
**Verification class**: independent - the change replaces what production runs and what strict command confinement trusts

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_module_set.py` | Add the staged-set freshness check used before anything is written. Take the program names and their removal of onefile entries from `entrypoints.programs`. | `swap --modules` verifies completeness and checksums, not freshness against the deployed revision. `PROGRAM_NAMES` comes from the onefile source table. | REQ-001, REQ-005 / AC-1, AC-5 | `check` reads only `<root>/modules/current`; `PROGRAM_NAMES = tuple(BINARY_SOURCES)` | `tests/tools/test_module_set.py` | Verified |
| `tools/manage_binaries.py` | Accept `check --modules --stage-dir`. Remove the build-script entries of the source table and the messages naming them. | The deploy script calls one tool. The scripts no longer exist. | REQ-001, REQ-005 / AC-1, AC-5 | `_run_modules` requires `--root`; `BINARY_SOURCES` lists the three build scripts | `tests/tools/test_module_set.py` | Verified |
| `tests/tools/test_module_set.py` | Test the staged-set check. | Pins REQ-001. | REQ-001 / AC-1 | The module drives the tool on temporary roots | itself | Verified |
| `deploy/deploy.sh` | Check the stage, provision the runtime venv, swap the module set; drop the onefile copy. | The cutover. | REQ-002 / AC-2 | Checks and swaps `BINARY_NAMES` from `BUILD_OUTPUT_DIR` | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `tests/deploy/test_deploy_module_layout.py` | Create tests of the deploy script's module order and failure behavior. | Pins REQ-002. | REQ-002 / AC-2 | No test runs `deploy/deploy.sh` | itself | Verified |
| `deploy/start_agent.sh` | Check the module set and name the module build commands. | The freshness check reads `bin` as onefile files. | REQ-003 / AC-3 | Calls `check --bin-dir /opt/llm/bin` | `tests/deploy/test_start_agent_preflight.py` | Verified |
| `deploy/setup_services.sh` | Name the module build commands in messages. | The messages name a removed script. | REQ-003 / AC-3 | Refers to `build_eventbus_binary.sh` | `tests/deploy/test_setup_services_eventbus.py` | Verified |
| `deploy/load_env.sh` | Name the module build commands in messages. | The message names a removed script. | REQ-003 / AC-3 | `require_ctl` names `build_llmctl_binary.sh` | `tests/deploy/test_uv_run_root_pinning.py` | Verified |
| `tests/deploy/test_uv_run_root_pinning.py` | Expect the new message. | Pins the old script name. | REQ-003 / AC-3 | Asserts `deploy/build_llmctl_binary.sh` | itself | Verified |
| `tests/deploy/test_start_agent_preflight.py` | Expect the new message. | Pins the old script name. | REQ-003 / AC-3 | Asserts `deploy/build_binaries.sh` | itself | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Describe the module layout, build order, failure behavior, and rollback. | It describes onefile binaries. | REQ-004 / AC-4 | Section 2.6 is about `--onefile` | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `docs/01_overview/overview_02_files.md` | Update the build-script sentence. | It names onefile packaging. | REQ-004 / AC-4 | Build scripts paragraph | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Point server registration at the module build. | It names the removed script. | REQ-004 / AC-4 | `rg build_binaries` | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `rules/env.md` | Update the deployment commands. | They run onefile builds. | REQ-004 / AC-4 | Deployment command block | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `skills/deploy/SKILL.md` | Update the deploy skill to the module layout. | It describes onefile binaries. | REQ-004 / AC-4 | Script table and rollback text | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `skills/deploy/workflow.md` | Update the deploy workflow. | It describes onefile builds. | REQ-004 / AC-4 | ccache and rollback steps | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `skills/mcp-server-add/SKILL.md` | Point server registration at the module build. | It names the removed script. | REQ-004 / AC-4 | `rg build_binaries` | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `skills/mcp-server-add/workflow.md` | Point server registration at the module build. | It names the removed script. | REQ-004 / AC-4 | `rg build_binaries` | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `skills/python-refactoring/workflow.md` | Point build references at the module build. | It names the removed script. | REQ-004 / AC-4 | `rg build_binaries` | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Describe the module build as the deployed form. | Rows name onefile binaries. | REQ-004 / AC-4 | `manage_binaries.py` row | `tests/deploy/test_deploy_module_layout.py` | Verified |
| `tests/tools/test_manage_binaries.py` | Remove the cases that read or run the onefile scripts. | They test removed files. | REQ-005 / AC-5 | Reads `build_binaries.sh` | itself | Verified |
| `tests/entrypoints/test_entrypoints_programs.py` | Remove the comparison with the onefile scripts. | The dispatcher table becomes the only list. | REQ-005 / AC-5 | Reads `build_binaries.sh` | itself | Verified |
| `tests/entrypoints/test_entrypoints_llmctl.py` | Remove the comparison with the onefile script. | Same. | REQ-005 / AC-5 | Reads `build_llmctl_binary.sh` | itself | Verified |
| `tests/mcp_servers/test_server_inventory_drift.py` | Compare the server inventory with `entrypoints.programs`. | Its source of truth is removed. | REQ-005 / AC-5 | Parses `ENTRIES` | itself | Verified |
| `tests/mcp_servers/test_config_isolation_import.py` | Read the server list from `entrypoints.programs`. | Same. | REQ-005 / AC-5 | Parses `build_binaries.sh` | itself | Verified |
| `tests/deploy/test_binary_data_files.py` | Assert that the module build copies the package data. | It reads the removed scripts. | REQ-005 / AC-5 | Parametrized over two onefile scripts | itself | Verified |
| `tests/tools/test_build_binaries_script.py` | Delete. | Tests a removed script. | REQ-005 / AC-5 | Runs `build_binaries.sh` | itself | Verified |
| `deploy/build_binaries.sh` | Delete. | Onefile build retired. | REQ-005 / AC-5 | `--onefile` build | `tests/deploy/test_binary_data_files.py` | Verified |
| `deploy/build_eventbus_binary.sh` | Delete. | Onefile build retired. | REQ-005 / AC-5 | `--onefile` build | `tests/deploy/test_binary_data_files.py` | Verified |
| `deploy/build_llmctl_binary.sh` | Delete. | Onefile build retired. | REQ-005 / AC-5 | `--onefile` build | `tests/deploy/test_binary_data_files.py` | Verified |
| `scripts/entrypoints/programs.py` | Update the module docstring. | It cites the removed scripts. | REQ-005 / AC-5 | Docstring | `tests/entrypoints/test_entrypoints_programs.py` | Verified |
| `scripts/entrypoints/llmctl.py` | Update the module docstring. | It cites the removed script. | REQ-005 / AC-5 | Docstring | `tests/entrypoints/test_entrypoints_llmctl.py` | Verified |
| `scripts/agent/repl.py` | Update the module docstring. | It cites the removed script. | REQ-005 / AC-5 | Docstring | `tests/entrypoints/test_entrypoints_programs.py` | Verified |
| `tests/agent/test_mcp_server_cmd_paths.py` | Update the description of the program layout. | Its text says onefile. | REQ-005 / AC-5 | Module docstring | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/provision_runtime_venv.sh` | Called by the deploy script. | `deploy/deploy.sh` |
| `deploy/build_modules.sh` | Produces the stage and copies package data. | `REQ-001` |
| `deploy/init_db.sh` | Uses `LLMCTL_BIN`; no change expected. | `REQ-003` |
| `deploy/dev_ctl.sh` | Development runner; runs modules from source. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A stale staged module makes the check exit non-zero and names the package.
- `AC-2` (`REQ-002`): With a failing provision or check, `deploy/deploy.sh` leaves `modules/current` unchanged.
- `AC-3` (`REQ-003`): `tests/deploy` passes.
- `AC-4` (`REQ-004`): `rg -n -i "onefile|build_binaries|build_llmctl|build_eventbus" docs rules skills --glob '*.md'` finds no statement that production runs onefile binaries.
- `AC-5` (`REQ-005`): No file in the repository reads or runs a removed script, and the gates report no `Fail`.
- Host outcomes of the Issue (all services start, no `/tmp/onefile_*`, memory and build-time figures recorded and lower) are observed on the user's deployment and gate Phase 4.

## Tests
- `tests/deploy/test_deploy_module_layout.py` runs `deploy/deploy.sh` against a temporary root with stubbed `uv` and provisioning; the script needs an overridable root for this.
- Tests that used the onefile scripts as the list of programs use `scripts/entrypoints/programs.py`.

## Documentation Impact
Deployment documents and the deploy skill. No file trees or port numbers (`skills/DESIGN.md`).

## Assumptions
- Program names stay hard links to the stub, so service scripts need no new launch commands (binmod002 verification: `llmctl` and `mcp_file_read` through the stub).
- `deploy/dev_ctl.sh` needs no change (`Explicit in code`: it runs `python -m` from the source tree).
- The overlap on `tools/TOOL_DESCRIPTIONS.md` with other Frozen Plans is compatible: they edit the rows of other tools.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Total memory and tmpfs use with all services running. | A deployment on the host. | Recorded 20261227 on the deployment host after the module cutover with all services running: 13 program processes (agent, eventbus, llmctl, 10 MCP servers), total RSS 957 MiB, total PSS 637 MiB (shared interpreter); no `/tmp/onefile_*` extraction remains (21 dirs / 6.1 GB before the restart, 0 after, cleaned). Pre-cutover one-file baseline: 11 processes, total RSS 58 MB, `/tmp/onefile_*` 21 dirs / 6.1 GB. Module set 41 MB on disk, build wall time 628 s for 8 packages. Caveat: this host's `/tmp` is on disk, not tmpfs; the tmpfs gain is for the production host where 263 MB per-process extraction exhausted its 1.9 GB tmpfs. Gates Phase 4, confirmed by the user. | False |
| UNK-02 | What happens to `bin.prev`, `bin.onefile`, and `/opt/llm/scripts` on existing hosts. | A user decision. | Recorded 20261227: the swap saved the previous `bin` contents to `/opt/llm/bin.onefile` (802 MB, kept); no `bin.prev` was created (first swap, previous set none); `/opt/llm/scripts`, `/opt/llm/tests`, and the old `/opt/llm/.venv` remain untouched and are no longer read by the deploy path. Nothing removed; disposal is a separate owner decision. Ask with the measurements; no file is removed by this Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_module_set.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/manage_binaries.py` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_module_set.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not deployed) |
| `deploy/deploy.sh` | Modify | Medium | 7 | High (100% single author) | not applicable (not rsynced) |
| `tests/deploy/test_deploy_module_layout.py` | Create | Medium | N/A (new) | N/A (new) | not applicable (not deployed) |
| `deploy/start_agent.sh` | Modify | Medium | 5 | High (100% single author) | not applicable (not rsynced) |
| `deploy/setup_services.sh` | Modify | Medium | 7 | High (100% single author) | not applicable (not rsynced) |
| `deploy/load_env.sh` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/deploy/test_uv_run_root_pinning.py` | Modify | Medium | 2 | High (100% single author) | not applicable (not deployed) |
| `tests/deploy/test_start_agent_preflight.py` | Modify | Medium | 2 | High (100% single author) | not applicable (not deployed) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Medium | 20 | High (100% single author) | not applicable (not deployed) |
| `docs/01_overview/overview_02_files.md` | Modify | Medium | 5 | High (100% single author) | not applicable (not deployed) |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify | Medium | 7 | High (100% single author) | not applicable (not deployed) |
| `rules/env.md` | Modify | Medium | 6 | High (94% single author) | not applicable (not rsynced) |
| `skills/deploy/SKILL.md` | Modify | Medium | 2 | High (100% single author) | not applicable (not rsynced) |
| `skills/deploy/workflow.md` | Modify | Medium | 5 | High (96% single author) | not applicable (not rsynced) |
| `skills/mcp-server-add/SKILL.md` | Modify | Medium | 2 | High (100% single author) | not applicable (not rsynced) |
| `skills/mcp-server-add/workflow.md` | Modify | Medium | 2 | High (95% single author) | not applicable (not rsynced) |
| `skills/python-refactoring/workflow.md` | Modify | Medium | 2 | High (90% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Medium | 148 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_manage_binaries.py` | Modify | Medium | 3 | High (100% single author) | not applicable (not deployed) |
| `tests/entrypoints/test_entrypoints_programs.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not deployed) |
| `tests/entrypoints/test_entrypoints_llmctl.py` | Delete | Medium | 1 | High (100% single author) | not applicable (not deployed) |
| `tests/mcp_servers/test_server_inventory_drift.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not deployed) |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify | Medium | 4 | High (100% single author) | not applicable (not deployed) |
| `tests/deploy/test_binary_data_files.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not deployed) |
| `tests/tools/test_build_binaries_script.py` | Modify | Medium | 2 | High (100% single author) | not applicable (not deployed) |
| `deploy/build_binaries.sh` | Modify | Medium | 5 | High (100% single author) | not applicable (not rsynced) |
| `deploy/build_eventbus_binary.sh` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `deploy/build_llmctl_binary.sh` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `scripts/entrypoints/programs.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not deployed) |
| `scripts/entrypoints/llmctl.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/repl.py` | Modify | Medium | 7 | High (92% single author) | not applicable (not deployed) |
| `tests/agent/test_mcp_server_cmd_paths.py` | Modify | Medium | 0 | High (100% single author) | not applicable (not deployed) |

## Design
- **D1.** `deploy/deploy.sh` takes its root from `LLMAGENT_ROOT` (default `/opt/llm`), as `deploy/provision_runtime_venv.sh` does.
- **D2.** Order: check the stage, copy configuration, provision the venv, swap, record. Services are restarted by the user, as before.
- **D3.** `rollback --modules` does not restore the venv; after a `uv.lock` change, rolling back also means provisioning from the older revision. The documents say so.
- **D4.** Program names move from the onefile source table to `scripts/entrypoints/programs.py` in Phase 4.
- Persisted schema check: does not apply.

## Implementation steps
1. **Phase 1: Staged-set check**
   - [ ] Add the check and its command-line form (`REQ-001`; `tools/_module_set.py`, `tools/manage_binaries.py`, `tests/tools/test_module_set.py`).
2. **Phase 2: Scripts**
   - [ ] Update the deploy script and add its test (`REQ-002`; `deploy/deploy.sh`, `tests/deploy/test_deploy_module_layout.py`).
   - [ ] Update the service scripts and their tests (`REQ-003`; `deploy/start_agent.sh`, `deploy/setup_services.sh`, `deploy/load_env.sh`, `tests/deploy/test_uv_run_root_pinning.py`, `tests/deploy/test_start_agent_preflight.py`).
3. **Phase 3: Documents**
   - [ ] Update the documents, rules, skills, and tool reference (`REQ-004`; `docs/90_deployment/deployment_01_deployment.md`, `docs/01_overview/overview_02_files.md`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`, `rules/env.md`, `skills/deploy/SKILL.md`, `skills/deploy/workflow.md`, `skills/mcp-server-add/SKILL.md`, `skills/mcp-server-add/workflow.md`, `skills/python-refactoring/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`).
4. **Phase 4: Retire the onefile builds (only after the user confirms the recorded measurements)**
   - [ ] Move the program list and remove the scripts, their tests, and their citations (`REQ-005`; `tools/_module_set.py`, `tools/manage_binaries.py`, `tests/tools/test_manage_binaries.py`, `tests/entrypoints/test_entrypoints_programs.py`, `tests/entrypoints/test_entrypoints_llmctl.py`, `tests/mcp_servers/test_server_inventory_drift.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/deploy/test_binary_data_files.py`, `tests/tools/test_build_binaries_script.py`, `deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`, `scripts/entrypoints/programs.py`, `scripts/entrypoints/llmctl.py`, `scripts/agent/repl.py`, `tests/agent/test_mcp_server_cmd_paths.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| staged check | Unit | `uv run pytest tests/tools/test_module_set.py -q` | All pass | passes at the evidence revision |
| scripts | Integration | `uv run pytest tests/deploy -q` | All pass | passes at the evidence revision |
| whole repository | Gates and suite | `uv run python tools/run_validation_gates.py --full` | No Fail | full suite passed before the evidence revision |

## Risks
- **Risk**: The documented layout precedes the host's confirmation. -> **Mitigation**: the onefile scripts stay until Phase 4, and the first swap saves the files `bin` held.
- **Risk**: A venv that no longer matches a rolled-back set. -> **Mitigation**: D3, stated in the rollback documentation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the staged-set check | Completed | — | 20261227-011124 |  |
| 2 | Switch the deploy and service scripts | Completed | — | 20261227-011124 |  |
| 3 | Update documents and skills | Completed | — | 20261227-011124 |  |
| 4 | Retire the onefile builds | Completed | — | 20261227-071409 | waits for the user's confirmation host cutover 20261227; measurements recorded in Unknowns; user confirmed the gate |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261227-002143_01_tools__module_set.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261227-002143_02_tools_manage_binaries.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261227-002143_03_tests_tools_test_module_set.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261227-002143_04_deploy_deploy.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261227-002143_05_tests_deploy_test_deploy_module_layout.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261227-002143_06_deploy_start_agent.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261227-002143_07_deploy_setup_services.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261227-002143_08_deploy_load_env.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261227-002143_09_tests_deploy_test_uv_run_root_pinning.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261227-002143_10_tests_deploy_test_start_agent_preflight.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261227-002143_11_docs_90_deployment_deployment_01_deployment.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_12_docs_01_overview_overview_02_files.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_13_docs_22_mcp_mcp_06_12_new-mcp-server-addition-checklist.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_14_rules_env.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_15_skills_deploy_SKILL.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_16_skills_deploy_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_17_skills_mcp-server-add_SKILL.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_18_skills_mcp-server-add_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_19_skills_python-refactoring_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_20_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261227-002143_21_tests_tools_test_manage_binaries.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_22_tests_entrypoints_test_entrypoints_programs.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_23_tests_entrypoints_test_entrypoints_llmctl.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_24_tests_mcp_servers_test_server_inventory_drift.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_25_tests_mcp_servers_test_config_isolation_import.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_26_tests_deploy_test_binary_data_files.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_27_tests_tools_test_build_binaries_script.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_28_deploy_build_binaries.sh.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_29_deploy_build_eventbus_binary.sh.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_30_deploy_build_llmctl_binary.sh.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_31_scripts_entrypoints_programs.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_32_scripts_entrypoints_llmctl.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_33_scripts_agent_repl.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261227-002143_34_tests_agent_test_mcp_server_cmd_paths.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-134903_binmod004_retire-onefile-binaries.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-175642
- **Evidence revision**: 497dfcadc8012f734d0923d8692f26e56e09df09
- **Related target files**: `tools/_module_set.py`, `tools/manage_binaries.py`, `tests/tools/test_module_set.py`, `deploy/deploy.sh`, `tests/deploy/test_deploy_module_layout.py`, `deploy/start_agent.sh`, `deploy/setup_services.sh`, `deploy/load_env.sh`, `tests/deploy/test_uv_run_root_pinning.py`, `tests/deploy/test_start_agent_preflight.py`, `docs/90_deployment/deployment_01_deployment.md`, `docs/01_overview/overview_02_files.md`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`, `rules/env.md`, `skills/deploy/SKILL.md`, `skills/deploy/workflow.md`, `skills/mcp-server-add/SKILL.md`, `skills/mcp-server-add/workflow.md`, `skills/python-refactoring/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_manage_binaries.py`, `tests/entrypoints/test_entrypoints_programs.py`, `tests/entrypoints/test_entrypoints_llmctl.py`, `tests/mcp_servers/test_server_inventory_drift.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/deploy/test_binary_data_files.py`, `tests/tools/test_build_binaries_script.py`, `deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`, `scripts/entrypoints/programs.py`, `scripts/entrypoints/llmctl.py`, `scripts/agent/repl.py`, `tests/agent/test_mcp_server_cmd_paths.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (module-set swap in deploy.sh); onefile deploy checks its build output | `tools/_module_set.py` | 1, 4 | AC-1, AC-5 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tools/_module_set.py` | 1, 4 | AC-1, AC-5 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (module-set swap in deploy.sh); onefile deploy checks its build output | `tools/manage_binaries.py` | 1, 4 | AC-1, AC-5 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tools/manage_binaries.py` | 1, 4 | AC-1, AC-5 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (module-set swap in deploy.sh); onefile deploy checks its build output | `tests/tools/test_module_set.py` | 1 | AC-1 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-002 | Issue Implementation Intent (one deploy order) | `deploy/deploy.sh` | 2 | AC-2 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-002 | Issue Implementation Intent (one deploy order) | `tests/deploy/test_deploy_module_layout.py` | 2 | AC-2 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (service scripts) | `deploy/start_agent.sh` | 2 | AC-3 | `tests/deploy/test_start_agent_preflight.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (service scripts) | `deploy/setup_services.sh` | 2 | AC-3 | `tests/deploy/test_setup_services_eventbus.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (service scripts) | `deploy/load_env.sh` | 2 | AC-3 | `tests/deploy/test_uv_run_root_pinning.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (service scripts) | `tests/deploy/test_uv_run_root_pinning.py` | 2 | AC-3 | `tests/deploy/test_uv_run_root_pinning.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (service scripts) | `tests/deploy/test_start_agent_preflight.py` | 2 | AC-3 | `tests/deploy/test_start_agent_preflight.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `docs/90_deployment/deployment_01_deployment.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `docs/01_overview/overview_02_files.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `rules/env.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `skills/deploy/SKILL.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `skills/deploy/workflow.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `skills/mcp-server-add/SKILL.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `skills/mcp-server-add/workflow.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `skills/python-refactoring/workflow.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-4 | `tests/deploy/test_deploy_module_layout.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/tools/test_manage_binaries.py` | 4 | AC-5 | `tests/tools/test_manage_binaries.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/entrypoints/test_entrypoints_programs.py` | 4 | AC-5 | `tests/entrypoints/test_entrypoints_programs.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/entrypoints/test_entrypoints_llmctl.py` | 4 | AC-5 | `tests/entrypoints/test_entrypoints_llmctl.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/mcp_servers/test_server_inventory_drift.py` | 4 | AC-5 | `tests/mcp_servers/test_server_inventory_drift.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/mcp_servers/test_config_isolation_import.py` | 4 | AC-5 | `tests/mcp_servers/test_config_isolation_import.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/deploy/test_binary_data_files.py` | 4 | AC-5 | `tests/deploy/test_binary_data_files.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/tools/test_build_binaries_script.py` | 4 | AC-5 | `tests/tools/test_build_binaries_script.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `deploy/build_binaries.sh` | 4 | AC-5 | `tests/deploy/test_binary_data_files.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `deploy/build_eventbus_binary.sh` | 4 | AC-5 | `tests/deploy/test_binary_data_files.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `deploy/build_llmctl_binary.sh` | 4 | AC-5 | `tests/deploy/test_binary_data_files.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `scripts/entrypoints/programs.py` | 4 | AC-5 | `tests/entrypoints/test_entrypoints_programs.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `scripts/entrypoints/llmctl.py` | 4 | AC-5 | `tests/entrypoints/test_entrypoints_llmctl.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `scripts/agent/repl.py` | 4 | AC-5 | `tests/entrypoints/test_entrypoints_programs.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (remove after measurements and confirmation) | `tests/agent/test_mcp_server_cmd_paths.py` | 4 | AC-5 | `tests/agent/test_mcp_server_cmd_paths.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261227-002143 -->
