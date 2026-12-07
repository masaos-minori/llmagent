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
- Depends on issues/done/20261201-182226_auditsql001_audit-domain-writer-boundary.md, issues/done/20261201-182227_auditsql002_audit-event-store-contract.md, issues/done/20261201-182228_auditsql003_audit-emission-migration.md and issues/done/20261201-182229_auditsql004_audit-intent-before-dispatch.md (done), and on issues/20261201-182230_auditsql005_audit-ops-recovery-query.md and issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md (open, added 2026-12-07); start only after both are done.
- Overlaps `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md` (removes the `audit.log` instruction from the health document) and `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`; re-run the `audit.log` search across `docs/` instead of assuming their results.

## Unresolved Questions
- 不明: the full set of legacy audit writers, readers, parsers, and rotation code; enumerate by search before editing.
- 不明: whether the deployed `/opt/llm/logs` legacy audit files should be deleted by this issue or by the operator at deployment; deletion of production data needs explicit user confirmation.
- 不明: how legacy `audit_log_path` keys in deployed `/opt/llm` configuration are handled during cutover (rejection of unknown keys could prevent startup until configs are updated).

## AI Implementation Instruction
- Verify with search that no emitter, reader, or config still depends on a legacy path before deleting it.
- Delete only audit-specific legacy code; never touch `shared/logger.py` application logging, MCP stderr, session diagnostics, or OpenTelemetry.
- Ask for confirmation before any recursive or multi-file deletion; stop and report if a non-audit consumer is found.

