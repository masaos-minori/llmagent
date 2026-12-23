---
title: "DB API and Operations — Maintenance and Rotation"
area: shared
tags:
  - shared
  - db
  - maintenance-rotation
related:
  - db_04_api_and_operations-module-boundaries-and-helper.md
  - db_05_api_and_operations-protocol-and-backend.md
  - db_01_architecture_and_schema-overview-and-config.md
---
# DB API and Operations

- Schema → [db_01_architecture_and_schema-overview-and-config.md](db_01_architecture_and_schema-overview-and-config.md)

## 6. Maintenance Functions (`db/maintenance.py`)

All functions accept the typed configuration supplied by the process that owns `config/agent.toml`, plus the `SQLiteHelper` instance where a database is involved, and delegate low-level operations to it. No `db/` module reads a configuration file.

- `checkpoint_wal` flushes the WAL. The default mode comes from `DbMaintenanceConfig.wal_checkpoint_mode`, which the owning process builds from `config/agent.toml::sqlite_wal_checkpoint_mode` (a code-level default applies when the key is absent); an invalid mode raises `ValueError`.
- `vacuum_db` delegates to `db.vacuum()` and must be called outside an active transaction. In BEST_EFFORT mode it catches any `sqlite3.Error` (not only `OperationalError`) plus `RuntimeError`.
- `purge_old_sessions` performs age-based and count-based session purging as one `BEGIN IMMEDIATE` transaction: both delete rules commit together, and a failure in either rule rolls back the whole purge — a failed BEST_EFFORT purge reports zero counts and leaves the sessions table unchanged. When an active-session guard is supplied, the guarded session is exempt from both retention rules and the exemption is reported in the result data.
- `prune_old_memories` is retired with the `/memory prune` command and removal-pending (SHARED-003); it is not a supported maintenance operation. Episodic deletion is supported only through the retention run described in 6.1.

Each of `vacuum_db` and `purge_old_sessions` takes a `MaintenanceMode` and returns a `MaintenanceResult` (`success`, `action`, `mode`, optional failure `detail` and `data`).

**Mode Semantics:**
- **STRICT (Default):** Behaves as before mode introduction—exceptions propagate directly. A successful operation returns `MaintenanceResult(success=True)`.
- **BEST_EFFORT:** Database and filesystem errors are caught and logged as `ERROR`, then returned as `MaintenanceResult(success=False, detail=str(exc))`. Callers **MUST** check `result.success`. Configuration-construction failures (`DbMaintenanceConfig.from_mapping()` and `build_db_config()`) are the deliberate exception: the config file is read by the process that owns it, and `db/` validates only the mapping it is given, so a wrong-typed or negative value raises before the maintenance call and propagates in **both** modes, because a persistent misconfiguration must not hide behind per-run logs. The same holds for the retention `ValueError`s the delete helpers raise on negative limits — they are not `sqlite3.Error`s, so they propagate in both modes and the purge transaction rolls back with no partial deletions.

`RetentionConfig` defines the session retention limits (`max_sessions` and `max_age_days`; `0` disables the corresponding rule). The values come from `DbMaintenanceConfig`, the typed configuration supplied by the process that owns `config/agent.toml`; `RetentionConfig.from_typed()` is a pure projection of that object, and `from_mapping()` is where the keys are read as typed integers. A wrong type (including `bool`) or a negative value raises a key-naming `ValueError` at that construction. The delete helpers re-apply the same non-negative contract, so directly constructed configs fail the same way. Cutoffs compare against the canonical `T/Z` (UTC) stored timestamp format, and the count rule resolves equal-`created_at` ties deterministically: the lowest `session_id` is deleted first. Defaults are in the dataclass. When the purge comes from the agent command path, the session currently active in the agent is guarded and therefore exempt from both rules; when the exemption fires, the kept session count may exceed `max_sessions` by one.

### 6.1 Episodic Retention (`db/episodic_retention.py`)

Owns the eligibility decision and the bounded delete for canonical Episodic event rows and their derived FTS and Vector state. It is called through the maintenance service wrapper, which owns the connection and the post-run verification; the engine owns the decision and receives the policy values from the caller, so no `db/` module reads a configuration file.

