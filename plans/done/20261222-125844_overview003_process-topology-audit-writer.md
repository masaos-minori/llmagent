## Goal
- Add the Audit Writer to the Overview process topology as an independent process with IPC clients, and state the per-process configuration isolation rule once in `docs/01_overview/overview_01_01-arch-process.md`.

## Priority
Medium

## Scope
- **In-Scope**: one concise Audit Writer entry (responsibility, owned state, runtime call edge, start/stop management edge, `config/audit_writer.toml`) in `docs/01_overview/overview_01_01-arch-process.md` with links to ADR-018, ADR-008, and db_10; merging the two config isolation passages of that page into one; one sentence about the Writer launch in the "Agent launcher" paragraph of `docs/01_overview/overview_02_files.md`.
- **Out-of-Scope**: store recovery wording and the seven-store classification (the overview001 Plan); Memory and WAL wording (the overview004 Plan); the EventBus non-use statement in `overview_02_files.md` (verified against the code, unchanged); any code change; generated guarded blocks.
- **Dependencies**: the overview001 Plan edits `overview_02_files.md` and settles the store ownership wording first; the overview004 Plan edits the neighbouring Overview pages, so the edits are applied one at a time.
  - **Depends on**: plans/20261222-124545_overview001_store-recovery-contract-conflict.md | phase 3 | store ownership wording in `overview_02_files.md` is settled first, then this Plan edits another passage of the same file.

