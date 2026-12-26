---
title: "Deployment Guide"
area: deployment
class: Reference
tags:
  - deployment
  - environment
  - setup
  - installation
  - provisioning
  - operations
  - llama-cpp
  - sqlite-vec
  - db-initialization
related:
  - overview_00_document-guide.md
  - agent_03_03_turn-processing-flow-workflow-engine.md
  - db_01_architecture_and_schema-overview-and-config.md
  - overview_02_files.md
  - rag_05_01-configuration-reference.md
  - governance_03_issue-and-uncertainty-management.md
  - mcp_06_14_mcp-authentication-setup.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - adr_02_02_001_agent-workflow-engine-mandatory.md
---

# Deployment Guide

## 1. Environment Setup

### 1.1 OS Provisioning (Gentoo Linux)

The provisioning procedure in this repository targets Gentoo Linux. The deployment scripts (`deploy/*.sh`) are plain bash and contain no distribution-specific commands, and the `conf.d/` files follow the Gentoo `/etc/conf.d/<service>` layout. (Explicit in code — `deploy/deploy.sh`, `conf.d/`)

```bash
# Required Packages
emerge --ask sys-devel/gcc sys-devel/make dev-util/cmake dev-util/ninja dev-db/sqlite dev-lang/python:3.13 dev-libs/libxml2 dev-libs/libxslt dev-vcs/git
```

> If the Python `sqlite3` module does not support loadable extensions:
> ```bash
> echo 'dev-lang/python sqlite' >> /etc/portage/package.use/python
> emerge --ask dev-lang/python
> ```

### 1.2 Python Environment Setup (using uv)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Dependency management is centralized in `pyproject.toml`/`uv.lock` (`requirements.txt` does not exist). Runtime dependencies are declared in `[project].dependencies`; development tools are declared separately in the `dev` dependency group.

The deployment scripts do not run `uv sync`. `deploy/deploy.sh` copies `pyproject.toml` and `uv.lock` into the production install root, and `deploy/deploy.sh`, `deploy/setup_services.sh`, `deploy/init_db.sh` and `deploy/start_agent.sh` invoke their Python helper steps (workflow-definition validation, schema creation and version checks, configuration reads) through `uv run` with `UV_SYSTEM_CERTS=true`; each of them passes `--frozen --no-dev` (through `UV_PROD_FLAGS`), so the production environment never installs the `dev` dependency group and never rewrites the lockfile. Each call also passes `--directory` with its install or checkout root, so the caller's working directory selects neither the environment nor the imported modules. The agent and the MCP servers themselves are not started through `uv run`; they run as compiled binaries (see section 2.6). (Explicit in code — `deploy/deploy.sh`, `deploy/start_agent.sh`, `pyproject.toml`) The `uv sync --dev --system-certs` command in `rules/toolchain.md` is the development-checkout setup, not a production step.

### 1.3 Building llama.cpp

Illustrative commands (`<install-root>` is the production install root used by `deploy/deploy.sh`):

```bash
git clone https://github.com/ggerganov/llama.cpp.git <install-root>/llama.cpp
cd <install-root>/llama.cpp
cmake -B build -DGGML_NATIVE=ON -DLLAMA_SERVER=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release -j$(nproc)
```

### 1.4 Obtaining LLM Models

Place model files under the models directory of the production install root (the same root `deploy/deploy.sh` populates). File names must match the names used in each service configuration (e.g., `model-path`).

> **Canonical source** — This section is the canonical source for model provisioning. `docs/01_overview/overview_02_files.md` and `docs/21_rag/rag_05_01-configuration-reference.md` refer to this.

Two model roles are required: an embedding model (served as `embed-llm`) and a chat LLM (served as `agent-llm`). The embedding model must match the embedding dimension used by the RAG schema (see `scripts/shared/vector_validation.py::get_embedding_dims()`). The concrete model files and quantizations are operator choices recorded in each LLM service's start configuration, not in this document.

---

## 2. Service Configuration

### 2.1 Building sqlite-vec (first time only)

SQLite vector approximate nearest neighbor (KNN: K-Nearest Neighbor) extension. Provides vector embedding storage and similarity search via the `vec0` virtual table.

```bash
bash deploy/build_sqlite_vec.sh
```

The build output path must match `sqlite_vec_so` in `config/agent.toml`.

By default the script builds the latest default branch. Set `SQLITE_VEC_REF` to a tag or commit to build that exact revision instead; CI pins it so the extension matches the release production runs.

### 2.2 Deploying binaries and configuration

