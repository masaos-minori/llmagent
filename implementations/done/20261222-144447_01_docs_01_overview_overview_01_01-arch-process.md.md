## Goal
- Add the Audit Writer to the process topology of `docs/01_overview/overview_01_01-arch-process.md` as an independent process with IPC clients, keep call edges and start/stop management edges separate, and state the per-process configuration isolation rule once (`REQ-001`: Audit Writer entry; `REQ-002`: edge separation; `REQ-003`: single isolation rule; `REQ-005`: no unsupported edge).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the process page only: front matter `related`, the "2.1 Process Topology" intro sentence and the three bold lists (responsibilities, owned state, dependency direction), the "Reason for per-process configuration separation" paragraph (deleted), and the "Configuration File Isolation Policy" section (process list and table).
- Out of scope: see the Out of Scope section.

## Assumptions
- Step 3a re-verification (the evidence check reported changed `scripts/mcp_servers/*` and uncommitted `scripts/agent/*` files): `scripts/mcp_servers/server.py` still imports `audit_store.client` and `audit_store.socket_writer` (the change since the Plan was 6 lines of the posture gate); `scripts/agent/tool_audit.py` imports `audit_store.client`; `scripts/agent/orchestrator.py` builds an `AuditEventEmitter` and emits turn events; `deploy/start_agent.sh` still starts the Writer first (section `audit-writer`), reuses a ready Writer, and stops it last. The Plan claims hold.
- Overlap judgment (Step 2): the overview001 Plan edits another file's paragraph and the overview004 Plan edits Memory and WAL wording on other Overview pages; this page is not a target of either, so the overlap with this page is none. Apply order for the Overview file page is in the seq 02 document.
- The Overview summarizes only the boundary and the launch order; trust-boundary details (peer credentials, allow-list) stay in ADR-018 (`UNK-01`, resolved in the Plan).
- `UNK-02` (Plan): the `session_vector_enabled` versus `memory_embed_enabled` distinction is not added to the Overview; it stays in `agent_08_01_configuration-loading-agent-config.md` and `agent_11_01_memory-overview-and-modes.md`.
- Line facts at generation time (hints only): front matter `related` `:11-20`, intro sentence `:37`, the three lists `:39-60`, reason paragraph `:74`, isolation section `:84`.

## Design decisions
- One bullet per list (responsibility, owned state, dependency direction) plus one management-edge bullet, each of one or two sentences, linking ADR-018, ADR-008, and db_10 once.
- The deleted reason paragraph's content is already carried by the kept "Configuration File Isolation Policy" section and its ADR-002 link; the `ConfigLoader.restrict_to()` enforcement detail is not repeated (it is owned by ADR-002).

## Alternatives considered
- Keep the reason paragraph and delete the policy section instead: rejected because the policy section carries the process table and the "Process Separation Policy" link that the Plan keeps as the single statement.

## Implementation
### Target file
`docs/01_overview/overview_01_01-arch-process.md`

### Procedure
1. Re-read the file. In the front matter `related` list, append `adr_02_01_018_platform-audit-writer-process-boundary.md` and `db_10_audit_store.md` after `eventbus_01_system-overview.md`. Keep them only if `uv run python tools/run_validation_gates.py` (docs structure check) accepts them; otherwise remove them again and keep the body links.
2. In "2.1 Process Topology", change `the Agent CLI REPL, LLM services, and MCP servers` to `the Agent CLI REPL, LLM services, MCP servers, and the Audit Writer`.
3. Under `**Component responsibilities:**`, after the MCP server group bullet, add: `- **Audit Writer** (`scripts/audit_store/writer_main.py`, started with `python -m audit_store.writer_main`): The single write owner of `audit.sqlite`. The Agent CLI and the MCP servers are its IPC clients and send audit events to it; no client has SQL access to the store. It reads only `config/audit_writer.toml`. Details: [ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md), [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md), [db_10_audit_store.md](../41_db/db_10_audit_store.md).`
4. Under `**Owned state:**`, after the MCP server bullet, add: `- The Audit Writer owns `audit.sqlite`; no other process opens it.`
5. Under `**Allowed dependency direction:**`, after the bullet `MCP servers do not depend on the Agent CLI...`, add two bullets: `- Runtime call edge: the Agent CLI and every MCP server send audit events to the Audit Writer over IPC. The Audit Writer depends on none of them.` and `- Start/stop management edge (not a call edge): the Agent launcher (`deploy/start_agent.sh`) starts the Audit Writer before the Agent and stops it after the Agent and its MCP servers have exited; the Agent does not start without a ready Writer.`
6. Delete the paragraph `**Reason for per-process configuration separation:**` and its body paragraph, including the blank line before `#### Implementation Notes`.
7. In "Configuration File Isolation Policy", change `(Agent, each MCP server, crawler, ingester, chunk_splitter, EventBus)` to `(Agent, each MCP server, crawler, ingester, chunk_splitter, EventBus, Audit Writer)`, and add the table row `| audit_writer | `config/audit_writer.toml` |` after the `chunk_splitter` row.