## Background
Verified at current source (Step 2):
- The four Overview pages `overview_00_document-guide.md`, `overview_01_01-arch-process.md`, `overview_01_02-arch-pipelines.md`, and `overview_01_03-arch-features.md` have no Audit Writer reference; the only "audit" hit is the startup security audit (`overview_01_01-arch-process.md:80`) (checked in Step 2).
- The Writer is implemented: `scripts/audit_store/writer_main.py` (`main`, entry `python -m audit_store.writer_main`), `scripts/agent/audit_event_emitter.py`; clients: the Agent (`scripts/agent/tool_audit.py`, `scripts/agent/orchestrator.py`) and MCP servers (`scripts/mcp_servers/server.py` imports `audit_store`), matching ADR-018 Decision Details 1-2 (one write owner, Agent and every MCP process are IPC clients with no SQL access) (checked in Step 2).
- The launch is a start/stop management edge, not a call edge: `deploy/start_agent.sh:214-260` starts the Writer first, waits for readiness, and stops it last (ADR-018 Decision Detail 3). The Writer reads only `config/audit_writer.toml` and no client reads it (`scripts/audit_store/writer_config.py:3` `:35`, ADR-018 INV-02) (checked in Step 2).
- The configuration isolation rule appears twice in `overview_01_01-arch-process.md`: the "Reason for per-process configuration separation" paragraph (`:74`) and the "Configuration File Isolation Policy" section (`:84`), plus a short pointer in `overview_02_files.md` "Per-Process Config Isolation Policy" (`:152`) that already delegates to the process page (checked in Step 2).
- Adversarial corrections to the Issue: (a) neither `session_vector_enabled` nor a fail-closed startup rule appears in the current isolation text of the Overview pages, so there is nothing to "keep"; the `session_vector_enabled` versus `memory_embed_enabled` distinction lives in `agent_08_01_configuration-loading-agent-config.md` and `agent_11_01_memory-overview-and-modes.md` and is not added to the Overview (`skills/DESIGN.md` "Avoid implementation-reference duplication"); (b) `governance_05_change-impact-and-dependency-graphs.md` has no Audit Writer content, so it is not evidence; (c) ADR-002 has no Audit Writer mention, so it is a link target for the isolation rationale only (checked in Step 2).
- The EventBus claim in `overview_02_files.md:166` stands: no production module under `scripts/agent`, `scripts/mcp_servers`, or `scripts/rag` imports an EventBus client (the Issue's check, not re-run) (checked in Step 2).

## Problem
A new reader cannot see that audit evidence has its own writer process and store, and the duplicated isolation text can drift.

## Reason for Change
The Overview is the entry point for new readers; the omission is a documentation structure gap, not an operator hazard. It follows the store-recovery wording fix.

## Implementation Intent
Add the Audit Writer as an independent process to the component responsibilities, owned state, and allowed dependency direction of the process page (clients call it over IPC; the Agent launcher starts and stops it; no client opens the store), linking ADR-018, ADR-008, and db_10 instead of repeating details. Keep the "Configuration File Isolation Policy" section as the one statement of the rule with the ADR-002 link, add the `audit_writer` row to its table, and delete the duplicate reason paragraph. Add the Writer launch to the "Agent launcher" paragraph of the file page. Add no EventBus client and no direct Agent-to-RAG edge.

## Requirements
- `REQ-001`: The process page names the Audit Writer as an independent process (single write owner of `audit.sqlite`; Agent and MCP processes are IPC clients) and links ADR-018, ADR-008, and db_10.
- `REQ-002`: The process page keeps runtime call edges separate from start/stop management edges: the Agent launcher starts the Writer first and stops it last; clients only send events.
- `REQ-003`: The per-process configuration isolation rule appears once in `overview_01_01-arch-process.md`, with the ADR-002 link, the `audit_writer` configuration file in the table, and no `session_vector_enabled` or `memory_embed_enabled` text.
- `REQ-004`: The "Agent launcher" paragraph of `overview_02_files.md` states that the launcher starts the Audit Writer before the agent, in one sentence.
- `REQ-005`: No unsupported runtime edge is added and the EventBus statement is unchanged.
- `REQ-006`: Docs structure, quality, consistency, and content-policy checks report no new finding.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/01_overview/overview_01_01-arch-process.md` | Modify: add the Audit Writer entry, merge the two isolation passages, add the `audit_writer` config row and the `related` links | The page has no Audit Writer entry and states the isolation rule twice (`:74`, `:84`) | REQ-001; REQ-002; REQ-003; REQ-005; AC-1; AC-2; AC-3; AC-5 | `docs/01_overview/overview_01_01-arch-process.md` `:40-60` `:74` `:84`; `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` Decision Details 1-3; `deploy/start_agent.sh:214-260` (checked in Step 2) | N/A: documentation | Verified |
| `docs/01_overview/overview_02_files.md` | Modify: add the Writer launch sentence to the "Agent launcher" paragraph | The launcher paragraph omits the Writer start and its readiness gate | REQ-004; REQ-005; AC-4; AC-5 | `docs/01_overview/overview_02_files.md` "Agent launcher" `:62`; `deploy/start_agent.sh:214-260` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Source of the process boundary, client contract, and launch order to summarize; not modified | REQ-001; REQ-002 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | DD-28 names the single write owner; link target; not modified | REQ-001 |
| `docs/41_db/db_10_audit_store.md` | Owner of the store detail; link target; not modified | REQ-001 |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Rationale link target for the isolation rule; not modified | REQ-003 |
| `scripts/audit_store/writer_main.py` | Evidence the Writer process entry point exists; not modified | REQ-001 |
| `scripts/audit_store/writer_config.py` | Evidence the Writer reads only `config/audit_writer.toml`; not modified | REQ-003 |
| `scripts/agent/audit_event_emitter.py` | Evidence of the Agent client side; not modified | REQ-001 |
| `scripts/mcp_servers/server.py` | Evidence that MCP servers are clients; not modified | REQ-001 |
| `deploy/start_agent.sh` | Evidence of the Writer start, readiness gate, and stop order; not modified | REQ-002; REQ-004 |
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Named by the Issue; holds no Audit Writer content; not modified | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): The process page contains one Audit Writer entry naming it an independent process with Agent and MCP IPC clients and linking ADR-018, ADR-008, and db_10.
- AC-2 (REQ-002): The entry names the launcher start/stop as a management edge and the client event path as the call edge, in separate sentences.
- AC-3 (REQ-003): `rg -n "only reads its own" docs/01_overview/overview_01_01-arch-process.md` finds the isolation rule once, the table has an `audit_writer` row, and the reason paragraph is gone.
- AC-4 (REQ-004): The "Agent launcher" paragraph states the Writer start in one sentence.
- AC-5 (REQ-005): `git diff` shows no EventBus sentence change and no new runtime edge other than Agent and MCP to the Audit Writer.
- AC-6 (REQ-006): `uv run python tools/run_validation_gates.py` reports no new finding for the changed docs.

## Tests
- No pytest: documentation-only (the Issue's Testing Expectations).
- REQ-006: `uv run python tools/run_validation_gates.py` (docs structure, quality, consistency, and content-policy checks; `git add -N` of any new file first).
- Diff-cover baseline: `N/A: no scripts/ Python target`.

## Documentation Impact
The documentation change itself: process boundaries, ownership, the trust boundary between Agent/MCP and the Audit Writer, and the config isolation intent, in the Overview pages named by `docs/00_index.md` (architecture overview). No other doc is changed.

## Assumptions
- The Overview summarizes only the process boundary and links the owners; trust-boundary details (peer credentials, allow-list) stay in ADR-018 (`skills/DESIGN.md` "Avoid implementation-reference duplication").
- The Agent launcher (`deploy/start_agent.sh`) is the component ADR-018 calls "Agent startup" for the Writer launch; the Overview wording follows ADR-018 and says the launcher.
- Overlap judgment (Step 8b): the overview001 Plan also targets `overview_02_files.md` (the "Database Domains" paragraph); this Plan edits the "Agent launcher" paragraph, so the overlap is a sequencing dependency recorded in `Scope`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which ADR-018 statements about IPC and trust boundaries may be summarized in the Overview | None remaining for the boundary summary: Decision Details 1-3 and the Summary are read in Step 2; deeper statements stay linked, not summarized | Implementation keeps the entry to the boundary and the launch order, and links ADR-018 for the rest | False |
| UNK-02 | Where the `session_vector_enabled` versus `memory_embed_enabled` distinction should be stated | The Issue asks to keep it in the isolation text, but it is not there | It stays in `agent_08_01_configuration-loading-agent-config.md` and `agent_11_01_memory-overview-and-modes.md`; the owner may ask for an Overview sentence | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/01_overview/overview_01_01-arch-process.md` | Modify | Low: Overview prose; linked from the other Overview pages | 0 | N/A | not applicable (rsynced) |
| `docs/01_overview/overview_02_files.md` | Modify | Low: one sentence; not under the size gate | 0 | N/A | not applicable (rsynced) |

## Design
- Path A: two docs rows, no code, interface, or schema change; no consumer scan (no symbol removed); architecture, dependency, historical, and operational analyses are not required.
- Edge separation (REQ-002): call edge = Agent and MCP clients send audit events to the Writer over IPC (ADR-018 Decision Details 1-2); management edge = the Agent launcher starts the Writer first and stops it last (Decision Detail 3, `deploy/start_agent.sh`). The Overview does not draw the Writer as called by the Agent for startup or as a client of anything.
- Predictable fallout (Step 3): module size gate not applicable (no `scripts/` or `tools/` file); skill size not applicable; pinned counts: `rg` over `tests/` for the two Overview file names finds no assertion on the changed passages; tool inventory and generated blocks not affected (the edited passages are outside guarded blocks).
- Front matter `related` of the process page gains the ADR-018 and db_10 file names only if the docs structure check accepts them; otherwise the links stay in the body.

## Implementation steps
1. **Phase 1: Process page**
   - [ ] Add the Audit Writer entry to the component responsibilities, owned state, and dependency direction, with the call edge and the management edge in separate sentences (REQ-001; REQ-002; REQ-005; `docs/01_overview/overview_01_01-arch-process.md`).
   - [ ] Delete the "Reason for per-process configuration separation" paragraph, keep the "Configuration File Isolation Policy" section with its ADR-002 link, and add the `audit_writer` row (REQ-003; same file).
2. **Phase 2: File page**
   - [ ] Add the one-sentence Writer launch to the "Agent launcher" paragraph, after the overview001 Plan's `overview_02_files.md` edit (REQ-004; `docs/01_overview/overview_02_files.md`).
3. **Phase 3: Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py`; no deploy step (no `scripts/` or `config/` change) (REQ-006; `docs/01_overview/overview_01_01-arch-process.md`; `docs/01_overview/overview_02_files.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/01_overview/overview_01_01-arch-process.md` | Docs review against ADR-018 and `deploy/start_agent.sh` | `rg -n "Audit Writer" docs/01_overview/overview_01_01-arch-process.md` and a sentence check | One entry; isolation rule once |
| `docs/01_overview/overview_02_files.md` | Docs review | `git diff` | Launcher sentence added; EventBus sentence unchanged |
| Changed files | Static checks | `uv run python tools/run_validation_gates.py` | No new finding |

## Risks
- **Risk**: the Overview entry repeats ADR-018 detail that later drifts → **Mitigation**: the entry states the boundary and launch order in two to three sentences and links the owners.
- **Risk**: the Writer is drawn as a call target of startup, mixing the call edge and the management edge → **Mitigation**: REQ-002 requires separate sentences; AC-2 checks it.
- **Risk**: this Plan and the overview001 and overview004 Plans edit the same Overview pages in one window → **Mitigation**: apply one at a time in the order overview001, this Plan, overview004; re-read each file before its edit.
- **Risk**: deleting the reason paragraph drops its rationale link → **Mitigation**: the kept policy section carries the ADR-002 link and the process-separation link the paragraph used.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Process page: Audit Writer entry and single isolation rule | Completed | — | 20261222-154128 |  |
| 2 | File page: Agent launcher Writer sentence | Completed | — | 20261222-154128 |  |
| 3 | Validation gates | Completed | — | 20261222-154128 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-144447_01_docs_01_overview_overview_01_01-arch-process.md.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261222-144447_02_docs_01_overview_overview_02_files.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-113438_overview003_process-topology-audit-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-125844
- **Evidence revision**: 4a4f3f3773d83731205abb726dd9044d7bb67100
- **Related target files**: `docs/01_overview/overview_01_01-arch-process.md`, `docs/01_overview/overview_02_files.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; no Audit Writer in `docs/01_overview/overview_01_01-arch-process.md`, ADR-018 Decision Details 1-2, `scripts/audit_store/writer_main.py` | `docs/01_overview/overview_01_01-arch-process.md` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; `deploy/start_agent.sh:214-260`, ADR-018 Decision Detail 3 | `docs/01_overview/overview_01_01-arch-process.md` | Phase 1 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Required Changes; isolation text at `docs/01_overview/overview_01_01-arch-process.md:74` and `:84`; `scripts/audit_store/writer_config.py:35` | `docs/01_overview/overview_01_01-arch-process.md` | Phase 1 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Derived from the Writer launch evidence; `docs/01_overview/overview_02_files.md:62` | `docs/01_overview/overview_02_files.md` | Phase 2 | AC-4 | Validation plan row 2 | Derived from confirmed evidence |
| REQ-005 | Constraints; EventBus statement at `docs/01_overview/overview_02_files.md:166` checked | `docs/01_overview/overview_01_01-arch-process.md`, `docs/01_overview/overview_02_files.md` | Phase 1, Phase 2 | AC-5 | Validation plan row 2 | Explicit in issue |
| REQ-006 | Acceptance Criteria and Testing Expectations | `docs/01_overview/overview_01_01-arch-process.md`, `docs/01_overview/overview_02_files.md` | Phase 3 | AC-6 | Validation plan row 3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-144447 -->
