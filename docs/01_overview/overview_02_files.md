---
title: "File Structure"
area: overview
tags:
  - file-structure
  - build
  - llama-cpp
  - models
  - gguf
  - deployment
  - rag
  - rag-src
  - crawler
  - chunk-splitter
  - ingester
  - embedding
  - scripts
  - agent
  - mcp-server
  - shared
  - db
  - sqlite
  - configuration
  - toml
  - agent-toml
  - mcp-server-config
  - rag-config
  - eventbus
  - logs
  - system-configuration
related:
  - overview_00_document-guide.md
  - overview_01_01-arch-process.md
  - overview_01_02-arch-pipelines.md
  - overview_01_03-arch-features.md
  - deployment_01_deployment.md
  - db_08_active_databases.md
---

# File Structure

Architecture Overview → [`overview_01_01-arch-process.md`](overview_01_01-arch-process.md), [`overview_01_02-arch-pipelines.md`](overview_01_02-arch-pipelines.md), [`overview_01_03-arch-features.md`](overview_01_03-arch-features.md)

## 3. File Structure

This document covers the file structure by logical directory boundaries: build and models, RAG, scripts, shared infrastructure, configuration, and miscellaneous.

## 3.1 Build and Models

See `deploy/` for the current file layout.

### Build Component Responsibilities

**Build artifacts** — Compiles and maintains the inference runtime. Owns the compiled shared libraries and headers produced by the build process. Consumed by the deployment layer.

**Model assets** — Chat and embedding model weights acquired independently. Consumed by their respective LLM processes. Dependency direction flows from model acquisition into these components.

### Deployment Artifacts

**Build scripts** — One-time setup operations: sqlite-vec extension compilation, Nuitka binary packaging of the agent and MCP servers, Python script and configuration deployment, and SQLite schema initialization. Each runs sequentially; later steps depend on earlier ones completing successfully.

**Service orchestration** — Runs the workflow pre-flight checks and starts the Event Bus; requires workflow definitions validated and database tables present before starting. MCP servers are started by the agent as subprocesses on agent startup. LLM services (`embed-llm`, `agent-llm`) are not started by any deployment or startup script (`init.d/` holds example launchers that are not deployed) and must already be running (see [deployment_01_deployment.md](../90_deployment/deployment_01_deployment.md)).

**Agent launcher** — Starts the AgentREPL process by launching the compiled agent binary. Before the agent starts, it starts the Audit Writer and waits until the Writer is ready (a Writer that already answers is reused; the agent does not start without a ready Writer), and it stops a Writer it started after the agent has exited. It prefers the production install root over the repository root only for the `.env` lookup, `PYTHONPATH` and the `pyproject.toml` check. Dependent on service orchestration completing first.

### Startup Sequence Dependencies

Workflow validation is a hard prerequisite for both deployment and service orchestration. Database existence check is a precondition for service orchestration.

Startup order: build scripts → deployment → schema initialization → service orchestration → agent launcher

### Reason for Process Separation

Deployment is split into separate scripts under `deploy/`, each an independent bash script using `set -euo pipefail`.
- One-time steps (such as building the sqlite-vec extension) are not repeated on every deployment.
- Each step can be re-run on its own, for example `start_agent.sh` can be run again without re-running the deployment steps.

## 3.2 RAG Files

The RAG working directory is set by `rag_src_dir` in `config/crawler.toml`, `config/chunk_splitter.toml`, and `config/ingester.toml` (`/opt/llm/rag-src` as shipped).

### RAG Component Responsibilities

**Crawled content** — Raw crawled data collected by the crawler process. Owned by the crawler; feeds into the chunking stage. Dependency direction flows from crawler into this component.

**Chunked content** — Produced by the chunk_splitter process from crawled content. Feeds into the ingester stage. Dependency direction flows from chunk_splitter into this staging area.

**Post-ingestion staging** — Files moved here by the ingester after successful database insertion. No automated retention or cleanup applies to this staging area; files accumulate until removed manually.

**Vector search extension** — SQLite extension module providing vector search capability. Runtime dependency of the RAG pipeline's vector store layer.

### Data Flow Dependencies

Crawler produces crawled content consumed by chunk_splitter; chunk_splitter produces chunks consumed by ingester for database insertion; ingester moves processed files to post-ingestion staging; vector search extension supports embedding similarity queries across all stages.

## 3.3 Scripts: Agent Core and Memory

### Key Directories and Responsibilities

- `scripts/agent/` — Agent REPL package: entry point, startup sequence, turn control, tool execution and policy, session management, lifecycle of MCP server processes, and diagnostics.
- `scripts/agent/memory/` — Memory subpackage: data model, storage, search, ingestion, injection, and scoring.

For the per-file layout, refer to the repository tree under these directories.

### Notes on Changes

- When changing tool approval flow, check both `tool_approval.py` and `repository_gateway.py` together.
- When changing memory search algorithms, check both `retriever.py` and `scoring.py` together.

## 3.4 Shared Infrastructure: .venv/ and scripts/db/

