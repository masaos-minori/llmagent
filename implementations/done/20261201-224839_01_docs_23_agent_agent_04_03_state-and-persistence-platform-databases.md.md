## Goal

Refocus this document on the Agent-facing persistence access boundaries, delegate every fact another document owns to a link, and apply the scoped count wording and controlled vocabulary defined by plan `dbdocs001` (`REQ-001` access-boundary structure, `REQ-002` delegation to links, `REQ-003` retained Agent content, `REQ-004` scoped counts, `REQ-005` future-domain boundary, `REQ-007` link resolution, `REQ-008` `related:` metadata, `REQ-009` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Restructure the body to the sections named in the Plan's Requirement text: Purpose; Agent-facing persistence domains; direct and indirect access paths; ownership boundaries from the Agent perspective; Session and Episodic Memory logical ownership; Workflow execution state and `tool_call_state`; prohibited direct access; canonical DB documentation references.
- Remove the inventory table (lines 37-42) and the delegated detail, and replace each delegated topic with a link to the document that owns it.
- Update the front matter `related:` list (key at line 10, entries lines 11-18) to the documents the refocused body links to.

## Assumptions

- Execution order: this row runs after plan `dbdocs001` is implemented, because its vocabulary, scoped count term, and the canonical home of each delegated topic are that Plan's output; the Plan records the same sequencing dependency in `Scope` and `Assumptions`. `tools/compute_plan_dependency_order.py` reports this Plan `ready` because `dbdocs001` is archived, so the marker below records the execution order the user chose, not a tool-reported gate.
- Design decision D1: the maintenance service split stays in this document, because `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` does not document `DbMaintenanceService` or `RagMaintenanceService`; delegating it would leave the topic without a canonical home.
- Design decision D4: retained Agent-specific sections keep their headings, so the inbound links (all file-level, from `agent_04_01`, `agent_04_02`, `agent_07_10`, `db_04`, `db_09`) continue to resolve; no referrer is rewritten here.
- The Plan's claim that this file holds no `PRAGMA` detail and no Workflow lease-column detail is confirmed at source (grep, 2026-12-01): lines 44 and 63-66 state configuration and service boundaries, not PRAGMA statements, and lines 76-78 name `tool_call_state` responsibility without column detail. So those parts of the Issue's claim are not applicable, and nothing is removed for them.
- `tool_call_state`'s full column contract is reached through the existing link to `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, which is a `dbdocs001` target row.

## Design decisions

- The document keeps only facts the Agent layer owns (runtime ownership, access paths, the logical ownership split inside `session.sqlite`, the Agent-level meaning of `tool_call_state`, the maintenance service split, the prohibited direct access); every other fact becomes a link.
- Count wording uses the scoped term `platform database` as defined by `docs/41_db/db_08_active_databases.md`, so the Agent layer's participation in the four Agent-facing persistence domains is stated without asserting a system-wide store count.
- The future `audit.sqlite` domain is stated as an access boundary only — no schema, recovery, retention, or capacity content (`REQ-005`).

## Alternatives considered

- Delegate the maintenance service split to the maintenance document; rejected per plan decision D1 (no canonical home there).
- Keep the four-row inventory table with links; rejected by `REQ-001`, because an inventory table is the model `docs/41_db/db_08_active_databases.md` owns.
- Rewrite every inbound referrer; rejected per plan decision D4, since the referrers link at file level and headings of retained sections do not change.

## Implementation
### Target file
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`

### Procedure

1. Rewrite `## Purpose` so it names the Agent-facing access boundaries as this document's concern, with the store facts reached by link.
2. Replace the inventory table (lines 37-42) with a link to `docs/41_db/db_08_active_databases.md`, and state the Agent layer's participation in the four Agent-facing persistence domains using the scoped term.
3. Delegate to the canonical documents by link: separation rationale to `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` and `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`; task status, attempt leases, retries, and stale-attempt recovery to `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (replacing the section-9.7 citation at line 102); physical corruption, backup, restore, and archive-and-recreate to `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`; schema and table detail to `docs/41_db/db_02_architecture_and_schema-schema-reference.md`; configuration keys, backup, and rotation to `docs/41_db/db_08_active_databases.md` and `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`.
4. Keep the Agent-specific content in its own sections: ownership by `AgentSession`, `MemoryStore`, `StateStore` (line 46), the logical ownership inside `session.sqlite` (line 50), the Session/RAG boundary (line 54), the maintenance service split (lines 56-66), the Agent-level `tool_call_state` lifecycle (lines 76-78), the prohibited direct access (lines 89-91), and the `begin_stage_if_new` operational note (line 101).
5. Add the future-domain boundary sentence for an approved `audit.sqlite` domain, access boundary only.
6. Update the front matter `related:` list to the documents the refocused body links to; keep `agent_00_document-guide.md`.

### Method

- Documentation-only change; no Agent runtime, Workflow retry, schema, or Episodic Memory design change is permitted, so the two tests that read this chapter set must pass unchanged.
- No config key, port, or symbol reference may be removed in a way that breaks the claim cross-check, so `tools/check_docs_consistency.py --domain agent` and `--domain db` must pass.
- Links use the chapter's existing relative form (`../41_db/...`, `agent_03_03_...md`); every new link must be separated from adjacent text so `tools/check_docs_quality.py` reports no finding.

### Details

- Retained sections keep their current headings (plan decision D4); only the delegated sections change headings.
- `tool_call_state`'s column contract, migration path, and replay decision table stay as a link, not restated.
- The retired `execution_snapshots` paragraph (line 80) is this document's own operational record and stays.

### Verification findings (2026-12-02)

- The recorded Evidence revision `3bc6da9a65e44cea72458617c97930c74a4b7029` is not a commit of this
  repository (`tools/check_evidence_freshness.py check` exits 2 on this file), so the procedure's claims
  were re-verified against the working tree at this pass instead of against that revision.
- Premises re-confirmed at source before the edit: the inventory table at lines 37-42; the count
  statements at lines 29 and 35; no `PRAGMA` occurrence anywhere in the file; no Workflow lease-column
  detail, so the Issue's PRAGMA and lease-column removal items were not applicable and nothing was
  removed for them; the table at lines 76-78 has a consistent column count.
- Each delegated topic was confirmed to exist in its canonical document before linking, so no delegation
  left a topic without a canonical home: `db_08` line 28 defines the scoped term `platform database`;
  `db_02` sections 5, 6, 7 hold the schema detail the inventory pointed to; `db_07` section 9.7
  "Persistence-domain policy" holds the stale-attempt narrative the line-102 citation named;
  `agent_03_03` lines 163-167 hold the lease, retry, and stale-attempt recovery rules; `db_06` documents
  neither `DbMaintenanceService` nor `RagMaintenanceService`, so plan decision D1 holds and the
  maintenance service split stayed in this document.
- Referrer enumeration refinement: the file-level referrers at this pass are `agent_04_01` (13),
  `agent_04_02` (11), `agent_07_10` (53), `agent_07_07` (53, a plain-text mention, and 77), `db_04` (56),
  and `db_09` (21, 31, 210). The procedure's decision D4 list omitted `agent_07_07`; that instance is the
  confirmed defect fixed by procedure 3's own target row, so this procedure rewrote no referrer. The
  Plan's `db_09` citation at line 205 is now line 210; the link is file-level, so no impact.
- Gate expectation correction: `tools/check_docs_content_policy.py --strict` exits 1 on one pre-existing
  warning at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85`, and `tools/check_docs_consistency.py
  --domain agent` reports one pre-existing warning in
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md:49`. Both findings are in files this
  procedure does not edit and are present at HEAD, so the expected outcome reads "no findings for the
  files this procedure edits". The non-strict content-policy run exits 0.
- UNK-02 resolved by the edit: the front matter `related:` list now holds exactly the documents the
  refocused body links to, plus `agent_00_document-guide.md`. The canonical-reference section is written
  as a link list rather than a table so the document keeps no inventory-shaped table (`AC-001`).

## Compatibility considerations

- No test asserts this document's wording (`grep -rn "agent_04_03" tests/` finds no test reading its content); `tests/docs/test_command_docs_sync.py` scans the chapter set and must pass unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` — no findings; every inbound link to `agent_04_03` resolves.
- `uv run python tools/check_docs_consistency.py --domain agent` and `--domain db` — pass.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings for the files this procedure edits. `--strict` exits 1 on one pre-existing warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85`, outside the target rows (see Verification findings); the non-strict run exits 0.
- `uv run python tools/check_adr_reference.py` — pass (no ADR change).
- `uv run pytest tests/docs/test_command_docs_sync.py tests/tools/test_check_command_contracts.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- No inventory table and no system-wide count statement remain in this document (`AC-001`).
- Each delegated topic is reached by link and no delegated fact is restated (`AC-002`).
- The Agent access paths, runtime ownership, the logical ownership split, the Agent-level `tool_call_state` meaning, the maintenance service split, and the prohibited direct access are still present (`AC-003`).
- Every count statement names its scope and uses the `dbdocs001` vocabulary (`AC-004`); the future-domain statement names only the access boundary (`AC-008`).
- Every link resolves and the front matter `related:` list matches the documents the body links to (`AC-006`, `AC-007`).

## Out of Scope

- The canonical model itself (`dbdocs001`); the DB documents reached by link; the `related:` entries of documents this Plan does not edit; new consistency tests; any Agent runtime, schema, or Episodic Memory design change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-103614 | 20261202-103752 | Gated: plans/done/20261201-192410_dbdocs001_db-canonical-responsibility-model.md phase all - applies that Plan's vocabulary and scoped counts; its rows must be implemented first so this document links instead of restating. executed at this pass: inventory table replaced by a link to db_08, count wording scoped to the four Agent-facing persistence domains with the platform database term, delegated topics turned into links, retained Agent content kept in its own sections, audit.sqlite access-boundary sentence added, related: list matched to the body links; the gate condition was satisfied by the archived dbdocs001 plan (tool reports ready), so the marker records the order the owner chose |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-103614 | 20261202-103752 | Gated: plans/done/20261201-192410_dbdocs001_db-canonical-responsibility-model.md phase all - the gates compare this document's wording against the vocabulary that Plan writes. executed at this pass: structure, quality, content policy, metadata field policy, ADR reference, and the fast gate set plus drift pass for the edited file; the two tests that read the chapter set pass unchanged; the two pre-existing warnings outside the target rows are recorded in Verification findings |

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
- **Requirement ID**: `REQ-001` (access-boundary structure), `REQ-002` (delegation to links), `REQ-003` (retained Agent content), `REQ-004` (scoped counts and vocabulary), `REQ-005` (future-domain access boundary), `REQ-007` (link resolution), `REQ-008` (`related:` metadata), `REQ-009` (existing gates only)
- **Source issue**: `issues/done/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-193712_dbdocs002_agent-persistence-docs-refocus.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-224839
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
