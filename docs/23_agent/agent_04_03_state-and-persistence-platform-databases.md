---
title: "Agent State and Persistence - Platform Databases"
area: agent
tags:
  - agent
  - state
  - persistence
  - platform-databases
  - workflow-sqlite
related:
  - agent_00_document-guide.md
  - agent_02_runtime-architecture.md
  - agent_03_01_turn-processing-flow-overview.md
  - agent_03_03_turn-processing-flow-workflow-engine.md
  - agent_09_01_data-layer-session-db.md
  - adr_02_05_008_db-sqlite-store-separation.md
  - db_01_architecture_and_schema-overview-and-config.md
  - db_02_architecture_and_schema-schema-reference.md
  - db_06_api_and_operations-maintenance-and-rotation.md
  - db_07_api_and_operations-recovery-and-reference.md
  - db_08_active_databases.md
  - db_09_mcp_dedup_and_execution_snapshot.md
---

# Agent State and Persistence - Platform Databases

- Runtime Architecture → [agent_02_runtime-architecture.md](agent_02_runtime-architecture.md)
- Turn Flow → [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md)
- Workflow Engine → [agent_03_03_turn-processing-flow-workflow-engine.md](agent_03_03_turn-processing-flow-workflow-engine.md)
- Data Layer (Schema) → [agent_09_01_data-layer-session-db.md](agent_09_01_data-layer-session-db.md)

## Purpose

To document the Agent layer's persistence access boundaries: which store each Agent component owns, how it reaches that store, and where each store fact is documented. The store inventory, schema and table detail, configuration-key lists, backup and rotation, recovery sequences, and Workflow engine detail are not maintained here; each is reached by a link to the document that owns it, listed under Canonical DB documentation references.

## Agent-facing persistence domains

The Agent runtime directly or indirectly participates in four persistence domains: Session, RAG, Workflow, and Event Bus. The scoped term `platform database` names the four databases that [db_08](../41_db/db_08_active_databases.md) defines: `rag.sqlite`, `session.sqlite`, and `workflow.sqlite`, which have path keys in the DB-layer configuration, and `eventbus.sqlite`, whose path is `db_path` in `config/eventbus.toml`; the full store inventory, including the stores outside the four persistence domains named above, and the separation rationale are owned by that document, [db_01](../41_db/db_01_architecture_and_schema-overview-and-config.md), and [ADR-008](../10_adr/adr_02_05_008_db-sqlite-store-separation.md). Event Bus is out of scope for this document.

## Direct and indirect access paths

- `AgentSession` accesses only `session.sqlite` and imports nothing from the RAG layer. Diagnostic logs (`session_diagnostics`) are written by `DiagnosticStore`.
- RAG document operations (ingestion, search, chunk management) are performed through the RAG MCP path, not through the session object.
- Workflow state is reached only through `StateStore` and the `WorkflowEngine`; no slash command exposes `workflow.sqlite` directly for maintenance.
- `agent/repository_gateway.py` is a tool-call execution gate and is not part of DB responsibility boundaries.

## Ownership boundaries from the Agent perspective

`session.sqlite` is owned by `AgentSession` (`agent/session.py`) and, for Episodic Memory, `MemoryStore` (`agent/memory/store.py`); `workflow.sqlite` by `StateStore` (`agent/workflow/state_store.py`); `rag.sqlite` by the RAG MCP server (`scripts/mcp_servers/rag_pipeline/`).

Configuration sources, backup, and rotation are owned by [db_08](../41_db/db_08_active_databases.md) and [db_06](../41_db/db_06_api_and_operations-maintenance-and-rotation.md); schema and table detail is owned by [db_02](../41_db/db_02_architecture_and_schema-schema-reference.md).

### Service Responsibility Boundaries

Maintenance is split by database: `DbMaintenanceService` (`agent/services/db_maintenance_service.py`) covers `session.sqlite` (stats, health, checkpoint, vacuum, purge, session recovery, and Episodic retention) and `RagMaintenanceService` (`agent/services/rag_maintenance_service.py`) covers `rag.sqlite` (RAG stats, FTS/vector rebuild, consistency, recovery). Both are thin wrappers over `db/maintenance.py`, which has no imports from `rag/`. Backup and rotation are owned by [db_06](../41_db/db_06_api_and_operations-maintenance-and-rotation.md).

