---
name: deploy
description: |
  Use this skill PROACTIVELY when deploying changes to the production environment,
  initializing the database, or syncing scripts and
  configs to /opt/llm/. Use this when the task involves deploy.sh, init_db.sh,
  setup_services.sh, service restarts, or verifying that deployed files are current.
---

# Deploy Skill

## Purpose

Deploy code and config changes safely to `/opt/llm/`; manage services without disrupting the running agent or MCP servers.

Environment details (paths, service names, ports): see `rules/env.md`.

## Deploy scripts

| Script | Purpose | When to run |
|---|---|---|
| `deploy/deploy.sh` | Place the binaries and the dictionary; copy `config/*.toml`, `registry/`, `schemas/`, `pyproject.toml`, `uv.lock`, and `start_agent.sh`; record `/opt/llm/DEPLOYED_REV`. It does NOT copy `scripts/`, `tests/`, or `docs/`: production runs no Python source tree | Every code or config change |
| `deploy/init_db.sh` | Initialize the SQLite schemas (the separated DBs, ADR-008) via `create_schema.py` | First run only (`IF NOT EXISTS`, so idempotent; skip if the DBs already exist) |
| `deploy/setup_services.sh` | Check the remote LLM health and start the Event Bus (MCP servers are started by the agent) | First run only |
| `deploy/build_binaries.sh` | Build the Nuitka `--onefile` binaries (the MCP `ENTRIES` entries in one multi-main invocation, one artifact installed under each `mcp_<server>` name; the agent builds separately; select a subset with `BUILD_ONLY`) into a staging directory, swap them into `/opt/llm/bin/` after all pass, and keep the previous set (`--rollback` restores it) | Whenever a binary is stale (Phase 1b), on the build host |
| `deploy/build_llmctl_binary.sh` | Build the `llmctl` binary (`llmctl <module>`): the deploy-time Python steps (schema gates, workflow validation, Audit Writer, `eventbus.db_tools`, ingestion) that `start_agent.sh`, `init_db.sh`, and `setup_services.sh` run. `--rollback` restores the previous one. Independent of `build_binaries.sh` | When one of those modules or `shared`/`db`/`eventbus`/`audit_store`/`rag` code they import changes; before the first `init_db.sh` / `start_agent.sh` |
| `deploy/build_eventbus_binary.sh` | Build `/opt/llm/bin/eventbus` (started by `setup_services.sh`); `--rollback` restores the previous one. Independent of `build_binaries.sh` | When `scripts/eventbus/` or `scripts/shared/` changes |
| `deploy/dev_ctl.sh` | Development stand-in for `llmctl`: `LLMCTL_BIN=deploy/dev_ctl.sh` runs the same modules from the source tree. Never used in production | Development and the deploy tests only |
| `tools/manage_binaries.py` | Build info, freshness check, staged swap, rollback, and deployed-revision record for the binaries (called by the two scripts above) | Run `check` before every deploy |

## Binary layout

Compiled artifacts under `/opt/llm/`:

- `/opt/llm/bin/`: the Nuitka `--onefile` binaries (`agent` plus one `mcp_<server>` per MCP server; the list is `BINARY_NAMES` in `deploy/deploy.sh`). It MUST NOT be group/world-writable; the CommandValidator rejects binaries under a writable directory.
- `/opt/llm/dict/system.dic`: external Sudachi dictionary (built by `deploy/build_binaries.sh`, placed by `deploy/deploy.sh`).
- `config/`: stays external (copied by `deploy/deploy.sh`).

The agent binary resolves these via:

- `LLMAGENT_CONFIG_DIR=/opt/llm/config`
- `LLMAGENT_SUDACHI_DICT=/opt/llm/dict/system.dic`

`deploy/start_agent.sh` exports both before launch. A missing config directory or dictionary fails startup with an explicit error naming the path.

## Phase overview

| Phase | Goal | Gate |
|---|---|---|
| 1 Pre-deploy | Clean-tree and revision check + syntax check + deploy.sh config/binary list confirmation + binary freshness report | the working tree is clean and `HEAD` is pushed and validated, `compileall` reports no `SyntaxError`, `check_db_separation.py` exits 0, config and binary list diffs empty or explained (`workflow.md` Phase 1 Completed when) |
| 1b Build | Rebuild the binaries the freshness report lists as stale or unknown; the `mcp_<server>` names are one rebuild unit — a single rebuild refreshes all of them | `tools/manage_binaries.py check` lists no stale or unknown binary (`workflow.md` Phase 1b Completed when) |
| 2 Deploy | Preview the sync, obtain the user's approval, then copy files to `/opt/llm/` | the user approved (`workflow.md` Approval gate) and `bash deploy/deploy.sh` exits 0 |
| 3 Restart | Restart only the affected services the approval covered | Port health check returns OK |
| 4 Verify | Log check + basic operation | No new errors in logs |

