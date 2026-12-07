# Implement audit store backup and restore, parameterized query and controlled export

## Priority
Medium

## Summary
Add online backup and a staged, validated restore of `audit.sqlite`, a parameterized read-only query interface and a controlled export, all inside the Audit Writer domain and served on the maintenance socket. Third of three Issues split from the audit operations Issue (`issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`).

## Background
Evidence labels follow `skills/DESIGN.md`.

- `Explicit in code`: no backup or restore script exists for any store in `deploy/` (`deploy/deploy.sh`, `deploy/init_db.sh`, `deploy/setup_services.sh`); `docs/41_db/db_08_active_databases.md` records that the repository defines no backup schedule.
- `Explicit in code`: the generic recovery code exists under `scripts/db/` (`recovery_restore.py`, `recovery_verification.py`, `recovery_classification.py`, `recovery_drill.py`) for the other stores and does not own audit append-only behavior, event sequencing, hash chains, legal holds or Writer lifecycle; it may be read for the drill structure only.
- `Explicit in code`: `docs/22_mcp/mcp_06_05_reading-audit-logs.md` documents reading audit logs and the health-document rebuild (`issues/done/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md`) delegates audit-query guidance to a runbook that has no SQLite query interface yet.
- `Documentation only`: ADR-008's Recovery Policy Matrix gives `audit.sqlite` no backup source and no automated restore; `NC-004` tracks the audit query interface as open.
- Findings carried from the 2026-12-02 and 2026-12-07 verification of the parent Issue: restore is a Writer-stopped operation (restoring while the Writer holds the file open and clients are connected is unsafe), so restore means Writer down, restore, validate, start, and clients see ordinary outage behavior; the query and export operations must themselves be audited by the Writer, so the maintenance path appends events.
- The Writer and its runtime IPC are planned by the Plan for `issues/done/20261207-093603_auditwriter001_audit-writer-process-ipc.md`; the maintenance socket is delivered by `issues/20261207-100130_auditops001_audit-retention-integrity.md`.

## Problem
There is no recovery path for the system of record and no way to read it without raw SQL access or a legacy JSON Lines reader, so operators cannot recover from corruption or answer an audit question safely.

## Reason for Change
The store cannot be run in production without a verified backup and restore path and a controlled query path; the MCP health documentation rebuild waits on a defined query interface.

## Implementation Intent
- Backup uses the SQLite online backup API from the Writer into a staging path, verifies it (integrity check, store identity, last sequence, stream-head hash tail), then moves it into the backup directory with a manifest; it runs while the Writer is live.
- Restore runs with the Writer stopped: validate the candidate offline, rename the current file aside, atomically replace it with the candidate, verify after activation, roll back on failure, and keep the original on any unknown failure; empty recreation after corruption is an explicit operator action only.
- Query is a fixed set of parameterized statements built from a whitelist of filter columns, with mandatory period and a hard result cap, executed on a read-only connection opened by the Writer process and returned on the maintenance socket; no `SELECT` text crosses the boundary.
- Export writes JSON or CSV with owner-only permissions under an allowed root, escapes formula-leading cells, allows JSON Lines only as a generated output option, reuses the redaction rules so no secret, raw URL or absolute path leaves the store, and is itself audited.

## Target Files or Areas
- `scripts/audit_store/` (backup and restore, query, export modules and their maintenance requests)
- `config/audit_writer.toml` (backup directory, query limits, allowed export root)
- `deploy/` (a backup and restore command wrapper only if the repository convention needs one, `Unknown` until the design step)
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` and an audit query runbook and a backup and restore runbook (locations `Unknown` until located)
- `tests/audit_store/` and `tests/integration/` (new tests, including the recovery drill)

## Required Changes
- Backup: online backup with coordinated checkpoint, staging, verification of integrity and identity, manifest.
- Restore: staged and validated restore with Writer stopped, atomic activation, post-restore verification, rollback, original preserved on unknown failure.
- Query: parameterized read-only queries; period and result-count limits; filters for event type, service, operation, request, session, turn, workflow, task identifiers, tool, outcome, error code, actor hash and target identifier.
- Export: JSON and CSV (JSON Lines only as a generated output), owner-only file permissions, formula-injection escaping, redaction reuse, an audit event for the export operation.
- Recovery drill: an integration test that appends, backs up, corrupts the live file, confirms the Writer refuses to start, restores and verifies the chain; it doubles as the documented drill.

## Constraints
- No raw SQL accepted, no legacy JSON Lines reader, no automatic empty recreation after corruption.
- Exports contain no secrets, raw URLs or absolute paths.
- The runtime socket gains no query or export request; those live on the maintenance socket only.
- Documentation is written in English and states current behavior only; the document that gives the query interface MUST be written so `healthdocs003` can delegate to it.

## Acceptance Criteria
- A backup is verified before it is accepted and a restore candidate is validated before activation.
- Corruption never triggers automatic empty recreation, and the original is preserved on any unknown restore failure.
- Raw SQL is not accepted; every query is bounded by period and result cap; exports contain no secrets and have owner-only permissions.
- The export and query operations are themselves audited.
- A recovery drill can be executed and verified.

## Testing Expectations
- Unit tests for filter whitelisting and limits, export contents, escaping and permissions, manifest and backup verification, and restore rollback.
- The recovery-drill integration test described above; full validation per `rules/toolchain.md`; documentation checkers for the touched domains.

## Documentation Impact
Yes: the audit query runbook, the backup and restore runbook, `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (rewritten for the query interface, in the form the health documentation issue can delegate to), `docs/41_db/db_10_audit_store.md` and the recovery documentation. Record intent, boundaries, failure behavior and operational notes.

