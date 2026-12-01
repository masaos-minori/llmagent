# cleanup(audit): remove legacy JSON Lines auditing and synchronize documentation and tests

## Priority
Low

## Summary
After the new audit infrastructure is complete, delete all legacy JSON Lines audit data, code, configuration, tests, runbooks, and generated references in one final cutover so `audit.sqlite` is the only audit system of record, keep non-audit observability unchanged, and synchronize the architecture, operations, and verification documents with the seven-store architecture. Work package 6 of 6.

## Background
Evidence (Confirmed by repository reads, 2026-12-01):
- Legacy audit configuration still exists: `config/shell_mcp_server.toml` (line 39, `audit_log_path = "/opt/llm/logs/shell_audit.log"`), `config/github_mcp_server.toml` (line 51, `audit_log_path`), and `scripts/mcp_servers/shell/shell_models.py` (lines 59 and 85) and `scripts/shared/protocols/shell.py` (line 40) carry `audit_log_path`. Git, File delete, and MDQ configs already contain comments recording earlier removal of `audit_log_path`.
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` contain `audit.log` and `jq`-based audit viewing instructions (see `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md`).

Evidence (Explicit in memo, not re-verified): the confirmed policy is to delete historical audit data and all legacy functionality without migration, retention, or compatibility support; application logs from `shared/logger.py`, MCP application logs, MCP subprocess stderr, session diagnostics, and OpenTelemetry must remain.

## Problem
Keeping a JSON Lines backend, compatibility readers, or backend-selection settings would let the audit system of record split during failures or configuration mistakes. Removing the legacy path before the Writer, emission migration, intent and completion contract, health, recovery, and query capabilities exist would create an unaudited period.

## Reason for Change
This is the final cutover that makes SQLite the only audit system of record and removes operator instructions that point to removed files. It is Low only because it must run last and is not independently urgent; it must not start before the other five are complete.

## Implementation Intent
- One final cutover, not incremental removal, after all five prior issues are done and verified.
- Delete legacy audit functionality only; retain application logging, console and stderr fallback, MCP application logs, MCP subprocess stderr, session diagnostics, and OpenTelemetry.
- Reject legacy configuration keys as unknown keys rather than silently ignoring them; no dual-write, backend selection, migration, archival, or manifest logic remains.
- Synchronize every architecture, operations, and verification document to the seven-store contract.

## Target Files or Areas
- All legacy audit writers, readers, parsers, append, flush, and rotation logic (locate by search; `Unknown` until enumerated)
- `config/agent.toml` and all `config/*_mcp_server.toml` files; `registry/manifests/config_ownership.yaml`; `deploy/init_db.sh`
- Documentation: the SQLite store separation ADR, database overview, schema, recovery, and Active Databases documents, Agent and MCP audit documentation, configuration inventory, audit query runbook, backup and restore runbook, monitoring guide, pre-production checklist, and generated references
- The aggregate-document and generated-reference generators, Markdown lint configuration, and the current audit test suite

## Required Changes
- Delete legacy audit data, `audit.log`, rotated audit logs, JSON Lines audit writers, append, flush, and rotation logic, legacy readers and parsers, `jq`-based audit viewing, old-schema compatibility, backend-selection settings, `audit_log_path`, dual-write logic, migration, archival, and manifest logic, legacy tests, and legacy runbooks.
- Preserve non-audit observability as listed in Implementation Intent.
- Update or add tests: Agent and MCP audit, exactly-once, approval and turn-lifecycle, Writer IPC, restart, and backpressure, multi-process load, intent and completion failure, `applied_audit_failed` propagation, health and availability, retention and capacity, backup and restore, removed-name, and secret-leakage tests.
- Update documentation to state the seventh persistence domain, Audit Writer ownership and IPC, SQLite as the only system of record, deletion of legacy JSON Lines, no migration of historical data, continued application logging, intent and completion events, `applied_audit_failed`, availability behavior, retention and capacity, backup and restore, query and export, and hash-chain verification.

## Constraints
- Deleting legacy audit data and many files is destructive: obtain explicit user confirmation before deleting data or a directory tree (`AGENTS.md` Policy), and list exactly what will be removed first.
- Run only after the five prior issues are complete; never leave a period with no audit path.
- No migration, retention, archive, or compatibility reader for historical audit data (confirmed policy).
- Do not edit generated guard blocks by hand; if a defect is in generated or aggregate output, fix the generator.
- Documentation is written in English; current-specification-only wording.

## Acceptance Criteria
- SQLite is the only audit system of record, and no fallback to JSON Lines exists.
- No legacy audit file is generated after restart, and no legacy audit data remains.
- Legacy configuration keys are rejected as unknown keys, and legacy readers and writers cannot be imported.
- Removed-name checks pass, and application logging continues to work as before.
- The seven-store architecture is consistent across all documents.
- Markdown, link, and generated-reference checks pass.

## Testing Expectations
- Removed-name and secret-leakage tests, config unknown-key rejection test, a restart test showing no legacy audit file is created, and all updated tests listed above.
- Full validation per `rules/toolchain.md`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_consistency.py` for the touched domains, and `rg -n 'audit\.log|audit_log_path' scripts config docs deploy` before and after.

## Documentation Impact
This issue is a large documentation synchronization: seven-store consistency, audit contract, runbooks, monitoring, pre-production checklist, and generated references; remove every remaining `audit.log` and `jq` audit instruction.

## Out of Scope
- Any new audit capability (earlier issues), changing ordinary application logging, session diagnostics, or OpenTelemetry, and migrating or archiving historical audit data.

## Dependencies
- Depends on issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md, issues/20261201-182227_auditsql002_audit-event-store-contract.md, issues/20261201-182228_auditsql003_audit-emission-migration.md, issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md, and issues/20261201-182230_auditsql005_audit-ops-recovery-query.md; start only after all five are done.
- Overlaps `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` (removes the `audit.log` instruction from the health document) and `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`; re-run the `audit.log` search across `docs/` instead of assuming their results.

## Unresolved Questions
- 不明: the full set of legacy audit writers, readers, parsers, and rotation code; enumerate by search before editing.
- 不明: whether the deployed `/opt/llm/logs` legacy audit files should be deleted by this issue or by the operator at deployment; deletion of production data needs explicit user confirmation.
- 不明: how legacy `audit_log_path` keys in deployed `/opt/llm` configuration are handled during cutover (rejection of unknown keys could prevent startup until configs are updated).

## AI Implementation Instruction
- Verify with search that no emitter, reader, or config still depends on a legacy path before deleting it.
- Delete only audit-specific legacy code; never touch `shared/logger.py` application logging, MCP stderr, session diagnostics, or OpenTelemetry.
- Ask for confirmation before any recursive or multi-file deletion; stop and report if a non-audit consumer is found.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182231
- **Related target files**: `config/agent.toml`, `config/shell_mcp_server.toml`, `config/github_mcp_server.toml`, `registry/manifests/config_ownership.yaml`, `deploy/init_db.sh`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