Policy:

- Age alone never authorizes deletion. Protection is decided before the age rule, in the order resolution state, importance, relation reference, then age, so an unresolved row, a row at or above the configured importance threshold, and a row referenced by a relation are kept regardless of age.
- Fail closed on an unmapped event type: a type with no approved period is never deletable, so an unknown type is retained rather than deleted by a fallback period.
- Per-run bounds: deletion happens in batches and stops at the configured per-cycle limit, so one run cannot empty the store. A run that reaches a bound ends with what it has selected, reports itself as bounded or interrupted, and the next run continues from the remaining rows.

Consequence for the derived indexes: the canonical delete and the derived FTS and Vector state are removed in the same transaction, and relation rows follow the canonical row through the cascade, so a completed run leaves no orphan row in the derived indexes. The post-run check re-counts the canonical rows and compares them with the rows the run reported as deleted, which is the consistency the contract tests assert; a Vector index failure never invalidates canonical events or FTS.

---

## 7. DB Rotation (`db/rotation.py`)

This document owns maintenance and rotation operations; the SQLite-store inventory and its five per-store attributes are maintained by [db_08](db_08_active_databases.md), which this section reaches by link.

`db/rotation.py` archives databases with a timestamp suffix using the SQLite online backup API: per-database rotation for `session.sqlite` and `workflow.sqlite`, and `rotate_all_dbs()` for the three platform databases it owns (rag, session, and workflow, three of the four platform databases in the scope [db_08](db_08_active_databases.md) defines; ADR-008). The fourth platform database, `eventbus.sqlite`, is archived by the EventBus-owned tool `python -m eventbus.db_tools rotate`, not by `rotation.py`.

The archive directory comes from `DbMaintenanceConfig.archive_dir`, which the process that owns `config/agent.toml` builds from that file's `sqlite_archive_dir` key; `rotation.resolve_archive_dir()` applies the documented code-level fallback when the key is absent. The rotation format is `{stem}_{YYYYMMDD_HHMMSS}{suffix}` in the `archive_dir`. It uses the SQLite online backup API to ensure WAL integrity is preserved during rotation. The archive is that single copy; no `-wal` or `-shm` file is copied beside it.

**Older sidecar copies:** archive directories may still hold `session_<timestamp>-wal` and `session_<timestamp>-shm` files written by earlier rotations. Nothing reads them and no sweep removes them, and they contain conversation data; delete them by hand.

**Corrupt-archive retention (`CorruptArchiveRetentionConfig`, `db/maintenance.py`):** timestamped `*_corrupt_*` archives that `db.recovery` creates before restoring a database are pruned by two optional `config/agent.toml` keys. `sqlite_corrupt_archive_max_files` keeps the most recent N archives per source database, and `sqlite_corrupt_archive_max_age_days` deletes archives older than N days (`0` disables the corresponding rule). Both values are typed integers read by the process that owns `config/agent.toml`, which supplies them to `db/` as a `DbMaintenanceConfig`; `CorruptArchiveRetentionConfig.from_typed()` projects that object, so no `db/` module reads the file. The same fail-closed contract applies at that construction (wrong type or negative value raises a key-naming `ValueError`), values fall back to in-code defaults when the keys are absent, and `ProductionConfigValidator` accepts the keys as known `config/agent.toml` keys because they are derived from `DbMaintenanceConfig`'s fields.