## Out of Scope
- Retention, the maintenance socket and integrity verification (`issues/20261207-100130_auditops001_audit-retention-integrity.md`).
- Capacity monitoring and health mapping (`issues/20261207-100130_auditops002_audit-capacity-health.md`).
- The Writer runtime IPC, the legacy JSON Lines removal, and the generic recovery code of the other stores.

## Dependencies
- Depends on `issues/done/20261207-093603_auditwriter001_audit-writer-process-ipc.md` (the Writer and its configuration file) and on `issues/20261207-100130_auditops001_audit-retention-integrity.md` (the maintenance socket, which carries query and export).
- Unblocks the audit-query delegation in `issues/done/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` (that issue must not document a SQLite query command until this interface exists) and blocks `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`.
- Overlap: `docs/22_mcp/mcp_06_05_reading-audit-logs.md` is also in the legacy removal Issue's scope; this Issue rewrites it for the query interface first and the cutover removes the remaining legacy text.
- Supersedes the backup, restore, query and export parts of `issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`.

## Unresolved Questions
- 不明: the hard result cap and the maximum period of a query (recommended: 1000 rows and 90 days), the backup directory and its retention of backups, and the allowed export root (recommended: a directory under the Writer's run area, owner-only).
- 不明: where the audit query runbook and the backup and restore runbook belong in `docs/`; locate through `docs/00_index.md` before planning.
- `Needs confirmation`: whether a deployment wrapper script is needed or the Writer module's command suffices.
- `Needs confirmation`: how `healthdocs003` is sequenced against this Issue; it must not document a query command earlier.

## AI Implementation Instruction
- Keep backup, restore, query and export inside the Writer domain; do not modify the generic recovery code for the other stores.
- Add no raw SQL path and no JSON Lines reader; never add a query or export request to the runtime socket.
- Stop and report when a limit or directory value beyond the approved set is needed.
- Restore is destructive and runs with the Writer stopped; never run it against `/opt/llm` and do not deploy.

## Adversarial Verification (2026-12-07, planning pass)
- Held, no Plan generated. This Issue serves query, export and restore commands on the maintenance socket, whose protocol module, store connection and worker routing are created by the Plan for `issues/done/20261207-100130_auditops001_audit-retention-integrity.md` (plan `plans/20261207-112218_auditops001_audit-retention-integrity.md`). Those files do not exist yet, so a Plan modifying them cannot pass the Plan Freeze existence check; plan this Issue after that Plan's procedures are executed.
- Confirmed at HEAD `b6761166f`: no backup or restore code exists; the Writer runs one store worker thread that owns the store connection, so an online backup must run as a job on that worker (or on its own connection) and a restore must run with the Writer stopped.
- New finding: auditing the export operation needs a contract vocabulary member, as the retention purge does (`EVENT_TYPES` has no export or query event type). The planning pass for the retention Issue added `retention_purged` the same way; this Issue needs its own type and detail keys and so a vocabulary change, which the Plan must list as a target and a test pin.
- New finding: the retention Plan changes the canonical shape to version 2 (per-stream anchors); backup identity checks (store UUID, generation, last sequence, stream heads) must use the new shape and the anchors, so verification of a backup reuses the retention Plan's verification module.
- Corrected: `issues/done/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` is already archived with its Plan done; the delegation it must not document before this interface exists is the `NC-004` statement in `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, which this Issue rewrites.

## Verification update (2026-12-08)
- The hold lifted: `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_store.py` and `scripts/audit_store/writer_server.py` exist, so the Plan Freeze existence check passes. Plan `plans/20261208-065410_auditops003_audit-backup-restore-query.md` was generated at HEAD `68d9414d97f767c5a5c18608fab17b38bd8a257b` and frozen; the results of that pass are in the Plan, not here.
- Owner decisions of 2026-12-08 closed this Issue's Unresolved Questions: query cap 1000 rows and maximum period 90 days; backup directory `/opt/llm/backups/audit` with 10 retained generations; export root `/opt/llm/run/audit_exports`, owner-only; no `deploy/*.sh` wrapper; the runbooks stay in the existing documents named by `docs/00_index.md`; `ADR-008`'s audit column is amended; the vocabulary is one member `maintenance_op` with an `op` detail key; the maintenance frame limit is 524288 B and the query reply carries the contract identification fields only.
- Corrected: `restore` is not served on the maintenance socket, because it runs with the Writer stopped; it is an offline operator command. Query, export and backup are served on the socket.
- The plan's scope excludes deletion of files under production `/opt/llm/logs`, which stays an operator action needing explicit confirmation.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-100130
- **Related target files**: `scripts/audit_store/`, `config/audit_writer.toml`, `deploy/`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