See `.venv/` for the virtual environment contents. See `scripts/db/` for the DB layer package. See `scripts/shared/` for the current file layout.

### Virtual Environment (.venv/)

Python virtual environment managed by uv; `uv.lock` tracks the dependency list. Owned by the build/deployment process; consumed by all Python processes.

### Database Domains

Seven isolated SQLite stores (see [db_08_active_databases.md](../41_db/db_08_active_databases.md)): four platform databases (`rag.sqlite`, `session.sqlite`, and `workflow.sqlite`, with path keys in the DB-layer configuration, and `eventbus.sqlite`, whose path is `db_path` in `config/eventbus.toml`), the audit store `audit.sqlite` owned by the Audit Writer process (ADR-018), and two stores outside the platform domains, `mcp_dedup.sqlite` (the shared MCP dispatcher's dedup ledger) and the `mdq-mcp`-owned `mdq.sqlite`. Each platform database operates in WAL mode; persistence separated by domain to isolate different write patterns, limit failure impact, and clarify ownership. See ADR-008 for the rationale behind the per-domain separation. Shared DB path builder via `DbConfig` dataclass in `config.py`.

### DB Layer Package (scripts/db/)

Schema initialization, connection management (WAL mode, busy_timeout), and maintenance operations. Module boundaries: see `db_08_active_databases.md`.

### Shared Infrastructure Components (scripts/shared/)

Shared by the agent and MCP servers: LLM client and transport (SSE streaming, retry), tool routing and execution, configuration loading and health tracking, and common utilities. See `scripts/shared/` for the module list.

### Design Intent and Operational Specifications

#### Health Check-Based Dispatch Control

Health checks using `mcp_health.py` enable dispatch control based on server status (HEALTHY/DEGRADED/UNAVAILABLE/HALF_OPEN).

#### Drift Validation Behavior

Live routing drift (live `/v1/tools` against `ToolRegistry`), declared write-classification drift, and duplicate tool ownership across servers are always FATAL and abort startup.

## 3.5 Configuration

See `config/` for the current file layout.

### Configuration Directory Structure

**`config/workflows/default.json`** — Default workflow definition file; required by deploy.sh and setup_services.sh for startup validation. Owned by the deployment process; consumed by all services requiring workflow definitions.

**`config/agent.toml`** — Settings read only by the agent process: DB paths, embedding URLs, and the MCP server connection descriptors the Agent uses. No other process (including MCP servers) reads this file.

**`config/<key>_mcp_server.toml`** — Per-MCP-server configuration files (one per server, for example `shell_mcp_server.toml`); each contains the server's service-specific settings such as allowlists and the auth token reference.

### Per-Process Config Isolation Policy

Each process reads only its own config file; the MCP servers read their respective `<key>_mcp_server.toml` files and the agent reads `agent.toml`. The policy, its enforcement and exceptions are defined in [overview_01_01-arch-process.md](overview_01_01-arch-process.md) and ADR-002.

### MCP Server Configuration Responsibilities

MCP server configs define service-specific settings (allowlists, limits, auth token reference). Transport, URL, and startup settings for each server are defined in `config/agent.toml` (`McpServerConfig`). Each MCP server has its own config file because each server operates independently and may have different requirements.

## 3.6 Miscellaneous

See `scripts/eventbus/` for the current file layout. See `conf.d/` for per-server environment files holding operational credentials (the TOML configuration files are under `config/`).

### Event Bus Architecture

The event bus is a standalone service that provides publish-subscribe messaging with SQLite-backed persistence and delivery guarantees. No Agent, RAG, or MCP runtime component publishes to or subscribes from it; the repository contains no Event Bus client module.

### Delivery Mechanisms

At-least-once delivery via SQLite transactional writes ensures no event loss during normal operation. A retry mechanism handles transient failures, with a dead letter queue (DLQ) capturing messages that exceed the maximum retry threshold. DLQ inspection and recovery are performed through dedicated endpoints; requeuing restores events to the active queue. Replay functionality (independent of DLQ recovery) allows consumers to reload from past offsets.

### Persistence Layer

SQLite-based event store with WAL mode for concurrent access. Events are indexed by topic and sequence number.

### Configuration Files (conf.d/)

Per-MCP-server environment files under `conf.d/` for `cicd-mcp`, `git-mcp`, `github-mcp`, and `web-search-mcp`. The cicd and github files hold `GITHUB_TOKEN`; the git file defines no variables (comments only); the web-search file lists search-provider API keys that no code under `scripts/` reads (see [deployment_01_deployment.md](../90_deployment/deployment_01_deployment.md)). MCP authentication tokens are not part of `conf.d/`. These files contain sensitive settings and are managed separately from code.

## Keywords

- file-structure
- build
- llama-cpp
- models
- gguf
- deployment
- rag
- rag-src
- crawler
- chunk-splitter
- ingester
- embedding
- scripts
- agent
- mcp-server
- shared
- db
- sqlite
- configuration
- toml
- agent-toml
- mcp-server-config
- rag-config
- eventbus
- logs
- system-configuration
