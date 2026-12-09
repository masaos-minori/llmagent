## Goal
- Emit exactly one typed `mcp_tool_exec` audit event per authenticated `shell_run` call through the shared Audit Client and the exactly-once emission guard, carrying only redacted identifiers and hashes, and make an audit-persistence failure visible to the caller through the typed result contract instead of a counted warning; remove the shell-specific second audit record.

## Priority
High

## Scope
- **In-Scope**: the shell emission path and its redaction — the single emission owned by the call-boundary handler; a policy-only shell redaction module that produces the hashed command value, the hashed argument list, the CWD identifier, and the command identity; `target_type` and `target_id` for a shell event; coverage of every outcome class including the early-rejection paths; propagation of an Audit Writer refusal through the result contract with a new member of the closed `error_code` registry; the intent/completion boundary for shell execution; correlation with the Agent record and the dedup row; replacement of the raw-value tests with typed audit-event tests; documentation of the single path, the redaction rules, the boundary, and the failure outcome.
- **Out-of-Scope**: the Audit Writer, the event contract, IPC, and the shared emission migration; retention, backup, query, and export; deleting audit configuration or writers for the other servers; the deletion of `audit_log_path` from the config layer (the final cutover); changes to the shared `AuditEmission` constructor or to any shared response DTO; application logs, MCP stderr, and session diagnostics; command, environment, CWD, and identity policy (the fail-closed policy plan).
- **Dependencies**: depends on the Shell fail-closed policy plan and the Shell typed outcome contract plan written earlier in this batch, and on the audit event store contract and the emission migration that are already completed; coordinates with the intent-before-dispatch rule (the Agent gate is authoritative) and with the legacy-audit removal cutover, which owns `audit_log_path`; this Plan blocks the Shell sandbox health readiness work.
  - **Depends on**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md` | phase all | the executable allow-list and the fail-closed posture define the identity and the classification this Plan records
  - **Depends on**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` | phase all | the stable error codes and the result-contract carrier that delivers the audit-failure outcome to the caller

## Background
Shell is the tool whose audit fields hold the most sensitive data (raw command text, raw arguments, absolute paths that can contain credentials or personal data) and whose side effects cannot be proven after the fact. The audit system of record is the Audit Writer and `audit.sqlite`; the shell path still keeps a second record of its own, and the values it writes are raw. The shared emission guard and the client are already in place for every server, so what remains is the shell-specific redaction, the coverage of the rejection paths, and the failure posture.

Evidence verified against master in Step 2:
- `scripts/mcp_servers/shell/shell_server.py:198-243` builds the `AuditEmission` guard at call entry and appends once from `finally`, so the disabled-tool and malformed-context paths are already covered; `target` is the raw command truncated to 80 characters and `details` is empty.
- `scripts/mcp_servers/shell/shell_service.py:389-433` appends a second record through the client, called after execution at `scripts/mcp_servers/shell/shell_service.py:526`; its `details` carries raw `cmd`, raw `argv`, raw `cwd`, `uid`, `exit`, `elapsed`, `truncated`. `scripts/mcp_servers/shell/shell_service.py:283` still keeps `_audit_log_path` from the policy, used only by the removed raw-file writer tests.
- The dedicated raw-file writer is already gone, and the application-logger path no longer writes audit JSON, so the issue's remaining problem is the duplicate record and the unredacted values.
- `scripts/mcp_servers/audit.py` provides `hash_query_value()` (16 hex), `path_identifier()`, the exactly-once guard, and `count_and_report()`; `scripts/audit_store/events.py` holds `ERROR_CODES`, which has no member for an audit-persistence failure, and `DETAILS_ALLOW_LIST["mcp_tool_exec"]`, which already allows `cmd`, `argv`, `cwd`, `uid`, `exit`, `elapsed`, `truncated`.

## Problem
Two records exist for one shell call: the call-boundary emission and the service's own append, which breaks exactly-once and is the record that stores raw values. The handler reports an append refusal only through the shared counter, so a call whose record was refused reads as an ordinary result. Shell emits no command identity, `target_type` is empty, and `target_id` is raw command text truncated to 80 characters.

## Reason for Change
The Writer, the event contract, and the emission migration exist, so the shell slice can be closed: privacy-sensitive persisted values, exactly-once enforcement, and an audit-failure result that the caller and the workflow state can see. Priority High.

## Implementation Intent
- One event per authenticated call, appended through the shared client and the exactly-once guard bound to the `shell` server key; no shell-specific writer.
- Redaction at the source: the shell redaction module produces the values that enter the record, so raw command text, raw arguments, absolute CWD, environment values, and secrets never reach `build_event()`.
- Execution facts that the call boundary cannot observe are expressed by the typed terminal outcome and the stable code from the typed outcome contract plan, not by detail keys.
- An Audit Writer refusal is a typed result, not a counted warning: it is delivered on the result contract as its own stable code and never as a plain success.
- Correlation uses the contract fields the request already carries: session id, request id, and the hashed logical call id.