`deploy/deploy.sh` places the binaries, the dictionary, the configuration, the registry, and the schemas. It does not copy `scripts/`, `tests/`, or `docs/`: production runs no Python source tree.

```bash
bash deploy/deploy.sh
```

deploy.sh copies the runtime artifacts required for production operation (dependency definitions, binaries, dictionary, configuration, registry, and schemas) into the production install root and creates the necessary directory structure. For exact details, refer to the comments in `deploy/deploy.sh`.

**Workflow artifact responsibilities (deploy.sh):**
- Checks that `config/workflows/default.json` exists — aborts before any copy if missing
- Validates the workflow definition (parseable JSON, required fields/stages/retry-policy) from the repository checkout (`python -m agent.workflow.validate`; `deploy.sh` runs on the build host)
- Copies `config/workflows/` into the production install root
- Prints workflow name, version, stage list, and SHA256 checksums (source and deployed); aborts if the checksums differ

The workflow definition is a **required deployment artifact**, deployed to the same relative path under the production install root. There is no disable, fallback, or workflow-optional mode.

### 2.2a Starting the LLM Services

The two LLM services are `llama-server` processes built in section 1.3. No deployment or startup script starts them. `init.d/agent-llm` and `init.d/embed-llm` are example launcher scripts with host-specific values that `deploy/deploy.sh` does not install; the operator places and adapts them, or writes their own, and runs the services before `deploy/setup_services.sh`, which checks both `/health` endpoints (section 2.3). The services may run on a different host from the agent; their addresses are set by the operator in the configuration files below.

| Service | Role | Address must match |
|---|---|---|
| `embed-llm` | Embedding model (section 1.4) | `memory_embed_url` in `config/agent.toml`; `embed_url` in `config/ingester.toml`, `config/rag_pipeline_mcp_server.toml` |
| `agent-llm` | Chat model (section 1.4) | `llm_url` in `config/agent.toml`, `config/rag_pipeline_mcp_server.toml` |

Illustrative commands (`<install-root>`, model file names, addresses, ports and thread counts are operator choices):

```bash
# embed-llm
<install-root>/llama.cpp/build/bin/llama-server \
  --model <install-root>/models/<embedding-model>.gguf \
  --embedding --host <bind_address> --port <embed_port> --threads <n>

# agent-llm
<install-root>/llama.cpp/build/bin/llama-server \
  --model <install-root>/models/<chat-model>.gguf \
  --host <bind_address> --port <llm_port> --ctx-size <n_ctx> --threads <n>
```

To run them as OpenRC services (Gentoo, section 1.1), create one init script per service. Example for `embed-llm`:

```sh
#!/sbin/openrc-run
# /etc/init.d/embed-llm
command="<install-root>/llama.cpp/build/bin/llama-server"
command_args="${EMBED_LLM_ARGS}"
command_user="llm:llm"
command_background=true
pidfile="/run/${RC_SVCNAME}.pid"
output_log="/var/log/${RC_SVCNAME}.log"
error_log="/var/log/${RC_SVCNAME}.log"
```

Put the arguments in `/etc/conf.d/embed-llm` (`EMBED_LLM_ARGS="--model ... --embedding --host <bind_address> --port <embed_port>"`), then:

```bash
rc-update add embed-llm default
rc-service embed-llm start
```

Create `agent-llm` the same way. Verify both with the `curl` commands in section 2.3 before starting the agent.

### 2.3 Starting Services

`deploy/setup_services.sh` runs the workflow pre-flight checks, verifies the Event Bus credential, and starts the Event Bus. It does not start the LLM services (section 2.2a) — it validates their remote `/health` endpoints (read from the deployed `agent.toml` in the directory named by `LLMAGENT_CONFIG_DIR`, otherwise `/opt/llm/config`, and from the checkout `config/agent.toml` only when that file is absent), waiting for them rather than spawning them — nor the Audit Writer or the MCP servers, which Agent startup handles. An unhealthy `agent-llm` aborts the script; an unreachable `embed-llm` only warns and the Event Bus still starts, unless `LLM_GATE_STRICT=1` requires both.

The shell-mcp sandbox's no-root and identity-switching behavior depends on host privileges the operator provides. The repository defines no capability setting, records none, and applies none; that is not a defect this deployment fixes but the confirmed shape of the operator-provided precondition. An operator who moves the service to another host re-establishes the precondition there.

