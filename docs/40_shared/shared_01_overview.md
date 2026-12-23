---
title: "Shared and DB Layer Overview"
area: shared
tags:
  - shared
  - db
  - overview
  - purpose
  - scope
  - out-of-scope
  - layer-structure
  - responsibilities
  - architecture
  - import-direction
  - constraints
  - executive-summary
  - ai-reference
related:
  - shared_00_document-guide.md
  - shared_02_01_types_and_protocols-core-types.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
  - db_01_architecture_and_schema-overview-and-config.md
  - db_04_api_and_operations-module-boundaries-and-helper.md
  - governance_03_issue-and-uncertainty-management.md
  - db_08_active_databases.md
  - agent_05_llm-and-streaming.md
  - adr_02_05_008_db-seven-sqlite-store-separation.md
  - db_02_architecture_and_schema-schema-reference.md
  - db_05_api_and_operations-protocol-and-backend.md
---

# Shared and DB Layer Overview

- Document guide → [shared_00_document-guide.md](shared_00_document-guide.md)

## 1. Purpose

This document provides an overview of the `shared/` and `db/` layers. It covers purpose, scope, dependencies, import constraints, and the overall architecture of persistent data.

**Key Points:**
- `shared/` provides cross-cutting infrastructure: configuration loading, logging, types, tool routing, OTel, and DTOs.
- `db/` provides persistent storage: SQLite connection management, schema creation, store protocols, and maintenance.
- Both are low-level dependencies used by all other layers (`agent/`, `mcp_servers/`, `rag/`).

---

## 2. Scope

**In Scope:**
- `shared` provides configuration types, DTOs, logging infrastructure, caching, and client abstractions.
- `db` provides schema management, migration, store protocols, backend implementations, and recovery.
- The SQLite database files listed in [db_08_active_databases.md](../41_db/db_08_active_databases.md)

**Out of Scope:**
- MCP server implementations (`mcp_servers/`)
- RAG pipeline logic (`rag/`)
- Agent REPL (`agent/`)
- LLM and embedding servers (external processes)
- Distributed or replicated SQLite configurations
- External vector databases (only in-process `sqlite-vec` is supported)
- Detailed LLM communication protocols (handled in [agent_05_llm-and-streaming.md](../23_agent/agent_05_llm-and-streaming.md))

---

## 3. Overall Layer Structure

``` text
External Libraries
        ↑
   shared/          ← Bottom layer. All other layers depend on this.
        ↑
       db/           ← Depends only on shared/
        ↑
  rag/ | mcp_servers/   ← Depend on db/ and shared/
        ↑
      agent/           ← Depends on all layers
```

Import direction is enforced by `.importlinter`. Violations cause `lint-imports` to fail.

---

## 4. Responsibilities of `shared/`

Bottom layer. All other layers depend on it.

**Ownership:** `shared` owns configuration types, DTOs, logging infrastructure, caching, client abstractions (LLM/MCP), token measurement, format utilities, OTel tracing, constants, streaming protocol, and the capacity vocabulary.

The embedding vector contract is `shared/vector_validation.py`: the element count (when the caller supplies the expected dimension), the numeric element type (booleans, strings, and null are rejected), finiteness, the float32 range, and the stored-BLOB form of the same rules. It also unwraps the embed endpoint response into the flat vector, accepting the object shape and the list-of-one-object shape and returning none for any other shape. It returns a structured violation and imports only the standard library; the dimension itself is also defined there (`get_embedding_dims()`), and the rule functions take the expected value from the caller.

The capacity vocabulary is `shared/capacity_metrics.py`: the metric names, the units, the severity levels, the severity-direction rule, the warning and critical classification, and the revalidation state. It is a pure vocabulary leaf that imports no layer module, which is the claim the import-direction rule enforces; the measurements, the integrity condition, and the thresholds are supplied by the caller, and an unconfigured threshold assigns no level. No numeric value is stated here: the values live in configuration.

The episodic vocabulary is `shared/episodic_values.py`: the event-type, resolution-state, and
relation-type value sets, the expiring resolution-state subset, and the default resolution state,
each defined once as a constant and assembled into ordered tuples. It is a pure vocabulary leaf
that imports no layer module, which is the claim the import-direction rule enforces and the reason
the vocabularies could not live in `agent`: `shared` is the leaf both `db` and `agent` may import.
The consumers read the values from this home, and the pins that keep them equal live in
`tests/db/test_session_consistency.py` and `tests/db/test_episodic_retention.py`.

**NOT in `shared/`:**
- Schema definitions, query execution, DB connection management → `db/`
- Business logic for tool calls → `agent/`
- RAG pipeline control → `rag/`

---

## 5. Responsibilities of `db/`

`db/` depends only on `shared/`.

**Ownership:** `db` owns schema management, migration, store protocols, backend implementations, recovery.

**NOT in `db/`:**
- Common type definitions → `shared/`
- Tool execution logic → `shared/tool_executor.py`
- LLM communication → `shared/llm_client.py`

---

## 6. Import Direction Constraints

**Rule:** `shared/` → external libraries only. Imports from `agent/`, `mcp_servers/`, `rag/`, or `db/` are **prohibited**.

**Rule:** `db/` → `shared/` only. Imports from `agent/`, `mcp_servers/`, or `rag/` are **prohibited**.

Enforced by `.importlinter` (violations cause `PYTHONPATH=scripts uv run lint-imports` to fail).

Critical constraint: `orjson.dumps()` returns `bytes` (`not str`). If a `str` is required, you must call `.decode()`. For asynchronous HTTP, use `httpx.AsyncClient` instead of `requests`.

---

## 7. Persistent Data Overview

The store inventory, the platform-database term and every store count live in [db_08_active_databases.md](../41_db/db_08_active_databases.md); this page states no inventory or count. See [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) for the separation decision.

---

## 8. Other Key Constraints

Constraints not already covered above (import direction, JSON library, HTTP client — see Import Direction Constraints above):

- **Configuration Format:** TOML / JSON under the deployed config directory — see [Process Separation Policy](shared_03_01_runtime_and_execution-config-and-logging.md#2a-process-separation-policy-config-isolation-policy) for the ownership table
- **Log Messages:** English only (do not use Japanese in code comments or logs)
- **SQLite WAL:** Use `PRAGMA journal_mode=WAL` for all connections
- The production configuration validator lives in the agent package (`agent/production_config_validator.py`) and is described in the agent configuration document; it validates required keys and `allowed_tools`; a configuration naming the removed per-tool maps is rejected as unknown keys at validation

---

## 9. Summary

`shared/` is the lowest dependency layer and `db/` depends only on `shared/`; `db/` is the canonical source for schema definitions. All persistent data resides in SQLite files (see Persistent Data Overview).

## Keywords

- shared
- db
- overview
- purpose
- scope
- out-of-scope
- layer-structure
- responsibilities
- architecture
- import-direction
- constraints
- executive-summary
- ai-reference
