## Goal

Correct `docs/23_agent/agent_09_01_data-layer-session-db.md`: replace the legacy-table sentence with the live tables and the optional Vector index, and state the vector schema mode and its mismatch handling (`REQ-002`, `REQ-004`, `REQ-005`; `AC-002`, `AC-004`, `AC-005`).

## Scope
**Release unit**: N/A: not part of a release unit

One curated page: `docs/23_agent/agent_09_01_data-layer-session-db.md`. Documentation-only: no code, config or ledger change. This page owns the schema-mode contract for the Memory document family.

## Assumptions

- Verified 20261210: line 51 lists the derived indexes as unconditional and then states that the legacy `memories`, `memories_fts`, `memories_vec` and `memory_links` tables "belong to the retired model and are tracked under SHARED-003", which reads as a claim that they are still part of the schema. `scripts/db/schema_sql.py` declares none of them.
- Verified 20261210: `scripts/db/schema_sql.py` builds the session DDL from a template that always includes `sessions`, `messages`, `session_diagnostics`, `episodic_events`, `episodic_relations` and `episodic_events_fts`, and appends the `episodic_events_vec` table only when `vector_enabled` is true (`build_session_schema_sql`); `DbConfig.session_vector_enabled` (`scripts/db/config.py` line 48) is read from the `[db]` section and is `true` at `config/agent.toml` line 18.
- Verified 20261210: `scripts/db/helper.py` line 151 skips loading `sqlite-vec` for the `session` store when the mode is off, and `scripts/db/create_schema.py` line 54 documents the validate-first gate that fingerprints an existing database before use. `config/agent.toml` states the operator consequence in its own comment: a mode change on an existing database is refused by the fingerprint gate and needs operator Archive/Recreate.
- The archive-and-recreate policy already on the page (line 59, ADR-008 Decision Detail #22) is correct and stays; what is missing is the link between that policy and the schema mode, because a mode change is itself a schema change.
- 3b corrections 20261210 (execution-time re-verification): the cited line numbers drifted — the archive-and-recreate paragraph is page line 57 (not 59) and the SQLite-backup-recovery claim is page line 49 (not 53). `helper.py` skips the `sqlite-vec` load for the vector-disabled session mode at lines 151-154; `_refuse_existing_drift` is the validate-first fingerprint gate in `scripts/db/create_schema.py` (docstring at line 54); `config/agent.toml` carries the mode comment at lines 13-17 and `session_vector_enabled = true` at line 18; `memory_embed_enabled` exists separately at `scripts/agent/config_dataclasses.py` line 229, so the independence claim holds.
- 3b addition 20261210 (REQ-003 scope): page line 41 states "the period values are undecided, SHARED-005", the same ledger contradiction corrected on `agent_11_01` and `agent_11_03`; `REQ-003` applies to this row-4 page, so the parenthetical at line 41 is corrected to the three-item retention split (`NC-013`, `NC-014`) in Step 2. The Procedure's "keep the retention ownership statement unchanged" bullet referred to the ownership half of the sentence, not to the wrong period-value claim.
- Execution precondition (Plan Blocker Log, Step 2): do not execute before the embedding/dedup Plan's steps 1-6 are `Completed`; the vector-mode statements this page must carry are settled by the vector-schema-mode Plan (already landed) and the contract statements of the dependency Plan.

## Design decisions

- This page owns the schema-mode contract and the table inventory; `agent_11_01` and `agent_11_02` link here (Plan Design: one owning page, links from the others), so the mode statement is written once here in full.
- Describe the mismatch handling as a guarantee plus an operator action, not as a code path: the page states what the gate refuses and what the operator must do, and names `scripts/db/create_schema.py` only as the owner of the gate.
- Keep the SHARED-003 reference as a historical marker, phrased so a reader cannot infer the retired tables exist: the ledger tracks the retired surface, the schema does not contain it.

## Alternatives considered

- Delete the legacy-table sentence entirely: rejected, `tests/tools/test_removed_memory_surface_scan.py` and the `check_docs_consistency.py` `removedfiles` historical exemption rely on documentation naming the historical identifiers as historical record, and `REQ-005` protects the ADR-008 record of what was retired.
- Document the mode by listing the DDL strings: rejected, that is the mechanical duplication `skills/DESIGN.md` and `REQ-005` remove; the page states the mode and its effect instead.

## Implementation
### Target file
`docs/23_agent/agent_09_01_data-layer-session-db.md`

### Procedure
- Rewrite the sentence at line 51: `episodic_events` and `episodic_relations` are the authoritative tables; `episodic_events_fts` is a derived index present in both schema modes; `episodic_events_vec` is a derived index present only in the vector-enabled mode. State that the retired dual-model tables are historical record tracked under SHARED-003 and are declared in no current schema template. Keep the "no foreign key to `sessions`" clause.
- Add a short `Vector schema mode` statement to the `### Episodic Memory Ownership` part of the page: `session_vector_enabled` in the `[db]` section selects the mode, independent of `memory_embed_enabled`; with the mode on the Episodic Vector table exists and `sqlite-vec` is loaded into `session.sqlite`, with the mode off the store opens without the extension and every retrieval is FTS-only. Name `DbConfig.session_vector_enabled` as the setting and do not reproduce the reader code.
- Extend the mismatch-handling paragraph (line 59) with the mode consequence: changing `session_vector_enabled` changes the schema, so an existing database built in the other mode is refused by the schema fingerprint gate at startup and the operator resolves it with the same Archive/Recreate policy already described, exporting conversation history first. State the guarantee (a database is never silently used with a mismatched schema) and the operator action, and name `scripts/db/create_schema.py` as the owner of the gate.
- Keep every other paragraph, including the backup and recovery scope, the `session_diagnostics` role and the retention ownership statement, unchanged.

### Method
- Sentence-level edits in `### Episodic Memory Ownership` and `### Backup and Recovery Scope`; no new top-level heading, so the cross-links from `agent_11_01` and `agent_11_02` keep resolving.
- Confirm no page in the family restates the table inventory after the edit (`AC-005`).

### Details
- The mode-off case must be described as a supported configuration state, not a degraded one: the FTS-only guarantee is the contract `agent_11_02` (Plan row 2) states for retrieval, so this page states only the schema side and links there.
- The page's existing claim that Episodic Memory is recovered only from a verified SQLite backup (line 53) is the INV-21 scope the ledger keeps open (SHARED-003 and SHARED-004); this document neither asserts nor drops that scope, it leaves the sentence as it is.

## Compatibility considerations

- The dependency Plan regenerates `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md`; neither is referenced by name on this page, so this page cannot drift from them.
- `config/agent.toml` carries a matching comment block for the mode (lines 13-17). The page states the same consequence in documentation terms; the configuration file is not a target of this Plan and is not edited here.

## Security considerations

- N/A: documentation-only edit; no data-flow or trust-boundary change. The statement that Episodic Memory is part of the Session DB backup and recovery scope stays unchanged.

## Rollback considerations

- Revert this file alone (`git checkout -- docs/23_agent/agent_09_01_data-layer-session-db.md`); no generated artifact depends on it.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent` exits 0.
- `uv run python tools/run_validation_gates.py` exits 0.
- `git diff --stat` shows only the five curated pages changed across the Plan.
- Manual read for terminology, typos and fence integrity (`REQ-006`).

## Completion criteria

- No sentence on the page presents a retired memory table as part of the current schema, and the Vector index is described as optional to the schema mode.
- The page states the `session_vector_enabled` mode, its independence from `memory_embed_enabled`, and the fingerprint-refusal plus Archive/Recreate consequence of changing it.
- Both validation commands exit 0, with commands and exit codes recorded.

## Out of Scope

- `scripts/db/schema_sql.py`, `scripts/db/config.py`, `scripts/db/helper.py`, `scripts/db/create_schema.py` and `config/agent.toml`: read-only references, never targets of this Plan.
- The retrieval-side fallback contract, owned by `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (Plan row 2).
- The ledger entries SHARED-003 and SHARED-004, owned by the ledger Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify lines 46-59 and the schema-mode statements against current code (precondition: dependency Plan steps 1-6 `Completed`) | Completed | — | 20261210-112352 | re-verify: Pass; schema template modes verified (schema_sql.py:178-188), helper.py:151-154 vec-load skip, create_schema.py _refuse_existing_drift fingerprint gate, agent.toml:13-18, config.py:48, memory_embed_enabled independence (config_dataclasses.py:229); 3b: line drifts + REQ-003 line-41 addition recorded |
| 2 | Apply the Procedure edits to the page | Completed | 20261210-112352 | 20261210-112505 | edits: Files: docs/23_agent/agent_09_01_data-layer-session-db.md; tables sentence + Vector schema mode paragraph + mode-change mismatch consequence + line-41 retention fix (REQ-003) |
| 3 | Run the documentation checks and record commands and exit codes | Completed | — | 20261210-112505 | checks: check_docs_consistency.py --domain agent Pass exit 0; run_validation_gates.py Pass exit 0 |
| 4 | Read the per-file diff and report it | Completed | — | 20261210-112505 | diff: 1 file, +5/-3 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Dependency Plan memc002 procedures are not executed yet; the statements that reference its contract must be re-verified after they land | Yes | 20261210-112135 (memc002 steps 1-6 Completed, commit cacd6aa6f) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261207-160243_memc005_memory-design-reconcile.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110410_memc005_memory-design-reconcile.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-082637
- **Related target files**: `docs/23_agent/agent_09_01_data-layer-session-db.md`
