## Goal
- Give the audit store an operator-facing read and recovery surface inside the Audit Writer domain: a parameterized read-only query, a controlled export, a verified online backup with retained generations, and a staged validated restore, each recorded as an audited maintenance operation.

## Priority
Medium

## Scope
- **In-Scope**: the maintenance kinds for query, export and backup; the query filter whitelist and its limits; the export writer; the backup generation and its manifest and verification; the offline restore sequence; the maintenance-connection read grant that identity verification needs; the configuration keys; the operator commands; the contract vocabulary member for maintenance operations; their tests including the recovery drill; and the documents that state the query interface and the backup and restore policy.
- **Out-of-Scope**: retention, the maintenance socket itself and integrity verification (the retention Plan); capacity monitoring and health mapping (the capacity Plan); the Writer runtime IPC and its request set; the generic recovery code of the other stores; any legacy JSON Lines reader; deleting files under production `/opt/llm/logs`; deploying.
- **Dependencies**: The maintenance protocol, store connection and worker routing this Plan modifies are delivered by the executed retention Plan (id `auditops001`), so its existence check now passes. The Writer process and its configuration file are delivered by `auditwriter001`. This Plan lands after the retention Plan's Writer integration phase and re-reads the shared files. The legacy removal Issue (`auditsql006`) is gated on this Plan: it is held until the audit Plan family is executed, and this Plan is the query interface its documentation waits for.
  - **Depends on**: plans/20261207-112218_auditops001_audit-retention-integrity.md | phase 3 | this Plan adds kinds, reply fields, configuration keys and worker routing to the modules that Plan creates; its grant statement also diverges (Blocker Log, row 5)