**Artifact retention (`ArtifactRetentionConfig`, `db/artifact_retention.py`):** the non-corrupt artifact classes — rotation archives, drill JSON audit artifacts, recovery sidecar-quarantine directories, and stale restore/drill working files — are swept by `purge_archive_artifacts()`, an operator-invoked procedure with no in-repo caller that an operator or external job runs on a suggested weekly cadence; `purge_corrupt_archives()` is the same kind of operator-invoked procedure, and `purge_archive_artifacts()` receives the typed configuration rather than reading a file. Six optional `config/agent.toml` keys bound the first three classes: `sqlite_archive_max_files` / `sqlite_archive_max_age_days`, `sqlite_drill_artifact_max_files` / `sqlite_drill_artifact_max_age_days`, and `sqlite_quarantine_max_files` / `sqlite_quarantine_max_age_days`. Each class keeps the most recent N artifacts per source database and deletes artifacts older than N days (`0` disables the corresponding rule); the age rule runs before the count rule, and the newest archive and newest quarantine dir are never deleted even when older than the age limit (drill JSONs are pure audit history and carry no such minimum-keep protection). Stale `.tmp_` restore staging files and `_restored` drill working files older than one day are removed as a crashed-run backstop. `*_corrupt_*` archives are excluded from these sweeps — they belong to `purge_corrupt_archives()`. A quarantine directory is removed only when its full name matches the quarantine naming pattern and it is a directory. The six values follow the same typed-integer, fail-closed contract as the corrupt-retention values (wrong type, bool, or negative value raises a key-naming `ValueError` at the owner's construction; absent keys fall back to in-code defaults), reach `ArtifactRetentionConfig` through `DbMaintenanceConfig` and its `from_typed()` projection, and `ProductionConfigValidator` accepts the keys as known `config/agent.toml` keys because they are derived from `DbMaintenanceConfig`'s fields.

---

### 7.1 Manual Restoration of `workflow.sqlite` and `eventbus.sqlite` from a Rotation Archive

When `workflow.sqlite` or `eventbus.sqlite` becomes corrupted (e.g., disk failure, unexpected shutdown), `recover_corruption()` returns `action="no_recovery_allowed"` for `workflow` and `action="unsupported_target"` for `eventbus` (the Event Bus service owns that store, so the Agent-side call has no path for it) — ADR-008 INV-18 prohibits automatic restoration for these two domains. Recovery is an operator action. Prefer restoring from a rotation-archive backup (below); fall back to recreating empty databases (Step 6) only when no valid backup exists.

**Step 1 — Stop the writing processes completely** (ensure no remaining subprocesses): stop the Agent process, then stop the standalone EventBus service. The EventBus is a persistent uvicorn HTTP process (`scripts/eventbus/app.py`) that binds `cfg.host:cfg.port` and holds `eventbus.sqlite` open; it is separate from the Agent process, so the Agent's own shutdown does not stop it. Stop it via its service manager (or the process that launched it) and confirm no `eventbus` uvicorn process remains. This step applies when the EventBus is enabled; name it regardless, because `adr_02_05_008` lists the EventBus as a target process that holds `eventbus.sqlite`.

**Step 2 — Preserve the corrupted files for forensics.** The configured database paths are authoritative: `workflow_db_path` in `config/agent.toml` and `db_path` in `config/eventbus.toml` (`python -m eventbus.db_tools path` prints the EventBus path). Define them once, in the shell used for Steps 2 to 6; every command below uses these absolute paths, so none of them depends on the current directory, and an unset variable stops the command before any file is touched:
```bash
WORKFLOW_DB="${WORKFLOW_DB:?set to the configured workflow_db_path}"
EVENTBUS_DB="${EVENTBUS_DB:?set to the configured EventBus db_path}"
cp "$WORKFLOW_DB" "$WORKFLOW_DB.corrupted"
cp "$EVENTBUS_DB" "$EVENTBUS_DB.corrupted"
```

**Step 3 — Locate available backups.** `rotate_all_dbs()` (`scripts/db/rotation.py`) archives `rag.sqlite`, `session.sqlite`, and `workflow.sqlite` (and `python -m eventbus.db_tools rotate` archives `eventbus.sqlite`) via the SQLite online backup API, writing WAL-consistent copies to the configured archive directory (`sqlite_archive_dir` in `agent.toml`) named `{stem}_{YYYYMMDD_HHMMSS}{suffix}` in UTC (e.g. `workflow_20260901_063000.sqlite`):
```bash
ARCHIVE_DIR="${SQLITE_ARCHIVE_DIR:?set to the configured sqlite_archive_dir}"
ls -lt "$ARCHIVE_DIR"/workflow_[0-9]*_[0-9]*.sqlite 2>/dev/null
ls -lt "$ARCHIVE_DIR"/eventbus_[0-9]*_[0-9]*.sqlite 2>/dev/null
```
List is sorted newest-first (`-t`); if none are listed, skip to Step 6 (No backup available).

**Note on retention**: archives written by `rotate_all_dbs()`/`rotate_workflow_db()` and by `python -m eventbus.db_tools rotate` have no automatic cleanup — they accumulate indefinitely in the archive directory unless an operator or external job removes them. This is distinct from `scripts/db/maintenance.py`'s `CorruptArchiveRetentionConfig` (`max_files`/`max_age_days`), which governs only the timestamped `*_corrupt_*` pre-restore safety copies `recover_corruption()` creates for `rag`/`session` — it does not apply to these workflow/eventbus rotation archives.

**Step 4 — Validate a candidate backup**, starting with the most recent and working backward until one passes:
```bash
sqlite3 "$ARCHIVE_DIR/workflow_<YYYYMMDD_HHMMSS>.sqlite" "PRAGMA integrity_check;"
sqlite3 "$ARCHIVE_DIR/eventbus_<YYYYMMDD_HHMMSS>.sqlite" "PRAGMA integrity_check;"
```
Each must print exactly `ok`. Reject and try the next-older archive otherwise.

**Step 4b — Move `-wal`/`-shm` sidecars aside before restoring.** Leaving stale sidecars in place lets SQLite replay those frames onto the restored file on next open, producing a corrupted or mixed database — the same hazard the automated path closes by quarantining sidecars (`scripts/db/recovery_restore.py::_quarantine_sidecar_files()`). Move each database's sidecars aside to a timestamped quarantine directory before Step 5's `cp`:
```bash
QUARANTINE_DIR="$(dirname "$WORKFLOW_DB")/recovery_quarantine_$(date -u +%Y%m%d_%H%M%S)"
mkdir -p "$QUARANTINE_DIR"
for db in "$WORKFLOW_DB" "$EVENTBUS_DB"; do
  for ext in -wal -shm; do
    [ -f "${db}${ext}" ] && mv "${db}${ext}" "$QUARANTINE_DIR/"
  done
done
```

**Step 5 — Apply the validated backup, then re-verify:**
```bash
cp "$ARCHIVE_DIR/workflow_<YYYYMMDD_HHMMSS>.sqlite" "$WORKFLOW_DB"
cp "$ARCHIVE_DIR/eventbus_<YYYYMMDD_HHMMSS>.sqlite" "$EVENTBUS_DB"
sqlite3 "$WORKFLOW_DB" "PRAGMA integrity_check;"
sqlite3 "$EVENTBUS_DB" "PRAGMA integrity_check;"
```
Both must print `ok` again post-copy before starting the agent. Data committed after the backup's timestamp is lost — this is expected; note the gap when escalating if it matters operationally. Then verify the schema of the restored `workflow.sqlite` and `eventbus.sqlite` against the shared schema fingerprint, as described in [db_03](db_03_architecture_and_schema-migration-and-scaling.md): a fingerprint mismatch means the restore did not produce the expected schema, so do not start the agent — revert to the archived original and escalate.

**Step 6 — No valid backup available (all candidates missing or failing integrity check).** Fall back to recreating empty databases — this is a last resort, not the default path. `recover_corruption()` has no reinitialization path for these domains (it returns `no_recovery_allowed` for `workflow` and `unsupported_target` for `eventbus`), so the empty state is produced by removing the corrupted files and running the schema creation functions of `scripts/db/create_schema.py` (Explicit in code — `scripts/db/recovery.py`, `scripts/db/create_schema.py`). The corrupted content is not re-imported; Step 2's `.corrupted` copies are the only remaining record of it.
```bash
rm -f "$WORKFLOW_DB" "$WORKFLOW_DB-wal" "$WORKFLOW_DB-shm"
rm -f "$EVENTBUS_DB" "$EVENTBUS_DB-wal" "$EVENTBUS_DB-shm"
```
Then create the schemas from the deployment root, with `PYTHONPATH` set to the deployed scripts directory (these two commands read the configured paths themselves):
```bash
uv run python -c 'from db.config import build_db_config; from shared.config_loader import ConfigLoader; from db.create_schema import create_workflow_schema; create_workflow_schema(build_db_config(ConfigLoader().load("agent.toml")))'
uv run python -m eventbus.db_tools ensure
```
The recreated databases contain schema only: all workflow state (tasks, attempts, processed events, artifacts), and all events, consumer delivery state, and offsets are lost. If the data loss is significant, escalate before proceeding — the removal is irreversible apart from the Step 2 copies.

**Step 7 — Start the agent process again** and confirm normal startup (see [agent_10_01](../23_agent/agent_10_01_operations-and-observability-startup-and-health.md), Severity Mapping for Startup Verification).

## 8. RAG Consistency Checks (`db/rag_consistency.py`)

`check_rag_consistency(db, embed_failed=0) -> RagConsistencyReport`: A read-only report containing chunk/FTS/vec row counts and orphan detection. Note that `embed_failed` (the number of embedding failures known by the caller) is passed in but not detected by this function itself.

`is_consistent(report) -> bool`: Returns `True` when every rule in the module's `_CHECKS` group is clean: `fts_gap == 0`, `fts_orphan_count == 0`, `orphan_vec_count == 0`, `vec == chunks`, `documents_without_chunks_count == 0`, `chunks_without_vec_count == 0`, `duplicate_chunk_index_count == 0`, no `url_level_mismatches`, `fk_inconsistency_count == 0`, `dimension_mismatch == 0`, `unknown_schema == 0`, no `diagnostic_errors`, `read_smoke_test_ok`, and no unverified-dimension flags (section 8.1).

`summarize_issues(report) -> list[str]`: Provides human-readable issue descriptions for the `_CHECKS` rules that are not clean, in tuple order.

`RagConsistencyReport` holds the chunk, FTS and vec row counts, orphan vector count, `fts_gap` (`chunks - fts`; positive means missing FTS entries), `fts_orphan_count` (`fts - chunks`; positive means extra FTS entries, a data-loss risk), the caller-supplied `embed_failed`, the issue strings, and up to 10 affected chunk, document and orphan identifiers for diagnosis.

**Implementation Details:**
- The rules are one `_CHECKS` tuple of `(clean predicate, issue builder)` pairs. `is_consistent` requires every predicate to hold; `summarize_issues` renders the builder of each predicate that does not. `diagnostic_errors`, `read_smoke_test_ok`, and the three unverified-dimension flags (section 8.1) are the rules with no builder, so they make a report inconsistent without adding an issue string.
- **Read-only SQL probes** (`scripts/db/rag_consistency_queries.py`): the table-level count queries, the per-URL count queries, the top-10 affected-identifier queries, and the read smoke test. `check_rag_consistency()` calls them stage by stage, turns the `sqlite3.Error` a stage raises into a `diagnostic_errors` entry, and assembles the `RagConsistencyReport`. The `_CHECKS` rules, the issue builders, and the issue text stay in `db/rag_consistency.py`.
- `check_rag_consistency` automatically calls `summarize_issues(report)` and populates the `issues` field in the report.
- Diagnostic identifier lists (`affected_*`) are only populated when `fts_gap > 0` or `orphan_vec_count > 0`.

### 8.1 Verification Status (unverified-dimension flags)

`RagConsistencyReport` carries per-dimension unverified flags `fk_unverified`, `embedding_unverified`, and `schema_unverified`, each defaulting to `False`. `check_rag_consistency` sets a flag when the corresponding probe (FK consistency, embedding dimension, schema recognition) raises `sqlite3.Error`, for example when the `sqlite-vec` extension is unavailable, and records a matching `diagnostic_errors` entry. Each probe runs under its own guard: a failed probe never cancels the other dimensions.

The flags are fail-closed `_CHECKS` rules alongside the numeric predicates above: a report with any flag set is inconsistent even when every numeric count is zero. An unverified dimension is never aggregated as a healthy zero.

Consumer expectations: recovery verification (`_verify_rag_logic`, `db/recovery_verification.py`) returns a verification failure whose count-only detail names the unverified dimension(s), and the recovery drill (`db/recovery_drill.py`) records `rag_consistency: false` in the rag artifact and fails the domain. An unverified dimension is a verification failure, not a pass.

---

## Keywords

- shared
- db
- maintenance-rotation