Boundaries:

- `/session stats|health|checkpoint|vacuum|purge|recover|retention` target `DbMaintenanceService`; `/session rag-consistency|rag-rebuild-fts|rag-prune-vec|rag-recover` target `RagMaintenanceService`.
- Memory has no service-owned delete method. The retired memory shape's age-based delete path is historical record and is not defined under `scripts/`; retention runs through `DbMaintenanceService.run_retention()`, which delegates to `run_retention()` in `db/episodic_retention.py`, and age alone never authorizes deletion (SHARED-003, ADR-008 DD-23).

## Session and Episodic Memory logical ownership

The memory layer (`MemoryStore` in `agent/memory/store.py`) is read-only at HEAD and uses `SQLiteHelper("session")`: `iter_events()` is its only read accessor, and it performs no write. Episodic Memory is persisted in `session.sqlite` by `save_event()` in `agent/memory/write_ops.py`, where events and relations are authoritative and the FTS and Vector indexes are derived (ADR-008). No JSONL file exists for Agent memory; `JsonlMemoryStore` is the historical name of the retired store and is not present in `scripts/agent/memory/` (SHARED-003). The layer is separate from `rag.sqlite` and independent from the RAG document/chunk embedding store.

The file is shared physically, but the data has separate logical owners. `AgentSession` owns `sessions`, `messages`, and `session_diagnostics`; Episodic Memory has its own logical owner. Session operations never write Episodic Memory data, and Episodic Memory operations never write the session tables. Deleting a session leaves Episodic Memory in place; there is no session-scoped Episodic deletion and no user-level deletion API.

## Workflow execution state and `tool_call_state`

`StateStore` manages tasks, attempts, artifact references, stage-level idempotency, and the tool-call lifecycle in `workflow.sqlite`, through the operation modules under `agent/workflow/`. Task status, attempt leases, retries, and stale-attempt recovery are documented in [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md).

At the Agent level, `tool_call_state` holds the lifecycle of each dispatched tool call (`pending` / `dispatch_starting` / `dispatched` / `response_received` / `completed` / `failed` / `interrupted` / `outcome_unknown` / `reconciliation_required`): stale rows of the current session's tasks (past `pending_timeout_minutes` in `config/agent.toml`, or at once when another, already ended task left them) are classified (`interrupted` for a call that never reached the wire, `outcome_unknown`, which is never replayed, for one already dispatched) and surfaced to the next LLM turn as a control message. After a completed turn, an offered row that was not replayed moves to `reconciliation_required`. `begin_stage_if_new` checks the `event_id` and starts an attempt atomically (check and insertion in a single transaction), so a stage is not started twice. The full column contract, migration path, and the replay decision table, including the distinction between the task-scoped `task_nonce` and the content-derived transport dedup key, are documented in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md).

The former `execution_snapshots` table is retired: no code path ever wrote it, fresh databases no longer create it or the `tool_call_state.snapshot_id` foreign key, and a legacy database that still carries the empty table fails startup under exact fingerprint matching and is archived and recreated by the operator.

## Prohibited direct access

Each database must only be accessed by its owner module. Direct access to other databases is prohibited.

Once an `audit.sqlite` domain is approved, this document may describe only the Agent-to-Audit-Writer access boundary; audit schema, recovery, retention, and capacity belong to the DB documentation.

## Canonical DB documentation references

- Store inventory and the scoped count vocabulary: [db_08](../41_db/db_08_active_databases.md)
- Separation rationale, `DbConfig`, and connection behavior: [db_01](../41_db/db_01_architecture_and_schema-overview-and-config.md) and [ADR-008](../10_adr/adr_02_05_008_db-sqlite-store-separation.md)
- Schema and table detail: [db_02](../41_db/db_02_architecture_and_schema-schema-reference.md)
- Archive-and-recreate and corruption recovery: [db_07](../41_db/db_07_api_and_operations-recovery-and-reference.md)
- Configuration keys, backup, and rotation: [db_08](../41_db/db_08_active_databases.md) and [db_06](../41_db/db_06_api_and_operations-maintenance-and-rotation.md)
- Task status, attempt leases, retries, and stale-attempt recovery: [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md)
- `tool_call_state` column contract and dedup key: [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md)

## Keywords

- platform databases
- StateStore methods
- task/attempt/approval/artifact operations