## Background
- Hold lifted: the planning pass of this Issue held because the maintenance protocol, store connection and worker routing it modifies did not exist. They are now in the repository (`scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/writer_server.py`), so the Plan Freeze existence check passes and this Plan was generated at HEAD `68d9414d97f767c5a5c18608fab17b38bd8a257b`.
- Verification at HEAD `68d9414d97f767c5a5c18608fab17b38bd8a257b` (adversarial, against the Issue's claims):
  - `Confirmed`: no backup or restore code exists for the audit store. `deploy/deploy.sh`, `deploy/init_db.sh` and `deploy/setup_services.sh` contain no backup step for `audit.sqlite`; `rotate_all_dbs()` is mentioned only at `deploy/init_db.sh:101`. `docs/41_db/db_08_active_databases.md:25` states that no backup schedule is defined by the code in this repository, and the audit entry at line 88 records the ADR-008 recovery classification as no backup source and no automated restore. Both statements change with this Plan.
  - `Confirmed`: the generic recovery modules exist for the other stores (`scripts/db/recovery_restore.py`, `recovery_verification.py`, `recovery_classification.py`, `recovery_drill.py`) and do not own audit append-only behavior, hash chains, legal holds or Writer lifecycle. They stay reference-only.
  - `Confirmed`: `EVENT_TYPES` has 13 members and none is a query, export, backup or maintenance operation member (`scripts/audit_store/events.py:28-48`; set body at 35-49, counted 2026-12-08, correcting the Issue's 14); `DETAILS_ALLOW_LIST` has no entry outside `EVENT_TYPES` and `tests/audit_store/test_events.py:150` pins the two sets as equal, so the vocabulary member this Plan adds changes that pin. `retention_purged` is the model: its detail keys are the contract values of one run (`scripts/audit_store/events.py:169-173`).
  - `Confirmed`: `MAINTENANCE_KINDS` is the four members `purge`, `verify`, `hold`, `release` (`scripts/audit_store/maintenance_protocol.py:22-26`), pinned by `tests/audit_store/test_maintenance_protocol.py:25`; `REPLY_FIELDS` is the six count-or-findings fields (`scripts/audit_store/maintenance_protocol.py:52-54`), pinned at `tests/audit_store/test_maintenance_protocol.py:149`. Both pins change.
  - `Confirmed`: the maintenance authorizer grants READ, INSERT and DELETE on `AUDIT_TABLES` (`scripts/audit_store/maintenance_store.py:48-56`, grants at `scripts/audit_store/maintenance_store.py:71-76`) and `store_meta` is deliberately outside that set: its comment at line 46 states the stamp is read before the authorizer is installed, and `tests/audit_store/test_maintenance_store.py:40` pins that `store_meta` is not in `AUDIT_TABLES`. Verification of a backup generation requires reading the copy's identity row, which is a new grant (REQ-006, owner decision of 2026-12-08).
  - `Corrected (design finding)`: `identity.verify_identity()` cannot be applied to a backup generation. `marker_path()` (`scripts/audit_store/identity.py:78`) is one marker file in the store's parent directory, not a per-file marker, so a copy under the backup directory would read the marker of whatever directory holds it, and a file with tables but no `store_meta` row is refused as `legacy_or_unverified` (`scripts/audit_store/identity.py:107-121`). Identity for a backup generation is therefore established by comparing the copy's `store_meta` row with the live store's stamped identity, not by the marker rule. The marker rule stays the authority for the live store only.
  - `Confirmed` by probe (2026-12-08, `sqlite3` 3.53.4): `Connection.backup()` issues no authorizer callback, so a copy of the store is produced through a connection whose authorizer denies `store_meta`; `VACUUM INTO` does issue callbacks and is refused. The online backup API is therefore the only copy path that needs no new grant, and the new grant is needed only for verification. This is recorded in `tests/audit_store/test_maintenance_backup.py`.
  - `Corrected (design finding)`: `restore` cannot be a maintenance socket kind. Restore runs with the Writer stopped, and a request on the maintenance socket requires the Writer to be running. Restore is an offline operator command in the Writer domain (`scripts/audit_store/maintenance_restore.py`, run through `scripts/audit_store/maintenance_cli.py`) that refuses while the maintenance socket answers. The Issue's Implementation Intent says all four operations are served on the maintenance socket; query, export and backup are, restore is not.
  - `Corrected (design finding)`: the configured frame limit is 16384 B (`config/audit_writer.toml:8`) and a 1000-row reply of the contract fields is far larger, so a query reply cannot cross the existing limit. The owner decision of 2026-12-08 is a separate maintenance frame limit of 524288 B and a row payload limited to the contract identification fields, so the largest possible reply is inside the limit and a test pins it. `scripts/shared/protocols` and the runtime limit are unchanged. Amended on 2026-12-08 during procedure 3: measured at the realistic maximum row shape (64-character `actor_id_hash`, UUID-shaped identifiers), one 17-field row is 650 B, so the 1000-row reply encodes 651,056 B and exceeds 524288 B; the contract has no per-field length cap, so the worst case is larger. The owner decision amended the maintenance frame limit to 1048576 B, which keeps the 1000 row cap and the 17-field projection. A row cap of 800 would be the alternative that keeps 524288 B.
  - `Corrected`: the Issue's Unknowns about runbook locations are resolved by `docs/00_index.md`'s task mapping: the audit store task maps to `docs/41_db/db_10_audit_store.md` (its Maintenance socket section at line 280 and its operator runbook at line 210), and recovery and drills are owned by `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (sections 9.5, 9.7 and 12). `docs/22_mcp/mcp_06_05_reading-audit-logs.md:22` is the sentence that states no query interface exists; rewriting it closes `NC-004` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (entry at line 265). No new document file is created.
  - `Confirmed`: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` states for `audit.sqlite` in the Recovery Policy Matrix: no backup source (line 94), restore not applicable (line 96), backup method none (line 98), physical integrity verification not applicable (line 101). These are the rows this Plan amends; ADR convention requires every item of an amended list to carry its identifier in the same change (`docs/00_governance/governance_01_documentation-policy.md:375`). `INV-14` (line 279) is unchanged and becomes applicable to the audit store.
  - `Confirmed`: the Issue's "deploy wrapper" question is answered by the repository convention — `deploy/deploy.sh:168` already copies `config/audit_writer.toml`, and no per-store backup wrapper exists, so no shell wrapper is added; the operator surface is `python -m audit_store.maintenance_cli` (owner decision of 2026-12-08). `deploy/deploy.sh` changes only by creating the backup directory.
  - `Confirmed`: `tests/audit_store/test_package_contract.py` reads the layer contract from `.importlinter` (contract `audit-store-is-leaf`, lines 72-81), so the new modules in `scripts/audit_store/` are covered without changing that test. `scripts/audit_store/` must not import `agent`, `mcp_servers`, `rag` or `db`.
  - `Confirmed`: the Writer runs one worker thread that owns both connections (`scripts/audit_store/writer_server.py:17-20`, `_execute` at 496), so a backup runs as a job on that worker on its own destination connection, and the frame read path for the maintenance socket is at line 400.

- Owner decisions of 2026-12-08: query cap 1000 rows and maximum period 90 days; backup directory `/opt/llm/backups/audit` with 10 retained generations; export root `/opt/llm/run/audit_exports` with owner-only permissions; no `deploy/*.sh` wrapper; the maintenance frame limit is 524288 B; the query reply carries the contract identification fields only; `ADR-008`'s audit column is amended; the maintenance operation vocabulary is one member `maintenance_op` with an `op` detail key; the maintenance connection gains READ on `store_meta`.

## Problem
- The system of record has no verified recovery path and no controlled read path: an operator can only use raw SQL or a legacy JSON Lines reader, so corruption cannot be recovered from and an audit question cannot be answered without widening the store's grant boundary.

## Reason for Change
- The store cannot be operated in production without a verified backup, a validated restore and a bounded query path; the health documentation's audit-query delegation (`NC-004`) and the legacy removal issue both wait on the query interface this Plan defines.

## Implementation Intent
- Query, export and backup are maintenance socket kinds executed on the worker that owns the maintenance connection; restore is an offline command that refuses while the Writer is live.
- No SQL text crosses the boundary: the query module builds statements only from a closed filter-column whitelist and bound parameters.
- Backup copies the store through the online backup API from the live worker, verifies the copy, then moves it into the backup directory with a manifest; generations beyond the configured retention are dropped by the Writer itself.
- Restore validates the candidate before anything is replaced, renames the live file aside, activates atomically, verifies after activation, and rolls back on failure; the original file is preserved on any unknown failure and no empty recreation is ever performed.
- Every operation that runs while the Writer is live appends its own record through the normal append path.

## Requirements
- `REQ-001`: The maintenance vocabulary MUST gain `query`, `export` and `backup` with typed arguments; the runtime request set MUST stay unchanged, and the two vocabularies MUST still refuse each other's kinds.
- `REQ-002`: Query MUST be a closed set of parameterized statements built from a whitelist of filter columns (`event_type`, `service`, `stream_id`, `session_id`, `turn_id`, `workflow_id`, `task_id`, `operation_id`, `request_id`, `tool_name`, `outcome`, `error_code`, `actor_id_hash`, `target_id`); no `SELECT` text, table name or column name may come from the caller. A period is mandatory, the period is bounded by 90 days, and the result is bounded by 1000 rows with the truncation reported.
- `REQ-003`: A query reply MUST carry the contract identification fields only (17 fields, `details_json` and the hash-chain fields excluded); the maintenance socket MUST use its own configured frame limit (1048576 B, amended from 524288 B by the owner decision of 2026-12-08 during procedure 3, see the Blocker Log) and the largest possible reply MUST fit inside it.
- `REQ-004`: Export MUST write JSON, JSON Lines or CSV under the configured root, with directory `0700` and file `0600`; CSV cells with a formula-leading character MUST be escaped; no new redaction rule may be introduced — the export reuses the contract's value rules, so no secret, raw URL or absolute path leaves the store.
- `REQ-005`: Backup MUST run on the live worker through the SQLite online backup API into a staging file, verify it, then move it into the backup directory and write a manifest; the configured number of generations (10) is retained and older ones are removed by the Writer.
- `REQ-006`: Backup verification MUST check the copy's identity row (`store_uuid`, `generation`, `PRAGMA user_version`, schema fingerprint) against the live store's stamped identity, verify the whole hash chain on the copy with the existing integrity walk, and compare each stream head and last sequence with the live store; the maintenance connection MUST gain READ on `store_meta` for this, and the copy MUST never be treated as a live store by the installation-marker rule.
- `REQ-007`: Restore MUST run with the Writer stopped and MUST refuse while the maintenance socket answers; it MUST validate the manifest and the candidate before touching the target, rename the current file aside, activate the candidate atomically, verify after activation, roll back on any failure, and preserve the original on any unknown failure; automatic empty recreation is prohibited.
- `REQ-008`: The event contract MUST gain one vocabulary member `maintenance_op` with its detail keys, used by query, export and backup; the pins for the closed sets MUST be updated in the same change.
- `REQ-009`: New configuration keys MUST be added to the Writer configuration with defaults and unknown-key refusals: backup directory, retained generations, export root, query row cap, query maximum period, and the maintenance frame limit.
- `REQ-010`: The documents MUST state current behavior only: the query interface, the backup and restore policy, the export boundary, the drill, and the `NC-004` closure; `ADR-008`'s audit column rows and `ADR-018`'s query-interface statements must stop asserting that no interface exists.
- `REQ-011`: A recovery drill MUST exist as an integration test that appends, backs up, corrupts the live file, confirms the Writer refuses to start, restores and verifies the chain; it runs under a temporary directory and never against production paths.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-08, `issue-to-plan` Step 8; all rows `Verified` via `uv run python tools/finalize_plan.py` pre-freeze checks and `uv run python tools/audit_plan_target_paths.py`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | Add `maintenance_op` to `EVENT_TYPES` and its `DETAILS_ALLOW_LIST` entry (`op`, `rows_returned`, `format`, `path_hash`, `backup_id`, `truncated`) | Query, export and backup must be audited; no member of the closed set names a maintenance read or copy operation | REQ-008; AC-6 | `EVENT_TYPES` at `scripts/audit_store/events.py:28-48` has 13 members (counted 2026-12-08); `DETAILS_ALLOW_LIST` is keyed by event type and `retention_purged` at line 169 is the model for a maintenance-run entry | `tests/audit_store/test_events.py` | Verified |
| `tests/audit_store/test_events.py` | Update the pinned equality of `DETAILS_ALLOW_LIST` and `EVENT_TYPES` and cover the new entry's keys | The test pins the closed sets | REQ-008; AC-6 | pin at `tests/audit_store/test_events.py:150`, `set(mod.DETAILS_ALLOW_LIST) == set(mod.EVENT_TYPES)` | itself | Verified |
| `scripts/audit_store/maintenance_protocol.py` | Add the kinds `query`, `export` and `backup` with their typed argument allow-lists, add the reply fields for rows and a manifest, and define the query row payload field set | The maintenance vocabulary is where these commands enter; a reply currently carries only counts and findings | REQ-001, REQ-003; AC-3, AC-4 | `MAINTENANCE_KINDS` at `scripts/audit_store/maintenance_protocol.py:22-26`, argument allow-list at 36-46, `REPLY_FIELDS` at 52-54 | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `tests/audit_store/test_maintenance_protocol.py` | Update the pinned kind set and reply field set, cover argument typing and the largest reply shape | The test pins the closed vocabulary | REQ-001, REQ-003; AC-3, AC-4 | kind pin at `tests/audit_store/test_maintenance_protocol.py:25`, reply pin at 149 | itself | Verified |
| `scripts/audit_store/maintenance_store.py` | Grant READ on `store_meta` for the maintenance connection only, as a separate read grant outside `AUDIT_TABLES` | Backup verification must read the copy's identity row through the granted connection; the module's current statement is that `store_meta` is read only before the authorizer | REQ-006; AC-2, AC-5 | grants at `scripts/audit_store/maintenance_store.py:71-76`, `AUDIT_TABLES` at 48-56, the `store_meta` comment at 46 | `tests/audit_store/test_maintenance_store.py` | Verified |
| `tests/audit_store/test_maintenance_store.py` | Cover the new read grant and replace the pin that asserts `store_meta` is not granted | The test pins the capability boundary | REQ-006; AC-2, AC-5 | pins at `tests/audit_store/test_maintenance_store.py:31` and `:40` | itself | Verified |
| `scripts/audit_store/writer_config.py` | Add the backup directory, retained generations, export root, query row cap, query maximum period and maintenance frame limit to `WriterConfig` and the loader | The limits and directories are configuration, not constants | REQ-002, REQ-003, REQ-005, REQ-009; AC-1, AC-3, AC-5 | `WriterConfig` fields at `scripts/audit_store/writer_config.py:71-86`; the loader refuses an unknown key | `tests/audit_store/test_writer_config.py` | Verified |
| `config/audit_writer.toml` | Add the six keys with the approved values | Owner decisions of 2026-12-08 | REQ-009; AC-1, AC-3, AC-5 | `config/audit_writer.toml` holds 16 keys, `max_frame_bytes = 16384` at line 8; `tools/check_config_comment_length.py` allows blocks of at most 5 comment lines | `tests/audit_store/test_writer_config.py` | Verified |
| `tests/audit_store/test_writer_config.py` | Cover the new keys, their defaults and their refusals | The loader gains keys | REQ-009; AC-1, AC-3, AC-5 | the module reads the shipped file (its existing cases read the config at lines 29 and 37) | itself | Verified |
| `scripts/audit_store/maintenance_query.py` | Create the query module: the filter-column whitelist, the closed statement templates, bound parameters, the mandatory period, the 90 day and 1000 row bounds, the row payload projection, and the audited run | No read path exists for the store; raw SQL is prohibited by the Issue's constraints | REQ-002, REQ-003, REQ-008; AC-3, AC-4, AC-6 | `scripts/audit_store/` has no query module; `scripts/audit_store/integrity.py:50` shows the contract field tuple used as the projection model | `tests/audit_store/test_maintenance_query.py` | Verified |
| `tests/audit_store/test_maintenance_query.py` | Create tests for whitelist refusal, injected column or statement text, period and cap enforcement, boundary values, and the reply size against the configured frame limit | Verifies REQ-002, REQ-003 | REQ-002, REQ-003; AC-3, AC-4 | `tests/audit_store/test_retention.py` is the model for a maintenance module over a granted connection | itself | Verified |
| `scripts/audit_store/maintenance_export.py` | Create the export module: formats, the owner-only root and file permissions, CSV formula escaping, reuse of the contract's value rules, and the audited run | The Issue requires a controlled export that leaves no secret, raw URL or absolute path | REQ-004, REQ-008; AC-4, AC-6 | value rules are owned by `carry_value()` and `_reject_path_or_url()` at `scripts/audit_store/events.py:294-316` | `tests/audit_store/test_maintenance_export.py` | Verified |
| `tests/audit_store/test_maintenance_export.py` | Create tests for permissions, escaping, each format, the export root refusal, and the audited record | Verifies REQ-004 | REQ-004; AC-4, AC-6 | `tests/audit_store/test_events.py` covers the path and URL refusal as the redaction model | itself | Verified |
| `scripts/audit_store/maintenance_backup.py` | Create the backup module: staging through the online backup API, identity and chain verification of the copy, the manifest, generation retention, and the audited run | No backup source exists for the system of record | REQ-005, REQ-006, REQ-008; AC-1, AC-2, AC-6 | `Connection.backup()` issues no authorizer callback (probe of 2026-12-08, `sqlite3` 3.53.4); `scripts/audit_store/identity.py:94` and `scripts/audit_store/integrity.py:177` are the authorities the verification reuses | `tests/audit_store/test_maintenance_backup.py` | Verified |
| `tests/audit_store/test_maintenance_backup.py` | Create tests for verification before acceptance, the identity comparison without the marker rule, manifest contents, the copy path through the denying authorizer, and generation retention | Verifies REQ-005, REQ-006 | REQ-005, REQ-006; AC-1, AC-2 | `tests/audit_store/test_identity.py` is the model for the refusal states; `tests/audit_store/test_integrity.py` for the walk | itself | Verified |
| `scripts/audit_store/maintenance_restore.py` | Create the restore module: candidate validation, the Writer-stopped refusal, rename aside, atomic activation, post-activation verification, rollback, and preservation of the original on unknown failure | Recovery from corruption has no path; restore is destructive and must never recreate an empty store | REQ-007; AC-2, AC-5 | `scripts/db/recovery_drill.py` and `recovery_restore.py` are the structural model but do not own audit behavior; the runtime refusal-not-upgrade policy is `rules/persisted-schema-change.md` | `tests/audit_store/test_maintenance_restore.py` | Verified |
| `tests/audit_store/test_maintenance_restore.py` | Create tests for validation-before-activation, rollback on each failure point, the original preserved on an unknown failure, and the refusal while a maintenance socket is reachable | Verifies REQ-007 | REQ-007; AC-2, AC-5 | `tests/db/test_db_recovery.py` cases are the model for a rejected candidate leaving the target untouched | itself | Verified |
| `scripts/audit_store/writer_server.py` | Route the three new kinds on the worker, use the configured maintenance frame limit on the maintenance socket, and record the operation event through the append path | The worker owns the maintenance connection and the frame read path | REQ-001, REQ-003, REQ-008 | the maintenance handler reads frames with `self._config.max_frame_bytes` at `scripts/audit_store/writer_server.py:400`; `_execute` at 496 is where jobs run | `tests/audit_store/test_writer_server.py` | Verified |
| `tests/audit_store/test_writer_server.py` | Cover routing of the new kinds, the refusal of the new kinds on the runtime socket, and the larger maintenance frame with the runtime limit unchanged | Verifies REQ-001, REQ-003 | REQ-001, REQ-003; AC-3, AC-6 | the module drives the server over a real socket with injected collaborators | itself | Verified |
| `scripts/audit_store/maintenance_cli.py` | Add the operator commands `query`, `export` and `backup` on the maintenance socket and `restore` as the offline command that refuses while the Writer answers | Operators need the surface without a shell wrapper (owner decision of 2026-12-08) | REQ-001, REQ-007; AC-3, AC-5 | `parse_command()` at `scripts/audit_store/maintenance_cli.py:47`, `run_command()` at 80, `print_reply()` at 111 | `tests/audit_store/test_maintenance_cli.py` | Verified |
| `tests/audit_store/test_maintenance_cli.py` | Cover the new commands, their argument refusal, and the restore command's refusal while the Writer is live | Verifies REQ-001, REQ-007 | REQ-001, REQ-007; AC-3, AC-5 | the module calls the entry-point functions in process | itself | Verified |
| `tests/integration/test_audit_maintenance_roundtrip.py` | Extend the roundtrip with query, export and backup over a real Writer and maintenance socket | The reply shapes and the audited records are only provable end to end | REQ-002, REQ-004, REQ-008; AC-4, AC-6 | the test already starts the command as a subprocess at `tests/integration/test_audit_maintenance_roundtrip.py:102` | itself | Verified |
| `tests/integration/test_audit_recovery_drill.py` | Create the drill: append, back up, corrupt the live file, confirm the Writer refuses to start, restore, and verify the chain, under a temporary directory | REQ-011; AC-7 | a drill doubles as the documented runbook path | `tests/integration/test_audit_writer_roundtrip.py` is the model for a real Writer subprocess; `tests/integration/` has no audit drill | itself | Verified |
| `deploy/deploy.sh` | Create the backup directory, owner-only, in the deployment layout | The backup root is outside the directories `deploy.sh` already creates (`deploy/deploy.sh:54-63`); the config copy line already exists at 168 | REQ-005, REQ-009; AC-5 | `deploy/deploy.sh` has no backup step for any store; `deploy/init_db.sh:101` is the only mention of `rotate_all_dbs()` | `tests/deploy/test_setup_services_audit_writer.py` | Verified |
| `tests/deploy/test_setup_services_audit_writer.py` | Cover the new owner-only directory creation alongside the existing copy-line and run-directory assertions | The deployment script gains a directory the code alone would not create | REQ-005, REQ-009; AC-5 | `test_run_directory_is_created_owner_only` at `tests/deploy/test_setup_services_audit_writer.py:79` and `test_deploy_script_copies_the_writer_configuration` at 82 are the existing patterns | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | State the query interface, the export boundary, the backup and restore policy, the new vocabulary member, and the maintenance read grant in current-behavior wording | The audit store document is the mapping target for the audit store task in `docs/00_index.md` | REQ-010; AC-8 | the Maintenance socket section at `docs/41_db/db_10_audit_store.md:280`, the operator runbook at 210, the module ownership list at 300-301 | `uv run python tools/generate_reference_table.py --check` | Verified |
| `docs/41_db/db_08_active_databases.md` | Replace the statement that no backup schedule is defined by code and rewrite the audit entry's recovery classification and backup method | The claim is falsified by this Plan | REQ-010; AC-8 | `docs/41_db/db_08_active_databases.md:25` and the audit entry at line 88 | docs checkers for the `db` domain | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Record the audit store in the recovery policy section and the drill inventory | The recovery document owns the restoration sequence and the drills | REQ-010, REQ-011; AC-7, AC-8 | sections 9.5, 9.7, 12 and 13 of `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | docs checkers for the `db` domain | Verified |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Rewrite the reading document as the canonical audit query runbook in the form the health document delegates to | The health document delegates audit query guidance here by reference | REQ-010; AC-8 | `docs/22_mcp/mcp_06_05_reading-audit-logs.md:22` states no query interface exists; `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:229-231` delegates to it | docs checkers for the `mcp` domain | Verified |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Amend the audit column of the Recovery Policy Matrix: backup source, manual restore, backup method and physical integrity verification, each row carrying its identifier in the same change | The Plan adds a backup source and a validated restore, which the ADR currently records as not applicable | REQ-010; AC-8 | rows at lines 94, 96, 98 and 101; `INV-14` at 279; the amend convention at `docs/00_governance/governance_01_documentation-policy.md:375` | docs checkers for the `governance` domain | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | State the query interface as present and remove the `NC-004` dependency from the query-interface statements | The boundary document currently says the query interface has no code path | REQ-010; AC-8 | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md:76-78`, Known Deviations at 298, Review Triggers at 354 | docs checkers for the `governance` domain | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Close `NC-004` with the resolution reference to the query interface | The open question is answered by this Plan | REQ-010; AC-8 | `NC-004` entry at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:265` | `uv run python tools/run_validation_gates.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/identity.py` | The marker rule, the refusal states and `StoreIdentity` fields define what identity verification can and cannot mean for a backup generation | REQ-006; `scripts/audit_store/maintenance_backup.py` |
| `scripts/audit_store/integrity.py` | `verify_all()`, `FINDING_REASONS` and the anchor walk are reused for backup and post-restore verification | REQ-006, REQ-007; `scripts/audit_store/maintenance_backup.py` |
| `scripts/audit_store/ddl.py` | `AUDIT_USER_VERSION` and `AUDIT_CANONICAL_DDL` are the identity stamp the copy is compared with; no schema change is made | REQ-006 |
| `scripts/audit_store/ipc_protocol.py` | Frame reading and writing and the typed reply codes; the runtime request set must stay unchanged | REQ-001, REQ-003 |
| `scripts/audit_store/retention.py` | The pattern for a maintenance run that appends its completion record through the normal append path | REQ-008 |
| `scripts/shared/schema_fingerprint.py` | The fingerprint comparison used by the copy verification | REQ-006 |
| `scripts/db/recovery_drill.py` | Drill structure model only; the audit store is not covered by it and must not be added to its store map | REQ-011 |
| `.importlinter` | The `audit-store-is-leaf` contract that the new modules must satisfy | REQ-011 |
| `rules/persisted-schema-change.md` | The refusal-not-upgrade policy that forbids automatic recreation | REQ-007 |
| `docs/00_governance/governance_01_documentation-policy.md` | The ADR amendment convention applied to ADR-008's audit column | REQ-010 |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | The delegation sentence that must resolve against the rewritten runbook | REQ-010 |
| `docs/00_index.md` | The task-to-document mapping used to name the runbook targets | REQ-010 |

## Acceptance Criteria
- `AC-1`: A backup is verified before it is accepted, and only a verified generation enters the backup directory (REQ-005, REQ-006).
- `AC-2`: A restore candidate is validated before activation, the original is preserved on any unknown failure, and corruption never triggers automatic empty recreation (REQ-006, REQ-007).
- `AC-3`: Raw SQL is not accepted: the query module refuses any filter column outside the whitelist, and every query is bounded by a mandatory period, 90 days and 1000 rows, with truncation reported (REQ-002, REQ-003).
- `AC-4`: Exports contain no secrets, raw URLs or absolute paths, carry owner-only permissions, escape formula-leading cells, and a full-cap query reply fits the configured maintenance frame limit (REQ-003, REQ-004).
- `AC-5`: The documented limits, directories and generation count come from configuration, and the drill runs without touching a production path (REQ-007, REQ-009, REQ-011).
- `AC-6`: Query, export and backup each append their own record through the normal append path, and the closed-vocabulary pins are updated in the same change as the member (REQ-008).
- `AC-7`: The recovery drill passes and is the documented drill path (REQ-011).
- `AC-8`: The documents state current behavior only, the query runbook is written in the form the health document delegates to, `NC-004` is closed, and ADR-008's audit column no longer asserts that no backup source exists (REQ-010).

## Tests
- Unit tests for the filter whitelist, injected column or statement text, the mandatory period, the 90 day and 1000 row bounds, the reply projection, and the largest reply inside the configured frame limit (REQ-002, REQ-003; AC-3, AC-4).
- Unit tests for export permissions, each format, formula escaping, and the export-root refusal (REQ-004; AC-4).
- Unit tests for backup verification before acceptance, the identity comparison without the installation-marker rule, the manifest, the copy path through an authorizer that denies `store_meta`, and generation retention (REQ-005, REQ-006; AC-1, AC-2).
- Unit tests for restore validation before activation, rollback at each failure point, preservation of the original, and the refusal while the maintenance socket answers (REQ-007; AC-2).
- Updated pins for `EVENT_TYPES` and `DETAILS_ALLOW_LIST`, `MAINTENANCE_KINDS`, `REPLY_FIELDS`, the configuration keys, and the maintenance read grant (REQ-008, REQ-009; AC-3, AC-6).
- Integration: the maintenance roundtrip extended with query, export and backup over a real Writer, and the recovery drill (REQ-011; AC-6, AC-7).
- Full validation per `rules/toolchain.md`: `uv run pytest`, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml`, `uv run python tools/generate_reference_table.py --check`, the docs checkers for the `db`, `mcp` and `governance` domains, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Yes. `docs/00_index.md` maps the audit store task to `docs/41_db/db_10_audit_store.md`, and the recovery and drill inventory is owned by `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`. The MCP audit reading runbook named by the health document's delegation is `docs/22_mcp/mcp_06_05_reading-audit-logs.md`. The ADR entries are the audit column of ADR-008 and the query-interface statements of ADR-018, and `NC-004` in the governance issue-management document is closed by this Plan. `docs/41_db/db_08_active_databases.md` changes because its "no backup schedule is defined by the code in this repository" claim becomes false. Documents are written in English and state current behavior only (REQ-010; AC-8).

## Assumptions
- The backup and export roots are created by the Writer process with owner-only permissions; the deployment step only creates the backup directory.
- The installation marker rule applies to the live store only; a backup generation is evidence, not an installed store.
- Restore is not part of the maintenance socket vocabulary because it requires the Writer to be stopped.
- The `store_meta` read grant is added for the maintenance connection only; the runtime store's grants are unchanged.
- No audit row is removed, changed or recreated by this Plan; retention stays the only removal path.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the query reply should include `details_json` for a row whose detail keys are allow-listed | No consumer of the reply exists yet, so the shape is a contract choice, not a measurement | Resolved by the owner decision of 2026-12-08: identification fields only, `details_json` excluded from the query reply and included in export output | False |
| UNK-02 | Whether an offline restore can produce an audit record | No append path exists while the Writer is stopped, and no client path is permitted for the CLI | Resolved as a documented boundary: restore's evidence is its manifest and the post-activation verification reply; query, export and backup are audited, restore is not (AC-6 names only the live operations) | False |
| UNK-03 | Whether the maintenance grant change contradicts the frozen retention Plan's statement that READ is granted on `AUDIT_TABLES` only | That Plan is Frozen and executed; the change is a divergence, not a correction of it | Resolved by the owner decision of 2026-12-08: the grant is added for the maintenance connection and the document statement that names `AUDIT_TABLES` only is rewritten by row 26; the divergence stays recorded because a Frozen Plan cannot be amended | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | vocabulary member and detail keys | every consumer that reads the closed sets, plus the pins | 3 | 1 author | none |
| `scripts/audit_store/maintenance_protocol.py` | three kinds, reply fields | maintenance callers and the pinned vocabulary | 1 | 1 author | none |
| `scripts/audit_store/maintenance_store.py` | new read grant | the capability boundary and its pin | 1 | 1 author | none |
| `scripts/audit_store/writer_config.py` | six keys | the loader and its pin | 3 | 1 author | config copy already exists |
| `scripts/audit_store/writer_server.py` | routing and frame limit | the worker and both sockets | 3 | 1 author | none |
| `scripts/audit_store/maintenance_cli.py` | four commands | the operator surface | 1 | 1 author | none |
| `scripts/audit_store/maintenance_query.py` | new module | none yet | 0 | new | none |
| `scripts/audit_store/maintenance_export.py` | new module | none yet | 0 | new | none |
| `scripts/audit_store/maintenance_backup.py` | new module | none yet | 0 | new | backup directory creation |
| `scripts/audit_store/maintenance_restore.py` | new module, destructive path | the live store file | 0 | new | none |
| `deploy/deploy.sh` | directory creation | deployment layout | 4 | 2 authors | direct change |
| `tests/deploy/test_setup_services_audit_writer.py` | new assertion for the owner-only directory | the deployment pin | 1 | 1 author | direct change |
| `docs/41_db/db_08_active_databases.md` | claim rewrite | the store inventory claims | 18 | 2 authors | none |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | policy and drill inventory | recovery documentation | 23 | 2 authors | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `NC-004` closure | the open-question ledger | 61 | 2 authors | none |

## Design
- Consumer scan (`uv run python tools/scan_change_consumers.py`) for the changed symbols: `EVENT_TYPES` reaches `tools/normalize_audit_capture_tests.py:46,317` and `tools/split_audit_capture_rules.py:96`, so the new member must be readable by those tools without changing them (both only test membership against the closed set); `AUDIT_TABLES` reaches `tests/audit_store/test_maintenance_store.py:31,38,40` only, which is the pin this Plan updates; `store_meta` reaches `deploy/init_db.sh:111,174,183` and the dedup and architecture documents, none of which the audit grant change touches; `config/audit_writer.toml` reaches `deploy/deploy.sh:168`, `deploy/setup_services.sh:186-189`, `scripts/audit_store/writer_config.py:26` and the deployment documents; `scripts/audit_store/maintenance_cli.py` reaches `tests/integration/test_audit_maintenance_roundtrip.py:102`, the integration entry point that must cover the new commands.
- Path B checks: `tools/generate_reference_table.py` reads the audit identity stamp through AST from `scripts/audit_store/ddl.py` (lines 63, 633-642), so the `--check` gate must pass without a `user_version` change; no new table or index is created, so `tools/check_db_separation.py` and the schema-version manifest are unaffected. `tools/check_config_comment_length.py` bounds the comment blocks in `config/audit_writer.toml` at 5 lines.
- The query module is the only place that constructs a statement, and it constructs it only from closed templates plus the whitelist; parameters are bound, never interpolated. The filter columns are contract field names, so a caller cannot name a table or a column outside the whitelist.
- Backup runs on the worker that owns the maintenance connection, through the online backup API to a staging file; the authorizer does not observe the copy path, and verification uses the granted connection, which is why the `store_meta` read grant is the only grant change required.
- Identity for a generation is established by comparison, not by the marker rule, because the marker is one file per directory and asserts installation. The manifest records the identity, the row count, the stream heads, the chain head hash, and the file hash; a generation whose contents do not match its manifest is never a restore candidate.
- Restore is the only destructive path: validation first, rename aside, `os.replace`, post-activation verification, rollback on failure, and the original kept on any unknown failure. It refuses while the maintenance socket answers, which is the fail-closed form of "Writer stopped".
- Restore's evidence is the manifest plus the post-activation verification reply; the audit record requirement applies to query, export and backup, which run while the Writer is live. Recorded in `docs/41_db/db_10_audit_store.md`.
- Path B: `restore` is a command name in the operator surface, not a maintenance kind. This is a deliberate divergence from the Issue's Implementation Intent and is recorded in Background and in the Blocker Log.
- Cross-plan overlap (`uv run python tools/finalize_plan.py --stage post-freeze`, 17 findings): seventeen target rows are shared with the Frozen plans `auditops001` and `auditops002`. The designs do not contradict: this Plan adds members to vocabularies those Plans created, adds configuration keys to the same loader, and routes new kinds on the same worker. `auditops001` is executed, so its rows are the current state this Plan extends; `auditops002` is Frozen with its verification phase pending, and its two open divergence blockers (the shared capacity vocabulary and the health mapping) are not touched here. The one genuine contradiction is the `store_meta` read grant, recorded in the Blocker Log.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order.

1. **Phase 1: Contract vocabulary and maintenance protocol surface**
   - [ ] Add `maintenance_op` and its detail keys in `scripts/audit_store/events.py` and update the pinned set equality in `tests/audit_store/test_events.py` (REQ-008; rows 1, 2)
   - [ ] Add the kinds `query`, `export` and `backup`, their typed argument allow-lists, the reply fields for rows and a manifest, and the query row projection in `scripts/audit_store/maintenance_protocol.py`, and update the pins in `tests/audit_store/test_maintenance_protocol.py` (REQ-001, REQ-003; rows 3, 4)
2. **Phase 2: Maintenance read grant**
   - [ ] Grant READ on `store_meta` for the maintenance connection in `scripts/audit_store/maintenance_store.py` and update the pins in `tests/audit_store/test_maintenance_store.py` (REQ-006; rows 5, 6)
3. **Phase 3: Configuration**
   - [ ] Add the six keys to `scripts/audit_store/writer_config.py`, the values to `config/audit_writer.toml`, and the loader cases to `tests/audit_store/test_writer_config.py` (REQ-009; rows 7, 8, 9)
4. **Phase 4: Query**
   - [ ] Create `scripts/audit_store/maintenance_query.py` with the whitelist, closed templates, bounds, projection and the audited run, and `tests/audit_store/test_maintenance_query.py` (REQ-002, REQ-003, REQ-008; rows 10, 11)
5. **Phase 5: Export**
   - [ ] Create `scripts/audit_store/maintenance_export.py` with formats, permissions, escaping, redaction reuse and the audited run, and `tests/audit_store/test_maintenance_export.py` (REQ-004, REQ-008; rows 12, 13)
6. **Phase 6: Backup**
   - [ ] Create `scripts/audit_store/maintenance_backup.py` with staging, verification, manifest, retention and the audited run, and `tests/audit_store/test_maintenance_backup.py` (REQ-005, REQ-006, REQ-008; rows 14, 15)
7. **Phase 7: Restore**
   - [ ] Create `scripts/audit_store/maintenance_restore.py` with validation, activation, rollback and preservation, and `tests/audit_store/test_maintenance_restore.py` (REQ-007; rows 16, 17)
8. **Phase 8: Writer routing and operator commands**
   - [ ] Route the new kinds, use the maintenance frame limit and append the operation record in `scripts/audit_store/writer_server.py`, and update `tests/audit_store/test_writer_server.py` (REQ-001, REQ-003, REQ-008; rows 18, 19)
   - [ ] Add the commands in `scripts/audit_store/maintenance_cli.py` and `tests/audit_store/test_maintenance_cli.py` (REQ-001, REQ-007; rows 20, 21)
9. **Phase 9: Integration and drill**
   - [ ] Extend `tests/integration/test_audit_maintenance_roundtrip.py` with query, export and backup, and create `tests/integration/test_audit_recovery_drill.py` (REQ-011; rows 22, 23)
10. **Phase 10: Deployment**
    - [ ] Create the owner-only backup directory in `deploy/deploy.sh` and add the assertion to `tests/deploy/test_setup_services_audit_writer.py`; confirm the config copy line and the service unit are unchanged (REQ-005, REQ-009; rows 24, 25)
11. **Phase 11: Documentation**
    - [ ] Update `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` and `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (REQ-010; rows 26, 27, 28, 29, 30, 31, 32)
12. **Phase 12: Verification and hand-off**
    - [ ] Run the targeted tests, the full suite with the coverage gate, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml`, `uv run python tools/generate_reference_table.py --check`, the docs checkers for the `db`, `mcp` and `governance` domains, and `uv run python tools/run_validation_gates.py`; confirm the runtime request set is unchanged and that no production path was written (REQ-011; rows 1-32). Deploy hand-off: `scripts/`, `config/` and `deploy/deploy.sh` change, so after the change is committed and pushed, deploying is the user's decision through `skills/deploy/SKILL.md`; the drill never runs against `/opt/llm`.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store/test_events.py -q` | the closed sets match and the new entry's keys are pinned |
| `scripts/audit_store/maintenance_protocol.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_protocol.py -q` | the three kinds parse with typed arguments and the reply field set is pinned |
| `scripts/audit_store/maintenance_store.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_store.py -q` | `store_meta` is read on the maintenance connection and every DDL code is still refused |
| `scripts/audit_store/writer_config.py` | Unit | `uv run pytest tests/audit_store/test_writer_config.py -q` | the six keys load with defaults and an unknown key is refused |
| `scripts/audit_store/maintenance_query.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_query.py -q` | a filter outside the whitelist is refused, the period and cap are enforced, the largest reply fits the configured limit |
| `scripts/audit_store/maintenance_export.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_export.py -q` | permissions, escaping and formats; no path or URL value leaves the store |
| `scripts/audit_store/maintenance_backup.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_backup.py -q` | an unverified generation is never accepted; the copy path works through a `store_meta`-denying authorizer |
| `scripts/audit_store/maintenance_restore.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_restore.py -q` | validation precedes activation, rollback restores the target, the original is preserved |
| `scripts/audit_store/writer_server.py` | Unit | `uv run pytest tests/audit_store/test_writer_server.py -q` | the new kinds route on the maintenance socket only and the runtime frame limit is unchanged |
| `scripts/audit_store/maintenance_cli.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_cli.py -q` | the commands parse and restore refuses while the Writer answers |
| integration | Integration | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py tests/integration/test_audit_recovery_drill.py -q` | query, export and backup answer over a real socket with an audited record; the drill recovers and verifies the chain |
| layer contract | Static | `uv run lint-imports` | `audit_store` stays a leaf |
| security | Static | `uv run bandit -r scripts/ -c pyproject.toml` | no finding for the new modules |
| docs and gates | Documentation | `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` | the generated reference table is current, no stale claim or unregistered marker remains |

## Risks
- **Risk**: the maintenance read grant widens the capability boundary frozen by the retention Plan → **Mitigation**: the grant is READ only on `store_meta`, is pinned by its own test, and is recorded as a divergence from the frozen Plan (owner decision of 2026-12-08) in the Blocker Log and in the document that states the grant set.
- **Risk**: restore is destructive and could replace a healthy store with an unverified candidate → **Mitigation**: validation precedes activation, activation is a single atomic `os.replace`, verification follows activation, and any failure including an unknown one rolls back and keeps the original.
- **Risk**: a large query reply exceeds the frame limit and the client sees `frame_too_large` → **Mitigation**: the projection is fixed at the identification fields, the cap is 1000 rows, the limit is configured, and the maximum reply size is pinned by a test.
- **Risk**: a backup generation is treated as an installed store and refused as `legacy_or_unverified` → **Mitigation**: identity for a generation is established by comparison against the live stamp; the marker rule is applied to the live store only, and the boundary is documented.
- **Risk**: export writes a value that carries a path or URL → **Mitigation**: the export uses the contract's existing value rules through the same authority, and the test asserts no path-shaped or URL-shaped value appears in the output.
- **Risk**: the drill writes to a production path → **Mitigation**: the drill uses a temporary directory and an explicit assertion that no configured production path is opened.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: contract vocabulary and maintenance protocol surface | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 2 | Phase 2: maintenance read grant | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 3 | Phase 3: configuration | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 4 | Phase 4: query | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 5 | Phase 5: export | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 6 | Phase 6: backup | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 7 | Phase 7: restore | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 8 | Phase 8: Writer routing and operator commands | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 9 | Phase 9: integration and drill | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 10 | Phase 10: deployment | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 11 | Phase 11: documentation | Completed | — | 20261209-111127 | procedure document generated this cycle (20261208-075108) |
| 12 | Phase 12: verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | The `store_meta` read grant diverges from the frozen retention Plan's statement that the maintenance connection is granted READ on `AUDIT_TABLES` only; the divergence is recorded because a Frozen Plan cannot be amended, and the document statement is rewritten by row 26 | Yes (owner decision of 2026-12-08) | 2026-12-08 |
| 1 | Path B divergence: `restore` is an operator command, not a maintenance socket kind, because restore runs with the Writer stopped; this contradicts the Issue's Implementation Intent that all four operations are served on the maintenance socket | Yes (resolved as a documented boundary before freeze) | 2026-12-08 |
| 3 | Path B divergence: the configured 16384 B frame limit cannot carry a 1000-row reply; resolved by the owner decision of 2026-12-08 (separate maintenance limit, 524288 B, identification fields only) | Yes | 2026-12-08 |
| 3 | Amendment approved 2026-12-08 during procedure 3: 524288 B cannot carry the full-cap reply either (measured 651,056 B at the realistic maximum 17-field row shape), so REQ-003's maintenance frame limit is amended to 1048576 B, keeping the 1000 row cap and the 17-field projection. Pinned by `tests/audit_store/test_maintenance_protocol.py::TestReplies::test_largest_reply_fits_the_amended_maintenance_frame_limit` | Yes (owner decision of 2026-12-08) | 2026-12-08 |
| 11 | ADR-008's audit column currently states no backup source and no restore; this Plan amends four rows of that matrix, approved by the owner decision of 2026-12-08 | Yes | 2026-12-08 |
| 9 | Procedure 22 found that REQ-003's limit was applied on the read path only: `_send()` encoded every reply with `max_frame_bytes`, so the full-cap reply the query module can produce was not deliverable on the maintenance socket. Owner decision of 2026-12-08: the reply is encoded with the limit of the socket it is written to, so the maintenance handler uses `maintenance_frame_bytes` and the runtime socket keeps `max_frame_bytes` (AC-3) | Yes (owner decision of 2026-12-08) | 2026-12-08 |
| 9 | Procedure 22 found that a `maintenance_op` record is not verifiable from the chain: `append()` hashed with the head pointer but stored the event's carried `previous_hash`, so the backup refused its own copy. Owner decision of 2026-12-08: `append()` stores the pointer it resolves from the head. Recorded as a divergence because `scripts/audit_store/store.py` is not a row of the frozen Implementation Target Files table | Yes (owner decision of 2026-12-08) | 2026-12-08 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-075108_01_scripts_audit_store_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-075108_03_scripts_audit_store_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-075108_05_scripts_audit_store_maintenance_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-075108_07_scripts_audit_store_writer_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-075108_08_config_audit_writer.toml.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-075108_09_tests_audit_store_test_writer_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-075108_10_scripts_audit_store_maintenance_query.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-075108_12_scripts_audit_store_maintenance_export.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-075108_14_scripts_audit_store_maintenance_backup.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261208-075108_16_scripts_audit_store_maintenance_restore.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261208-075108_18_scripts_audit_store_writer_server.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261208-075108_20_scripts_audit_store_maintenance_cli.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261208-075108_22_tests_integration_test_audit_maintenance_roundtrip.py.md | 9 | Procedure | Completed | — | — |
| implementations/20261208-075108_23_tests_integration_test_audit_recovery_drill.py.md | 9 | Procedure | Completed | — | — |
| implementations/20261208-075108_24_deploy_deploy.sh.md | 10,12 | Procedure | Completed | — | — |
| implementations/20261208-075108_26_docs_41_db_db_10_audit_store.md.md | 11 | Procedure | Completed | — | — |
| implementations/20261208-075108_27_docs_41_db_db_08_active_databases.md.md | 11 | Procedure | Completed | — | — |
| implementations/20261208-075108_28_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 11 | Procedure | Completed | — | — |
| implementations/20261208-075108_29_docs_22_mcp_mcp_06_05_reading-audit-logs.md.md | 11 | Procedure | Completed | — | — |
| implementations/20261208-075108_30_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 11 | Procedure | Completed | — | — |
| implementations/20261208-075108_31_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 11 | Procedure | Completed | — | — |
| implementations/20261208-075108_32_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 11 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261208-065410
- **Evidence revision**: 68d9414d97f767c5a5c18608fab17b38bd8a257b
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`, `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_protocol.py`, `scripts/audit_store/maintenance_store.py`, `tests/audit_store/test_maintenance_store.py`, `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `tests/audit_store/test_writer_config.py`, `scripts/audit_store/maintenance_query.py`, `tests/audit_store/test_maintenance_query.py`, `scripts/audit_store/maintenance_export.py`, `tests/audit_store/test_maintenance_export.py`, `scripts/audit_store/maintenance_backup.py`, `tests/audit_store/test_maintenance_backup.py`, `scripts/audit_store/maintenance_restore.py`, `tests/audit_store/test_maintenance_restore.py`, `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`, `scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_maintenance_cli.py`, `tests/integration/test_audit_maintenance_roundtrip.py`, `tests/integration/test_audit_recovery_drill.py`, `deploy/deploy.sh`, `tests/deploy/test_setup_services_audit_writer.py`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-008 | Adversarial Verification (new finding): the export and query operations need a contract vocabulary member | `scripts/audit_store/events.py` | 1 | AC-6 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-008 | Adversarial Verification: `DETAILS_ALLOW_LIST` and `EVENT_TYPES` are pinned as equal | `tests/audit_store/test_events.py` | 1 | AC-6 | itself | Confirmed by repository evidence |
| REQ-001 | Required Changes and Constraints: the runtime socket gains no query or export request | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-3 | `tests/audit_store/test_maintenance_protocol.py` | Explicit in issue |
| REQ-003 | Design finding: the frame limit and the row payload scope (owner decision of 2026-12-08) | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-3, AC-4 | `tests/audit_store/test_maintenance_protocol.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes: operator commands, no deploy wrapper (owner decision of 2026-12-08) | `scripts/audit_store/maintenance_cli.py` | 8 | AC-3, AC-5 | `tests/audit_store/test_maintenance_cli.py` | Confirmed by repository evidence |
| REQ-007 | Implementation Intent and AI Implementation Instruction: restore is destructive and runs with the Writer stopped | `scripts/audit_store/maintenance_cli.py` | 8 | AC-2, AC-5 | `tests/audit_store/test_maintenance_cli.py` | Explicit in issue |
| REQ-006 | Design finding: identity verification needs the `store_meta` read through the granted connection (owner decision of 2026-12-08) | `scripts/audit_store/maintenance_store.py` | 2 | AC-2, AC-5 | `tests/audit_store/test_maintenance_store.py` | Derived from confirmed evidence |
| REQ-006 | Design finding: the copy path is not observed by the authorizer (probe of 2026-12-08) | `tests/audit_store/test_maintenance_store.py` | 2 | AC-2, AC-5 | itself | Confirmed by repository evidence |
| REQ-002 | Required Changes and Unresolved Questions resolved by owner decision: cap 1000, period 90 days | `scripts/audit_store/writer_config.py` | 3 | AC-1, AC-3 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-003 | Design finding: separate maintenance frame limit | `scripts/audit_store/writer_config.py` | 3 | AC-4 | `tests/audit_store/test_writer_config.py` | Derived from confirmed evidence |
| REQ-005 | Unresolved Questions resolved by owner decision: backup directory and 10 generations | `scripts/audit_store/writer_config.py` | 3 | AC-1, AC-5 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-004 | Unresolved Questions resolved by owner decision: export root `/opt/llm/run/audit_exports` | `scripts/audit_store/writer_config.py` | 3 | AC-4 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-009 | Required Changes: configuration of limits, directories and retention | `config/audit_writer.toml` | 3 | AC-1, AC-3, AC-5 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-002 | Required Changes: parameterized read-only queries and the filter whitelist | `scripts/audit_store/maintenance_query.py` | 4 | AC-3 | `tests/audit_store/test_maintenance_query.py` | Explicit in issue |
| REQ-003 | Design finding: reply projection and maximum reply size | `scripts/audit_store/maintenance_query.py` | 4 | AC-4 | `tests/audit_store/test_maintenance_query.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes: JSON, CSV, permissions, escaping, redaction reuse | `scripts/audit_store/maintenance_export.py` | 5 | AC-4 | `tests/audit_store/test_maintenance_export.py` | Explicit in issue |
| REQ-005 | Implementation Intent: online backup from the Writer into staging, then manifest | `scripts/audit_store/maintenance_backup.py` | 6 | AC-1 | `tests/audit_store/test_maintenance_backup.py` | Explicit in issue |
| REQ-006 | Design finding: identity comparison replaces the marker rule for a generation | `scripts/audit_store/maintenance_backup.py` | 6 | AC-2 | `tests/audit_store/test_maintenance_backup.py` | Derived from confirmed evidence |
| REQ-007 | Implementation Intent: staged validated restore, rollback, original preserved | `scripts/audit_store/maintenance_restore.py` | 7 | AC-2, AC-5 | `tests/audit_store/test_maintenance_restore.py` | Explicit in issue |
| REQ-001 | Design finding: routing on the worker that owns the maintenance connection | `scripts/audit_store/writer_server.py` | 8 | AC-3 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-008 | Design finding: the operation record is appended through the normal append path | `scripts/audit_store/writer_server.py` | 8 | AC-6 | `tests/audit_store/test_writer_server.py` | Derived from confirmed evidence |
| REQ-011 | Testing Expectations: the recovery drill | `tests/integration/test_audit_recovery_drill.py` | 9 | AC-7 | `uv run pytest tests/integration/test_audit_recovery_drill.py -q` | Explicit in issue |
| REQ-002 | Testing Expectations: limits and whitelisting exercised end to end | `tests/integration/test_audit_maintenance_roundtrip.py` | 9 | AC-3, AC-6 | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q` | Explicit in issue |
| REQ-005 | Confirmed by repository evidence: the backup root is not created by `deploy/deploy.sh` | `deploy/deploy.sh` | 10 | AC-5 | `tests/deploy/test_setup_services_audit_writer.py` | Confirmed by repository evidence |
| REQ-005 | Confirmed by repository evidence: the deployment script test pins owner-only directory creation | `tests/deploy/test_setup_services_audit_writer.py` | 10 | AC-5 | itself | Confirmed by repository evidence |
| REQ-010 | Documentation Impact: the audit store document named by `docs/00_index.md` | `docs/41_db/db_10_audit_store.md` | 11 | AC-8 | docs checkers for the `db` domain | Explicit in issue |
| REQ-010 | Confirmed by repository evidence: the "no backup schedule" claim becomes false | `docs/41_db/db_08_active_databases.md` | 11 | AC-8 | docs checkers for the `db` domain | Confirmed by repository evidence |
| REQ-010, REQ-011 | Documentation Impact: the recovery and drill inventory | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 11 | AC-7, AC-8 | docs checkers for the `db` domain | Explicit in issue |
| REQ-010 | Documentation Impact: the runbook the health document delegates to | `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | 11 | AC-8 | docs checkers for the `mcp` domain | Explicit in issue |
| REQ-010 | Confirmed by repository evidence: ADR-008's audit column rows 94, 96, 98, 101 | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 11 | AC-8 | docs checkers for the `governance` domain | Confirmed by repository evidence |
| REQ-010 | Confirmed by repository evidence: ADR-018 states the query interface has no code path | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 11 | AC-8 | docs checkers for the `governance` domain | Confirmed by repository evidence |
| REQ-010 | Background: `NC-004` tracks the audit query interface as open | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 11 | AC-8 | `uv run python tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-075108 -->
