## Goal
- Make `audit.sqlite` the only audit system of record in the code, configuration, registry, tests, and documents by deleting the remaining legacy audit configuration key `audit_log_path`, its dependent health check `server.audit_log_writable`, the legacy-named helpers and wording, and the tests that pin them, while keeping every audit emission that already goes through the audit client.

## Priority
Low

## Scope
- **In-Scope**: remove `audit_log_path` from the Shell, Git, and GitHub configuration layers (dataclass field, parser, protocol field, service attribute, shipped TOML); reject the removed key by name with a message that says it was deleted (new shared helper, applied to the three parsers); remove the GitHub health check `server.audit_log_writable` from the posture code, the posture contract, the generated health manifest, and the documents; rename the three `_audit_log_safe` helpers (live wrappers over the audit client) to a neutral name without changing behavior; remove legacy audit-file wording from source docstrings and from the Git, File delete, and MDQ configuration comments; add a maintained removed-name test and a no-legacy-audit-file test; update or delete the tests that pin the removed key and check; synchronize the MCP documents and one skill sentence; hand the deployment to `skills/deploy/SKILL.md`.
- **Out-of-Scope**: any new audit capability; application logging (`scripts/shared/logger.py`), console and stderr fallback, MCP subprocess stderr capture, session diagnostics, and OpenTelemetry; `scripts/eventbus/audit.py` (owner decision of 2026-12-08: operational application logging, kept); migration, retention, archival, or compatibility reading of historical audit data; `GitHubAuditError` and `GitHubAppliedAuditError` (live error types of the migrated contract); deletion of production files under `/opt/llm/logs` (already done at the owner's instruction on 2026-12-09); the Audit Writer, the event contract, IPC, retention, backup, query, and export; the flaky `tests/audit_store/test_maintenance_backup.py` case recorded in the Issue (needs its own Issue); deployment itself (the user's decision).
- **Dependencies**: This Plan is Work package 6 of 6 of the audit.sqlite migration. Every prerequisite Issue (audit domain and Writer boundary, event store contract, emission migration, intent before dispatch, ops recovery and query, Writer process and IPC, retention and integrity, capacity and health, backup restore and query) is done, with its Plan archived. The verification and hand-off steps of the capacity and health Plan (Phase 4) and the backup, restore, and query Plan (Step 12) were completed on 2026-12-09 (the verification passed; deployment stays the user's decision); neither edits a file of this Plan. Three Shell Plans (shellmcp004, shellmcp005, shellmcp006) have generated procedures that are not executed; the procedures edit files this Plan also changes (`scripts/mcp_servers/shell/shell_models.py`, `scripts/shared/security/posture_contract.py`, Shell and posture test files, and a Shell document), so the order is open (see UNK-01). The Shell audit-writer-events Plan (shellmcp003) was implemented on 2026-12-09 (commit `e58bf05df`) and removed the Shell service attribute that a former row of this Plan targeted; that row was removed from this Plan with the owner's approval and no `Depends on` bullet remains for it. The Audit Writer is started by Agent startup (`deploy/start_agent.sh`, ADR-018 Decision 3 amended and implemented on 2026-12-09, commit `2b3db809b`, deployed the same day); a first start on 2026-12-09 created `/opt/llm/run` and `/opt/llm/db/audit.sqlite`, but no Writer process is running now because the Agent startup check was stopped (the LLM servers are unreachable from the development host), and the Agent launch path has not been verified end to end (see UNK-02).
  - **Depends on**: `plans/done/20261207-101849_shellmcp004_shell-preview-schema-parity.md` | phase all | its procedures edit `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/shell/shell_service.py`, and `tests/mcp_servers/shell/test_shell_mcp_service.py`; rows 4 and 10 of this Plan must be revalidated after it lands
  - **Depends on**: `plans/done/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md` | phase all | its procedures edit `scripts/shared/security/posture_contract.py` and the Shell and posture tests of rows 9, 11, and 34; those rows of this Plan must be revalidated after it lands
  - **Depends on**: `plans/done/20261207-122723_shellmcp006_shell-test-docs-cleanup.md` | phase all | its procedures edit `scripts/mcp_servers/shell/shell_service.py` and the Shell tests of rows 7, 9, 10, and 11; those rows of this Plan must be revalidated after it lands

## Background
- The migration to one audit store was split into six Issues; this one is the final cutover. The Writer, the emission migration, the intent and completion contract, health, recovery, query, retention, capacity, and backup now exist, so the legacy path can be removed without an unaudited period.
- Evidence (Confirmed by repository reads, 2026-12-09, checked in Step 3): the removed-name search (`audit_log_file|audit_log_path|AUDIT_LOG_PATH|_audit_log_safe|audit\.log|_audit\.log|audit_logger`, case-insensitive) over `scripts config deploy registry` hit 17 files when this Plan was written and hits 16 after the Shell audit-writer-events implementation of 2026-12-09, which removed the only match in `scripts/mcp_servers/shell/shell_service.py`. `audit_log_path` is parsed in `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/git/git_models.py`, and `scripts/mcp_servers/github/github_models_config.py`, and is set live in `config/shell_mcp_server.toml:35` and `config/github_mcp_server.toml:51` (the same two keys are live in the deployed `/opt/llm/config`).
- Evidence (Confirmed, corrects the Issue): the Issue states that unknown-key rejection is implemented in no parser. Shell already rejects unknown keys through `reject_unknown_keys` (`scripts/mcp_servers/shell/shell_models.py:256`, key set `_SHELL_CONFIG_KEYS` at line 138, which lists `audit_log_path`). Git and GitHub reject nothing: `scripts/mcp_servers/git/git_models.py:75` and `scripts/mcp_servers/github/github_models_config.py:117` read the key with `get_str` and ignore every other key.
- Evidence (Confirmed, corrects the Issue): the three `_audit_log_safe` helpers (`scripts/mcp_servers/git/git_server.py:195`, `scripts/mcp_servers/file/write_server.py:178`, `scripts/mcp_servers/file/delete_server.py:180`) are not legacy writers. Each builds an event and appends it through `audit_client()`; only the name is legacy. Deleting them would remove live emission.
- Evidence (Confirmed, corrects the Issue): `AUDIT_LOG_PATH`, `audit_logger`, `audit_log_file`, and `_build_audit_logger` no longer appear in `scripts/`. `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/23_agent/agent_09_03_data-layer-indexing-boundaries.md`, and the `jq` instructions are already corrected. The seven-store wording is already consistent across `docs/41_db/` and ADR-008.

## Problem
- `audit_log_path` still exists as a live key and health-check subject for a file that nothing writes: `scripts/mcp_servers/github/github_service_security.py:433` still reads it and publishes `server.audit_log_writable` for a path no code opens; `scripts/mcp_servers/shell/shell_models.py` still parses it into the Shell policy (the service attribute that stored it was removed by the Shell audit-writer-events implementation on 2026-12-09). A reader or operator can conclude that a second audit destination exists, and the shipped `config/shell_mcp_server.toml` and `config/github_mcp_server.toml` tell operators to set one.
- Legacy names remain in source docstrings, configuration comments, one skill sentence, and tests. The Git document `docs/22_mcp/mcp_04_05_git.md:53` contradicts the code: it says Git does not append through the audit client, while `scripts/mcp_servers/git/git_server.py:195` does.
- No test or checker prevents a legacy name or a legacy audit file from coming back.

## Reason for Change
- This is the final cutover that leaves SQLite as the only audit system of record. It is Low priority only because it had to run last. Its gate is now met, and every day the key stays, the shipped configuration and health contract describe a second destination that does not exist.

## Implementation Intent
- One final cutover delivered as per-server phases, each of which passes its own validation, followed by guard tests and the documents.
- Delete audit-legacy names only; keep every emission that goes through the audit client (rename, never delete, the three wrappers).
- Reject a removed configuration key explicitly by name instead of ignoring it, using one shared helper so the message is identical in the three parsers.
- Keep the removal inventory as a maintained test, not as prose.

## Requirements
- `REQ-001`: `audit_log_path` is removed from the Shell, Git, and GitHub configuration layers: dataclass fields, parsers, the Shell policy protocol field, and the shipped TOML (the Shell service attribute was removed by the Shell audit-writer-events implementation on 2026-12-09).
- `REQ-002`: Loading a Shell, Git, or GitHub configuration that still carries `audit_log_path` fails with an error that names the key and states that it was removed; the Shell key set no longer lists it. A shared helper provides the check.
- `REQ-003`: The GitHub health check `server.audit_log_writable`, its helper, its posture-contract entry, its generated manifest entry, its documentation row, and its tests are removed together.
- `REQ-004`: The three `_audit_log_safe` helpers are renamed to `_emit_audit_event` with unchanged behavior, call sites, and tests; no emission is removed.
- `REQ-005`: Source docstrings and configuration comments no longer name a retired audit file or the removed key (`write_audit.log`, `delete_audit.log`, `audit_log_path`).
- `REQ-006`: A maintained removed-name test scans `scripts`, `config`, `deploy`, and `registry` case-insensitively for the maintained name list, with an explicit allow-list for the removal sites, and runs as part of the suite.
- `REQ-007`: A test shows that no legacy `*audit*.log` file is created in the configured log directory when the Shell, Git, GitHub, and File servers handle audited calls.
- `REQ-008`: Tests that pin the removed key, the removed check, or the old helper name are updated or deleted, and the config rejection tests, the secret-leakage tests, and the application-logging tests keep passing.
- `REQ-009`: The MCP documents and the one skill sentence state current behavior only: no `audit_log_path`, no `server.audit_log_writable`, Git appends through the audit client, no `audit.log` instruction.
- `REQ-010`: The deployment hand-off to `skills/deploy/SKILL.md` states its prerequisites (commit and push first; the deployed `/opt/llm/config` carries no removed key; the Writer is running) and its verification (no legacy audit file after restart).
- `REQ-011`: Non-audit observability is unchanged: `scripts/shared/logger.py`, `scripts/eventbus/audit.py`, MCP stderr capture, session diagnostics, and OpenTelemetry files are not modified.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_field_types.py` | Add `reject_removed_keys` next to `reject_unknown_keys` | One shared check gives the three parsers an identical message that names the key and says it was removed | REQ-002, AC-2 | `scripts/shared/config_field_types.py:262` defines `reject_unknown_keys`, whose message does not say a key was removed; the file is 10563 B, under the 32768 B gate (checked in Step 3) | `tests/shared/test_config_field_types.py` | Verified |
| `tests/shared/test_config_field_types.py` | Cover `reject_removed_keys` | The new helper needs its own cases (named key, removed wording, section path, no value in the message) | REQ-002, AC-2 | `tests/shared/test_config_field_types.py` exists (checked in Step 3) | itself | Verified |
| `scripts/shared/protocols/shell.py` | Remove `audit_log_path` from `ShellPolicy` | The policy carries a field nothing reads | REQ-001, AC-1 | `scripts/shared/protocols/shell.py:50` declares `audit_log_path: str` (checked in Step 3) | `tests/shared/protocols/test_shell_policy.py` | Verified |
| `scripts/mcp_servers/shell/shell_models.py` | Remove the field, the parse, the policy pass-through, and both key-set entries; call `reject_removed_keys` | The Shell parser must reject the removed key by name | REQ-001, REQ-002, AC-1, AC-2 | `scripts/mcp_servers/shell/shell_models.py:148`, `:163`, `:241`, `:268`, `:302`; `reject_unknown_keys` is called at `:256` (checked in Step 3) | `tests/mcp_servers/shell/test_shell_config_baseline.py` | Verified |
| `config/shell_mcp_server.toml` | Remove the commented description and the live key | The shipped configuration must not carry a removed key | REQ-001, AC-1, AC-10 | `config/shell_mcp_server.toml:34` and `:35`; the same two lines are in `/opt/llm/config/shell_mcp_server.toml` (checked in Step 3) | `tests/mcp_servers/shell/test_shell_config_baseline.py` | Verified |
| `tests/shared/protocols/test_shell_policy.py` | Drop the `audit_log_path` argument | The policy no longer has the field | REQ-008, AC-8 | `tests/shared/protocols/test_shell_policy.py:31` builds the policy with the key (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_command_env.py` | Drop the `audit_log_path` argument | Same | REQ-008, AC-8 | `tests/mcp_servers/shell/test_shell_command_env.py:47` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_config_baseline.py` | Drop the pinned value; add the removed-key rejection case | Baseline pins `/opt/llm/logs/shell_audit.log`; the rejection is new behavior | REQ-002, REQ-008, AC-2, AC-8 | `tests/mcp_servers/shell/test_shell_config_baseline.py:88` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Remove the field from the secret-leak list | The list reads `cfg.audit_log_path` | REQ-008, AC-8 | `tests/mcp_servers/shell/test_shell_health_posture.py:101` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Drop the `audit_log_path` arguments; shared with the open Shell Plans (UNK-01) | Two builders pass the key | REQ-008, AC-8 | `tests/mcp_servers/shell/test_shell_mcp_service.py:109` and `:510`; the docstring at `:65` names the retired `audit.log` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_security_validation.py` | Drop the key from the config dict | The dict would now be rejected | REQ-008, AC-8 | `tests/mcp_servers/shell/test_shell_security_validation.py:428` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Drop the `audit_log_path` argument | It builds `ShellPolicy` and `ShellConfig` with the key | REQ-008, AC-8 | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:108` (checked in Step 3) | itself | Verified |
| `scripts/mcp_servers/git/git_models.py` | Remove the field, the parse, and the constructor argument; call `reject_removed_keys` | Git parses a key its own TOML says was removed | REQ-001, REQ-002, AC-1, AC-2 | `scripts/mcp_servers/git/git_models.py:54`, `:75`, `:92` (checked in Step 3) | `tests/mcp_servers/git/test_git_models.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Rename `_audit_log_safe` to `_emit_audit_event` (definition and 7 call sites); drop the key from the health-posture docstring | The wrapper is live emission with a legacy name | REQ-004, REQ-005, AC-4, AC-5 | `scripts/mcp_servers/git/git_server.py:195` (definition), `:312`, `:325`, `:339`, `:356`, `:373`, `:389`, `:440` (calls), `:91` (docstring); the module is 21134 B and does not grow (checked in Step 3) | `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `config/git_mcp_server.toml` | Remove the historical removal note | Current-specification wording only | REQ-005, AC-5 | `config/git_mcp_server.toml:27` to `:31` (checked in Step 3) | `tests/mcp_servers/git/test_git_models.py` | Verified |
| `tests/mcp_servers/git/test_git_models.py` | Replace the parse assertions with the rejection case | The tests pin the field and a parsed value | REQ-002, REQ-008, AC-2, AC-8 | `tests/mcp_servers/git/test_git_models.py:55`, `:62`, `:69`, `:122` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/git/test_git_health_posture.py` | Remove the field from the secret-leak list | The list reads `cfg.audit_log_path` | REQ-008, AC-8 | `tests/mcp_servers/git/test_git_health_posture.py:91` (checked in Step 3) | itself | Verified |
| `scripts/mcp_servers/github/github_models_config.py` | Remove the field and the parse; call `reject_removed_keys`; reword the `GitHubAuditError` docstring | GitHub parses a key nothing writes | REQ-001, REQ-002, REQ-005, AC-1, AC-2, AC-5 | `scripts/mcp_servers/github/github_models_config.py:86`, `:117`, `:209` (checked in Step 3) | `tests/mcp_servers/github/test_github_mcp_service.py` | Verified |
| `scripts/mcp_servers/github/github_service_security.py` | Remove `_audit_log_reason` and the `server.audit_log_writable` check; reword the docstring that names the key | The check has no subject once the key is gone | REQ-003, REQ-005, AC-3, AC-5 | `scripts/mcp_servers/github/github_service_security.py:426` (helper), `:433`, `:583` to `:602` (check), `:186` (docstring); the module is 25504 B and shrinks (checked in Step 3) | `tests/mcp_servers/github/test_github_security_validation.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Drop the key from the health-posture docstring | The docstring lists the removed key | REQ-005, AC-5 | `scripts/mcp_servers/github/github_server.py:104` (checked in Step 3) | `tests/mcp_servers/github/test_github_health_posture.py` | Verified |
| `scripts/shared/security/posture_contract.py` | Remove `server.audit_log_writable` from the `github` check tuple | The contract lists the removed check | REQ-003, AC-3 | `scripts/shared/security/posture_contract.py:62` (checked in Step 3) | `tests/shared/test_security_posture_contract.py` | Verified |
| `registry/manifests/health_contracts.yaml` | Regenerate; never edit by hand | The manifest is generated from the posture contract | REQ-003, AC-3 | `registry/manifests/health_contracts.yaml:49`; `tools/generate_reference_table.py:526` maps `health_contracts` to `scripts/shared/security/posture_contract.py` (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `config/github_mcp_server.toml` | Remove the commented description and the live key | The shipped configuration must not carry a removed key | REQ-001, AC-1, AC-10 | `config/github_mcp_server.toml:50` and `:51`; the same lines are in `/opt/llm/config/github_mcp_server.toml` (checked in Step 3) | `tests/mcp_servers/github/test_github_mcp_service.py` | Verified |
| `tests/mcp_servers/github/test_service_repository.py` | Drop the key from the service config dicts | The dicts would now be rejected | REQ-008, AC-8 | `tests/mcp_servers/github/test_service_repository.py:281`, `:283`, `:302`, `:304` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_github_security_validation.py` | Delete the six audit-writable cases; drop the field from the config builder | The check no longer exists | REQ-003, REQ-008, AC-3, AC-8 | `tests/mcp_servers/github/test_github_security_validation.py:35`, `:101`, `:141` to `:187`, `:249` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_service_dispatch.py` | Drop the key from the service config dicts | Same | REQ-008, AC-8 | `tests/mcp_servers/github/test_service_dispatch.py:1008`, `:1012`, `:1045`, `:1062`, `:1083` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_github_mcp_service.py` | Drop the key from the dicts; replace the `cfg.audit_log_path == ""` assertion with the rejection case | Same, plus the new rejection | REQ-002, REQ-008, AC-2, AC-8 | `tests/mcp_servers/github/test_github_mcp_service.py:209`, `:216`, `:228`, `:239`, `:254`, `:273`, `:499`, `:942`, `:952`, `:982` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_service_pull_requests.py` | Drop the key from the service config dicts | Same | REQ-008, AC-8 | `tests/mcp_servers/github/test_service_pull_requests.py:231`, `:383`, `:583`, `:588` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_service_file.py` | Drop the key from the service config dicts | Same | REQ-008, AC-8 | `tests/mcp_servers/github/test_service_file.py:300`, `:391`, `:467` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_service_security.py` | Drop the key from the service config dicts | Same | REQ-008, AC-8 | `tests/mcp_servers/github/test_service_security.py:197`, `:209`, `:303`, `:315` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_github_health_posture.py` | Drop the check id from the expected list and the field from the secret-leak list | The check and the field are removed | REQ-003, REQ-008, AC-3, AC-8 | `tests/mcp_servers/github/test_github_health_posture.py:38`, `:111` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_service_issues.py` | Drop the key from the service config dicts | Same | REQ-008, AC-8 | `tests/mcp_servers/github/test_service_issues.py:240`, `:330` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/github/test_github_write_outcomes.py` | Remove the `audit_log_path` parameter of `_make_service` | The builder forwards the key | REQ-008, AC-8 | `tests/mcp_servers/github/test_github_write_outcomes.py:69`, `:74` (checked in Step 3) | itself | Verified |
| `tests/shared/test_security_posture_contract.py` | Drop the check id from the expected GitHub tuple | The contract no longer lists it | REQ-003, REQ-008, AC-3 | `tests/shared/test_security_posture_contract.py:57` (checked in Step 3) | itself | Verified |
| `scripts/mcp_servers/file/write_server.py` | Rename `_audit_log_safe` to `_emit_audit_event` (definition and call) | Live emission with a legacy name | REQ-004, AC-4 | `scripts/mcp_servers/file/write_server.py:178` (definition), `:237` (call) (checked in Step 3) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `scripts/mcp_servers/file/write_service.py` | Reword the docstring that names `write_audit.log` | The retired file name is a removed name | REQ-005, AC-5 | `scripts/mcp_servers/file/write_service.py:167` (checked in Step 3) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Rename `_audit_log_safe` to `_emit_audit_event` (definition and call) | Live emission with a legacy name | REQ-004, AC-4 | `scripts/mcp_servers/file/delete_server.py:180` (definition), `:238` (call) (checked in Step 3) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Verified |
| `scripts/mcp_servers/file/delete_service.py` | Reword the docstring that names `delete_audit.log` | The retired file name is a removed name | REQ-005, AC-5 | `scripts/mcp_servers/file/delete_service.py:118` (checked in Step 3) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Verified |
| `config/file_delete_mcp_server.toml` | Remove the historical removal note | Current-specification wording only | REQ-005, AC-5 | `config/file_delete_mcp_server.toml:12` to `:16` (checked in Step 3) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Verified |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Call `write_server._emit_audit_event` | The test calls the helper by its old name | REQ-004, REQ-008, AC-4 | `tests/mcp_servers/file/test_call_tool_validation.py:568` (checked in Step 3) | itself | Verified |
| `config/mdq_mcp_server.toml` | Remove the name `audit_log_path` from the historical removed-keys note | The note names a removed key | REQ-005, AC-5 | `config/mdq_mcp_server.toml:102` (checked in Step 3) | `tests/mcp_servers/mdq/test_mdq_service.py` | Verified |
| `tests/agent/test_repl.py` | Remove the assignment of the retired Agent key `obs.audit_log_file` | No code reads it; it is legacy test residue | REQ-008, AC-8 | `tests/agent/test_repl.py:86` assigns it; `audit_log_file` appears nowhere in `scripts/` (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_removed_audit_names.py` | Create the maintained removed-name test | The removal inventory must be enforced, not prose | REQ-006, AC-6 | New file; `tests/audit_store/` exists and holds the audit store tests (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_no_legacy_audit_files.py` | Create the no-legacy-audit-file test | The Issue requires a restart-style proof that no legacy file is created | REQ-007, AC-7 | New file; `tests/mcp_servers/` exists and holds cross-server tests such as `tests/mcp_servers/test_config_isolation_import.py` (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Remove the `audit_log_path is parsed and unused` bullet | The key is deleted | REQ-009, AC-9 | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:80` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Remove the clause `no audit_log_path key is read by this server` | Current-specification wording only | REQ-009, AC-9 | `docs/22_mcp/mcp_04_04_mdq.md:48` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Rewrite the audit paragraph and the `_audit_log_safe()` mention to the actual behavior | The text says Git does not append through the audit client; the code does | REQ-009, AC-9 | `docs/22_mcp/mcp_04_05_git.md:53` and `:131`; `scripts/mcp_servers/git/git_server.py:195` appends through `audit_client()` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Remove the `audit_log_path` / `server.audit_log_writable` table row | The check is removed | REQ-003, REQ-009, AC-3, AC-9 | `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md:59` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Remove `audit_log_path` from the Shell empty-value list | The key is deleted | REQ-009, AC-9 | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:136` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Rename `_audit_log_safe()` in the audit-write failure paragraph | The helper is renamed | REQ-004, REQ-009, AC-9 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:75` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `skills/python-debug-root-cause/workflow.md` | Remove the `audit.log` item from the log list; the text must not grow | The sentence tells a debugger to read a file that no longer exists | REQ-009, AC-9 | `skills/python-debug-root-cause/workflow.md:109`; headroom is 15 B (`check_skill_size.py --headroom`, ceiling 30767 B), so the edit must shrink the text (checked in Step 3) | `uv run python tools/check_skill_size.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/deploy.sh` | Lines 153 to 177 copy every `config/*.toml` to `/opt/llm/config` before any service is restarted; this is the basis of the startup-risk mitigation and needs no change | REQ-010 |
| `deploy/setup_services.sh` | Checks the remote LLM health and starts the Event Bus after `deploy.sh`; it no longer starts the Audit Writer and never starts the MCP servers (re-verified 2026-12-09) | REQ-010 |
| `deploy/start_agent.sh` | Starts the Audit Writer first, reuses one that already answers, then runs the Agent, which starts the MCP servers; the restart step the hand-off verifies (ADR-018 Decision 3) | REQ-010 |
| `tools/generate_reference_table.py` | Generates `registry/manifests/health_contracts.yaml` from the posture contract (line 526) | REQ-003 |
| `scripts/mcp_servers/audit.py` | Owns `count_and_report`, the shared counter the renamed wrappers keep using | REQ-004 |
| `scripts/eventbus/audit.py` | Owner-classified application logging (2026-12-08); MUST stay unchanged | REQ-011 |
| `scripts/shared/logger.py` | Application logging that MUST stay unchanged | REQ-011 |
| `tests/conftest.py` | Provides the stand-in audit writer and the `audit` fixture the new no-legacy-file test uses | REQ-007 |
| `tests/mcp_servers/file/test_file_security_validation.py` | Asserts `server.audit_log_writable` is absent for the File servers (line 452); stays valid | REQ-003 |
| `tests/mcp_servers/file/test_file_delete_health_posture.py` | Asserts the same absence (lines 98, 121); stays valid | REQ-003 |
| `tests/mcp_servers/mdq/test_mdq_service.py` | Asserts `MdqService` has no `audit_log_path` attribute (line 242); stays valid | REQ-001 |
| `tests/mcp_servers/test_config_isolation_import.py` | Shows the cross-server test layout and the per-server config isolation the new test must respect | REQ-007 |
| `tools/check_compat_shims.py` | Flags stale `audit.log` documentation phrases (line 366); runs as a gate over the changed documents | REQ-009 |
| `tools/test_taxonomy_baseline.txt` | Records the test-taxonomy baseline the two new test files must satisfy | REQ-006 |
| `scripts/mcp_servers/shell/shell_service.py` | Read to confirm that no `_audit_log_path` attribute or reader remains after the Shell audit-writer-events implementation (commit `e58bf05df`); the former row for this file was removed and no change is required | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `audit_log_path` no longer appears in `scripts/` or `config/` except at the three removal sites allow-listed by the removed-name test (the `reject_removed_keys` calls in the Shell, Git, and GitHub parsers); `ShellPolicy`, `ShellConfig`, `GitConfig`, and `GitHubConfig` have no such field.
- `AC-2` (`REQ-002`): Loading a Shell, Git, or GitHub configuration that contains `audit_log_path` raises `ConfigFieldTypeError`; the message names `audit_log_path`, says it was removed, and does not echo the value; `_SHELL_CONFIG_KEYS` and `_EMPTY_ALLOWED_KEYS` no longer list it.
- `AC-3` (`REQ-003`): `server.audit_log_writable` appears in no file under `scripts/`, `registry/`, or `docs/`; `uv run python tools/generate_reference_table.py --check` passes; the File and MDQ absence assertions still pass.
- `AC-4` (`REQ-004`): `_audit_log_safe` appears nowhere in `scripts/` or `docs/`; the Git, File write, and File delete emission tests pass unchanged except for the helper name.
- `AC-5` (`REQ-005`): `rg -n -i 'audit\.log|_audit\.log|audit_log_path' scripts config deploy registry` finds only the allow-listed removal sites.
- `AC-6` (`REQ-006`): The removed-name test passes on the tree and fails when a listed name is added to a scanned file (negative case inside the test).
- `AC-7` (`REQ-007`): The no-legacy-file test passes: after audited calls through the Shell, Git, GitHub, and File servers, the configured log directory contains no `*audit*.log` file.
- `AC-8` (`REQ-008`): Every updated test passes; the config rejection cases, the secret-leakage tests, and the application-logging tests pass; the full validation sequence of `rules/toolchain.md` passes, with the known flaky case reported separately.
- `AC-9` (`REQ-009`, `REQ-003`, `REQ-004`): `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py` pass; no document or skill under `docs/` or `skills/` contains an `audit.log` or `audit_log_path` instruction; `check_skill_size.py` passes for `skills/python-debug-root-cause/workflow.md`.
- `AC-10` (`REQ-010`): The hand-off names its prerequisites and its verification; after the user deploys, the deployed `/opt/llm/config/shell_mcp_server.toml` and `/opt/llm/config/github_mcp_server.toml` contain no `audit_log_path`, and `/opt/llm/logs` holds no `*audit*.log` after the restart.
- `AC-11` (`REQ-011`): `git diff --stat` for the change lists none of `scripts/shared/logger.py`, `scripts/eventbus/audit.py`, the MCP stderr capture, the session diagnostics, or the OpenTelemetry modules.

## Tests
- `REQ-002`: unit cases for `reject_removed_keys` and one rejection case per parser (Shell, Git, GitHub), each asserting the key name and the removed wording and the absence of the value.
- `REQ-003`: the GitHub health posture tests assert the final check list without `server.audit_log_writable`; the posture contract test pins the new tuple; the generated manifest is checked by `generate_reference_table.py --check`.
- `REQ-004`: the existing emission tests of Git, File write, and File delete keep passing with the new helper name.
- `REQ-006`: the removed-name test, with the maintained list `audit_log_file`, `audit_log_path`, `AUDIT_LOG_PATH`, `_build_audit_logger`, `_audit_log_safe`, `audit_logger`, `audit_log_writable`, `audit.log`, `_audit.log`, scanned case-insensitively over `scripts`, `config`, `deploy`, and `registry`, plus a negative case.
- `REQ-007`: the no-legacy-file test, in process, with a temporary log directory and the stand-in audit writer.
- `REQ-001`, `REQ-005`, `REQ-008`: the updated per-server tests; targeted runs per phase, then the full suite with `-n logical -m "not repo_scan"` and the `repo_scan` marker when documents or checkers change (`rules/toolchain.md` sections 6 and 7).
- `REQ-009`: documentation checkers named in the Validation plan.

## Documentation Impact
- `docs/*.md` MUST be updated for `REQ-003`, `REQ-004`, and `REQ-009`: the MCP domain documents listed in `Implementation Target Files` (see `docs/00_index.md` "Document References by Task" for the MCP scope), written in English and in current-specification wording only. The seven-store wording in `docs/41_db/` and ADR-008 was re-verified as consistent and needs no change. The generated references are produced by `tools/generate_reference_table.py` and are never edited by hand. One sentence in `skills/python-debug-root-cause/workflow.md` is corrected because it points to a retired file.

## Assumptions
- The shipped `config/*.toml` files replace the deployed ones at deploy time (`deploy/deploy.sh:153` to `:177`, before `deploy/start_agent.sh` starts the Writer and the Agent starts the MCP servers), so removing the key from the repository files and rejecting it in the parsers cannot block startup as long as `deploy.sh` is run before the Agent is started. This is a judgment from reading the script, not a run; Phase 8 verifies it on the deployed files.
- Renaming `_audit_log_safe` is the right reading of the Issue's intent: the Issue requires the removed-name gate to pass and every emission to keep working, and only a rename satisfies both. The helpers are private to their modules and one test calls one of them (`tests/mcp_servers/file/test_call_tool_validation.py:568`). If the owner prefers to keep the names and drop `_audit_log_safe` from the gate list, rows 14, 35, 37, 40, 50 and the helper part of the gate shrink; no other row changes.
- `GitHubAuditError` and `GitHubAppliedAuditError` are live contract types (`scripts/mcp_servers/github/github_models_config.py:208`, `:221`) and are kept.
- The three open Shell Plans (shellmcp004, shellmcp005, shellmcp006; procedures generated, not executed) and this Plan overlap on `scripts/mcp_servers/shell/shell_models.py`, `scripts/shared/security/posture_contract.py`, five Shell and posture test files (rows 7, 9, 10, 11, 34), and the Shell document of row 45. This is a sequencing dependency (the Shell Plans first, as decided in UNK-01), not a conflict: they change Shell execution, preview, isolation, and test behavior, and none of them deletes `audit_log_path` (the shellmcp003 Plan stated that the deletion is left to this cutover, and its implementation removed only the service attribute). Rows shared with them are revalidated at procedure generation. The overlap checker reads only `plans/`, so it did not list the archived Plans.
- The two Pending hand-off steps of the capacity-and-health and the backup-restore-query Plans do not block the code cutover, because they edit no file of this Plan and the code and documents they delivered are committed.
- `scripts/eventbus/audit.py` is operational application logging and stays (owner decision of 2026-12-08, recorded in the Issue).
- Constraints carried from the Issue: before a legacy name is deleted, a search MUST show that no emitter, reader, or configuration still depends on it (the Step 3 scan is the starting evidence and the removed-name search runs again in each phase); a non-audit consumer found during implementation stops the phase and is reported; generated blocks and `registry/manifests/health_contracts.yaml` are never edited by hand; this Plan deletes no data and no directory tree (the production audit files were removed on 2026-12-09), and any recursive or multi-file deletion that turns out to be needed requires explicit user confirmation first (`AGENTS.md` Policy); documents are written in English in current-specification wording.
- The Issue's open question about the full set of legacy writers, readers, and parsers is resolved by the Step 3 inventory (Background): no legacy writer or reader remains; what remains is a configuration key, a health check, helper names, comments, and tests.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Execution order of the open Shell procedure batches that share target files with this Plan. Resolved on 2026-12-09 (see Resolution Path); updated the same day after shellmcp003 was implemented. The procedures of three Shell Plans are generated and not executed (their Plans were archived to `plans/done/` when the procedures were generated, which is the normal pipeline step, so the `Pending` Execution Status rows are expected): shellmcp004 (14 procedures, `implementations/20261207-183002_*`), shellmcp005 (34, `implementations/20261207-191709_*`), and shellmcp006 (12, `implementations/20261207-203741_*`). shellmcp003 landed in commit `e58bf05df`. Shared rows: `scripts/mcp_servers/shell/shell_models.py` (004), `scripts/shared/security/posture_contract.py` (005), `tests/mcp_servers/shell/test_shell_mcp_service.py` (004, 006), `tests/mcp_servers/shell/test_shell_security_validation.py` (005, 006), `tests/mcp_servers/shell/test_shell_health_posture.py` (005, 006), `tests/mcp_servers/shell/test_shell_command_env.py` (006), `tests/shared/test_security_posture_contract.py` (005), and the Shell document of row 45 (004, 005) | Evidence is complete: the order among the Shell Plans is declared by their own `Depends on` lines (004 depends on 001 to 003 and blocks 005; 005 is blocked by 001, 003, 004; 006 depends on 001 to 005), and shellmcp001, shellmcp002, and shellmcp003 are implemented. The schedule of the three remaining batches is not known | Resolved (decision of 2026-12-09, proposed by the assistant and confirmed by the user): run shellmcp004, shellmcp005, and shellmcp006 in that order first; then run this Plan in Phase order 1 to 7, because `code-implementation` runs the procedures of one Plan in `seq` order, which is the row order of the Frozen table, and the Shell rows (Phase 2) come before the other phases, so no phase can start earlier; then Phase 8 after UNK-02 is resolved. Rejected: splitting Phases 1, 3, and 5 into a separate earlier Plan (reorders a Frozen table and adds a second Plan for a Low-priority Issue). When `plan-to-implementation-procedure` runs for this Plan, revalidate the shared rows (4, 7, 9, 10, 11, 21, 34, 45, 50) against the then-current files and amend them as fallout (`rules/workflow-lifecycle.md` Plan Amendment Approval Classes) | False |
| UNK-02 | Whether the Audit Writer can start and serve in production, and whether the Agent launch path works end to end. Re-verified on 2026-12-09 (after the first plan check): the Writer is no longer started by `deploy/setup_services.sh`; Agent startup (`deploy/start_agent.sh`) starts it first, reuses one that already answers, and stops one it started last (ADR-018 Decision 3, commit `2b3db809b`, deployed). The first start created `/opt/llm/run` (owner-only) and `/opt/llm/db/audit.sqlite`, and the Writer reached its readiness check. No Writer process runs now: the Agent startup was stopped at its readiness check because the LLM servers (`llm_url`, `memory_embed_url` in `config/agent.toml`) are unreachable from the development host, so `/mcp` and the reuse path were not verified there | Whether a Writer that was started by Agent startup stays up while the Agent serves and whether the Agent's MCP servers all pass their startup checks on a host that reaches the LLM servers (not verified on the development host; the `cicd` server also failed its startup probe behind a TLS-inspecting proxy, a host condition unrelated to this Plan) | Before Phase 8 (the deploy hand-off): on the production host, start the Agent with `deploy/start_agent.sh`, then confirm the Writer process, `/opt/llm/db/audit.sqlite`, `/opt/llm/run/audit_writer.sock`, and `/mcp`; the cutover MUST NOT reach production while the Writer is down, because every audited call would fail closed | False |
| UNK-03 | Whether an in-process no-legacy-file test can drive one audited call through each of the Shell, Git, GitHub, and File servers with the stand-in writer | The per-server call helpers and the `audit` fixture shape across the four servers | Decide per server during procedure generation by reading the existing emission tests (`tests/mcp_servers/github/test_service_repository.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`); a server that cannot be driven in process is covered by a config-and-import check and recorded as a limit |Resolved at procedure generation (2026-12-09): all four servers bind the stand-in writer through `mcp_servers.dispatch.configure_audit_client` and append through `append_event(audit_client(), ...)`, so each is driven in process; the drivers are recorded in the procedure for `tests/mcp_servers/test_no_legacy_audit_files.py`, and no server needs the config-and-import fallback | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/config_field_types.py` | Modify | Medium |
| `tests/shared/test_config_field_types.py` | Modify | Low |
| `scripts/shared/protocols/shell.py` | Modify | Medium |
| `scripts/mcp_servers/shell/shell_models.py` | Modify | Medium |
| `config/shell_mcp_server.toml` | Modify | Low |
| `tests/shared/protocols/test_shell_policy.py` | Modify | Low |
| `tests/mcp_servers/shell/test_shell_command_env.py` | Modify | Low |
| `tests/mcp_servers/shell/test_shell_config_baseline.py` | Modify | Low |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify | Low |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Low |
| `tests/mcp_servers/shell/test_shell_security_validation.py` | Modify | Low |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Modify | Low |
| `scripts/mcp_servers/git/git_models.py` | Modify | Medium |
| `scripts/mcp_servers/git/git_server.py` | Modify | Low |
| `config/git_mcp_server.toml` | Modify | Low |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Low |
| `tests/mcp_servers/git/test_git_health_posture.py` | Modify | Low |
| `scripts/mcp_servers/github/github_models_config.py` | Modify | Medium |
| `scripts/mcp_servers/github/github_service_security.py` | Modify | Medium |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low |
| `scripts/shared/security/posture_contract.py` | Modify | Medium |
| `registry/manifests/health_contracts.yaml` | Modify | Medium |
| `config/github_mcp_server.toml` | Modify | Low |
| `tests/mcp_servers/github/test_service_repository.py` | Modify | Low |
| `tests/mcp_servers/github/test_github_security_validation.py` | Modify | Low |
| `tests/mcp_servers/github/test_service_dispatch.py` | Modify | Low |
| `tests/mcp_servers/github/test_github_mcp_service.py` | Modify | Low |
| `tests/mcp_servers/github/test_service_pull_requests.py` | Modify | Low |
| `tests/mcp_servers/github/test_service_file.py` | Modify | Low |
| `tests/mcp_servers/github/test_service_security.py` | Modify | Low |
| `tests/mcp_servers/github/test_github_health_posture.py` | Modify | Low |
| `tests/mcp_servers/github/test_service_issues.py` | Modify | Low |
| `tests/mcp_servers/github/test_github_write_outcomes.py` | Modify | Low |
| `tests/shared/test_security_posture_contract.py` | Modify | Low |
| `scripts/mcp_servers/file/write_server.py` | Modify | Low |
| `scripts/mcp_servers/file/write_service.py` | Modify | Low |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Low |
| `scripts/mcp_servers/file/delete_service.py` | Modify | Low |
| `config/file_delete_mcp_server.toml` | Modify | Low |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Modify | Low |
| `config/mdq_mcp_server.toml` | Modify | Low |
| `tests/agent/test_repl.py` | Modify | Low |
| `tests/audit_store/test_removed_audit_names.py` | Create | Low |
| `tests/mcp_servers/test_no_legacy_audit_files.py` | Create | Low |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Low |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Modify | Low |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Low |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low |
| `skills/python-debug-root-cause/workflow.md` | Modify | Low |

## Design
Path B (more than three files, a changed public configuration and health-posture contract). Architecture, dependency, historical, and operational analyses were run once each (Step 3); the persisted-schema check does not apply because no DDL, schema version, or migration changes.

**Architecture and dependencies.** `scripts/shared/config_field_types.py` is the shared layer. The Shell parser already imports from it (`scripts/mcp_servers/shell/shell_models.py:18` imports `reject_unknown_keys`); the Git and GitHub parsers import only `shared.config_utils` today (`scripts/mcp_servers/git/git_models.py:16`, `scripts/mcp_servers/github/github_models_config.py:17`) and gain one import from the same shared layer, an edge the Shell server already uses, so the `lint-imports` contract is not expected to change (run in Phase 3 and Phase 4). `scripts/shared/security/posture_contract.py` and `registry/manifests/health_contracts.yaml` are linked by the generator (`tools/generate_reference_table.py:526`), so the manifest is regenerated, never edited. Blast radius measured per `rules/toolchain.md`: `audit_log_path` appears in 22 test files with 57 references, `server.audit_log_writable` in 5 test files with 11 references, `_audit_log_safe` in 1 test file with 1 reference. The first count exceeds the 10-file rule of thumb and is recorded in Risks; the work is budgeted as Phases 2 to 4.

**Historical analysis (30 days).** The highest-churn targets are `scripts/mcp_servers/shell/shell_server.py` (7, not a target), `scripts/mcp_servers/github/github_server.py` (7), `scripts/mcp_servers/file/delete_server.py` (6), and `scripts/shared/security/posture_contract.py` (5); the per-file values are in Affected areas.

**Operational dependency.** The Audit Writer is started by Agent startup (`deploy/start_agent.sh`, ADR-018 Decision 3); `/opt/llm/db/audit.sqlite` and `/opt/llm/run` exist since the first start on 2026-12-09, but no Writer process runs now and the Agent launch path was not verified end to end on the development host (the LLM servers are unreachable from it); UNK-02 carries it to the deployment hand-off. The deployed `/opt/llm/config/shell_mcp_server.toml` and `/opt/llm/config/github_mcp_server.toml` still carry the live key (read-only check, re-verified 2026-12-09).

**Decisions.**
- **D1 — removed-key mechanism.** A new `reject_removed_keys(payload, removed_keys, *, section)` in `scripts/shared/config_field_types.py` raises `ConfigFieldTypeError` (rule `RULE_UNKNOWN_KEY`) whose message names the key and says it was removed, never echoing the value. Alternative considered: `reject_unknown_keys` for Git and GitHub — rejected because it needs the full declared key set of two parsers that accept many keys today (a strictness change beyond this Issue) and its message does not say the key was deleted. Compatibility impact: a configuration that still carries the key stops loading, by design (Risk 1).
- **D2 — Shell.** `audit_log_path` is removed from `_SHELL_CONFIG_KEYS` and `_EMPTY_ALLOWED_KEYS`, and `reject_removed_keys` runs before `reject_unknown_keys` so the removed-key message wins over the generic unknown-key message.
- **D3 — `_audit_log_safe`.** Renamed to `_emit_audit_event` in the three servers, behavior unchanged. Alternative considered: keep the name and drop it from the gate list — rejected because the Issue's gate list is the accepted contract and the rename is mechanical (three definitions, 9 call sites, one test, two documents). Corrects the Issue's "delete the three helpers".
- **D4 — GitHub health check.** `server.audit_log_writable` is removed together with its helper and contract entry; the check has no subject once the key is gone. Alternative considered: keep it as a constant `ok` check — rejected, a check without a subject misleads operators. The File servers already removed the same check (asserted by `tests/mcp_servers/file/test_file_delete_health_posture.py:98`).
- **D5 — error types kept.** `GitHubAuditError` and `GitHubAppliedAuditError` stay; only the docstring that mentions the key changes.
- **D6 — removed-name gate.** One test, `tests/audit_store/test_removed_audit_names.py`, holds the maintained list (`audit_log_file`, `audit_log_path`, `AUDIT_LOG_PATH`, `_build_audit_logger`, `_audit_log_safe`, `audit_logger`, `audit_log_writable`, `audit.log`, `_audit.log`), scans `scripts`, `config`, `deploy`, and `registry` case-insensitively, and allow-lists exactly the three `reject_removed_keys` call sites. Tests and documents are outside the scan because they legitimately assert absence. The Issue's proposed `rg` pattern is kept as the manual before-and-after check.
- **D7 — Git document.** `docs/22_mcp/mcp_04_05_git.md:53` is rewritten to the code's behavior (Git appends through the audit client through the renamed wrapper); this corrects a pre-existing contradiction found in Step 3.
- **D8 — deploy ordering.** No `deploy/deploy.sh` change: it copies the shipped TOML before the services restart, so the removed key leaves `/opt/llm/config` in the same deploy that ships the rejecting parsers.

**Consumer scan (`tools/scan_change_consumers.py`, seeds `audit_log_path`, `_audit_log_safe`, `server.audit_log_writable`, `_audit_log_reason`; testmon stale, 10.2 days).**
- `audit_log_path` scripts (18 when scanned; 17 after the Shell audit-writer-events implementation removed the match in `scripts/mcp_servers/shell/shell_service.py`): target rows 3, 4, 13, 14, 18, 19, 20. Tests (53 in 22 files): target rows 6 to 12, 16, 17, 24 to 34; `tests/mcp_servers/mdq/test_mdq_service.py` and the two File posture tests are reference rows (absence assertions). Docs (5): target rows 45 to 49.
- `_audit_log_safe` scripts (12): target rows 14, 35, 37. Docs (2): target rows 47, 50. Test (1): target row 40. The 59 `adr-test-citation` candidates cite ADR test paths that do not contain the name (the only test containing it is row 40): not affected.
- `server.audit_log_writable` scripts (2): target rows 19, 21. Docs (1): target row 48. Tests (11): target rows 25, 31, 34; the two File tests are reference rows. The 3 `inventory` candidates are archived procedures under `implementations/done/`: not affected (archive).
- `_audit_log_reason` (2 in `scripts/mcp_servers/github/github_service_security.py`): target row 19. The 6 `patch-or-import` candidates import other symbols of that module: not affected.
- The scan is text search only; indirect users through a mock or a dynamic name are not detected (`tests/agent/test_repl.py:86` was found by a separate search and is row 42).

**Predictable fallout check.**
- Module size: only `scripts/shared/config_field_types.py` gains code (10563 B, gate 32768 B): no split row. The other scripts shrink or keep their size.
- Skill size: `skills/python-debug-root-cause/workflow.md` has 15 B of headroom, so row 51 only removes text.
- Pinned counts: the GitHub check list is pinned in rows 25, 31, and 34 (target rows); no test under `tests/tools/` pins the manifest's check count: not affected.
- Tool inventory: no `tools/*.py` is added or removed: not affected.
- Generated blocks: row 22 is regenerated; `uv run python tools/generate_reference_table.py --check` runs in Phase 4 and again in Phase 7.

## Implementation steps
Each step cites rows of `Implementation Target Files` in row order; every path is written in backticks.

1. **Phase 1: Shared removed-key helper**
   - [ ] Add `reject_removed_keys` and its message (REQ-002; row 1 `scripts/shared/config_field_types.py`)
   - [ ] Add unit cases (REQ-002; row 2 `tests/shared/test_config_field_types.py`)
2. **Phase 2: Shell cutover**
   - [ ] Remove the policy protocol field (REQ-001; row 3 `scripts/shared/protocols/shell.py`)
   - [ ] Remove the field, parse, pass-through, and key-set entries; reject the removed key (REQ-001, REQ-002; row 4 `scripts/mcp_servers/shell/shell_models.py`)
   - [ ] Remove the shipped key (REQ-001; row 5 `config/shell_mcp_server.toml`)
   - [ ] Drop the removed argument from the policy test (REQ-008; row 6 `tests/shared/protocols/test_shell_policy.py`)
   - [ ] Drop the removed argument from the command-environment test (REQ-008; row 7 `tests/mcp_servers/shell/test_shell_command_env.py`)
   - [ ] Drop the pinned value and add the removed-key rejection case (REQ-002, REQ-008; row 8 `tests/mcp_servers/shell/test_shell_config_baseline.py`)
   - [ ] Remove the field from the secret-leak list (REQ-008; row 9 `tests/mcp_servers/shell/test_shell_health_posture.py`)
   - [ ] Drop the removed arguments from the two builders, after revalidating against the open Shell Plans (REQ-008; row 10 `tests/mcp_servers/shell/test_shell_mcp_service.py`)
   - [ ] Drop the key from the config dict (REQ-008; row 11 `tests/mcp_servers/shell/test_shell_security_validation.py`)
   - [ ] Drop the removed argument from the layer-consistency builders (REQ-008; row 12 `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`)
3. **Phase 3: Git cutover**
   - [ ] Remove the field and parse, reject the removed key (REQ-001, REQ-002; row 13 `scripts/mcp_servers/git/git_models.py`)
   - [ ] Rename the helper and its 7 call sites, drop the docstring mention (REQ-004, REQ-005; row 14 `scripts/mcp_servers/git/git_server.py`)
   - [ ] Remove the removal note (REQ-005; row 15 `config/git_mcp_server.toml`)
   - [ ] Replace the parse assertions with the rejection case (REQ-002, REQ-008; row 16 `tests/mcp_servers/git/test_git_models.py`)
   - [ ] Remove the field from the secret-leak list (REQ-008; row 17 `tests/mcp_servers/git/test_git_health_posture.py`)
4. **Phase 4: GitHub cutover and health-check removal**
   - [ ] Remove the field and parse, reject the removed key, reword the docstring (REQ-001, REQ-002, REQ-005; row 18 `scripts/mcp_servers/github/github_models_config.py`)
   - [ ] Remove the helper, the check, and the docstring mention (REQ-003, REQ-005; row 19 `scripts/mcp_servers/github/github_service_security.py`)
   - [ ] Drop the docstring mention (REQ-005; row 20 `scripts/mcp_servers/github/github_server.py`)
   - [ ] Remove the contract entry (REQ-003; row 21 `scripts/shared/security/posture_contract.py`)
   - [ ] Regenerate the manifest with `uv run python tools/generate_reference_table.py --manifests` (the tool writes every manifest; `--check` reported no drift on 2026-12-09, so only `registry/manifests/health_contracts.yaml` changes, and any other changed manifest stops the phase; `health_contracts` has no guarded doc block) (REQ-003; row 22 `registry/manifests/health_contracts.yaml`)
   - [ ] Remove the shipped key (REQ-001; row 23 `config/github_mcp_server.toml`)
   - [ ] Drop the key from the service config dicts (REQ-008; row 24 `tests/mcp_servers/github/test_service_repository.py`)
   - [ ] Delete the six audit-writable cases and drop the field from the builder (REQ-003, REQ-008; row 25 `tests/mcp_servers/github/test_github_security_validation.py`)
   - [ ] Drop the key from the service config dicts (REQ-008; row 26 `tests/mcp_servers/github/test_service_dispatch.py`)
   - [ ] Drop the key and add the rejection case (REQ-002, REQ-008; row 27 `tests/mcp_servers/github/test_github_mcp_service.py`)
   - [ ] Drop the key from the service config dicts (REQ-008; row 28 `tests/mcp_servers/github/test_service_pull_requests.py`)
   - [ ] Drop the key from the service config dicts (REQ-008; row 29 `tests/mcp_servers/github/test_service_file.py`)
   - [ ] Drop the key from the service config dicts (REQ-008; row 30 `tests/mcp_servers/github/test_service_security.py`)
   - [ ] Drop the check id and the field from the expected lists (REQ-003, REQ-008; row 31 `tests/mcp_servers/github/test_github_health_posture.py`)
   - [ ] Drop the key from the service config dicts (REQ-008; row 32 `tests/mcp_servers/github/test_service_issues.py`)
   - [ ] Remove the builder parameter (REQ-008; row 33 `tests/mcp_servers/github/test_github_write_outcomes.py`)
   - [ ] Drop the check id from the expected tuple (REQ-003, REQ-008; row 34 `tests/shared/test_security_posture_contract.py`)
5. **Phase 5: File servers, MDQ, and Agent test residue**
   - [ ] Rename the helper in the write server (REQ-004; row 35 `scripts/mcp_servers/file/write_server.py`)
   - [ ] Reword the docstring that names the retired file (REQ-005; row 36 `scripts/mcp_servers/file/write_service.py`)
   - [ ] Rename the helper in the delete server (REQ-004; row 37 `scripts/mcp_servers/file/delete_server.py`)
   - [ ] Reword the docstring that names the retired file (REQ-005; row 38 `scripts/mcp_servers/file/delete_service.py`)
   - [ ] Remove the removal note (REQ-005; row 39 `config/file_delete_mcp_server.toml`)
   - [ ] Call the renamed helper (REQ-004, REQ-008; row 40 `tests/mcp_servers/file/test_call_tool_validation.py`)
   - [ ] Remove the key name from the removed-keys note (REQ-005; row 41 `config/mdq_mcp_server.toml`)
   - [ ] Remove the retired Agent key assignment (REQ-008; row 42 `tests/agent/test_repl.py`)
6. **Phase 6: Guard tests**
   - [ ] Create the removed-name test with its negative case (REQ-006; row 43 `tests/audit_store/test_removed_audit_names.py`)
   - [ ] Create the no-legacy-file test, resolving UNK-03 first (REQ-007; row 44 `tests/mcp_servers/test_no_legacy_audit_files.py`)
7. **Phase 7: Documentation**
   - [ ] Remove the unused-key bullet (REQ-009; row 45 `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`)
   - [ ] Remove the clause about the key (REQ-009; row 46 `docs/22_mcp/mcp_04_04_mdq.md`)
   - [ ] Rewrite the audit paragraph and the helper mention to the actual behavior (REQ-004, REQ-009; row 47 `docs/22_mcp/mcp_04_05_git.md`)
   - [ ] Remove the check row (REQ-003, REQ-009; row 48 `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`)
   - [ ] Remove the key from the empty-value list (REQ-009; row 49 `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`)
   - [ ] Rename the helper in the failure-policy paragraph (REQ-004, REQ-009; row 50 `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
   - [ ] Remove the `audit.log` item without growing the file (REQ-009; row 51 `skills/python-debug-root-cause/workflow.md`)
   - [ ] Run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_consistency.py --domain mcp` (REQ-009)
8. **Phase 8: Deployment and verification (hand-off)**
   - [ ] Hand off to `skills/deploy/SKILL.md`. Prerequisites: the change is committed and pushed first; deploying is the user's decision (it has an approval gate); UNK-02 is resolved (the Writer starts with the Agent and is running); `deploy/deploy.sh` replaces the deployed `/opt/llm/config` before `deploy/start_agent.sh` starts the Writer and the Agent starts the MCP servers (REQ-010; no file row)
   - [ ] After the user deploys, verify that `rg -n -i 'audit_log_path' /opt/llm/config` finds nothing and `/opt/llm/logs` holds no `*audit*.log` after the restart (REQ-010, AC-10)
   - [ ] Confirm that `git diff --stat` lists none of the REQ-011 files (REQ-011, AC-11)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/config_field_types.py` | Unit | `uv run pytest tests/shared/test_config_field_types.py -v` | New helper cases pass |
| Shell rows 3 to 12 | Unit, integration | `uv run pytest tests/shared/protocols/test_shell_policy.py tests/mcp_servers/shell tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -v` | Pass with the rejection case |
| Git rows 13 to 17 | Unit | `uv run pytest tests/mcp_servers/git -v` | Pass with the rejection case |
| GitHub rows 18 to 34 | Unit, contract | `uv run pytest tests/mcp_servers/github tests/shared/test_security_posture_contract.py tests/tools/test_generate_reference_table.py -v` | Pass; final check list has no `server.audit_log_writable` |
| File rows 35 to 40 | Unit | `uv run pytest tests/mcp_servers/file tests/mcp_servers/mdq -v` | Pass with the renamed helper |
| Guard rows 43, 44 | Unit | `uv run pytest tests/audit_store/test_removed_audit_names.py tests/mcp_servers/test_no_legacy_audit_files.py -v` | Pass; negative case fails when a name is added |
| All Python rows | Static | `uv run ruff format scripts/ && uv run ruff check scripts/ && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools && PYTHONPATH=scripts uv run lint-imports && uv run bandit -r scripts/ -c pyproject.toml -ll` | Clean; no new bandit finding |
| Whole change | Suite and coverage | `uv run pytest -n logical -m "not repo_scan"`, then the section 7 `diff-cover` sequence of `rules/toolchain.md` | Pass; changed-line coverage at or above 90% |
| Documents and generated blocks | Checkers | `uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_consistency.py --domain mcp`; `uv run python tools/run_validation_gates.py` | Pass |
| Before and after search | Search | `rg -n -i 'audit_log_file\|audit_log_path\|_audit_log_safe\|audit\.log\|_audit\.log\|audit_logger\|audit_log_writable' scripts config deploy registry` | Only the three allow-listed removal sites remain |

Validation baseline (Step 5, recorded before any change): `radon cc -n C` on the eight Python targets lists `apply_field_rule` (C, 11) in `scripts/shared/config_field_types.py`, `validate_github_security` (C, 11) in `scripts/mcp_servers/github/github_service_security.py`, and `call_tool` (C, 17) in `scripts/mcp_servers/git/git_server.py`; the Plan does not raise any of them. `vulture scripts/ --min-confidence 80` lists five pre-existing items in `scripts/rag/` and `scripts/shared/runtime_paths.py`, none in a target. `bandit -r scripts/ -c pyproject.toml` reports 0 high-severity and 4 medium-severity findings at baseline, all pre-existing. The working tree equals `master` at baseline, so `diff-cover` has no changed lines to report; the 90% threshold of `rules/toolchain.md` section 7 applies to the change this Plan makes.

## Risks
- **Risk**: The removed-key rejection stops a service from starting when a deployed configuration still carries `audit_log_path` (the deployed Shell and GitHub files do today) → **Mitigation**: `deploy/deploy.sh:153` to `:177` replaces the deployed TOML before the restart; the error names the key and says it was removed; Phase 8 verifies the deployed files before the restart is accepted.
- **Risk**: Blast radius of the key removal is 22 test files and 57 references (measured, `rules/toolchain.md` Impact-radius check), so a missed test fails the suite late → **Mitigation**: one phase per server with its own targeted test run, and the removed-name search before and after.
- **Risk**: The cutover reaches production while the Audit Writer is not running, so every audited call fails closed → **Mitigation**: UNK-02 is a precondition of the hand-off; the hand-off states it; Agent startup starts the Writer and refuses to start the Agent when the Writer does not become ready.
- **Risk**: Renaming `_audit_log_safe` breaks a call site or an external patch target → **Mitigation**: the scan found 9 call sites and one test, all rows; the Git, File write, and File delete emission tests run in the same phase.
- **Risk**: One of the three open Shell Plans (shellmcp004, shellmcp005, shellmcp006) lands after this one and conflicts on a shared Shell, posture, test, or document file → **Mitigation**: the `Depends on` bullets order them first; their state is UNK-01; the shared rows are revalidated at procedure generation, and Phases 3, 5, and 6 touch none of those files.
- **Risk**: The removed-name test reports a false positive on a removal message or on a future legitimate use of a name → **Mitigation**: an explicit allow-list of the three removal sites, a negative case, and a scan limited to `scripts`, `config`, `deploy`, and `registry`.
- **Risk**: Removing the GitHub health check changes the published `/health` check list and a consumer pins it → **Mitigation**: the scan found only rows 25, 31, and 34 plus the generated manifest; `generate_reference_table.py --check` and the posture contract test run in Phase 4.
- **Risk**: High-churn files (`scripts/mcp_servers/github/github_server.py` 7 commits, `scripts/mcp_servers/file/delete_server.py` 6, `scripts/shared/security/posture_contract.py` 5 in 30 days) conflict with parallel sessions → **Mitigation**: change only the named lines, commit per phase, and re-read the file before each edit.
- **Risk**: `tests/audit_store/test_maintenance_backup.py::TestVerificationBeforeAcceptance::test_a_refused_run_leaves_nothing_behind` fails in 1 of 3 parallel runs (recorded in the Issue, passes alone) and can fake a failure in the full-suite run → **Mitigation**: rerun it alone before treating the suite as red, and report it as a pre-existing, unrelated failure; it needs its own Issue.
- **Risk**: The documents and the code drift if Phase 7 runs before the code phases → **Mitigation**: Phase 7 is ordered last, and the MCP consistency check runs in it.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shared removed-key helper | Completed | — | 20261210-001734 | rows 1, 2 |
| 2 | Shell cutover | Completed | — | 20261210-001734 | rows 3 to 12; revalidate rows 4, 7, 9, 10, 11 against the open Shell Plans (UNK-01) |
| 3 | Git cutover | Completed | — | 20261210-002322 | rows 13 to 17 |
| 4 | GitHub cutover and health-check removal | Completed | — | 20261210-003849 | rows 18 to 34; regenerate row 22 |
| 5 | File servers, MDQ, and Agent test residue | Completed | — | 20261210-004303 | rows 35 to 42 |
| 6 | Guard tests | Completed | — | 20261210-010142 | rows 43, 44; UNK-03 |
| 7 | Documentation | Completed | — | 20261210-010216 | rows 45 to 51 |
| 8 | Deployment and verification (hand-off) | Pending | — | — | no file row; UNK-02; deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-164632_01_scripts_shared_config_field_types.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-164632_03_scripts_shared_protocols_shell.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_04_scripts_mcp_servers_shell_shell_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_05_config_shell_mcp_server.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_07_tests_mcp_servers_shell_test_shell_command_env.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_08_tests_mcp_servers_shell_test_shell_config_baseline.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_09_tests_mcp_servers_shell_test_shell_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_10_tests_mcp_servers_shell_test_shell_mcp_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_11_tests_mcp_servers_shell_test_shell_security_validation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_12_tests_mcp_servers_cicd_test_tool_server_layer_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-164632_13_scripts_mcp_servers_git_git_models.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-164632_14_scripts_mcp_servers_git_git_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-164632_15_config_git_mcp_server.toml.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-164632_16_tests_mcp_servers_git_test_git_models.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-164632_17_tests_mcp_servers_git_test_git_health_posture.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-164632_18_scripts_mcp_servers_github_github_models_config.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_19_scripts_mcp_servers_github_github_service_security.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_20_scripts_mcp_servers_github_github_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_21_scripts_shared_security_posture_contract.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_22_registry_manifests_health_contracts.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_23_config_github_mcp_server.toml.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_24_tests_mcp_servers_github_test_service_repository.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_26_tests_mcp_servers_github_test_service_dispatch.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_27_tests_mcp_servers_github_test_github_mcp_service.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_28_tests_mcp_servers_github_test_service_pull_requests.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_29_tests_mcp_servers_github_test_service_file.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_30_tests_mcp_servers_github_test_service_security.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_32_tests_mcp_servers_github_test_service_issues.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_33_tests_mcp_servers_github_test_github_write_outcomes.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-164632_35_scripts_mcp_servers_file_write_server.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_36_scripts_mcp_servers_file_write_service.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_37_scripts_mcp_servers_file_delete_server.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_38_scripts_mcp_servers_file_delete_service.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_39_config_file_delete_mcp_server.toml.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_40_tests_mcp_servers_file_test_call_tool_validation.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_41_config_mdq_mcp_server.toml.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_42_tests_agent_test_repl.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-164632_43_tests_audit_store_test_removed_audit_names.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261209-164632_44_tests_mcp_servers_test_no_legacy_audit_files.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261209-164632_45_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261209-164632_46_docs_22_mcp_mcp_04_04_mdq.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261209-164632_47_docs_22_mcp_mcp_04_05_git.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261209-164632_48_docs_22_mcp_mcp_05_03_fail-open-fail-closed-and-risk-tiers.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261209-164632_49_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261209-164632_50_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261209-164632_51_skills_python-debug-root-cause_workflow.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261209-131458
- **Evidence revision**: 2b3db809b61bcfcdf0efaac11133e4f1b465e852
- **Related target files**: `scripts/shared/config_field_types.py`, `tests/shared/test_config_field_types.py`, `scripts/shared/protocols/shell.py`, `scripts/mcp_servers/shell/shell_models.py`, `config/shell_mcp_server.toml`, `tests/shared/protocols/test_shell_policy.py`, `tests/mcp_servers/shell/test_shell_command_env.py`, `tests/mcp_servers/shell/test_shell_config_baseline.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`, `tests/mcp_servers/shell/test_shell_security_validation.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/git_server.py`, `config/git_mcp_server.toml`, `tests/mcp_servers/git/test_git_models.py`, `tests/mcp_servers/git/test_git_health_posture.py`, `scripts/mcp_servers/github/github_models_config.py`, `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/shared/security/posture_contract.py`, `registry/manifests/health_contracts.yaml`, `config/github_mcp_server.toml`, `tests/mcp_servers/github/test_service_repository.py`, `tests/mcp_servers/github/test_github_security_validation.py`, `tests/mcp_servers/github/test_service_dispatch.py`, `tests/mcp_servers/github/test_github_mcp_service.py`, `tests/mcp_servers/github/test_service_pull_requests.py`, `tests/mcp_servers/github/test_service_file.py`, `tests/mcp_servers/github/test_service_security.py`, `tests/mcp_servers/github/test_github_health_posture.py`, `tests/mcp_servers/github/test_service_issues.py`, `tests/mcp_servers/github/test_github_write_outcomes.py`, `tests/shared/test_security_posture_contract.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/delete_service.py`, `config/file_delete_mcp_server.toml`, `tests/mcp_servers/file/test_call_tool_validation.py`, `config/mdq_mcp_server.toml`, `tests/agent/test_repl.py`, `tests/audit_store/test_removed_audit_names.py`, `tests/mcp_servers/test_no_legacy_audit_files.py`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_04_04_mdq.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `skills/python-debug-root-cause/workflow.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `scripts/shared/config_field_types.py` | 1 | AC-2 | `tests/shared/test_config_field_types.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `tests/shared/test_config_field_types.py` | 1 | AC-2 | `uv run pytest tests/shared/test_config_field_types.py -v` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes; Background (legacy config keys) | `scripts/shared/protocols/shell.py` | 2 | AC-1 | `tests/shared/protocols/test_shell_policy.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Background (legacy config keys) | `scripts/mcp_servers/shell/shell_models.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_config_baseline.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `scripts/mcp_servers/shell/shell_models.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_config_baseline.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes; Background (legacy config keys) | `config/shell_mcp_server.toml` | 2 | AC-1, AC-10 | `tests/mcp_servers/shell/test_shell_config_baseline.py` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/shared/protocols/test_shell_policy.py` | 2 | AC-8 | `uv run pytest tests/shared/protocols/test_shell_policy.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/shell/test_shell_command_env.py` | 2 | AC-8 | `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -v` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `tests/mcp_servers/shell/test_shell_config_baseline.py` | 2 | AC-2, AC-8 | `uv run pytest tests/mcp_servers/shell/test_shell_config_baseline.py -v` | Derived from confirmed evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/shell/test_shell_config_baseline.py` | 2 | AC-2, AC-8 | `uv run pytest tests/mcp_servers/shell/test_shell_config_baseline.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/shell/test_shell_health_posture.py` | 2 | AC-8 | `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 2 | AC-8 | `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/shell/test_shell_security_validation.py` | 2 | AC-8 | `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | 2 | AC-8 | `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -v` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Background (legacy config keys) | `scripts/mcp_servers/git/git_models.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `scripts/mcp_servers/git/git_models.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/git/test_git_models.py` | Derived from confirmed evidence |
| REQ-004 | Proposed Realization Approach Step 2; corrected in Step 3 (the helpers are live audit-client wrappers) | `scripts/mcp_servers/git/git_server.py` | 3 | AC-4, AC-5 | `tests/mcp_servers/git/test_git_security_compliance.py` | Derived from confirmed evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `scripts/mcp_servers/git/git_server.py` | 3 | AC-4, AC-5 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `config/git_mcp_server.toml` | 3 | AC-5 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `tests/mcp_servers/git/test_git_models.py` | 3 | AC-2, AC-8 | `uv run pytest tests/mcp_servers/git/test_git_models.py -v` | Derived from confirmed evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/git/test_git_models.py` | 3 | AC-2, AC-8 | `uv run pytest tests/mcp_servers/git/test_git_models.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/git/test_git_health_posture.py` | 3 | AC-8 | `uv run pytest tests/mcp_servers/git/test_git_health_posture.py -v` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Background (legacy config keys) | `scripts/mcp_servers/github/github_models_config.py` | 4 | AC-1, AC-2, AC-5 | `tests/mcp_servers/github/test_github_mcp_service.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `scripts/mcp_servers/github/github_models_config.py` | 4 | AC-1, AC-2, AC-5 | `tests/mcp_servers/github/test_github_mcp_service.py` | Derived from confirmed evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `scripts/mcp_servers/github/github_models_config.py` | 4 | AC-1, AC-2, AC-5 | `tests/mcp_servers/github/test_github_mcp_service.py` | Confirmed by repository evidence |
| REQ-003 | Adversarial Verification 2026-12-08 (posture entry live); Re-verification 2026-12-09 | `scripts/mcp_servers/github/github_service_security.py` | 4 | AC-3, AC-5 | `tests/mcp_servers/github/test_github_security_validation.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `scripts/mcp_servers/github/github_service_security.py` | 4 | AC-3, AC-5 | `tests/mcp_servers/github/test_github_security_validation.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `scripts/mcp_servers/github/github_server.py` | 4 | AC-5 | `tests/mcp_servers/github/test_github_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Adversarial Verification 2026-12-08 (posture entry live); Re-verification 2026-12-09 | `scripts/shared/security/posture_contract.py` | 4 | AC-3 | `tests/shared/test_security_posture_contract.py` | Confirmed by repository evidence |
| REQ-003 | Adversarial Verification 2026-12-08 (posture entry live); Re-verification 2026-12-09 | `registry/manifests/health_contracts.yaml` | 4 | AC-3 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Background (legacy config keys) | `config/github_mcp_server.toml` | 4 | AC-1, AC-10 | `tests/mcp_servers/github/test_github_mcp_service.py` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_service_repository.py` | 4 | AC-8 | `uv run pytest tests/mcp_servers/github/test_service_repository.py -v` | Confirmed by repository evidence |
| REQ-003 | Adversarial Verification 2026-12-08 (posture entry live); Re-verification 2026-12-09 | `tests/mcp_servers/github/test_github_security_validation.py` | 4 | AC-3, AC-8 | `uv run pytest tests/mcp_servers/github/test_github_security_validation.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_github_security_validation.py` | 4 | AC-3, AC-8 | `uv run pytest tests/mcp_servers/github/test_github_security_validation.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_service_dispatch.py` | 4 | AC-8 | `uv run pytest tests/mcp_servers/github/test_service_dispatch.py -v` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (unknown keys rejected); Adversarial Verification 2026-12-02; corrected in Step 3 (Shell already rejects unknown keys) | `tests/mcp_servers/github/test_github_mcp_service.py` | 4 | AC-2, AC-8 | `uv run pytest tests/mcp_servers/github/test_github_mcp_service.py -v` | Derived from confirmed evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_github_mcp_service.py` | 4 | AC-2, AC-8 | `uv run pytest tests/mcp_servers/github/test_github_mcp_service.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_service_pull_requests.py` | 4 | AC-8 | `uv run pytest tests/mcp_servers/github/test_service_pull_requests.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_service_file.py` | 4 | AC-8 | `uv run pytest tests/mcp_servers/github/test_service_file.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_service_security.py` | 4 | AC-8 | `uv run pytest tests/mcp_servers/github/test_service_security.py -v` | Confirmed by repository evidence |
| REQ-003 | Adversarial Verification 2026-12-08 (posture entry live); Re-verification 2026-12-09 | `tests/mcp_servers/github/test_github_health_posture.py` | 4 | AC-3, AC-8 | `uv run pytest tests/mcp_servers/github/test_github_health_posture.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_github_health_posture.py` | 4 | AC-3, AC-8 | `uv run pytest tests/mcp_servers/github/test_github_health_posture.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_service_issues.py` | 4 | AC-8 | `uv run pytest tests/mcp_servers/github/test_service_issues.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/github/test_github_write_outcomes.py` | 4 | AC-8 | `uv run pytest tests/mcp_servers/github/test_github_write_outcomes.py -v` | Confirmed by repository evidence |
| REQ-003 | Adversarial Verification 2026-12-08 (posture entry live); Re-verification 2026-12-09 | `tests/shared/test_security_posture_contract.py` | 4 | AC-3 | `uv run pytest tests/shared/test_security_posture_contract.py -v` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/shared/test_security_posture_contract.py` | 4 | AC-3 | `uv run pytest tests/shared/test_security_posture_contract.py -v` | Confirmed by repository evidence |
| REQ-004 | Proposed Realization Approach Step 2; corrected in Step 3 (the helpers are live audit-client wrappers) | `scripts/mcp_servers/file/write_server.py` | 5 | AC-4 | `tests/mcp_servers/file/test_call_tool_validation.py` | Derived from confirmed evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `scripts/mcp_servers/file/write_service.py` | 5 | AC-5 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-004 | Proposed Realization Approach Step 2; corrected in Step 3 (the helpers are live audit-client wrappers) | `scripts/mcp_servers/file/delete_server.py` | 5 | AC-4 | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Derived from confirmed evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `scripts/mcp_servers/file/delete_service.py` | 5 | AC-5 | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `config/file_delete_mcp_server.toml` | 5 | AC-5 | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Confirmed by repository evidence |
| REQ-004 | Proposed Realization Approach Step 2; corrected in Step 3 (the helpers are live audit-client wrappers) | `tests/mcp_servers/file/test_call_tool_validation.py` | 5 | AC-4 | `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py -v` | Derived from confirmed evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/mcp_servers/file/test_call_tool_validation.py` | 5 | AC-4 | `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py -v` | Confirmed by repository evidence |
| REQ-005 | Constraints (current-specification wording); Adversarial Verification 2026-12-07 (docstring and comment hits) | `config/mdq_mcp_server.toml` | 5 | AC-5 | `tests/mcp_servers/mdq/test_mdq_service.py` | Confirmed by repository evidence |
| REQ-008 | Required Changes (update or add tests); Testing Expectations | `tests/agent/test_repl.py` | 5 | AC-8 | `uv run pytest tests/agent/test_repl.py -v` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations (removed-name test); Proposed Realization Approach Step 4 | `tests/audit_store/test_removed_audit_names.py` | 6 | AC-6 | `uv run pytest tests/audit_store/test_removed_audit_names.py -v` | Explicit in issue |
| REQ-007 | Acceptance Criteria (no legacy file after restart); Testing Expectations | `tests/mcp_servers/test_no_legacy_audit_files.py` | 6 | AC-7 | `uv run pytest tests/mcp_servers/test_no_legacy_audit_files.py -v` | Explicit in issue |
| REQ-009 | Documentation Impact; Re-verification 2026-12-09 | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 7 | AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; Re-verification 2026-12-09 | `docs/22_mcp/mcp_04_04_mdq.md` | 7 | AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; Re-verification 2026-12-09 | `docs/22_mcp/mcp_04_05_git.md` | 7 | AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-003 | Adversarial Verification 2026-12-08 (posture entry live); Re-verification 2026-12-09 | `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | 7 | AC-3, AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; Re-verification 2026-12-09 | `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | 7 | AC-3, AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; Re-verification 2026-12-09 | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 7 | AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-004 | Proposed Realization Approach Step 2; corrected in Step 3 (the helpers are live audit-client wrappers) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Derived from confirmed evidence |
| REQ-009 | Documentation Impact; Re-verification 2026-12-09 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 7 | AC-9 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; Re-verification 2026-12-09 | `skills/python-debug-root-cause/workflow.md` | 7 | AC-9 | `uv run python tools/check_skill_size.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-164632 -->