## Adversarial Verification (2026-12-02)
- Confirmed: `config/shell_mcp_server.toml` 39 and `config/github_mcp_server.toml` 51 still set `audit_log_path`; `shell_models.py` 59 and 85 and `shared/protocols/shell.py` 40 carry it; Git, File delete, and MDQ configs record the earlier removal in comments (`git_mcp_server.toml` 27, `file_delete_mcp_server.toml` 12, `mdq_mcp_server.toml` 70).
- Defect (the verification command misses live legacy code): the proposed `rg -n 'audit\.log|audit_log_path' scripts config docs deploy` does not find several legacy paths. Not matched: the Agent key `audit_log_file` (`config_dataclasses.py` 339, `config_builders.py` 204-205, `factory.py` 82 `_build_audit_logger`, default `/opt/llm/logs/audit.log` matched only through the default string); the uppercase constant name `AUDIT_LOG_PATH` in `file/write_service.py` 45 and `file/delete_service.py` 60 (its string values `write_audit.log` and `delete_audit.log` do match `audit\.log`, but the constant and its usages are case-sensitive misses); `_audit_log_safe` helpers (`git_server.py` 192, `delete_server.py` 179, `write_server.py` 170); `GitHubAuditError` and `GitHubAppliedAuditError` naming. The removed-name gate must be a maintained list covering at least `audit_log_file`, `audit_log_path`, `AUDIT_LOG_PATH`, `_build_audit_logger`, `_audit_log_safe`, `audit.log`, `*_audit.log`, and `jq` audit viewing, with the pattern case-insensitive, and must run both before and after.
- Defect (incomplete inventory): the issue marks the writer inventory `Unknown`. Known direct writers now enumerated: Agent `audit_logger` (via `factory._build_audit_logger`); `scripts/shared/logger.py` docstring example uses `/opt/llm/logs/audit.log` (documentation of the shared logger, not a legacy writer: the logger class stays); File write `write_service.py` 146; File delete `delete_service.py`; Shell `shell_service.py` 411; GitHub `github_service_security.py` 218 and its `audit_log_path`-based health reason at 583 (`REASON_NOT_APPLICABLE: "audit_log_path is empty..."`), which is a health-contract string that must be removed or reworded together with the config key; Git `git_server.py` helper and `git_models.py` 54/75/92 (`audit_log_path` is still parsed in the model although the TOML comment says removed). The Git model keeping the field contradicts "already removed" in the issue Background.
- Defect (unknown-key rejection is not uniform): the issue requires legacy keys to be rejected as unknown. Whether each server's config loader rejects unknown keys today is not verified; `get_str(d, "audit_log_path")` style readers ignore extra keys. Rejection must be implemented in each config parser (Shell, GitHub, Git, Agent `config_builders`) and tested; this is new behavior, not a deletion. Agent default `audit_log_file` is not in `config/agent.toml` (only a code default), so the Agent has nothing to reject in the repository config but deployed `/opt/llm` configs may still carry the key.
- Risk confirmed: unknown-key rejection plus deployed configs can block startup (the issue's own question). Order the cutover so the deploy step updates `/opt/llm/config` first, and make the rejection message name the removed key and say it was deleted.
- Not confirmed: `deploy/init_db.sh` and `registry/manifests/config_ownership.yaml` contain no `audit` match (grep returned nothing for `audit` in them, `config/agent.toml` included), so they are touched only to add the Writer, not to remove legacy entries; the issue's Target Files listing them for removal is inaccurate.
- Dependency note: `healthdocs003` and `editdocs004` still open; re-run the search over `docs/` at execution time rather than trusting a count.
- Destructive-action policy applies: deletion of production files under `/opt/llm/logs` (`audit.log`, `shell_audit.log`, `github_audit.log`, `write_audit.log`, `delete_audit.log` and rotated copies) is multi-file deletion of production data; list the exact files and ask the user, per `AGENTS.md` Policy. The memo decides "no retention", but the confirmation requirement is independent of that decision.

## Adversarial Verification (2026-12-07)
- Defect (stale inventory): the Agent legacy writer no longer exists. At HEAD `0490a61b9`, `audit_logger`, `audit_log_file` and `_build_audit_logger` appear nowhere in `scripts/`, because the emission migration (commit `80e35a511`) removed them. The 2026-12-02 entries that list the Agent key and `factory._build_audit_logger` as live legacy code are stale.
- Confirmed: legacy remnants remain in the MCP servers and configuration. A case-insensitive search for `audit_log_file|audit_log_path|_audit_log_safe|audit\.log|_audit\.log|audit_logger` over `scripts config deploy registry` hits `scripts/mcp_servers/file/delete_service.py` (12), `git/git_server.py` (9), `file/delete_server.py` (9), `file/write_service.py` (5), `shell/shell_models.py`, `github/github_service_security.py`, `github/github_models_config.py` and `git/git_models.py` (3 each), `file/write_server.py` (2), `shell/shell_service.py`, `github/github_server.py` and `shared/protocols/shell.py` (1 each), and `config/` `shell_mcp_server.toml`, `github_mcp_server.toml`, `git_mcp_server.toml`, `file_delete_mcp_server.toml` (2 each) and `mdq_mcp_server.toml` (1). The File servers' `AUDIT_LOG_PATH`, unread path parameters and the `server.audit_log_writable` check are being removed by the Plan with id `auditsql003followup`, so this Issue's File scope shrinks to the `_audit_log_safe` helpers once that Plan lands. The writers in these services already append through the client; what remains is dead configuration, posture strings and helper names, not live file writers (`audit_log_path` is parsed and unread).
- Not confirmed (corrected): `deploy/init_db.sh`, `registry/manifests/config_ownership.yaml` and `config/agent.toml` still contain no `audit` match, so they are touched only for the Writer's own entries (the Writer Issue), not for removal.
- New finding: `scripts/eventbus/audit.py` logs JSON records (`log_auth_failure`, `log_privileged_action`, `log_authorization_change`) through the standard logger. It is neither the migrated contract nor named by this Issue's inventory. Whether it is audit-legacy (delete or migrate) or application logging (keep) is an owner classification before the cutover inventory freezes; the generated `docs/24_eventbus/eventbus_08_reference_api.md` carries its docstrings.
- Still gated: this Issue starts only after the audit operations Issue and the Writer Issue are done. The planning decision of 2026-12-07 is to hold it until then and to reuse this re-verification when it is planned.

## Planning pass (2026-12-07)
- Held, no Plan generated. This final cutover starts only after the audit operations Issues are done: retention and integrity (plan `plans/20261207-112218_auditops001_audit-retention-integrity.md`), capacity and health (plan `plans/20261207-112511_auditops002_audit-capacity-health.md`) and backup, restore and query (`issues/20261207-100130_auditops003_audit-backup-restore-query.md`, held). The first two are planned and Frozen but not executed; the third is not planned.
- The Writer exists (commit `b6761166f`), so the Writer precondition of the Issue's own gate holds; the removed-name inventory in the verification section above (2026-12-07) is the starting point and must be re-run at planning time, because the file servers' audit path constants and posture check are also being removed by the Plan for the auditsql003 follow-up findings (procedures generated, not executed).
- New finding: the cutover Plan will list files that the audit operations Plans create or edit (`config/audit_writer.toml`, the Writer modules, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`); it can freeze only after those Plans are executed.

## Adversarial Verification (2026-12-08)
- Re-verification at HEAD `68d9414d97f767c5a5c18608fab17b38bd8a257b`, against the 2026-12-02 and 2026-12-07 sections above. The removed-name gate keeps the maintained list from the 2026-12-02 entry: `audit_log_file`, `audit_log_path`, `AUDIT_LOG_PATH`, `_build_audit_logger`, `_audit_log_safe`, `audit.log`, `*_audit.log`, and `jq` audit viewing, case-insensitive, run both before and after.
- Confirmed: the legacy names are still live in the MCP servers. `scripts/mcp_servers/github/github_models_config.py:86,117` parses `audit_log_path` and `github_service_security.py:433` reads it; `scripts/mcp_servers/shell/shell_models.py:59,85,119` and `scripts/shared/protocols/shell.py:40` carry the field and `shell_service.py:283` binds it; `scripts/mcp_servers/git/git_models.py:54,75,92` still parses it although `config/git_mcp_server.toml:27` says the key was removed; the `_audit_log_safe` helpers are at `git_server.py:195`, `file/delete_server.py:180` and `file/write_server.py:178`.
- Confirmed: the posture entry `server.audit_log_writable` is live at `scripts/shared/security/posture_contract.py:58` and `scripts/mcp_servers/github/github_service_security.py:592`, and the health string at `github_service_security.py:600` still says an empty `audit_log_path` skips a record. Both must change in the same change as the configuration key.
- Corrected: `GitHubAuditError` and `GitHubAppliedAuditError` are not removal candidates. They are the live error types of the migrated contract (`github_models_config.py:208,221`, `exception_handlers.py:79`, `github_server.py:70`, `github_models.py:22,97`); the intent, applied-write and `applied_audit_failed` paths depend on them. Only the `audit_log_path` health string and the file-writer behavior they once served are legacy.
- Corrected (stale): `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (49 lines) contains no `jq` instruction and no `audit.log` text; what remains is the `NC-004` statement at line 22 that no query interface exists. `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` contains no audit-log viewing instruction either, and `jq` appears only as an unrelated tool-listing example at `docs/22_mcp/mcp_06_04_verification-methods.md:43`. The 2026-12-01 Background claim about `jq`-based audit viewing in these two documents is stale.
- New finding: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:122,130` still describes a dedicated `github_audit.log` layer and its three audit failure outcomes as current behavior. That contradicts the emission migration; the per-server dedicated audit file no longer exists, so these lines are stale documentation the cutover must rewrite. `docs/23_agent/agent_09_03_data-layer-indexing-boundaries.md:49` is the only other `audit.log` hit under `docs/`.
- Confirmed: `deploy/init_db.sh`, `registry/manifests/config_ownership.yaml` and `config/agent.toml` contain no `audit` match, so they are not removal targets; the 2026-12-02 finding holds.
- Owner decision of 2026-12-08: `scripts/eventbus/audit.py` is operational application logging, not a legacy audit writer, so it is classified as keep and excluded from the deletion inventory; its three emitters (`log_auth_failure`, `log_privileged_action`, `log_authorization_change`) stay.
- Gate status: the audit operations family is planned — `auditops001` is executed, `auditops002` is Frozen with its verification phase pending and two divergence blockers open, and `auditops003` is planned at `plans/20261208-065410_auditops003_audit-backup-restore-query.md`. This Issue stays held and no Plan was generated, because its target files include files that plan creates or rewrites (`config/audit_writer.toml`, `scripts/audit_store/maintenance_cli.py`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`), so the path audit would fail. It freezes only after those plans are executed.
- Sequencing note: `auditops003` owns the rewrite of `docs/22_mcp/mcp_06_05_reading-audit-logs.md` as the query runbook and the `NC-004` closure. This Issue's remaining scope in that file is only legacy wording, which after the re-verification above is none; the cutover must not restate the query interface. `deploy/deploy.sh` gains the backup directory from that plan, so the deployment test that pins it is a shared file.
- Out of scope for planning: deletion of the legacy files under production `/opt/llm/logs` remains a multi-file production deletion and needs explicit user confirmation before execution.

## Proposed Realization Approach
- Preconditions gate (script, not prose): a check that 001 to 005 acceptance is met: the Writer unit exists, no `audit_logger.info` call remains for audit events (search), side-effect intent gating test passes, health/availability test passes, recovery drill test passes. If any fails, stop.
- Step 1, inventory freeze: run the case-insensitive removed-name search above and write the hit list into the plan as the closed deletion set; every hit is classified as audit-legacy (delete) or non-audit (keep, with reason). `shared/logger.py` itself, console/stderr fallback, MCP stderr capture (`http_lifecycle_stderr_log_manager.py`), session diagnostics (`diagnostic_store.py`), and OpenTelemetry stay.
- Step 2, code deletion in one change: remove `_build_audit_logger`, `obs.audit_log_file` and its builder, `audit_log_path` fields and parsing in Shell, GitHub, Git models and protocols, `AUDIT_LOG_PATH` constants and file writers in File write/delete, Shell, and GitHub, the three `_audit_log_safe` helpers, and `GitHub*AuditError` types that only serve the file writer (verify each has no remaining consumer before removing; the `GitHubAppliedAuditError` path is migrated by 004 and must not be deleted blindly).
- Step 3, config: add unknown-key rejection for the removed keys (explicit message), update `config/*.toml`, and update deployed-config handling in `deploy/deploy.sh` documentation so `/opt/llm/config` is edited before restart.
- Step 4, tests: delete legacy audit file tests; add a removed-name test (AST or text scan of `scripts/` for the maintained list, with an allow-list for the unknown-key rejection messages), config rejection tests per parser, a restart test asserting no `*audit*.log` file is created in the configured log directory, and keep the application logging tests.
- Step 5, documentation: edit `mcp_06_05` (after 005), `mcp_06_10`, `agent_10_02`, `mcp_02_03`, `db_01`-`db_08`, ADR-008 references, configuration inventory, pre-production checklist; regenerate references with `uv run python tools/generate_reference_table.py` (never hand-edit generated blocks); run `tools/check_docs_consistency.py` for `db`, `mcp`, `agent` domains and `tools/run_validation_gates.py`.
- Step 6, production data: present the exact file list from `/opt/llm/logs` to the user and delete only after explicit confirmation; if declined, record that the operator removes them and keep a runbook line.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182231
- **Related target files**: `config/agent.toml`, `config/shell_mcp_server.toml`, `config/github_mcp_server.toml`, `registry/manifests/config_ownership.yaml`, `deploy/init_db.sh`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