### Method
- Use `Edit` with exact old text, one Edit per numbered item; keep the existing bullet style (`- ` bullets, backticked paths, relative links with `../`).
- Do not add the Writer to the service table (`agent-llm`, `embed-llm`, `eventbus`): it is not a network service.

### Details
- Do not add any EventBus statement, any direct Agent-to-RAG edge, or `session_vector_enabled` / `memory_embed_enabled` text (`REQ-003`, `REQ-005`).
- The call edge and the management edge MUST stay in separate bullets (`REQ-002`).

## Compatibility considerations
- Other Overview pages and `docs/00_index.md` link to this page by file name only; no anchor of a deleted heading is referenced (the deleted text is a bold paragraph, not a heading). Confirm with the validation gates (link check).
- `tests/` hold no assertion on the changed passages (Plan Step 3).

## Security considerations
- N/A: documentation only. The entry names IPC clients and the missing SQL access without restating the peer-credential rules, which stay in ADR-018.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `rg -n "Audit Writer" docs/01_overview/overview_01_01-arch-process.md` shows the entry in the intro, the three lists, and the policy section.
- `rg -n "only reads its own" docs/01_overview/overview_01_01-arch-process.md` finds the isolation rule once, and `rg -n "Reason for per-process configuration separation" docs/01_overview/overview_01_01-arch-process.md` finds nothing.
- `uv run python tools/run_validation_gates.py` reports no new finding (docs structure, quality, consistency, content policy, links).

## Completion criteria
- One Audit Writer entry names it an independent process with Agent and MCP IPC clients and links ADR-018, ADR-008, and db_10 (`REQ-001`).
- The call edge and the management edge are in separate bullets (`REQ-002`).
- The isolation rule appears once, the table has the `audit_writer` row, and the reason paragraph is gone (`REQ-003`).
- No unsupported runtime edge is added (`REQ-005`) and the gates report no new finding.

## Out of Scope
- The Overview file page (seq 02), store recovery and seven-store wording (overview001), Memory and WAL wording (overview004), the EventBus statement, and any code or generated guarded block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Audit Writer entry (intro, responsibilities, owned state, call edge, management edge, `related` links) | Completed | 20261222-154106 | 20261222-154106 | Files: docs/01_overview/overview_01_01-arch-process.md; stale check clean |
| 2 | Delete the reason paragraph and add the `audit_writer` process and table row | Completed | 20261222-154106 | 20261222-154106 |  |
| 3 | Run the documentation checkers named in `rules/tool-gates.md` (`tools/run_validation_gates.py`) | Completed | 20261222-154106 | 20261222-154106 | gates pass (related links accepted); rg checks ok; documentation-only |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |


## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (Audit Writer entry), `REQ-002` (edge separation), `REQ-003` (single isolation rule), `REQ-005` (no unsupported edge)
- **Source issue**: issues/20261222-113438_overview003_process-topology-audit-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-125844_overview003_process-topology-audit-writer.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-144447
- **Related target files**: `docs/01_overview/overview_01_01-arch-process.md`
