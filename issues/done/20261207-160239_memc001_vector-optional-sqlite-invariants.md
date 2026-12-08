# Make Episodic vector storage optional in the session DB and prove ADR-008 INV-20 to INV-22

## Priority
High

## Summary
Make the optional Episodic Vector capability a consistent, explicitly owned part of the persistent session DB contract, while keeping required FTS5, canonical data and verified-backup recovery. Verify ADR-008 INV-20, INV-21 and INV-22 with real tests, or keep their Partial / Not verified status accurate.

## Background
- Source: consolidated review memo `memo-issue.md` (MEM-C01, covering GOV-H01 and GOV-M01), checked against current source in this session.
- `scripts/db/schema_sql.py` defines `episodic_events_vec` as a `vec0` virtual table, `scripts/db/session_consistency.py` queries it directly, `scripts/db/episodic_retention.py` deletes from it, and `scripts/agent/memory/write_ops.py` inserts into it. Evidence label: `Explicit in code`.
- `scripts/db/helper.py` raises when a vec-loading connection is requested and `sqlite_vec_so` is not configured. Evidence label: `Explicit in code`.
- ADR-008 treats Episodic Vector as optional (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`). Evidence label: `Documentation only` for the "optional" semantics; the owner and meaning of a vector schema mode is `Needs confirmation`.
- `docs/10_adr/adr_01_index.md` records ADR-008 INV-20 as Not verified, and INV-21 and INV-22 as Partial. Evidence label: `Explicit in code` (index rows).
- Prior done work touched the same files: `implementations/done/20261115-075008_1_scripts_db_recovery_verification.py.md` made restore verification load sqlite-vec. A schema-mode change must be re-verified against that behavior.
- Adversarial verification (2026-12-08): ADR-008 DD-09 and DD-24 (approved 2026-11-24) already approve that sqlite-vec is loaded into `session.sqlite` only while Episodic Vector support is enabled; `scripts/db/helper.py:137` loads it unconditionally for `rag` and `session`, and `SHARED-003` keeps the switch open. Only the owner and name of the switch were undefined. Evidence label: `Explicit in code`, `Documentation only`.
- Owner decision (2026-12-08, user approval of the recommended option): the vector schema mode is a dedicated `[db]`-level setting `session_vector_enabled` (bool, default `true` = current behavior), independent of the runtime `memory_embed_enabled` (`config/agent.toml:132`). A mode mismatch is a fail-closed fingerprint mismatch resolved by operator Archive/Recreate; no migration is added.
- Verified mode-aware touch points: `scripts/db/session_consistency.py:102,109,153` query `episodic_events_vec` unconditionally; `scripts/db/episodic_retention.py:203` deletes from it; `scripts/agent/memory/write_ops.py:114-119` inserts into it when an embedding is given; `scripts/db/recovery_drill.py:96-128` and `scripts/db/recovery_verification.py:195-213` thread `sqlite_vec_so` unconditionally; `scripts/db/config.py:208-213` rejects an empty `sqlite_vec_so`, which is required for the `rag` domain and must stay so.
- ADR evidence verified as stated: INV-20 is Not verified; INV-21 and INV-22 are Partial; `tests/tools/test_removed_memory_surface_scan.py` scans `scripts`, `config`, `deploy`, `tools` and not `docs/`.
- No production code constructs `MemoryStore`, `HybridRetriever`, `MemoryInjectionService`, `MemoryIngestionService` or `MemoryServices`, and nothing sets `_memory_injected` (`rg` over `scripts/`, 2026-12-08; `Needs confirmation` for dynamic wiring). The user decided to record this as an Unknown and not to add wiring.

## Problem
Connection, schema creation, retention, consistency and recovery all assume the vector table exists, although ADR-008 treats it as optional. A runtime embedding outage is not a schema mode change, and no approved owner or semantics for a vector-disabled schema mode is recorded. Three ADR-008 invariants lack executed test evidence.

## Reason for Change
The session DB is the only persistent Agent memory store (ADR-008 INV-21). A DB lifecycle that cannot open or recover without sqlite-vec is a data-integrity and startup-reliability risk. This is the dependency root for MEM-C02, MEM-C05 and MEM-C06, so it should land first.

## Implementation Intent
- Decide, with owner approval, what a vector schema mode is and who owns it, independently of the runtime `memory_embed_enabled` setting. Do not invent a mode, migration or default.
- After approval, make sqlite-vec loading and vector DDL conditional only where approved; keep the RAG DB requirements unchanged.
- Keep FTS5, canonical events and relations required in both modes; keep fail-closed schema mismatch and operator Archive/Recreate.
- Align consistency checks, retention, backup restore, rollback and the recovery drill with the selected mode.
- Add real tests for INV-20, INV-21 and INV-22 and update the ADR evidence from executed results only.

## Target Files or Areas
- `scripts/db/config.py`
- `scripts/db/helper.py`
- `scripts/db/create_schema.py`
- `scripts/db/schema_sql.py`
- `scripts/db/session_consistency.py`
- `scripts/db/episodic_retention.py`
- `scripts/db/recovery.py`
- `scripts/db/recovery_verification.py`
- `scripts/db/recovery_drill.py`
- `scripts/agent/memory/write_ops.py`
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- Tests: `tests/db/test_sqlite_helper.py`, `tests/db/test_create_schema.py`, `tests/db/test_episodic_retention.py`, `tests/db/test_db_recovery.py`, `tests/integration/test_session_recovery.py`

## Required Changes
- Obtain and record the approved vector schema-mode decision before any DDL change.
- Inventory every session DB connection path and make extension loading conditional only where approved.
- Implement coherent vector-disabled and vector-enabled DDL and fingerprints.
- Make consistency checks, retention, restore, rollback and the recovery drill mode-aware.
- Add tests for INV-20 (Repository Context creates no DB rows or files; a snapshot with secret material is rejected), INV-21 (Episodic tables only in `session.sqlite`; recovery only from a verified SQLite backup) and INV-22 (no memory JSONL path, scan coverage including `docs/`).
- Update ADR-008 verification evidence; hand the ADR Index regeneration to the MEM-C06 issue.

## Constraints
- The schema mode needs owner approval; the schema fingerprint and persisted schema rules in `rules/persisted-schema-change.md` apply.
- Do not change RAG DB behavior or its sqlite-vec requirement.
- Preserve fail-closed rejection of incompatible schemas and invalid backups.
- Do not claim a test passed unless it was executed.
- `scripts/agent/memory/retriever.py` and `scripts/agent/memory/store.py` are read-only here; pass change requests to the owner issue.

## Acceptance Criteria
- A vector-disabled session DB creates, opens, reads, writes, retains and recovers without sqlite-vec or a vector table.
- Vector-enabled mode keeps its current behavior; both modes reject an incompatible schema and an invalid backup.
- INV-20, INV-21 and INV-22 each have executed test evidence, or keep an accurate Partial / Not verified statement.
- Commands and exit codes of the executed regression tests and documentation checks are recorded.
- Any blocked or unapproved change is reported, not treated as complete.

## Testing Expectations
- Unit and integration tests for both schema modes: schema creation and fingerprint, helper connection, consistency, retention, backup restore, rollback and recovery drill.
- A test that a vector-disabled DB works with FTS-only operation.
- `uv run python tools/run_validation_gates.py` for the changed files, and the documentation checks required for the ADR edit.

## Documentation Impact
Update ADR-008 verification evidence and the vector schema-mode decision record (intent, ownership, failure behavior, operational caution for Archive/Recreate). Record unapproved items as Needs Confirmation. Do not add file inventories or code catalogs.

## Out of Scope
- RAG DB schema and extension loading.
- Retrieval, dedup, embedding validation and legacy API removal (MEM-C02).
- Curated Memory design pages (MEM-C05) and ADR Index regeneration (MEM-C06).
- Creating `scripts/agent/services/memory_services.py` or `scripts/agent/services/retention_scheduler.py`; both are absent from the repository.

## Dependencies
- Depends on: none. An approved ADR-008 schema-mode decision is required before DDL changes.
- Blocks: `issues/20261207-160240_memc002_memory-contract-embedding-dedup.md` (vector-mode contract), `issues/20261207-160243_memc005_memory-design-reconcile.md`, `issues/20261207-160244_memc006_memory-docs-gate-regen.md`.
- Sibling check: `implementations/20261207-094054_12_tests_docs_test_command_docs_sync.py.md` concerns the retired `/memory` command test and does not overlap these files.

## Unresolved Questions
- Resolved: the owner, name and default of the vector schema mode (see Background, owner decision 2026-12-08).
- Resolved: `SHARED-003` already records the enablement condition; this issue implements it.
- Confirmed: the recovery drill and restore paths need mode awareness (`recovery_drill.py`, `recovery_verification.py`).
- `不明`: whether the Agent runtime wires the Episodic Memory services at all (no construction site found); recorded as a non-blocking Unknown, wiring is out of scope.

## AI Implementation Instruction
Keep changes minimal and limited to the listed files. Do not invent a schema mode or migration. Stop and report if the approval is missing. Do not edit generated Markdown blocks. Report actual commands, outcomes, changed files and unresolved decisions.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-160239
- **Related target files**: the files listed under Target Files or Areas above