See `workflow.md` for phase details and failure recovery.

## Completion checklist

- the working tree was clean and `HEAD` was pushed and validated before deploy
- syntax check passed before deploy
- the user approved the deployment and the restarts (Approval gate)
- the binary freshness report was read and every stale or unknown binary was rebuilt (Phase 1b)
- `deploy/deploy.sh` ran successfully and wrote `/opt/llm/DEPLOYED_REV`
- only affected services were restarted (apply `workflow.md` Phase 3 Step 3a decision criteria)
- all restarted services show running state
- no new errors in logs
- if agent was restarted: new REPL session verified with `/mcp`

## Composes with

- `mcp-server-add` — its Step 6 runs this skill's Phases 1, 1b, and 2 (including the Approval gate), and its Step 8 runs Phase 3; the approval gate lives here and is not duplicated there
- `python-implementation` — run after Phase 11 (Production Readiness) if scripts changed
- `python-refactoring` — run after Step 9 (CI gate) if scripts/ files changed or removed

## Scope notes

- **Config-only change** (no `scripts/` change): Phase 3 (Restart) may be skipped only if the
  changed field is in the service's `/reload`-eligible list (agent: hot-reload table in
  `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`). MCP server: `ConfigLoader().load(...)` called at module
  import / `__init__` time means startup-only (Phase 3 required); called
  inside a request handler means `/reload` suffices (Phase 3 skippable).
- **Rollback**: restore the previous binary set with `bash deploy/build_binaries.sh --rollback` (it needs no Nuitka and restores the set saved by the last swap). That restores the binaries only; `config/`, `scripts/`, `tests/`, and `docs/` stay at the new version, so also redeploy the previous commit's files. Components that run from the deployed source (Event Bus, ingestion, workflow validation) are rolled back the same way. Do it from a worktree, never with `git checkout <prev-sha>` in the working repository (that detaches `HEAD` and collides with uncommitted work): `git worktree add <dir> <prev-sha>`, run `bash <dir>/deploy/deploy.sh` (it derives its repository root from its own location), then `git worktree remove <dir>`. The Approval gate applies to a rollback deploy too. Service state is not rolled back automatically. See `AGENTS.md` Loop Prevention > Rollback Directive — if the same failure recurs after rollback, stop and report it rather than deploying forward again on the assumption the rollback fixed it. Only MCP servers can be launched through the `cmd` entries of `config/agent.toml`; the agent always starts as `/opt/llm/bin/agent` (see `deploy/start_agent.sh`), so reverting `cmd` entries does not change how the agent is launched.

## Required behavior

- MUST NOT run `deploy/deploy.sh`, stop or kill a service, or start the agent before the
  user has approved (`workflow.md` Approval gate; `AGENTS.md` Execution policy). An earlier deploy's approval does not carry over.
- Restart only the services selected by Phase 3 Step 3a; never restart one the criteria did not select.
- Before running `deploy/init_db.sh` on a production DB, confirm idempotency by checking
  whether the target tables already exist (see `deploy/init_db.sh`'s own `IF NOT EXISTS` guards).
- Before running `deploy/setup_services.sh`, check whether its services are
  already registered (`curl` each health endpoint per `rules/env.md`); run it only when at
  least one target service is not already running.
- Run the Phase 1 syntax check before every deploy; on a `SyntaxError`, fix it and re-run before Phase 2.
- Use `/reload` only for hot-reloadable config fields (Phase 3 Step 3a); `/reload` never copies code, so a `scripts/` change needs a full deploy (Phase 1b onward).
- A `scripts/` change reaches the agent and the MCP servers only after their binaries are rebuilt (`deploy/deploy.sh` alone never delivers it): run `tools/manage_binaries.py check` and rebuild the stale ones. The Event Bus and `llmctl` are separate binaries (`deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`) that `tools/manage_binaries.py` does not track: rebuild them by hand when their sources change, and restart the Event Bus process.

## Improvement feedback

After running this skill, if any step lacked information or failed unexpectedly:
note what was missing and update `workflow.md` with the recovery procedure.
