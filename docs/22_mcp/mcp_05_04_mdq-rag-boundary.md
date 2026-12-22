---
title: "MCP Security and Safety Model: MDQ vs RAG Boundary"
area: mcp
tags:
  - mcp
  - security
  - safety-model
  - mdq
  - rag
related:
  - mcp_00_document-guide.md
  - mcp_05_01_access-control-and-allowlists.md
  - mcp_05_02_auth-profiles-and-sandboxing.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - mcp_05_05_mdq-enforcement-and-lockdown.md
---

# MCP Security and Safety Model: MDQ vs RAG Boundary

## MDQ vs RAG boundary

### Purpose

Clearly defines the ownership boundaries between MDQ (Markdown Context Compression Engine) and RAG (Retrieval Augmented Generation), enabling engineers to decide which system to use for a specific task.

---

### When to use MDQ

Use MDQ when:

- Content is **Markdown only** (`.md`, `.markdown` files).
- Queries are related to **structure-aware search**: outlines, headings, hierarchical context.
- **Markdown-specific parsing** is required (section extraction, heading-based chunk boundaries).
- Workload is **low to medium volume** (thousands to tens of thousands of documents).

MDQ is optimized for Markdown documents where structural understanding is more critical than semantic embedding quality.

**Database:** `mdq.sqlite` (separate from `rag.sqlite`)
**Status:** Production ready

---

### When to use RAG

Use RAG when:

- Content is **multi-format**: PDF, HTML, text, code, Markdown, etc.
- **Semantic search** via embeddings (similarity-based search) is required.
- **Chunking strategies** beyond heading-based splitting are needed (recursive, token-based, etc.).
- Workloads are **large scale**, or require **refinement** (reranking, hybrid search with RRF).
- A **document ingestion pipeline** with metadata extraction and validation is required.

RAG is the primary document retrieval system for the agent layer. It supports generic search across all content types.

Served via `rag-pipeline-mcp`. There is no standalone search-only tool: search is an inseparable stage within `rag_run_pipeline` or `rag_debug_pipeline`.
**Database:** `rag.sqlite`
**Status:** Production ready

---

### Data Ownership

| System | Database | Owner |
|---|---|---|
| MDQ | `mdq.sqlite` | mdq-mcp server (MCP layer) |
| RAG | `rag.sqlite` | rag-pipeline-mcp server (MCP layer) |

Neither system has direct access to the other's database. Each maintains its own schema, indexes, and search logic: the MCP server that owns the database is the final enforcement point for that database, and the Agent layer reaches it only through tool calls. Import direction is enforced by the three `.importlinter` contracts `mdq-no-rag`, `rag_pipeline-no-mdq`, and `agent-no-mdq`; reaching another layer's store is enforced by the AST call check in `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (`test_mdq_layer_has_no_rag_sqlite_references`, `test_rag_pipeline_layer_has_no_mdq_sqlite_references`), which reads `mcp_servers/mdq`, `mcp_servers/rag_pipeline`, `agent`, and `shared`. The exception policy for that check is in `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`.

---

### Agent Access Patterns

The agent layer accesses both systems exclusively through **MCP tool calls**.

1. **Normal path:** The agent calls tools via MCP routing (`ToolRouteResolver`, `scripts/shared/route_resolver.py`). All tool calls pass through the MCP server abstraction layer.
2. **Administrator exception (`rag.sqlite` only):** The `/session rag-consistency`, `/session rag-rebuild-fts`, and `/session rag-prune-vec` commands in the Agent REPL access `rag.sqlite` directly through `RagMaintenanceService` (`scripts/agent/services/rag_maintenance_service.py`) for maintenance tasks. They are the only Agent-layer access to a database an MCP server owns, they are invoked by an operator and not by the LLM tool path, and `SQLiteHelper("rag")` in `scripts/agent/` appears only in that service (`tests/mcp_servers/mdq/test_mdq_rag_boundary.py::test_agent_layer_rag_sqlite_access_only_in_maintenance_service`).
3. **Direct DB access (prohibited):** Application code must NOT create a SQLite connection for `mdq.sqlite` or `rag.sqlite` outside the layer that owns it; importing `sqlite3` for row factories and exception types is not itself a violation. Always use MCP tools. The import direction is proven by the `agent-no-mdq` contract, and connection creation by `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (`test_agent_layer_has_no_direct_mdq_sqlite_access`, `test_shared_layer_has_no_direct_mdq_rag_sqlite_access`); the check resolves each call from the parsed tree: an aliased import and a connection created inside a wrapper function are found, comment text is not, and dynamic access through `importlib` or `getattr` is not resolved, so it is a source-level guard rather than a runtime guarantee.