**Workflow pre-flight responsibilities (setup_services.sh):**
- Re-checks that the deployed workflow definition (`config/workflows/default.json` under the production install root) exists and re-validates it
- Re-checks that `workflow.sqlite` exists with all required tables (`tasks`, `attempts`, `processed_events`, `artifacts`, `tool_call_state`); it performs no schema-version comparison
- The Event Bus is started **only if** all workflow checks pass — a failure here aborts before any service is spawned
- The Event Bus credential is checked against the variables its configuration references; a missing or empty one aborts with a `[FATAL]` list before the process is spawned

```bash
bash deploy/setup_services.sh
```

`deploy/start_agent.sh` starts the Audit Writer before the Agent (ADR-018 Decision 3): it creates the owner-only run directory (`/opt/llm/run`), starts the Writer, and waits for its readiness check, and a Writer that does not become ready aborts the script with a `[FATAL]` message before the Agent starts. A Writer that already answers its readiness check is reused and never started twice. The Agent then runs as a child of the script and starts the MCP servers itself. When the Agent exits, the script stops a Writer it started, last; a Writer it did not start is left running. The Writer drains queued appends on SIGTERM. Its own settings are in `config/audit_writer.toml`, which `deploy/deploy.sh` copies with the other configuration files.

To verify LLM connectivity manually and start the agent:

```bash
# Illustrative: use the base URLs from memory_embed_url and llm_url in config/agent.toml
curl -s http://<embed_base>/health   # embed-llm
curl -s http://<llm_base>/health     # agent-llm

bash deploy/start_agent.sh
```

### Implementation Supplement (Startup Method)

