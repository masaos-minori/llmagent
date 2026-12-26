# Complete one binary-only deployment and close its gaps

## Priority
High

## Summary
One binary-only deployment placed its files on 2026-12-26, but services and databases were not brought up, the binaries are behind the recorded commit, and two binaries are not tracked. Finish the deployment and close these gaps.

## Background
Commit `186901383` stopped copying `scripts/` to the host, and `1b73307f5` moved the Python steps of the service scripts into the `llmctl` binary (`Explicit in code`).

First run on the development host, 2026-12-26:

- `deploy/deploy.sh` exited 0 and `/opt/llm/DEPLOYED_REV` records `c3abb8a1c`, not dirty (`Operationally observed`).
- The eleven agent and MCP binaries record source commit `3ddb5dfaf`, whose `scripts/` tree equals that of `fabb8cef9` (`git diff --quiet 3ddb5dfaf fabb8cef9 -- scripts`).
- Reported by the session that ran it: the eleven binaries took about 2 hours to build, `llmctl` 55 minutes, `eventbus` 28 minutes, the last two from `c3abb8a1c`.

## Problem
- `setup_services.sh` and `start_agent.sh` were not run. Reported: the owner had the databases recreated; `rag`, `session`, `workflow`, and `eventbus` pass the schema check, `eventbus` only after creating it through `deploy/dev_ctl.sh` from the source tree; `mdq` is created when its server starts. The previous files are in `/opt/llm/db.bak`.
- `init_db.sh` does not set `LLMAGENT_CONFIG_DIR`, so `llmctl` looks for its configuration next to the compiled binary and fails (reported: `/home/sugimoto/config/agent.toml`). Setting `LLMAGENT_CONFIG_DIR=/opt/llm/config` gets past it. `setup_services.sh` exports the variable only when the caller set it (`Explicit in code`).
- `build_llmctl_binary.sh` and `build_eventbus_binary.sh` do not include `scripts/eventbus/schema.sql`, which `scripts/eventbus/db_conn.py` reads next to its own file (`Explicit in code`). Reported: `llmctl eventbus.db_tools ensure` raises `FileNotFoundError`, and `/opt/llm/bin/eventbus` fails to start even with an existing database.
- `python3 tools/manage_binaries.py check --bin-dir /opt/llm/bin --rev auto --repo .` reports all eleven binaries `stale`. `deploy.sh` only warned, so `DEPLOYED_REV` names a newer commit than the binaries were built from (`Operationally observed`).
- `tools/manage_binaries.py` names neither `llmctl` nor `eventbus`, and `DEPLOYED_REV` does not record them.
- `deploy/deploy.sh` places neither of the two.
- The host has `patchelf` 0.18.0, and the `llmctl` and `eventbus` build scripts require 0.19 or newer. Reported workaround: `uv run --group build --with patchelf`.
- Reported: the `eventbus` build failed on a permission error of `CCACHE_DIR=/var/tmp/ccache`. `build_binaries.sh` falls back to a user directory; the other two build scripts have no ccache handling (`Explicit in code`).
- `skills/deploy/workflow.md` "First-run only" lists no build step, and its Phase 1b still says the Event Bus and ingestion run from the deployed `scripts/`.
- `docs/90_deployment/deployment_01_deployment.md` still says in places that the start script requires `/opt/llm/scripts` and that `scripts/` stays deployed.
- The old `/opt/llm/scripts` and `/opt/llm/tests` remain on the host.

## Reason for Change
Today's security fixes are placed on the host, but the Event Bus binary cannot start, so the services cannot be brought up on them.

## Implementation Intent
Fix the two startup defects first, then make one documented build and deploy order that covers every binary and its build prerequisites, track all binaries the same way, and confirm the order up to a running agent.

## Target Files or Areas
- `deploy/deploy.sh`
- `deploy/build_llmctl_binary.sh`
- `deploy/build_eventbus_binary.sh`
- `tools/manage_binaries.py`
- `skills/deploy/workflow.md`
- `docs/90_deployment/deployment_01_deployment.md`

## Required Changes
- Include `schema.sql` in the `llmctl` and `eventbus` builds, and let each build's smoke check load it.
- Make `init_db.sh` and `setup_services.sh` use the deployed configuration directory without a variable from the caller.
- Include `llmctl` and `eventbus` in placement, freshness check, and revision record.
- Make the three build scripts share the `patchelf` and ccache handling.
- Decide whether a deployment with stale binaries fails by default.
- State the full build order for a first deployment and for an update.
- Remove the statements that production needs or holds `scripts/`.
- Run database initialization, service setup, and agent start, and record the result.

## Constraints
Existing databases are not recreated or deleted without the owner's approval. A deployment runs only on the user's instruction.

## Acceptance Criteria
- Build, deploy, database initialization, service setup, and agent start complete by following the documented order only.
- `/opt/llm/DEPLOYED_REV` records every binary, including `llmctl` and `eventbus`.
- The freshness check reports no stale binary after the deployment, and reports a stale `llmctl` or `eventbus`.
- `init_db.sh` succeeds with `LLMAGENT_CONFIG_DIR` unset.
- The built `eventbus` starts, and `llmctl eventbus.db_tools ensure` creates a database, without the source tree.
- The three build scripts run on a host with the default `CCACHE_DIR` above.
- No deployment document or skill says that production runs from `scripts/`.

## Testing Expectations
Unit tests for the added binaries in the freshness check; `tests/deploy` passing; one manual deployment run on the host.

## Documentation Impact
Deployment documentation and the deploy skill: build order, placed binaries, failure behavior.

## Out of Scope
Migration of database contents; the listing of undeployed commits; the move from onefile binaries to the module layout.

## Dependencies
- Blocks `issues/20261226-134902_binmod003_manage-module-artifacts.md` and `issues/20261226-134903_binmod004_retire-onefile-binaries.md`, which state that this issue is finished first.
- `plans/20261226-075402_planclose001_close-status-and-deploy.md` adds the pending-deployment list. Either order works.

## Unresolved Questions
- `Needs confirmation`: another session is fixing the missing `schema.sql` and the `LLMAGENT_CONFIG_DIR` defect as of 2026-12-26; re-verify those two items and their criteria against current source before planning.
- `Needs confirmation`: whether the 36 memory entries of the previous `session.sqlite` in `/opt/llm/db.bak` are to be restored.
- `Needs confirmation`: only `mcp_mdq` was reported as started and checked (`health`, `grep_docs`); the other servers were not started.
- `Needs confirmation`: what to do with the old `/opt/llm/scripts` and `/opt/llm/tests`.
- `Needs confirmation`: whether to do the build script changes at all, given that the `binmod` issues remove these scripts later. The two startup defects block the current deployment regardless.

## AI Implementation Instruction
Report the open questions before changing anything that touches database files. Do not run a deployment or delete anything under `/opt/llm` without the user's instruction.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-113129
- **Related target files**: deploy/deploy.sh, deploy/build_llmctl_binary.sh, deploy/build_eventbus_binary.sh, tools/manage_binaries.py, skills/deploy/workflow.md, docs/90_deployment/deployment_01_deployment.md