### RAG and Agent Responsibility Boundary

`RagPipeline` (`scripts/rag/pipeline.py`) handles the core RAG logic.
`rag-pipeline-mcp` (`scripts/mcp_servers/rag_pipeline/`) provides the production boundary via `RagPipelineMCPService` / `RagPipelineMCPServer`.
Direct imports are for testing and development purposes only.
*Note: This is currently a convention rather than enforced by `.importlinter` (the `agent -> rag` direction is currently permitted), so it is not one of the enforced directions; a convention proves nothing, while the three contracts and the AST call check enforce what they name.*

---

### Routing Policy

#### 1. Routing Heuristics (Classifier)

The agent uses a lightweight classifier (`agent/mode_classification.py`) to guide whether to choose MDQ or RAG based on the user query.

Queries containing Markdown structural terms (e.g., "heading", "outline", "hierarchy", "section", ".md", "table of contents") are classified as MDQ; otherwise, they default to RAG.

The classifier injects a single-line system prompt hint (~20-40 tokens) before each LLM turn. Since LLMs may not always follow this, use override mode if deterministic routing is required.

#### 2. Availability Fallback

| Condition | Behavior |
|---|---|
| MDQ selected, but `mdq-mcp` unavailable | Log WARNING; fallback to RAG hint. Availability is the live registry membership of `search_docs`, not a health call (`scripts/agent/mode_classification.py::classify_and_inject_mode()`) |
| RAG selected, but `rag-pipeline-mcp` unavailable | Return error; no fallback. The classifier performs no RAG availability check, so the failure surfaces from the tool call itself through `scripts/shared/tool_transport_invoker.py` |
| Override mode (`config_mode` = `mdq` or `rag`) | System prompt routing hint (`mode_classification.py::resolve_mode()`, `mode_classification.py::classify_and_inject_mode()`); an unknown `config_mode` value falls through to the classifier; tool call failure returns error via `scripts/shared/tool_transport_invoker.py` |

A heuristic validation pass (`_validate_classification()` in `scripts/agent/mode_classification.py`) falls back to the RAG hint only for a classifier-derived result with no matching keyword; an explicit override (`config_mode` = `mdq` or `rag`) is not validated, and classification and validation read the same keyword set. Proven by `tests/agent/test_mode_classification.py` for the fallback, and by `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (`test_mdq_layer_has_no_rag_sqlite_references`) for the boundary the classifier routes within.

RAG is always the preferred fallback in production environments.

---

### Migration Criteria: MDQ to RAG

Consider migrating from MDQ to RAG when:

- Content volume exceeds approximately 100,000 documents.
- Non-Markdown content types need to be ingested alongside Markdown.
- Semantic similarity search quality becomes a bottleneck.
- Document deduplication or deduplication-aware search is required.

There is no automatic migration path. Migration requires re-ingestion via the RAG pipeline.

---

### Guidance

For production workloads requiring general document search, prioritize `rag-pipeline-mcp`. Use `mdq-mcp` only for Markdown-specific structural queries where embedding quality is not critical. Both systems are production ready (MDQ: FTS5 search and indexing; RAG: ingestion pipeline, embeddings, hybrid search with RRF).

## Keywords

- mcp
- security
- safety-model
- mdq
- rag
- mdq-rag-boundary
- routing
- classifier
- data-ownership
- migration-criteria