## Requirements
- `REQ-001`: One typed `mcp_tool_exec` event per authenticated shell call, appended through the shared client and the exactly-once guard bound to the `shell` server key.
- `REQ-002`: The emission context is created at authenticated call entry, before the disabled-tool and malformed-context branches, so every path emits.
- `REQ-003`: Redaction at the source: `cmd` and `argv` enter as the 16-hex hash from `hash_query_value()`, and `cwd` as the root-relative identifier from `path_identifier()`; raw command text, raw argument values, absolute CWD, environment values, and secrets never enter `details_json`.
- `REQ-004`: `target_type` is `command` and `target_id` is the allow-listed executable identity or its hash, never raw command text or a truncated command string.
- `REQ-005`: Shell `details_json` carries only `cmd`, `argv`, and `cwd`; policy classification is recorded through the contract fields (`outcome`, `error_code`), not through a detail key.
- `REQ-006`: Every outcome class is audited, including audit disabled, malformed context, validation, authorization, timeout, and unexpected-error paths.
- `REQ-007`: The shell service no longer appends a record: the second writer path is removed and the call-boundary handler owns the single emission.
- `REQ-008`: An Audit Writer refusal is propagated through the result contract as the stable code `audit_unavailable` and is never reported as an ordinary success.
- `REQ-009`: `audit_unavailable` is added to the closed `ERROR_CODES` registry; no shell module defines a local code set.
- `REQ-010`: Shell writes no server-side intent event; the event is the completion record, and the Agent intent gate stays authoritative.
- `REQ-011`: Events correlate by session id, request id, and the hashed logical call id (`idempotency_key_hash`) plus `args_hash`; `operation_id` stays empty for shell events.
- `REQ-012`: `audit_log_path` is not read by the shell execution path; the key itself stays in the config layer until the final cutover.
- `REQ-013`: The raw-value tests are replaced by typed audit-event integration tests.
- `REQ-014`: The shell and audit documentation states the single path, the redaction rules, the intent/completion boundary, and the audit-failure outcome, and does not describe a dedicated shell audit file.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/error_codes.py` | Modify | Add the audit-persistence failure code to the closed `error_code` registry at the vocabulary source, so the shell code is a registry member, not a local spelling | REQ-009, AC-9 | `scripts/shared/error_codes.py:40-90` is the closed union and `scripts/audit_store/events.py:64-67` carries it as the derived reference (`ERROR_CODES: frozenset[str] = SHARED_ERROR_CODES`, asserted by `tests/shared/test_error_codes.py:41`), so the member is added in the source and no value is restated in the contract module; `validate_event()` refuses a code outside it at `scripts/audit_store/events.py:242`; no audit-failure member exists (re-verified against HEAD on 2026-12-09; the recorded revision's union at `events.py:63-100` moved to `shared` through plan shellmcp002 row 35) | `tests/audit_store/test_events.py` | Verified |
| `scripts/mcp_servers/shell/shell_audit_details.py` | Create | New policy-only shell redaction module: the hashed command value, the hashed argument list, the CWD identifier, and the command identity the handler emits | REQ-003, REQ-004, REQ-005, AC-1, AC-2, AC-3 | New file (checked in Step 3). `carry_value()` hashes only path-shaped or URL-shaped strings, so a list value is stored as canonical JSON text and must be hashed by the caller; `scripts/mcp_servers/shell/shell_server.py` is in the `pyproject.toml` coverage omit list, so the logic must live in a measured module | `tests/mcp_servers/shell/test_shell_audit_emission.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Emit the single terminal event with `target_type="command"` and the redacted identity, on every path, and propagate an append refusal through the result contract | REQ-001, REQ-002, REQ-006, REQ-008, REQ-010, REQ-011, AC-3, AC-4, AC-5, AC-8, AC-10, AC-11 | `scripts/mcp_servers/shell/shell_server.py:198-243`: guard built at entry, one `finally` emission, `target` is the raw command truncated to 80, `details={}`, refusal only counted by `count_and_report()` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py` | Verified |
| `scripts/mcp_servers/shell/shell_service.py` | Modify | Remove the second audit record path and the attribute only that path used | REQ-007, REQ-012, AC-6, AC-7 | `scripts/mcp_servers/shell/shell_service.py:389-433` appends a second record, called at `scripts/mcp_servers/shell/shell_service.py:526`; `scripts/mcp_servers/shell/shell_service.py:283` keeps `_audit_log_path` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Verified |
| `tests/mcp_servers/shell/test_shell_audit_emission.py` | Create | Typed audit-event integration tests: each outcome class, each early-rejection path, the secret-leakage check, exactly-once, and the Writer outage | REQ-001, REQ-003, REQ-005, REQ-006, REQ-008, REQ-013, AC-1, AC-2, AC-4, AC-5, AC-8, AC-13 | New file (checked in Step 3). The shared fixture pattern is `tests/conftest.py` (`build_audit_fixture`), already used by `tests/mcp_servers/shell/test_shell_server_endpoints.py:31-47` | itself | Verified |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify | Existing endpoint assertions move from raw values to the redacted values and the single-record shape; add the audit-failure response | REQ-003, REQ-004, REQ-008, AC-2, AC-3, AC-8 | `tests/mcp_servers/shell/test_shell_server_endpoints.py:130-197` asserts one record and the `session_id`/`request_id` order (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Remove the writer tests that assert raw values, with the writer | REQ-007, REQ-013, AC-6, AC-13 | `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331` asserts `details["cmd"] == "ls"`, `details["argv"] == '["ls","-la"]'`, `exit`, `truncated`, and `_audit_log_path` (checked in Step 2) | itself | Verified |
| `tests/audit_store/test_events.py` | Modify | Assert the new code is accepted by the validator and stays inside the closed union | REQ-009, AC-9 | `tests/audit_store/test_events.py:50` iterates `ERROR_CODES` dynamically, so the new member needs an explicit assertion (checked in Step 3) | itself | Verified |
| `tests/integration/test_shell_audit_correlation.py` | Create | Join the shell event with the Agent record and the dedup row through the hashed logical call id, the request id, and the session id | REQ-011, AC-11 | The join rule is `idempotency_key_hash` plus `args_hash` (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:61`); the existing pattern is `tests/agent/test_dedup_audit_correlation.py` (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Shell audit section: one event per call, the redaction rules, the completion-only boundary; remove the dedicated-file and pre-audit-return claims | REQ-014, AC-14 | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92,101,108` still describe `shell_audit.log` and a disabled-tool return before the audit call, which the current handler does not do (checked in Step 2) | N/A: documentation, verified by the documentation checker gate | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Record the shell `target_type` value, the shell redaction rules, the correlation fields, and the audit-failure outcome in the per-server failure policy paragraph | REQ-004, REQ-008, REQ-011, REQ-014, AC-3, AC-8, AC-11, AC-14 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:49,61,65,69,71`: shell is recorded as storing the command truncated to 80 characters and returns a disabled-tool rejection before the audit call (checked in Step 2) | N/A: documentation, verified by the documentation checker gate | Verified |
| `docs/41_db/db_10_audit_store.md` | Modify | Record `audit_unavailable` as a member of the closed `error_code` vocabulary and state which condition it and `audit_persist_failed` each answer | REQ-009, REQ-014, AC-9, AC-14 | `docs/41_db/db_10_audit_store.md:93,98-101` states the closed vocabularies are the union of the values the live emitters produce (re-verified against HEAD on 2026-12-07) | N/A: documentation, verified by the documentation checker gate | Verified |
| `scripts/mcp_servers/shell/shell_error_codes.py` | Modify | Record `audit_unavailable` as a member of the shell subset, with the constant the call boundary reads when it reports the refusal | REQ-008, REQ-009, AC-9 | `scripts/mcp_servers/shell/shell_error_codes.py:28-41` holds the constants and `:47-64` the shell subset, and `tests/mcp_servers/shell/test_shell_error_codes.py:70-91` compares that subset with a literal set, so a new member changes the assertion (checked against HEAD on 2026-12-09; owner decision of 2026-12-09, recorded in the Blocker Log) | `tests/mcp_servers/shell/test_shell_error_codes.py` | Verified |
| `tests/mcp_servers/shell/test_shell_error_codes.py` | Modify | Add the new member to the closed-shell-set assertion | REQ-009, AC-9 | `test_shell_set_is_closed` at `tests/mcp_servers/shell/test_shell_error_codes.py:70-91` compares `SHELL_DOMAIN_ERROR_CODES` with a literal `frozenset` (checked against HEAD on 2026-12-09) | itself | Verified |
| `scripts/mcp_servers/shell/shell_outcome_mapping.py` | Modify | Give the call-boundary refusal code a row in `CODE_OUTCOME`, so the write outcome the refusal response carries is decided by the table rather than by the handler | REQ-006, REQ-008, AC-8 | `CODE_OUTCOME` at `scripts/mcp_servers/shell/shell_outcome_mapping.py:69` has one entry (`AUDIT_PERSIST_FAILED` → `APPLIED_AUDIT_FAILED`) and `map_process_result()` reads it at `:124` before the termination-kind fallback, so a code the call boundary records has no row and falls back to the kind row. A refusal at append time is a failure after the process result, so the same outcome the persist-failure entry states applies to it (checked against HEAD on 2026-12-09; owner decision of 2026-12-09, recorded in the Blocker Log) | `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | Verified |
| `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | Modify | Add the case that the refusal code resolves through the table, not through the fallback | REQ-006, REQ-008, AC-8 | `test_the_caller_recorded_code_is_read_before_the_table` at `tests/mcp_servers/shell/test_shell_outcome_mapping.py:108-118` asserts the existing entry and `test_the_code_a_caller_records_outside_the_table_falls_back_to_the_kind` at `:119-131` asserts the fallback, so a new table row needs its own case (checked against HEAD on 2026-12-09) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/audit.py` | The shared helpers the redaction module calls (`hash_query_value()`, `path_identifier()`) and the exactly-once guard; 16 importing modules, so it is not modified here | REQ-001, REQ-003 |
| `scripts/audit_store/ddl.py` | Confirms `error_code` is a contract vocabulary, not a persisted CHECK constraint, so no schema change is needed | REQ-009 |
| `scripts/shared/write_outcome.py` | `AUDIT_PHASES` intent/completion vocabulary and `NO_AUTO_RETRY_OUTCOMES`; the vocabulary is not extended by this Plan | REQ-010 |
| `scripts/shared/transport_dto.py` | The response DTO that carries `error_type` to the caller | REQ-008 |
| `scripts/mcp_servers/dedup_gate.py` | `DispatchResult` has no details field, which is why redaction stays at the call boundary instead of crossing the dispatcher | REQ-005 |
| `scripts/mcp_servers/shell/shell_models.py` | `audit_log_path` stays as an inert config key until the final cutover | REQ-012 |
| `scripts/shared/protocols/shell.py` | The protocol field the cutover will remove; this Plan does not touch it | REQ-012 |
| `config/shell_mcp_server.toml` | The retained key and the executable allow-list that defines the identity | REQ-004, REQ-012 |
| `tests/shared/protocols/test_shell_policy.py` | Pins the retained `audit_log_path` field; must keep passing | REQ-012 |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Builds `ShellPolicy` and `ShellConfig` with `audit_log_path`; must keep passing | REQ-012 |
| `tests/mcp_servers/test_audit_redaction.py` | The existing shared redaction and exactly-once tests, which must keep passing unchanged | REQ-001, REQ-003 |
| `tests/agent/test_dedup_audit_correlation.py` | The correlation-test shape this Plan follows for the shell join | REQ-011 |
| `pyproject.toml` | The coverage omit list that excludes `scripts/mcp_servers/shell/shell_server.py`, which is why the redaction logic lives in a measured module | REQ-003 |

## Acceptance Criteria
- `AC-1`: A persisted shell event's `details_json` contains only `cmd`, `argv`, and `cwd`, and no raw command text, raw argument value, absolute CWD, environment value, or secret appears in the record (`REQ-003`, `REQ-005`).
- `AC-2`: A test places a secret-shaped value in the command, the arguments, and the CWD and shows the persisted values are hashes, not the input text (`REQ-003`).
- `AC-3`: `target_type` is `command` and `target_id` is the allow-listed executable identity or the 16-hex hash, never the raw command string (`REQ-004`).
- `AC-4`: Exactly one record exists per authenticated call, and an attempt to append a second one is refused by the guard (`REQ-001`, `REQ-007`).
- `AC-5`: Each outcome class produces one event, and the disabled-tool, malformed-context, validation, authorization, timeout, and unexpected-error paths are each covered by a test (`REQ-006`).
- `AC-6`: No shell code path appends a record other than the call-boundary emission, and no shell test asserts raw detail values (`REQ-007`, `REQ-013`).
- `AC-7`: `audit_log_path` is still present in the configuration layer and is not read by the shell execution path (`REQ-012`).
- `AC-8`: When the append is refused, the caller receives the stable code `audit_unavailable` on the result contract with `is_error` true, and the execution outcome is not reported as a plain success (`REQ-008`).
- `AC-9`: `audit_unavailable` is a member of the closed registry and the validator accepts it (`REQ-009`).
- `AC-10`: The shell server writes only the completion event; no shell-side intent event exists (`REQ-010`).
- `AC-11`: The shell event joins with the Agent record and the dedup row through `idempotency_key_hash` and `args_hash`, and carries the same session id and request id (`REQ-011`).
- `AC-12`: Shell `details_json` keys stay inside `DETAILS_ALLOW_LIST["mcp_tool_exec"]` and the event stays below `MAX_EVENT_BYTES` (`REQ-003`).
- `AC-13`: The replaced raw-log tests are gone, the typed tests pass, and the full validation sequence in `rules/toolchain.md` passes for the diff (`REQ-013`).
- `AC-14`: The three documentation targets describe the single path, the redaction rules, the boundary, and the failure outcome, and no current documentation describes a dedicated shell audit file (`REQ-014`).

## Tests
- Typed audit-event integration tests for each outcome class and each early-rejection path (`REQ-006`, `AC-5`).
- A secret-leakage test over the persisted event: command, arguments, and CWD carry secret-shaped values and the record holds hashes only (`REQ-003`, `AC-2`).
- An exactly-once test that proves the service no longer appends and the guard refuses a second emission (`REQ-001`, `REQ-007`, `AC-4`).
- A Writer-outage test in which the call reports `audit_unavailable` rather than a plain result (`REQ-008`, `AC-8`).
- A correlation test joining the shell, Agent, and dedup records (`REQ-011`, `AC-11`).
- Registry test asserting the new code is inside the closed union and accepted by the validator (`REQ-009`, `AC-9`).
- Existing tests that must keep passing unchanged: `tests/mcp_servers/test_audit_redaction.py`, `tests/shared/protocols/test_shell_policy.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` (`REQ-012`).
- Baselines measured in Step 5: `uv run pytest tests/mcp_servers/shell -q` = 147 passed; `tests/mcp_servers/shell` + `tests/audit_store/test_events.py` + `tests/mcp_servers/test_audit_redaction.py` = 211 passed. Re-measured at batch execution on 2026-12-09: 253 passed and 321 passed for the same two commands, so the 147/211 figures are the plan-time state and the batch compares against the count measured at the start of each cycle.
- Batch-close run on 2026-12-09: the marker-filtered suite measured 18484 passed, 4 skipped, and 1 failed, and the failure is the baselined entry in `tools/known_test_failures_baseline.txt` (`tests/mcp_servers/cicd/test_mcp_server_health_status.py::TestRagPipelineServerHealth::test_degraded_when_embed_url_not_configured`, owned by `issues/20261208-172433_raghealth001_health-test-ambient-config.md`), reproduced at HEAD before this batch's changes. The excluded-marker run measured 128 passed and 2 skipped. Diff coverage over the batch was 93 percent against the 90 gate, with 2 lines missing in `scripts/mcp_servers/shell/shell_audit_details.py`. `bandit -ll` reports one pre-existing finding at `scripts/db/episodic_retention.py:207`, outside this batch's diff.

## Documentation Impact
Documentation must be updated for three scopes, per `docs/00_index.md`'s "Document References by Task":
- MCP server spec: the shell server's audit subsection — single path, redaction rules, completion-only boundary (`REQ-014`, `AC-14`; `REQ-004`, `REQ-005`).
- Audit logging and errors: the `target_type` value for shell, the shell redaction rules, the correlation fields, and the per-server audit-write failure policy for shell (`REQ-004`, `REQ-008`, `REQ-011`, `REQ-014`).
- DB layer spec (audit store): the closed `error_code` vocabulary gains `audit_unavailable` (`REQ-009`, `REQ-014`).
Stale claims to correct are listed per row in `Implementation Target Files`; Needs Confirmation markers are recorded only in this Plan's Unknowns.

## Assumptions
- Owner decisions recorded for this cycle (2026-12-07): detail key names `cmd`, `argv`, `cwd` are retained and only their values change; values use `hash_query_value()` (16 hex); `target_type` is `command` with an executable identity or hash as `target_id`; `operation_id` stays empty for shell events and correlation joins on `idempotency_key_hash` plus `args_hash`; `audit_log_path` deletion is left to the final cutover; shell writes no server-side intent event.
- Execution facts the call boundary cannot observe (`uid`, `exit`, `elapsed`, `truncated`) are not detail values for shell events; they are expressed by the typed terminal outcome and the stable code from the typed outcome contract plan. The allow-list entries stay for other emitters.
- Early rejection paths already emit: the handler's single `finally` covers the disabled-tool and malformed-context returns, so the issue's open question on that point is resolved as already covered.
- `error_code` is validated by the contract module, not by a persisted CHECK constraint, so adding a member needs no schema or migration work.
- The shell server process is not running (port 8009 is not listening) and no database lock was checked because `fuser` is unavailable beyond `eventbus.sqlite`.
- Step 8b overlap judgments (`--stage post-freeze`, 7 findings naming this Plan), all
  compatible, none conflicting, so the section stays `Frozen`:
  - `scripts/audit_store/events.py`: the typed outcome contract plan registers the shell codes and this Plan adds
    one more member to the same closed union; additive on the same row, no reordering, so the two designs do not
    contradict each other. Sequencing dependency, already recorded as a `Depends on` bullet.
  - `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_service.py`,
    `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`:
    the fail-closed policy plan changes the input form and the allow-list, the typed outcome contract plan changes
    the response construction, and this Plan changes the emission placement and the detail values; each change is in
    a different part of the same files, and the three test rows assert different assertion targets. Compatible, and the
    execution order is the memo order, which the `Depends on` bullets record.
  - `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`: the intent-before-dispatch plan owns the intent/completion
    flow paragraph and the outcome vocabulary; this Plan owns the shell-specific statements in the same document.
    Compatible, with one wording condition the documentation step must satisfy: the flow paragraph states the pair as
    written by the Agent bridge, so the shell paragraph must say the shell contributes only the completion record and
    that its intent record is the Agent-side one, which is the same rule that plan records, not an exception to it.
  - `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`: the intent-before-dispatch plan corrects the File delete
    reference and its line numbers; this Plan rewrites the shell audit subsection. Different sections, compatible.
- `phase` is an allow-listed `mcp_tool_exec` detail key used to tell an intent/completion pair apart; shell emits one
  record, so the key is absent from shell events, which does not contradict the shared rule.
- The wire flag `is_error` keeps the meaning the typed outcome contract plan gives it (handler exception or dispatcher
  failure), and an append refusal at the call boundary is a handler-level failure, so `AC-8` states `is_error` true for
  the audit-failure response without contradicting that plan's rule that a completed shell failure keeps the flag
  false; `outcome` is still derived from the code by that plan's shared rule.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `audit_log_path` is removed in this Plan or in the final cutover | No Plan exists for the final cutover issue, so its row list cannot be compared with this Plan's rows | Owner decision of 2026-12-07: this Plan stops the second writer and leaves the key to the cutover; recheck when that Plan is generated | False |
| UNK-02 | Whether early rejection paths skip the record | Resolved by the trace of `scripts/mcp_servers/shell/shell_server.py:198-243` in Step 2 | No further evidence needed; recorded in Assumptions | False |
| UNK-03 | The shell intent and completion boundary | Resolved by the Agent-level rule in the intent-before-dispatch issue and the owner decision of 2026-12-07 | Completion-only emission; no shell-side intent event | False |
| UNK-04 | The CWD identifier format (relative path versus hash) | Resolved: `path_identifier()` returns the root-relative identifier inside an authorized root and the 16-hex hash otherwise | No further evidence needed | False |
| UNK-05 | Whether the closed `ERROR_CODES` comment "enumerated from live emitters on 2026-12-03" must be re-dated when a new member is added | The repository convention for re-dating a frozen-union comment is not stated in `rules/coding.md` | Follow the comment convention already used for the registered codes (`scripts/audit_store/events.py:63-100` names its registering plan rows); confirm at implementation time | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_audit_details.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | 6 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_service.py` | Modify | Medium | 2 | High (91% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_audit_emission.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_events.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_shell_audit_correlation.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (12 target rows; a change to a closed shared vocabulary with cross-layer consumers, a
cross-boundary change between the call-boundary handler and the service, and documentation owned by other Plans).

Architecture analysis: `uv run lint-imports` reports 10 kept contracts at `fd68e9602`. The new module sits inside
the shell layer and may import `scripts/mcp_servers/audit.py` and `scripts/shared/` only; the contract
`audit_store must not import from agent, mcp_servers, rag, db` and `shared must not import from agent, mcp_servers,
rag, or db` are what keep it that way, so the redaction module cannot be moved into `audit_store`. `grimp` direct
importers at the recorded revision: `scripts/mcp_servers/audit.py` 16, `scripts/audit_store/events.py` 5,
`scripts/mcp_servers/shell/shell_service.py` 1, `scripts/mcp_servers/shell/shell_models.py` 2,
`scripts/shared/protocols/shell.py` 2. The registry row is Medium because a closed vocabulary read by five modules
gains a member; the shell rows are Low because the change stays inside the shell layer.

Consumer scan (`tools/scan_change_consumers.py`, candidates only, testmon state `used`): `ERROR_CODES` has 7
`scripts/` candidates, 6 test candidates, 4 documentation lines, and 15 ADR citations. No candidate pins the union
contents; `tests/audit_store/test_events.py:50` iterates it dynamically and
`tests/integration/test_audit_emission_migration.py:161` asserts membership, so an added member is additive. The
`_write_audit_log` seed's other candidates are the file servers' own writers, which this Plan does not touch.
`audit_log_path` has no defining Python module, so its consumers are the configuration layer rows listed in
`Reference Files`.

Predictable fallout check:
- Module size: every `scripts/` target is below the 32768 B gate (`rules/tool-gates.md` `check_module_size.py`,
  `ALL OK` at the recorded revision). Measured sizes: `scripts/audit_store/events.py` 12268 B,
  `scripts/mcp_servers/shell/shell_server.py` 11700 B, `scripts/mcp_servers/shell/shell_service.py` 22165 B, so the
  smallest headroom is 10603 B and no split row is needed for the expected growth.
- Cyclomatic complexity (radon, target scope): `scripts/audit_store/events.py` max 13 (C, `validate_event`),
  `scripts/mcp_servers/shell/shell_service.py` max 22 (D, `_validate_arg_shape`; the deleted `_write_audit_log` is
  grade A), `scripts/mcp_servers/shell/shell_server.py` max 5 (A, `call_tool`). Only the handler grows, by one
  emission helper; the new redaction module is expected to stay grade A.
- Dead code (vulture, `--min-confidence 80` over the target modules): one existing finding,
  `scripts/mcp_servers/shell/shell_server.py:113 unused variable 'tool_name'` in `_shell_tool_availability()`, which
  is not this Plan's scope; deleting the second writer removes `ShellService._write_audit_log` from the scan, so no
  new finding is expected.
- Security baseline: `uv run bandit -r scripts/mcp_servers/shell -c pyproject.toml` reports one Low finding
  (`B404 subprocess import`, `scripts/mcp_servers/shell/shell_service.py:55`); the CI gate runs `-ll`, so nothing
  blocks. `pip-audit` was not run: no dependency change is planned.
- Pinned values that move: `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331` asserts raw detail values and
  `_audit_log_path`, and is removed with the writer; `tests/shared/protocols/test_shell_policy.py` and
  `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:108` pin the retained `audit_log_path` field and must
  keep passing; `tests/audit_store/test_events.py:50` reads the registry dynamically and needs the explicit assertion.
- Tool inventory: no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is `not affected`.
- Generated blocks: `uv run python tools/generate_reference_table.py --check` reports no drift, and none of the three
  documentation targets contains a generated block, so the Plan edits source Markdown only.
- Skill size: no covered instruction file (`skills/`, `rules/`, `prompts/`, `templates/`, `routing.md`, `AGENTS.md`,
  `CLAUDE.md`) gains text → `not affected`.

Operational dependency inspection: port 8009 (shell-mcp, `config/agent.toml`) is not listening, so no process holds
the service. `/opt/llm/audit.sqlite` is not present, so no audit-store lock or migration state is involved;
`/opt/llm/db/eventbus.sqlite` is held by pid 2733253 (python, 4 days), which this Plan does not open. `fuser` is
unavailable on this host. The shell `/health` endpoint has no audit-writable check, so the failure posture this Plan
adds is reported on the result contract, not on health; that stays with the sandbox health readiness work.

Historical analysis: `Churn (30d)` and `Bus Factor` per target row are printed by `tools/fill_affected_areas.py` in
the `Affected areas` table. The highest-churn targets are `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (11)
and `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (8), both single-author. `git log --since=30.days -S
'_write_audit_log' -- scripts/mcp_servers/shell/shell_service.py` names `80e35a511 feat(audit): route audit emission
through the contract client`, the commit that replaced the raw-file writer with a client append and left the duplicate
record this Plan removes, so no earlier regression commit is involved.

- **Redaction at the source, not at the store.** `carry_value()` hashes a detail value only when it is path-shaped or URL-shaped, so a list value such as `argv` is stored as canonical JSON text and keeps its raw content. The shell redaction module hashes the command and the argument list before `build_event()`, which is the only way the contract's requirement can hold for shell.
- **Key names retained, values changed.** `cmd`, `argv`, and `cwd` stay the allow-listed key names so the registry, the documentation rules, and the existing helper tests are unchanged; the assertion targets move to the hash values. Detail keys are limited to these three for shell events, because `uid`, `exit`, `elapsed`, and `truncated` are execution facts the call boundary does not observe, and the typed terminal outcome plus the stable code carry that information instead.
- **Identity fields.** `target_type` is `command` (the kind of object the operation acts on) and `target_id` is the allow-listed executable name when the requested executable is in the allow-list, otherwise the 16-hex hash. Policy classification is expressed by `outcome` (`ok`, `rejected`) and `error_code`, so no detail key is needed for it.
- **No shared DTO change.** `DispatchResult` carries no details field, and adding one would reach all eight servers and the transport parsing tests. Redaction therefore stays at the call boundary, where the request arguments and the policy are already available, and the redaction module takes them as parameters instead of reading configuration.
- **The module is measured.** `scripts/mcp_servers/shell/shell_server.py` is in the `pyproject.toml` coverage omit list as an HTTP entry point, so the redaction logic lives in `scripts/mcp_servers/shell/shell_audit_details.py`, which the coverage gate can measure.
- **Single emission.** The handler owns the one emission; the service returns no record of its own. The guard already refuses a second append with a warning, so exactly-once depends on there being one writer.
- **Failure propagation.** The emission is performed before the response is built, on every path, through one helper, so a refused append becomes the typed code `audit_unavailable` on the result contract with `is_error` true, while the execution outcome stays on the structured outcome field, derived from the code by the rule the typed outcome contract plan establishes. The wire flag is true here because an append refusal is a handler-level failure, which is the meaning that plan keeps for it, so this Plan does not add a case where a completed shell failure reports the flag true. `count_and_report()` remains the shared counter for the reported failure, but a refusal is no longer the only thing the caller can see. No new write-outcome member is added: the vocabulary from the typed outcome contract plan is reused, and the code is the carrier.
- **Boundary.** Shell emits the completion event only. The Agent-side intent gate is the authoritative intent record, so a shell-side intent event would duplicate it.
- **Correlation.** `operation_id` stays empty: the guard has no operation identifier parameter, and shell has no two-phase operation to group, so the documented join uses `idempotency_key_hash` and `args_hash` plus session id and request id. Changing the guard would touch all server call sites.
- **Persisted schema check**: not applicable — `error_code` is validated by the contract module and the DDL has no CHECK constraint on it, so no migration is involved.

## Implementation steps
1. **Phase 1: Registry**
   - [ ] Add `audit_unavailable` to the closed `ERROR_CODES` union with the registering comment, in the vocabulary source rather than restating it in the contract module (REQ-009; `scripts/shared/error_codes.py`)
   - [ ] Record the member in the shell subset the call boundary reports from, with the constant the handler reads (REQ-008, REQ-009; `scripts/mcp_servers/shell/shell_error_codes.py`, asserted by `tests/mcp_servers/shell/test_shell_error_codes.py`)
2. **Phase 2: Shell redaction module**
   - [ ] Create the policy-only module that returns the hashed command value, the hashed argument list, the CWD identifier, and the executable identity, taking the allowed roots and the allow-list as parameters and using the shared helpers (REQ-003, REQ-004, REQ-005; `scripts/mcp_servers/shell/shell_audit_details.py`)
   - [ ] Keep the module free of configuration reads and of any record shape (REQ-003, REQ-005; `scripts/mcp_servers/shell/shell_audit_details.py`)
3. **Phase 3: Call-boundary emission**
   - [ ] Build the emission guard at call entry with `target_type="command"`, emit through the redacted identity and detail values, and route every return path through one emission helper so the disabled-tool and malformed-context paths keep their coverage (REQ-001, REQ-002, REQ-004, REQ-006, REQ-011; `scripts/mcp_servers/shell/shell_server.py`)
   - [ ] Map a refused append to `audit_unavailable` on the response with `is_error` true while preserving the execution outcome, instead of only counting it (REQ-008; `scripts/mcp_servers/shell/shell_server.py`)
   - [ ] Decide the write outcome the refusal response carries through the table by giving the refusal code a `CODE_OUTCOME` row, so the handler reads the table instead of deciding the outcome at the boundary (REQ-006, REQ-008, AC-8; `scripts/mcp_servers/shell/shell_outcome_mapping.py`, asserted by `tests/mcp_servers/shell/test_shell_outcome_mapping.py`)
   - [ ] Do not write a shell-side intent event; the completion event is the only shell record (REQ-010; `scripts/mcp_servers/shell/shell_server.py`)
4. **Phase 4: Remove the second writer**
   - [ ] Delete the service's own append path and the `_audit_log_path` attribute it used; leave the configuration key to the final cutover (REQ-007, REQ-012; `scripts/mcp_servers/shell/shell_service.py`)
5. **Phase 5: Tests**
   - [ ] Add the typed integration tests for each outcome class, each early-rejection path, the secret-leakage check, exactly-once, and the Writer outage (REQ-001, REQ-003, REQ-005, REQ-006, REQ-008, REQ-013; `tests/mcp_servers/shell/test_shell_audit_emission.py`)
   - [ ] Move the endpoint assertions to the redacted values and the single-record shape, and assert the audit-failure response (REQ-003, REQ-004, REQ-008; `tests/mcp_servers/shell/test_shell_server_endpoints.py`)
   - [ ] Remove the raw-value writer tests that asserted the deleted path (REQ-007, REQ-013; `tests/mcp_servers/shell/test_shell_mcp_service.py`)
   - [ ] Assert the new code is accepted and remains inside the closed union (REQ-009; `tests/audit_store/test_events.py`)
   - [ ] Add the correlation test joining the shell, Agent, and dedup records (REQ-011; `tests/integration/test_shell_audit_correlation.py`)
6. **Phase 6: Documentation**
   - [ ] Update the shell audit section for the single path, the redaction rules, and the completion-only boundary, and remove the dedicated-file and pre-audit-return claims (REQ-014; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`)
   - [ ] Update the `target_type` value, the shell redaction rules, the correlation fields, and the per-server audit-write failure policy paragraph, and state the shell boundary as the same rule the intent-before-dispatch plan records for the Agent bridge — shell contributes only the completion record, and the intent record for a shell call is the Agent-side one (REQ-004, REQ-008, REQ-011, REQ-014; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
   - [ ] Record `audit_unavailable` in the closed `error_code` vocabulary statement (REQ-009, REQ-014; `docs/41_db/db_10_audit_store.md`)
7. **Phase 7: Deployment and verification**
   - [ ] Run the full validation sequence in `rules/toolchain.md` (format, lint, type, architecture, security, test, coverage) and `uv run lint-imports` for the new module, and confirm `uv run python tools/run_validation_gates.py` passes after `git add -N` for each new file (REQ-013; `scripts/mcp_servers/shell/shell_audit_details.py`)
   - [ ] Confirm no `cp` line is needed because the changed rows are rsynced and the retained configuration key is unchanged; restart the shell-mcp service and verify the deployed `scripts/mcp_servers/shell/shell_audit_details.py` is current (REQ-012, REQ-013; a deployment check that changes no file)

### Release units
**Unit**: single shell emission | **Phases**: 3, 4 | **Reason**: the exactly-once test fails while the service still appends its own record, so the handler emission and the writer removal cannot be validated separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/events.py` | Unit: validator accepts the new code | `uv run pytest tests/audit_store/test_events.py -q`, `uv run ruff check`, `uv run mypy` | Pass; the new member is asserted explicitly and the dynamic iteration test still passes |
| `scripts/mcp_servers/shell/shell_audit_details.py` | Unit: hash values, executable identity, root-relative CWD identifier, no raw value passes through | `uv run pytest tests/mcp_servers/shell/test_shell_audit_emission.py -q` | Pass; every returned value is a hash or a root-relative identifier |
| `scripts/mcp_servers/shell/shell_server.py` | Integration: one record per call, `target_type`, `target_id`, audit-failure response | `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` | Pass; the file is coverage-omitted, so the diff-cover gate reads the redaction module instead |
| `scripts/mcp_servers/shell/shell_service.py` | Integration: no second record, deleted path has no callers | `uv run pytest tests/mcp_servers/shell -q`, `uv run vulture scripts/mcp_servers/shell --min-confidence 80` | Pass; the baseline is 147 passed, so the new count must not drop below it minus the removed tests; no unused-import finding for `os` |
| `tests/mcp_servers/shell/test_shell_audit_emission.py` | Integration: outcome classes, early rejection, secret leakage, exactly-once, Writer outage | `uv run pytest tests/mcp_servers/shell/test_shell_audit_emission.py -q` | Pass; each case names the requirement ID |
| `tests/integration/test_shell_audit_correlation.py` | Integration: shell, Agent, and dedup records join | `uv run pytest tests/integration/test_shell_audit_correlation.py -q` | Pass; the join uses `idempotency_key_hash` and `args_hash` |
| Documentation targets | Document checker gate on the changed docs | `git add -N <path>` then `uv run python tools/run_validation_gates.py` | Pass; no stale claim and no unregistered Needs Confirmation marker |
| Architecture contract | Import direction for the new module | `uv run lint-imports` | Pass; `mcp_servers` does not gain an import from a lower layer and `audit_store` gains no import of `mcp_servers` |
| Coverage | Diff-scoped coverage | `uv run pytest --cov` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Pass; baselines: `scripts/mcp_servers/shell/shell_service.py` 91.4%, `scripts/mcp_servers/audit.py` 98.9%, `scripts/audit_store/events.py` 100%, `scripts/mcp_servers/shell/shell_models.py` 100%, `scripts/audit_store/client.py` 97.6% |
| Security | Static security scan over the changed shell files | `uv run bandit -r scripts/mcp_servers/shell/ -c pyproject.toml` | No new finding; the existing B404 `subprocess` import finding keeps its reviewed allowlist entry |
| Complexity | `radon cc` on the changed modules | `uv run radon cc scripts/mcp_servers/shell/shell_audit_details.py -s` | Every block stays grade A |

## Risks
- **Risk**: a raw value can still reach `details_json` through `detail_value()`, which serializes a structured value as canonical JSON and hashes only path-shaped or URL-shaped strings → **Mitigation**: the redaction module hashes the command and the argument list at the source, and the secret-leakage test asserts the persisted values are hashes.
- **Risk**: moving the emission out of `finally` can lose coverage of an exception raised inside the handler → **Mitigation**: one emission helper is called on every path including the exception path, and an integration test raises inside the handler to prove the record is still appended.
- **Risk**: dropping `uid`, `exit`, `elapsed`, and `truncated` from shell events removes observability the raw-log tests asserted → **Mitigation**: the typed terminal outcome and the stable code carry the execution fact, and the documentation records the change; the allow-list entries stay for other emitters.
- **Risk**: adding a member to a frozen union can break a consumer that pins its exact contents → **Mitigation**: the consumer scan found no test pinning `ERROR_CODES` contents (`tests/audit_store/test_events.py:50` iterates dynamically), and the new member is asserted explicitly.
- **Risk**: `audit_log_path` stays in the configuration while the shell execution path no longer reads it, which reads as an inconsistency until the cutover lands → **Mitigation**: the Unknown records the ownership, the docs do not describe a dedicated file, and the final cutover performs the single removed-name check.
- **Risk**: `scripts/mcp_servers/shell/shell_server.py` is excluded from coverage, so emission behavior is only visible through integration tests → **Mitigation**: all testable logic sits in the measured redaction module; the handler is covered by endpoint integration tests.
- **Risk**: high churn on the documentation targets (8 and 11 commits in the last 30 days) and single-author ownership → **Mitigation**: change only the audit subsections, and run the documentation checker gate on the diff.
- **Risk**: the shell service process is not running and database locks were not verified beyond `eventbus.sqlite` (`fuser` unavailable) → **Mitigation**: confirm no shell-mcp process holds the audit store before restarting the service in Phase 7.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Registry: `audit_unavailable` in `ERROR_CODES` | Completed | — | — | Rows 1, 13, 14. Row 1 executed by procedure 01 in scripts/shared/error_codes.py, the vocabulary source, after the row file path was corrected against HEAD on 2026-12-09. Row 13 executed by procedure 13 with row 14 as its companion. Blocker resolved by the owner decision of 2026-12-09. |
| 2 | Shell redaction module | Completed | — | — | Row 2 executed by procedure 02: module created with the four pure functions, citations re-verified against HEAD on 2026-12-09, and the pass-through rule narrowed to the 16-hex identifier form. No test written in this cycle because plan row 5 has its own procedure document. |
| 3 | Call-boundary emission and failure propagation | Completed | — | — | Row 3 executed by procedure 03 on 2026-12-09: kind and redacted values on every return path, one emission helper, and the refusal reported through the result contract using the row 15 `CODE_OUTCOME` entry. Companion row 6 assertions added in `tests/mcp_servers/shell/test_shell_server_endpoints.py` (15 passed). |
| 4 | Remove the second writer | Completed | — | — | Row 4 executed by procedure 04 on 2026-12-09: the method, its call site, the `_audit_log_path` assignment, and the import names that became unused are removed, and the call site forwards the mapping result. Companion row 7 deletes the two writer test classes and corrects the three tests that asserted the record the deleted writer produced. `tests/mcp_servers/shell` measures 247 passed, the measured 253 minus the six removed tests. |
| 5 | Typed audit-event tests | Completed | 2026-12-09 | 2026-12-09 | rows 5, 6, 7, 8, 9. Rows 6, 7, and 8 landed with procedures 03, 04, and 01. Row 5 landed on 2026-12-09 by procedure 05: 15 cases over the call boundary (7 outcome classes, 4 redaction, 2 exactly-once, 2 Writer outage), 15 passed, and `tests/mcp_servers/shell` measures 262, the 247 measured at the start of that cycle plus the 15. Row 9 landed on 2026-12-09 by procedure 09: 4 cases asserting the join that holds, 4 passed; the `args_hash` divergence is recorded in that procedure's Blocker Log. |
| 6 | Documentation | Completed | 2026-12-09 | 2026-12-09 | rows 10, 11, 12. Executed by procedures 10, 11, 12 on 2026-12-09. Each procedure was re-verified against HEAD first and its stale line positions were corrected before the edit (plan positions shifted). Row 10 rewrote the shell audit statements at `:92`, `:105`, `:124`; row 11 the field rows `:48` and `:49`, the correlation paragraph `:61`, the redaction paragraph `:69`, the exactly-once paragraph `:71-73`, and the failure-policy paragraph `:75`; row 12 the `error_code` field row `:91` and the vocabulary statement `:96-104`. Two further stale claims were corrected with the paragraph they sit in: the git-mcp disabled-tool claim, contradicted by `scripts/mcp_servers/git/git_server.py:301-335`, and the claim that validation of `error_code` was already stated in the audit store document. Row 11 states which condition `audit_unavailable` and `audit_persist_failed` each answer per the owner decision of 2026-12-09, and states the shell join on `idempotency_key_hash` plus `session_id` and `request_id` because a server-side record carries no `args_hash` value (finding recorded in procedure 09's Blocker Log). |
| 7 | Deployment and verification | Pending | — | — | rsynced, no `cp` line |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The same condition has two names across this batch: this Plan registers `audit_unavailable` for a Writer that cannot be reached at append time, while the archived typed outcome contract Plan registers `audit_persist_failed` for a refused persist. Both are additive members of the same closed union and the Step 8b judgment recorded them compatible, but the documentation row that lists the codes must state which condition each name answers before the vocabulary is read as one. Needs owner confirmation. | Yes | 2026-12-09 |
| 3 | The write outcome the audit-failure response carries was undecided: `CODE_OUTCOME` at `scripts/mcp_servers/shell/shell_outcome_mapping.py:69` had only the `audit_persist_failed` entry, so a code the call boundary records for a refused append fell through to the termination-kind fallback, and the mapping module is the only place a terminal state is decided. Owner decision of 2026-12-09: the refusal code gets its own table row with the same outcome, which added rows 15 and 16 to the frozen table. | Yes | 2026-12-09 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261207-174147_01_scripts_audit_store_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-174147_02_scripts_mcp_servers_shell_shell_audit_details.py.md | 2,7 | Procedure | Completed | — | — |
| implementations/20261207-174147_03_scripts_mcp_servers_shell_shell_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-174147_04_scripts_mcp_servers_shell_shell_service.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-174147_05_tests_mcp_servers_shell_test_shell_audit_emission.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-174147_09_tests_integration_test_shell_audit_correlation.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-174147_10_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261207-174147_11_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261207-174147_12_docs_41_db_db_10_audit_store.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261209-101901_13_scripts_mcp_servers_shell_shell_error_codes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-101901_15_scripts_mcp_servers_shell_shell_outcome_mapping.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-091718
- **Evidence revision**: f2606be795e416905af5b1a21d9009bee644ef88
- **Related target files**: `scripts/audit_store/events.py`, `scripts/mcp_servers/shell/shell_audit_details.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_service.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`, `tests/audit_store/test_events.py`, `tests/integration/test_shell_audit_correlation.py`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/41_db/db_10_audit_store.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-009 | Issue Implementation Intent (typed outcome carried through the result contract); owner decision of 2026-12-07 (add a member to `ERROR_CODES`); repository evidence `scripts/audit_store/events.py:63-100` has no audit-failure member | `scripts/audit_store/events.py` | 1 | AC-9 | `tests/audit_store/test_events.py` | Derived from confirmed evidence |
| REQ-003 | Issue Implementation Intent and Constraints (redaction at the source, no raw values); repository evidence `scripts/audit_store/events.py:291-320` (`carry_value()` hashes only path-shaped or URL-shaped strings) and `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331` asserting raw values | `scripts/mcp_servers/shell/shell_audit_details.py` | 2, 7 | AC-1, AC-2, AC-3 | `tests/mcp_servers/shell/test_shell_audit_emission.py` | Explicit in issue |
| REQ-004 | Issue Implementation Intent (executable identity or hash); owner decision of 2026-12-07 (`target_type` is `command`); repository evidence `scripts/mcp_servers/shell/shell_server.py:217` (raw command truncated to 80) and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:48` | `scripts/mcp_servers/shell/shell_audit_details.py` | 2, 7 | AC-1, AC-2, AC-3 | `tests/mcp_servers/shell/test_shell_audit_emission.py` | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes (record identity, argument hash, policy classification); owner decision of 2026-12-07 (detail keys limited to `cmd`, `argv`, `cwd`); `DETAILS_ALLOW_LIST["mcp_tool_exec"]` in `scripts/audit_store/events.py:140-161` | `scripts/mcp_servers/shell/shell_audit_details.py` | 2, 7 | AC-1, AC-2, AC-3 | `tests/mcp_servers/shell/test_shell_audit_emission.py` | Derived from confirmed evidence |
| REQ-001 | Issue Implementation Intent (one typed event through the shared client and the exactly-once guard); Problem (two competing records); Background (`scripts/mcp_servers/shell/shell_server.py:198-243` appends once from `finally`) | `scripts/mcp_servers/shell/shell_server.py` | 3 | AC-3, AC-4, AC-5, AC-8, AC-10, AC-11 | `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (create the emission context at authenticated call entry) and the Background Needs-confirmation note; resolved by the Step 2 trace of `scripts/mcp_servers/shell/shell_server.py:207-243` | `scripts/mcp_servers/shell/shell_server.py` | 3 | AC-3, AC-4, AC-5, AC-8, AC-10, AC-11 | `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py` | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes and Acceptance Criteria (early rejection included); the resolved Unknown about the early-rejection trace | `scripts/mcp_servers/shell/shell_server.py` | 3 | AC-3, AC-4, AC-5, AC-8, AC-10, AC-11 | `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py` | Explicit in issue |
| REQ-008 | Issue Required Changes (propagate the commit failure through the result contract from shellmcp002) and Acceptance Criteria (never ordinary success); repository evidence `scripts/mcp_servers/shell/shell_server.py:241-243` counts the refusal only | `scripts/mcp_servers/shell/shell_server.py` | 3 | AC-3, AC-4, AC-5, AC-8, AC-10, AC-11 | `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py` | Explicit in issue |
| REQ-010 | Issue Required Changes (determine the intent and completion boundary) aligned with the Agent-level rule in the intent-before-dispatch issue; owner decision of 2026-12-07 (no shell-side intent event) | `scripts/mcp_servers/shell/shell_server.py` | 3 | AC-3, AC-4, AC-5, AC-8, AC-10, AC-11 | `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py` | Derived from confirmed evidence |
| REQ-011 | Issue Implementation Intent and Acceptance Criteria (correlate by logical call id, request id, session id, operation id); owner decision of 2026-12-07 (`operation_id` empty, join through `idempotency_key_hash` plus `args_hash`); `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:61` | `scripts/mcp_servers/shell/shell_server.py` | 3 | AC-3, AC-4, AC-5, AC-8, AC-10, AC-11 | `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `tests/mcp_servers/shell/test_shell_audit_emission.py` | Derived from confirmed evidence |
| REQ-007 | Issue Implementation Intent (no second shell-specific audit writer) and Required Changes; repository evidence `scripts/mcp_servers/shell/shell_service.py:389-433`, called at `scripts/mcp_servers/shell/shell_service.py:526` | `scripts/mcp_servers/shell/shell_service.py` | 4 | AC-6, AC-7 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Explicit in issue |
| REQ-012 | Issue Required Changes and Unresolved Questions (timing against the final cutover); owner decision of 2026-12-07 (this Plan stops writing and leaves the key to the cutover); `scripts/mcp_servers/shell/shell_service.py:283` | `scripts/mcp_servers/shell/shell_service.py` | 4 | AC-6, AC-7 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Derived from confirmed evidence |
| REQ-001 | Issue Implementation Intent (one typed event through the shared client and the exactly-once guard); Problem (two competing records); Background (`scripts/mcp_servers/shell/shell_server.py:198-243` appends once from `finally`) | `tests/mcp_servers/shell/test_shell_audit_emission.py` | 5 | AC-1, AC-2, AC-4, AC-5, AC-8, AC-13 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-003 | Issue Implementation Intent and Constraints (redaction at the source, no raw values); repository evidence `scripts/audit_store/events.py:291-320` (`carry_value()` hashes only path-shaped or URL-shaped strings) and `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331` asserting raw values | `tests/mcp_servers/shell/test_shell_audit_emission.py` | 5 | AC-1, AC-2, AC-4, AC-5, AC-8, AC-13 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-005 | Issue Required Changes (record identity, argument hash, policy classification); owner decision of 2026-12-07 (detail keys limited to `cmd`, `argv`, `cwd`); `DETAILS_ALLOW_LIST["mcp_tool_exec"]` in `scripts/audit_store/events.py:140-161` | `tests/mcp_servers/shell/test_shell_audit_emission.py` | 5 | AC-1, AC-2, AC-4, AC-5, AC-8, AC-13 | N/A: the target row is the test that asserts the requirement | Derived from confirmed evidence |
| REQ-006 | Issue Required Changes and Acceptance Criteria (early rejection included); the resolved Unknown about the early-rejection trace | `tests/mcp_servers/shell/test_shell_audit_emission.py` | 5 | AC-1, AC-2, AC-4, AC-5, AC-8, AC-13 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-008 | Issue Required Changes (propagate the commit failure through the result contract from shellmcp002) and Acceptance Criteria (never ordinary success); repository evidence `scripts/mcp_servers/shell/shell_server.py:241-243` counts the refusal only | `tests/mcp_servers/shell/test_shell_audit_emission.py` | 5 | AC-1, AC-2, AC-4, AC-5, AC-8, AC-13 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-013 | Issue Required Changes and Testing Expectations (replace the raw-log tests); repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331` asserts raw values | `tests/mcp_servers/shell/test_shell_audit_emission.py` | 5 | AC-1, AC-2, AC-4, AC-5, AC-8, AC-13 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-003 | Issue Implementation Intent and Constraints (redaction at the source, no raw values); repository evidence `scripts/audit_store/events.py:291-320` (`carry_value()` hashes only path-shaped or URL-shaped strings) and `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331` asserting raw values | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 5 | AC-2, AC-3, AC-8 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-004 | Issue Implementation Intent (executable identity or hash); owner decision of 2026-12-07 (`target_type` is `command`); repository evidence `scripts/mcp_servers/shell/shell_server.py:217` (raw command truncated to 80) and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:48` | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 5 | AC-2, AC-3, AC-8 | N/A: the target row is the test that asserts the requirement | Derived from confirmed evidence |
| REQ-008 | Issue Required Changes (propagate the commit failure through the result contract from shellmcp002) and Acceptance Criteria (never ordinary success); repository evidence `scripts/mcp_servers/shell/shell_server.py:241-243` counts the refusal only | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | 5 | AC-2, AC-3, AC-8 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-007 | Issue Implementation Intent (no second shell-specific audit writer) and Required Changes; repository evidence `scripts/mcp_servers/shell/shell_service.py:389-433`, called at `scripts/mcp_servers/shell/shell_service.py:526` | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 5 | AC-6, AC-13 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-013 | Issue Required Changes and Testing Expectations (replace the raw-log tests); repository evidence `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331` asserts raw values | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 5 | AC-6, AC-13 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-009 | Issue Implementation Intent (typed outcome carried through the result contract); owner decision of 2026-12-07 (add a member to `ERROR_CODES`); repository evidence `scripts/audit_store/events.py:63-100` has no audit-failure member | `tests/audit_store/test_events.py` | 5 | AC-9 | N/A: the target row is the test that asserts the requirement | Derived from confirmed evidence |
| REQ-011 | Issue Implementation Intent and Acceptance Criteria (correlate by logical call id, request id, session id, operation id); owner decision of 2026-12-07 (`operation_id` empty, join through `idempotency_key_hash` plus `args_hash`); `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:61` | `tests/integration/test_shell_audit_correlation.py` | 5 | AC-11 | N/A: the target row is the test that asserts the requirement | Derived from confirmed evidence |
| REQ-014 | Issue Documentation Impact; stale claims in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92,101,108` and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:69` (checked in Step 2) | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 6 | AC-14 | N/A: the target row is the test that asserts the requirement | Confirmed by repository evidence |
| REQ-004 | Issue Implementation Intent (executable identity or hash); owner decision of 2026-12-07 (`target_type` is `command`); repository evidence `scripts/mcp_servers/shell/shell_server.py:217` (raw command truncated to 80) and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:48` | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 6 | AC-3, AC-8, AC-11, AC-14 | N/A: the target row is the test that asserts the requirement | Derived from confirmed evidence |
| REQ-008 | Issue Required Changes (propagate the commit failure through the result contract from shellmcp002) and Acceptance Criteria (never ordinary success); repository evidence `scripts/mcp_servers/shell/shell_server.py:241-243` counts the refusal only | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 6 | AC-3, AC-8, AC-11, AC-14 | N/A: the target row is the test that asserts the requirement | Explicit in issue |
| REQ-011 | Issue Implementation Intent and Acceptance Criteria (correlate by logical call id, request id, session id, operation id); owner decision of 2026-12-07 (`operation_id` empty, join through `idempotency_key_hash` plus `args_hash`); `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:61` | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 6 | AC-3, AC-8, AC-11, AC-14 | N/A: the target row is the test that asserts the requirement | Derived from confirmed evidence |
| REQ-014 | Issue Documentation Impact; stale claims in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92,101,108` and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:69` (checked in Step 2) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 6 | AC-3, AC-8, AC-11, AC-14 | N/A: the target row is the test that asserts the requirement | Confirmed by repository evidence |
| REQ-009 | Issue Implementation Intent (typed outcome carried through the result contract); owner decision of 2026-12-07 (add a member to `ERROR_CODES`); repository evidence `scripts/audit_store/events.py:63-100` has no audit-failure member | `docs/41_db/db_10_audit_store.md` | 6 | AC-9, AC-14 | N/A: the target row is the test that asserts the requirement | Derived from confirmed evidence |
| REQ-014 | Issue Documentation Impact; stale claims in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92,101,108` and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:69` (checked in Step 2) | `docs/41_db/db_10_audit_store.md` | 6 | AC-9, AC-14 | N/A: the target row is the test that asserts the requirement | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-101901 -->