`deploy/start_agent.sh` automatically detects whether to use the production install root or development (repository root) based on the presence of `pyproject.toml` in the production install root. That root selects only the `PYTHONPATH`, the `.env` lookup and the `pyproject.toml` check; the script then always launches the compiled `/opt/llm/bin/agent` program name (a link to the deployed module set's stub; see section 2.6) and requires the deployed `/opt/llm/config` and `/opt/llm/db` files, so a repository checkout alone cannot start the agent. (Explicit in code — `deploy/start_agent.sh`)

> API Key Configuration:
> - Web Search: DuckDuckGo — No API key required. DuckDuckGo is the only search provider the server implements; `BRAVE_API_KEY` and `BING_API_KEY` in `conf.d/web-search-mcp` are not referenced by any code under `scripts/`
> - GitHub Operations: Export `GITHUB_TOKEN` in shell or source `conf.d/github-mcp` before startup
> - CI/CD: `conf.d/cicd-mcp` holds `GITHUB_TOKEN` for `cicd-mcp`
> - `GITHUB_TOKEN` reaches a subprocess server only when that server's `[mcp_servers.*]` table declares `credential_env = ["GITHUB_TOKEN"]`. The shipped configuration declares it for `github` and `cicd`; no other server's child process receives it. (Explicit in code — `scripts/agent/http_lifecycle_launch_spec.py`)
>
> `conf.d/` contains environment files only for the `cicd-mcp`, `git-mcp`, `github-mcp` and `web-search-mcp` servers; `git-mcp` defines no variables there (comments only). `deploy/deploy.sh` does not copy `conf.d/`. The MCP authentication tokens (`MCP_<SERVER_KEY>_AUTH_TOKEN`) are not part of `conf.d/`; they are set as environment variables (see Section 2.5). (Explicit in code — `conf.d/`)

### 2.4 Verifying MCP Servers

MCP servers automatically start as uvicorn subprocesses according to the `startup_mode = "subprocess"` setting when the agent starts (ports are defined per server in `config/agent.toml`); this includes `mdq` and `rag_pipeline`, so no init script is kept for any MCP server. You can check the status of each server after agent startup using `/mcp status`.

---

### 2.5 MCP Authentication Tokens

Every enabled `[mcp_servers.*]` entry in `config/agent.toml` holds an `"${ENV:VAR_NAME}"` reference as its `auth_token` rather than a literal secret. Set the corresponding `MCP_<SERVER_KEY_UPPER>_AUTH_TOKEN` environment variable (for example `MCP_SHELL_AUTH_TOKEN`, `MCP_GIT_AUTH_TOKEN`) for every server before starting the agent; an unset variable raises `ValueError` at config-load time (fail-closed). Each entry's `[control]` table, and each server's `*_mcp_server.toml`, references `MCP_<SERVER_KEY_UPPER>_CONTROL_TOKEN`; set it for every server too. The agent's config load treats an unset control token as empty (control closed), but `deploy/start_agent.sh` requires every referenced variable (section 2.5.1). `git_mcp_server.toml` and `cicd_mcp_server.toml` use the same variable value as the corresponding `agent.toml` entry (shared secret between client and server); `web_search_mcp_server.toml` shares `MCP_WEB_SEARCH_AUTH_TOKEN` with its `agent.toml` entry in the same way; no separate browser token exists. Changes to authentication, MCP server definitions, or bind addresses take effect only after a full agent restart (not `/reload`). Each subprocess server receives only its own `MCP_<SERVER_KEY_UPPER>_AUTH_TOKEN` and `MCP_<SERVER_KEY_UPPER>_CONTROL_TOKEN`, derived from its section name; another server's tokens are absent from its environment. (Explicit in code — `config/agent.toml`, `scripts/shared/config_utils.py`, `scripts/agent/http_lifecycle_launch_spec.py`, `config/web_search_mcp_server.toml`) For setup and troubleshooting, see [`mcp_06_14_mcp-authentication-setup.md`](../22_mcp/mcp_06_14_mcp-authentication-setup.md).

### 2.5.1 Loading MCP tokens from a .env file

`deploy/start_agent.sh` loads operator secrets from a `.env` file when present, so tokens do not need to be exported manually on every session. The file location depends on the environment:

- Production: `<install-root>/.env` (the production install root used by `deploy/deploy.sh`)
- Development: `<repo-root>/.env`

The loader reads only simple `KEY=value` lines; comment lines (starting with `#`) and blank lines are ignored, and variables already set in the shell are never overridden. A line that is not in `KEY=value` form is skipped with a warning that names its line number; the warning never prints the line, because the line can hold a secret. Before launching, the startup script validates that every variable referenced by the deployed configuration (`${ENV:...}` entries in `config/agent.toml` and the per-server `*_mcp_server.toml` files) is set and non-empty. Any missing variable aborts startup with a `[FATAL]` message that lists exactly which variables are unset, instead of producing a deep traceback later. `deploy/setup_services.sh` reads the same file before it starts the Event Bus, through the shared `deploy/load_env.sh`, and gates on the variables the Event Bus configuration references; the shipped file references EVENTBUS_AUTH_TOKEN for its control-plane credential. `deploy/start_agent.sh` still carries its own inline copy of these rules (Explicit in code — `deploy/start_agent.sh`, `deploy/load_env.sh`, `deploy/setup_services.sh`, `config/eventbus.toml`).

Create the file with one secret per line. Replace the placeholder values below with real secrets:

```bash
# <install-root>/.env
MCP_SHELL_AUTH_TOKEN=
MCP_GIT_AUTH_TOKEN=
MCP_WEB_SEARCH_AUTH_TOKEN=
MCP_FILE_DELETE_AUTH_TOKEN=
MCP_FILE_WRITE_AUTH_TOKEN=
MCP_FILE_READ_AUTH_TOKEN=
MCP_GITHUB_AUTH_TOKEN=
MCP_CICD_AUTH_TOKEN=
MCP_RAG_PIPELINE_AUTH_TOKEN=
MCP_MDQ_AUTH_TOKEN=
MCP_SHELL_CONTROL_TOKEN=
MCP_GIT_CONTROL_TOKEN=
MCP_WEB_SEARCH_CONTROL_TOKEN=
MCP_FILE_DELETE_CONTROL_TOKEN=
MCP_FILE_WRITE_CONTROL_TOKEN=
MCP_FILE_READ_CONTROL_TOKEN=
MCP_GITHUB_CONTROL_TOKEN=
MCP_CICD_CONTROL_TOKEN=
MCP_RAG_PIPELINE_CONTROL_TOKEN=
MCP_MDQ_CONTROL_TOKEN=
EVENTBUS_AUTH_TOKEN=
```

Keep the `.env` file out of version control (it is gitignored) and restrict its permissions with `chmod 600`. (Explicit in code — `deploy/start_agent.sh`, `.gitignore`)

### 2.6 Compiled Artifacts (NUITKA `--module`)

Production runs the agent and its MCP servers as compiled package modules rather than launched through `uv run`. `deploy/build_modules.sh` builds every first-party package under `scripts/` into a `<pkg>.<abi>.so` module with Nuitka `--module` on the build host, and `deploy/build_launcher_stub.sh` compiles the `llmagent-stub` launcher that executes them through the provisioned runtime venv. Program names in `/opt/llm/bin/` (`agent`, one `mcp_<server>` per MCP server, `llmctl`, and `eventbus`) are hard links to the current set's stub, which dispatches by its own file name. `deploy/deploy.sh` checks the staged set, installs it under `/opt/llm/modules/`, and provisions the runtime venv (`deploy/provision_runtime_venv.sh`) as part of the deploy. A change under `scripts/` reaches production only after that package module is rebuilt and redeployed; `deploy/deploy.sh` never rebuilds anything itself.

Layout on the deployed host:

- `/opt/llm/modules/<id>/` holds one content-hashed set: the `<pkg>.<abi>.so` files with their build info and package data, and the `llmagent-stub` launcher. `current` and `previous` are links switched by one rename.
- `/opt/llm/bin/` holds the program names (hard links to the current set's stub). Command confinement is on by default: the directory and every `mcp_<server>` name must be owned by the user running the agent or by root, and neither may be group- or world-writable. A binary that fails these checks aborts startup with a `StartupFailure` naming the server and the path. (Explicit in code — `scripts/agent/http_lifecycle_command_validator.py`)
- `/opt/llm/bin.onefile/` holds only the files `bin` held before the first module swap (the saved pre-cutover binaries).
- `/opt/llm/python/` and `/opt/llm/venv/` are the runtime provisioned by `deploy/deploy.sh` through `deploy/provision_runtime_venv.sh`: the `.python-version` CPython and the `uv.lock` runtime dependencies only (no `dev` group, no Python source tree).
- `/opt/llm/dict/system.dic` is the external Sudachi dictionary (placed by `deploy/deploy.sh`).
- `config/` stays external (copied by `deploy/deploy.sh`).
- `/opt/llm/registry/` holds the machine-readable registry (synced with `rsync --delete` by `deploy/deploy.sh`).
- `/opt/llm/docs/` is no longer deployed by `deploy/deploy.sh`. `config/mdq_mcp_server.toml` lists it in `allowed_dirs`; without it mdq-mcp has nothing to serve and withholds all its tools, so the operator either provides the directory by other means or changes `allowed_dirs`.
- `/opt/llm/bin/llmctl` is the deploy-time tool program name (dispatched through the stub, like every other program name). `deploy/start_agent.sh`, `deploy/init_db.sh`, and `deploy/setup_services.sh` run their Python steps through it (`llmctl <module> [args]`; `llmctl --list` names the modules), so no script depends on a Python source tree. For development, `LLMCTL_BIN=deploy/dev_ctl.sh` runs the same modules from the source tree.
- `/opt/llm/bin/eventbus` is the Event Bus program name (also a link to the current stub); `deploy/setup_services.sh` starts it (`EVENTBUS_BIN` overrides the path).

`deploy/start_agent.sh` exports three variables before launch so the binary resolves these external files:

- `LLMAGENT_CONFIG_DIR=/opt/llm/config`
- `LLMAGENT_SUDACHI_DICT=/opt/llm/dict/system.dic`
- `LLMAGENT_REGISTRY_DIR=/opt/llm/registry`

A missing config directory or dictionary fails startup with an explicit error naming the path.

`LLMAGENT_COMMAND_MODE` is not set by any deploy script. Setting it to exactly `permissive` restores
the basename allowlist for development only; any other value keeps the strict default described
above, and setting it in production disables that control. (Explicit in code —
`scripts/agent/http_lifecycle_command_validator.py`)

**Missing binary pre-flight.** `deploy/start_agent.sh` verifies `/opt/llm/bin/agent` exists and is executable before launch; a missing or non-executable program name aborts startup with an actionable rebuild/redeploy message (`deploy/build_modules.sh` and `deploy/build_launcher_stub.sh` to rebuild from current source, then `deploy/deploy.sh` to deploy) instead of a bare bash ENOENT. Because the gate runs before the revision record is written, `/opt/llm/DEPLOYED_REV` records only a successful, gated deploy.

**MCP server launch.** Each subprocess-mode MCP server's `cmd` in `config/agent.toml` is the single element `/opt/llm/bin/mcp_<server>`. The agent launch in `deploy/start_agent.sh` is a compiled binary independent of those `cmd` entries. No `scripts/` tree is deployed.

**Build, freshness, and rollback.** The build scripts write the package modules and the launcher stub into a staging directory (`MODULES_STAGE_DIR`, default `${XDG_CACHE_HOME:-$HOME/.cache}/llmagent-modules/stage`), recording build information next to each member (checksum, source commit, whether the tree was dirty, build time). Before it writes anything, `deploy/deploy.sh` runs `tools/manage_binaries.py check --modules --stage-dir` on the staged set: completeness, file form, checksums, and freshness against the revision being deployed. Integrity problems (a checksum that differs from the build information, a missing or non-ELF member, a non-executable stub, or a writable install root) always fail the deploy; a stale or unknown member also fails it, before anything is written, unless `DEPLOY_STRICT_BINARIES=0` is set. `swap --modules` then installs the set as `/opt/llm/modules/<id>/` — content-hashed, so an identical build installs nothing new — and switches `current` with one rename, so a failed swap leaves the deployed set untouched; before the first swap it saves the files `bin` held into `/opt/llm/bin.onefile/`, and program names are hard links to the current set's stub. Freshness is per package: a package is stale only when source paths it embeds changed since it was built, so documentation-only commits do not mark every member stale. The table of embedded paths lives in that tool. `python3 tools/manage_binaries.py rollback --modules --root /opt/llm` restores the previous set, or the saved `bin.onefile/` files, without a toolchain; it does not restore the runtime venv, so after a `uv.lock` change a rollback also means provisioning from the older revision. After each deploy `/opt/llm/DEPLOYED_REV` records the deployed commit and the module set id with its per-member source commits.

**Build and deploy order.** First deployment: `build_sqlite_vec.sh`, `build_modules.sh`, `build_launcher_stub.sh`, `deploy.sh`, `init_db.sh`, `setup_services.sh`, `start_agent.sh` (all under `deploy/`). Update: `python3 tools/manage_binaries.py check --modules --root /opt/llm --list-stale` names the stale members; rebuild the named packages with `deploy/build_modules.sh <package> …`, rebuild the stub with `deploy/build_launcher_stub.sh` when `llmagent-stub` is listed, run `deploy.sh`, then restart the affected processes.

**Which components run from binaries.**

| Component | Runs from | After a code change |
|---|---|---|
| Agent | `/opt/llm/bin/agent` | Rebuild the package module (`deploy/build_modules.sh agent`), redeploy with `deploy/deploy.sh`, then restart the agent |
| MCP servers | `/opt/llm/bin/mcp_<server>` | Rebuild the package module, redeploy with `deploy/deploy.sh`, then restart that server |
| Event Bus | `/opt/llm/bin/eventbus` | Rebuild the `eventbus` package module, redeploy with `deploy/deploy.sh`, then restart the process |
| Audit Writer | `/opt/llm/bin/llmctl audit_store.writer_main` and `config/audit_writer.toml` | Rebuild the package module that holds the Writer, redeploy with `deploy/deploy.sh`, then restart the Agent with `deploy/start_agent.sh`, which restarts a Writer it started (a Writer restart interrupts audit appends, so side-effecting calls are refused meanwhile; a Writer started outside the script must be stopped by the operator after the Agent) |
| Ingestion pipeline, `init_db.sh`, `setup_services.sh` checks, and the workflow validation in `deploy/start_agent.sh` | `/opt/llm/bin/llmctl <module>` | Rebuild the package module that holds the module, then redeploy with `deploy/deploy.sh` |

### 2.7 Detecting Leftover Test Workers

Parallel test runs (`uv run pytest ... -n logical`) start pytest-xdist worker subprocesses. When tests run on a host that also runs these services, the operator checks for leftover workers after every parallel run, especially after an interrupted or timed-out one:

```bash
ps -eo pid,ppid,stat,etime,time,args | grep -Ei 'pytest|xdist' | grep -v grep
```

A healthy post-run state is an empty result: no pytest or pytest-xdist process remains. A worker line whose `PPID` column is `1` is an orphan — its controlling pytest session is gone and the worker keeps accumulating CPU until it is stopped. No repository code cleans this up; escalation is to the operator: confirm the PID names a leftover test worker (never a service process under the production install root), then stop it. (Operationally observed — xdistl001 investigation 2026-12-19: an orphaned worker survived the 2026-12-07 run on this host; bounded scenarios on the pinned pytest-xdist 3.8.0 showed workers self-terminating when the controller exits, is interrupted, or is killed, so an orphan indicates the run terminated abnormally and requires the operator check above.)

---

## 3. DB Initialization

### 3.0 Platform DB Overview

The agent uses the SQLite databases listed below. The `rag`, `session`,
and `workflow` databases have a path key in `agent.toml` or fall back to `DbConfig`'s
Python-level default (`scripts/db/config.py`); see the auto-generated DB Path Reference
below for which. The other paths are set elsewhere: `eventbus.sqlite` by `db_path` in
`config/eventbus.toml`, `audit.sqlite` by `store_path` in `config/audit_writer.toml`,
`mcp_dedup.sqlite` by the `[dedup]` table of each `*_mcp_server.toml`, and `mdq.sqlite`
by `db_path` in `config/mdq_mcp_server.toml`.

| DB | Purpose |
|---|---|
| `rag.sqlite` | RAG documents, chunks, embeddings |
| `session.sqlite` | Agent sessions, messages |
| `workflow.sqlite` | Task tracking, event processing |
| `eventbus.sqlite` | Event Bus records |
| `audit.sqlite` | Audit store, owned by the Audit Writer |
| `mcp_dedup.sqlite` | Dedup ledger of the MCP dispatcher |
| `mdq.sqlite` | Markdown index of the MDQ server (derived store, not a platform database) |

This chapter owns deployment and provisioning facts; the SQLite-store inventory and its per-store attributes are maintained by [active databases](../41_db/db_08_active_databases.md), which this section reaches by link. `mdq.sqlite` is a derived index owned by the MDQ server, outside the four platform databases ([ADR-008](../10_adr/adr_02_05_008_db-sqlite-store-separation.md), Stores Outside the Platform Domains). `init_db.sh` does not create it: `deploy.sh` provisions the DB directory, and the MDQ service creates the file and its tables when it starts. Recovery is by re-indexing the Markdown files; the backup and rotation helpers do not cover it. The MDQ health check reports a missing database file or an unhealthy schema as degraded.

Schema details: `db_01_architecture_and_schema-overview-and-config.md`

### 3.1 Applying Schema

```bash
bash deploy/init_db.sh
```

**Responsibilities of init_db.sh:**
- Runs `llmctl db.create_schema` to initialize the rag, session, and workflow databases, including the mandatory `workflow.sqlite` tables (section 2.3)
- Creates `eventbus.sqlite` with the EventBus-owned tool (`llmctl eventbus.db_tools ensure`) at the `config/eventbus.toml` `db_path`; every database is create-only, none is migrated
- Refuses any `rag.sqlite`, `session.sqlite`, or `workflow.sqlite` whose shape does not match the current canonical schema by the shared fingerprint; the refusal names the differing table, column, index, or constraint
- Extra tables (including the legacy migration marker tables `schema_migrations` and `workflow_schema_version`) and missing tables are refused by the same exact-match comparison; there is no separate marker-table query or name-only table-presence check
- Verifies `eventbus.sqlite` with `eventbus.db_tools verify` (integrity and the shared schema fingerprint) and aborts on any deviation
- Initializes the dedup store (`mcp_dedup.sqlite`) through `shared.mcp_dedup` after validating the `[dedup]` table of every `*_mcp_server.toml`, then verifies the store file, `user_version`, identity row, and installation marker; any failure is `[FATAL]`
- Runs the recovery drill (`llmctl db.recovery_drill --domain all`) only when `RUN_RECOVERY_DRILL=1`; a failed drill is `[FATAL]`

The generalized gate is the shared validator `scripts/shared/schema_fingerprint`. It derives the canonical shape — tables, columns (name/type/nullability/default/pk), indexes, table-level constraints, foreign keys, and triggers (if any) — from each database's canonical DDL via `PRAGMA` on a fresh in-memory apply, and `assert_matches()` raises on any mismatch against the target connection, independent of any file-header field. `init_db.sh` runs it directly for `workflow.sqlite`, `rag.sqlite`, and `session.sqlite` and through `eventbus.db_tools verify` for `eventbus.sqlite`; the schema-creation entry points (`create_rag_schema`, `create_session_schema`, `create_workflow_schema` in `scripts/db/create_schema.py`) and the EventBus startup path (`_init_schema()` in `scripts/eventbus/db_conn.py`) enforce the same validator, so a malformed database is refused identically at deployment and at service startup.

Run `init_db.sh` before `setup_services.sh`. A database refused by the gates above is recreated, not migrated: archive it first (`rotate_all_dbs()`, `eventbus.db_tools rotate`), delete it, then run `init_db.sh`; no deployment script records or stamps a version on an existing database. `setup_services.sh` proves Event Bus liveness and readiness with a bounded poll before reporting success: a dead child, a persistent connection failure, or a `/health` body failing the readiness predicate (`liveness` and `readiness` both true: liveness requires the DLQ sweep task and the authorization sweep task to be running, readiness requires a connectable database) is fatal, with child cleanup and last-response logging; an HTTP 503 carrying only capacity-only `degraded_reasons` (`lock_wait_high`, `slow_consumers_detected`, `query_duration_high`, `broker_queue_backlog_high`, `subscribers_at_capacity`) is tolerated. The workflow definition must not contain `require_approval`; the loader rejects the key.

**Recreating `session.sqlite`.** `session.sqlite` has no incremental migration, so a schema change to it requires recreating the file. The recreated file is empty: sessions, messages, diagnostics, and Episodic Memory are not recovered (ADR-020 DD-09), and past sessions can no longer be loaded.

| Step | Action |
|---|---|
| 1. Prepare | Export sessions worth keeping with `/session export` |
| 2. Stop | Stop the agent |
| 3. Archive | Archive every DB with `rotate_all_dbs()` (db_07, DB Recreation Procedure, Step 1) |
| 4. Delete | Delete only `session.sqlite` (`session_db_path` in `agent.toml`) |
| 5. Create | Run only `create_session_schema()`; do not touch other DBs |
| 6. Episodic Memory | Not carried over by recreation. To keep it, restore a verified backup of the whole Session DB instead of recreating; this is the final policy (ADR-020 DD-09) |
| 7. Verify | Confirm the new column with `PRAGMA table_info(sessions)` |

### 3.2 Deployment Checklist

- [ ] `config/workflows/default.json` exists
- [ ] `deploy.sh` finished successfully (no [FATAL] errors)
- [ ] `init_db.sh` reported all mandatory tables and no legacy migration markers
- [ ] `setup_services.sh` passed pre-flight checks
- [ ] `setup_services.sh` reported no `[FATAL]` Event Bus credential error, meaning EVENTBUS_AUTH_TOKEN is set in the environment file or shell
- [ ] Each Event Bus publisher and consumer process is configured with its own per-role token, and every consumer token has explicit `consumer_authorization` (`eventbus_07_configuration-and-operations.md`, Token Distribution)

### 3.3 Failure Modes

| Symptom | Failing Script | Remediation |
|---|---|---|
| `[FATAL] Missing required workflow definition` | deploy.sh | Add `config/workflows/default.json` |
| `[FATAL] Workflow definition failed validation; aborting deployment.` | deploy.sh | Fix JSON validation error |
| `[FATAL] Deployed workflow definition checksum does not match source; deployment corrupted.` | deploy.sh | Re-run `deploy.sh`, check filesystem integrity |
| `[FATAL] Workflow database schema is missing or incomplete.` | setup_services.sh | File absent: run `init_db.sh` |
| `[FATAL] Database schema does not match the current schema (workflow/rag/session).` | init_db.sh | Automatic migration is not supported: archive the database (`rotate_all_dbs()`), remove or rename it, and run `init_db.sh` to create a new database using the current schema |
| `[FATAL] Workflow database schema does not match the current schema.` | setup_services.sh | Archive the database (`rotate_all_dbs()`), remove or rename it, and re-run `init_db.sh` |
| `[FATAL] LLM services did not become ready within <N> attempts` | setup_services.sh | Start `agent-llm` (or `embed-llm` under `LLM_GATE_STRICT=1`); an unreachable `embed-llm` alone only warns |

For detailed diagnosis and recovery commands per failure mode, see [Workflow Deployment Runbook](../23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md#workflow-deployment-runbook).

Regarding why these deployment requirements are mandatory (design decisions for auditing, recovery, and persistence of workflow state), see [ADR-001](../10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md).

### DB Path Reference (auto-generated)

<!-- AUTO-GENERATED: generate_reference_table.py db-path-reference -->
Generated from `scripts/db/config.py` and `config/agent.toml`. Do not hand-edit between the guard comments; run `python tools/generate_reference_table.py --type deployment` to refresh.

| DB | Config key | Set in `agent.toml`? |
|---|---|---|
| `rag.sqlite` | `rag_db_path` | Yes |
| `session.sqlite` | `session_db_path` | Yes |
| `workflow.sqlite` | `workflow_db_path` | Yes |
<!-- END AUTO-GENERATED -->

`mdq.sqlite` is not in the table above because the table is generated only from `scripts/db/config.py` and `config/agent.toml`. For the MDQ store's owner, configuration source, and rebuild procedure, see [active databases](../41_db/db_08_active_databases.md) and [MDQ tools](../22_mcp/mcp_04_04_mdq.md).

## Keywords

- deployment
- environment
- setup
- installation
- provisioning
- operations
- llama-cpp
- sqlite-vec
- db-initialization
