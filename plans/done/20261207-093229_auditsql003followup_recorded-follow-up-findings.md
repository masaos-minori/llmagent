## Goal
- Close the findings recorded after the audit emission migration that are still open at HEAD: reword the six documents that still describe per-server audit log files, keep one `AuditUnavailableError` definition, retire the unread file-server audit path parameters and the `server.audit_log_writable` check of file-delete-mcp, and align the stale `/memory` registry test with the approved memory retirement, without changing the audit event contract.

## Priority
Medium

## Scope
- **In-Scope**: Six stale documents (`mcp_04_02`, `mcp_06_06`, `security_01`, `security_02`, `agent_10_03`, `agent_08_04`); the duplicate exception in `scripts/agent/tool_exceptions.py`; the file-write and file-delete audit path constants, parameters and posture check, including the `file_delete` entry of the shared posture contract, their tests and the configuration inventory line that lists the check; the `/memory` registry test; the regenerated reference row for the removed class.
- **Out-of-Scope**: The audit event contract (29 `AuditEvent` fields, `OUTCOMES`, `DETAIL_KEYS`, `MAX_EVENT_BYTES`) and the `ERROR_CODES` vocabulary (no `audit_unavailable` code is added, see Design); re-registering `/memory`; the same legacy surface in Shell, GitHub, Git and EventBus (the legacy cutover Issue owns it); the `_audit_log_safe` helpers; the Audit Writer process and the audit operations work; nine-document findings that do not hold at HEAD (see Assumptions).
- **Dependencies**: Overlap with the audit intent-before-dispatch Plan (id `auditsql004`), which lists `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` and `scripts/mcp_servers/file/delete_service.py` as Modify targets. Its code already landed (commit `e1f441e42`); compatible, the implementer re-reads each file first and keeps those edits. Open governance item `SHARED-003` does not block this Plan: the `/memory` retirement is decided by ADR-008 and `SHARED-003` only keeps the Episodic Vector enablement condition open.

## Background
- Plan `plans/done/20261203-092459_auditsql003_audit-emission-migration.md` froze its documentation scope to six rows and recorded findings outside it as follow-ups. This Issue is that record; its own instruction is to take each finding into its own phase when picked up.
- Step 2/3 re-verification at HEAD `0490a61b9` (adversarial, against the Issue's claims):
  - `Confirmed`: six of the nine documents still describe the pre-migration model. `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` lines 26, 50, 51, 58 and 63 name Layer3 `write_audit.log` and `delete_audit.log` and the `server.audit_log_writable` check; `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` lines 17-19, 36 and 42 give `jq` and `grep` instructions over `audit.log` and name per-server audit logs; `docs/91_security/security_01_architecture-and-trust-boundaries.md` lines 65 and 125 describe JSON-lines audit files at `audit_log_file`; `docs/91_security/security_02_high-risk-tool-common-policy.md` line 166 describes a JSON-lines audit record per call; `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md` lines 33, 58 and 70 name `audit.log`; `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` line 113 names the audit log path in `config/agent.toml`.
  - `Not confirmed (corrected)`: `docs/21_rag/rag_05_03-logging.md` line 29 is about RAG structured logging, not the audit model; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` states audit requirements without a legacy claim; `docs/24_eventbus/eventbus_08_reference_api.md` is generated from docstrings of `scripts/eventbus/audit.py`, whose functions log JSON records through the standard logger and are not part of the migrated model. None of the three is a target.
  - `Confirmed`: `scripts/agent/tool_exceptions.py` line 41 and `scripts/audit_store/client.py` line 42 both define `AuditUnavailableError`; an AST scan of `scripts/`, `tests/` and `tools/` finds no import of the `tool_exceptions` copy, and `scripts/agent/orchestrator.py` already imports the client's class.
  - `Confirmed with a correction`: the file servers no longer have config fields. They carry module constants `AUDIT_LOG_PATH` in `scripts/mcp_servers/file/write_service.py` line 53 and `scripts/mcp_servers/file/delete_service.py` line 70 and constructor parameters that nothing reads (`_audit_log_path` is assigned and never read in either service). The delete server still publishes `server.audit_log_writable` and `audit_log_path_configured` for a file that is never written. The check is also an entry of the shared contract `scripts/shared/security/posture_contract.py` (`file_delete`, line 88), which is why this change reaches the health contract.
  - `Resolved`: the error-code item. The intent gate that landed with `auditsql004` refuses with the existing `database_unavailable` code (`scripts/agent/tool_runner.py` line 86), so no `audit_unavailable` member is needed and `ERROR_CODES` stays closed.
  - `Confirmed`: `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry` fails at HEAD because `/memory` is not registered; the failure is not new and is not caused by audit work.

## Problem
Six documents tell a reader that audit records go to per-server JSON-lines files that no code writes, two copies of one exception class exist, file-delete-mcp publishes a startup check on a path it never writes (and can report `failed` on a deployment where `/opt/llm/logs` is not writable), and one registry test fails on a retired command.

## Reason for Change
The migrated model is now the code reality, so the unfixed documents contradict the code, the duplicate class and the unread parameters are dead surfaces, and the failing test hides real regressions in the full suite.

## Implementation Intent
Reword the six documents to the contract-record model (one client entry point, one store, no per-server file). Delete the duplicate exception so the client's definition is the only one. Remove the unread path constants and parameters from the two file services and the `server.audit_log_writable` check from file-delete-mcp together with its contract entry, tests and the documents that list it; ADR-018 INV-02 forbids a client store path key, so removal reintroduces no value. Replace the `/memory` expectation with the approved retirement. Do not change the event contract or the error-code vocabulary.

## Requirements
- `REQ-001`: The six documents named in Scope MUST describe audit emission as contract records appended through the single client entry point to one store, MUST NOT name a per-server audit log file, an `audit.log` file or a `jq` or `grep` instruction over one, and MUST keep each document's `docs/00_index.md` task-scope mapping.
- `REQ-002`: `AuditUnavailableError` MUST have exactly one definition under `scripts/`, in `scripts/audit_store/client.py`.
- `REQ-003`: The file-write and file-delete audit path constants and constructor parameters, the `server.audit_log_writable` check and the `audit_log_path_configured` view key of file-delete-mcp, and the `file_delete` entry of that check in `scripts/shared/security/posture_contract.py` MUST be removed; the tests and the two documents that name them (`mcp_04_02`, `mcp_06_01`) MUST agree; github-mcp's check is untouched.
- `REQ-004`: `ERROR_CODES` and the audit event contract MUST be unchanged, and the decision that no `audit_unavailable` code is added MUST be recorded in this Plan and reported (not written into the frozen `auditsql004` Plan).
- `REQ-005`: `test_memory_commands_in_registry` MUST assert the approved retirement (`/memory` is not a registered command) instead of requiring a registration.
- `REQ-006`: The full suite MUST have no failure inherited from the memory-surface removal, `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` and `uv run python tools/generate_reference_table.py --check` MUST be clean, and the documentation gates MUST pass.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-07, `issue-to-plan` Step 8; all rows `Verified`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_exceptions.py` | Delete the `AuditUnavailableError` class and nothing else | Second definition of the client's exception; the orchestrator already catches the client's class | REQ-002; AC-2 | `rg -n "class AuditUnavailableError" scripts` finds line 41 here and `scripts/audit_store/client.py:42`; an AST scan finds no importer of this copy; `scripts/agent/orchestrator.py:29` imports the client's class (checked in Step 3) | `tests/agent/test_tool_approval_preflight.py` | Verified |
| `scripts/shared/security/posture_contract.py` | Remove `server.audit_log_writable` from the `file_delete` check tuple only | The contract requires a check on a path the server never writes | REQ-003; AC-3 | the `file_delete` tuple at line 83-89 ends with `server.audit_log_writable`; the `github` tuple keeps its own entry; `scan_change_consumers.py --seed audit_log_writable` lists this file (checked in Step 3) | `tests/shared/test_security_posture_contract.py` | Verified |
| `scripts/mcp_servers/file/delete_service.py` | Remove `AUDIT_LOG_PATH`, the `audit_log_path` parameter and `_audit_log_path` field of `DeleteFileService`, and the `server.audit_log_writable` block of `validate_file_delete_security()` | The path is assigned and never read; the dedicated file is retired (docstring line 125) | REQ-003; AC-3 | `self._audit_log_path` is assigned at line 83 and read nowhere in `scripts/`; `AUDIT_LOG_PATH` at line 70 is passed at lines 364 and 370; the check block is lines 416-446 (checked in Step 3) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Remove the `AUDIT_LOG_PATH` import, the `audit_log_path` parameters of `_delete_security_view()` and the posture builder, and the `audit_log_path_configured` key | The server publishes a view key and passes a path for the removed check | REQ-003; AC-3 | import at line 53; parameters at lines 81 and 96; key at line 91; `validate_file_delete_security(cfg, audit_log_path)` call at line 113 (checked in Step 3) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Verified |
| `scripts/mcp_servers/file/write_service.py` | Remove `AUDIT_LOG_PATH`, the `audit_log_path` parameter and `_audit_log_path` field of the write service | Same unread parameter in the write service; its records go through the client (`_write_audit_log`) | REQ-003; AC-3 | constant at line 53, parameter at line 63, field at line 68 (never read), construction at line 503 (checked in Step 3) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Verified |
| `tests/shared/test_security_posture_contract.py` | Remove `server.audit_log_writable` from the expected `file_delete` tuple | The test pins the contract tuple | REQ-003; AC-3 | the `file_delete` tuple at lines 76-81 lists it; the `github` tuple at line 53 keeps it (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/file/test_file_delete_health_posture.py` | Drop the expected check id, the `AUDIT_LOG_PATH` use and the `audit_log_path_configured` assertion | The tests read the removed check, constant and view key | REQ-003; AC-3 | lines 31, 110, 120, 124 and 170 (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/file/test_file_security_validation.py` | Remove the delete-side audit path cases and the `audit_log_path` argument of the helper | The cases exercise the removed check | REQ-003; AC-3 | `AUDIT_LOG_PATH` import at line 20; helper parameter at line 385; check cases at lines 436-475; assertion at line 531 (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/file/test_delete_service.py` | Drop the `audit_log_path` constructor argument, the vestigial `test_write_audit_log_handles_os_error` and the default-path assertion | The arguments no longer exist; the OS-error test opens a path itself and exercises no code | REQ-003; AC-3 | constructor argument at lines 53 and 193; the test at lines 120-131 patches `_write_audit_log` and opens the file in the test; assertion at line 746 (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Drop the `audit_log_path` constructor argument | The argument no longer exists | REQ-003; AC-3 | lines 45, 417 and 443 (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Drop the `audit_log_path` constructor argument and the unused `write_audit.log` path | The argument no longer exists | REQ-003; AC-3 | lines 856 and 926-930 (checked in Step 3) | itself | Verified |
| `tests/docs/test_command_docs_sync.py` | Replace the `/memory` registration assertion with an assertion that it is not registered | ADR-008 INV-20 to INV-22 retire `/memory` data and `SHARED-003` records the retirement as historical | REQ-005; AC-5 | the test at lines 109-112 fails at HEAD (`/memory should be registered`); the registered set has no `/memory` (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Reword the file-write, file-delete and shell audit lines to the contract-record model and drop `server.audit_log_writable` from the delete posture sentence; the shell configuration key itself is not changed | Lines 26, 50, 51, 58 and 63 name `write_audit.log`, `delete_audit.log` and the removed check; lines 80, 92, 101 and 108 call `shell_audit.log` a dedicated file although `scripts/mcp_servers/shell/shell_service.py` appends through the client | REQ-001, REQ-003; AC-1, AC-3 | `rg -n -i -e "audit\.log" -e "audit_log_path" -e "audit_log_writable" docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` finds lines 26, 50, 51, 58, 63, 80, 92, 101 and 108; `rg -n "_audit_log_path" scripts/mcp_servers/shell/shell_service.py` finds one assignment and no read (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain mcp`) | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Remove `server.audit_log_writable` from the `file_delete_mcp_server.toml` posture sentence | Fallout of the removed check | REQ-003; AC-3 | line 87 lists the check (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain mcp`) | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Replace the `jq` and `grep` instructions over `audit.log` and the per-server log statement with the contract-record model | Lines 17-19, 36, 42 and 92 describe retired files | REQ-001; AC-1 | `rg -n -i -e "audit\.log" -e "audit logs" docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain mcp`) | Verified |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Reword the audit log file and retention statements to the single store | Lines 65 and 125 describe JSON-lines files with no retention | REQ-001; AC-1 | lines 65 and 125 (checked in Step 3) | `tools/check_docs_consistency.py` | Verified |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Reword the per-call JSON-lines audit record statement | Line 166 describes a JSON-lines record per call | REQ-001; AC-1 | line 166 (checked in Step 3) | `tools/check_docs_consistency.py` | Verified |
| `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md` | Reword the audit events and the `audit.log` troubleshooting step | Lines 33, 58 and 70 name JSON-lines output and `audit.log` | REQ-001; AC-1 | lines 33, 58 and 70 (checked in Step 3) | `tools/check_docs_consistency.py` | Verified |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Remove the audit log path from the list of `config/agent.toml` settings | Line 113 says the audit log path is configured in `config/agent.toml`; the file has no such key | REQ-001; AC-1 | line 113; `rg -n -i "audit" config/agent.toml` finds no audit path key (checked in Step 3) | `tools/check_docs_consistency.py` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate with `uv run python tools/generate_reference_table.py`; never edit by hand | Row at line 210 lists the removed class | REQ-002, REQ-006; AC-2, AC-6 | line 210 lists `AuditUnavailableError` under `tool_exceptions`; `generate_reference_table.py --check` reports no drift before the change (checked in Step 3) | `tools/generate_reference_table.py` (run with `--check`) | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.
## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/client.py` | Owns the single `AuditUnavailableError` definition the duplicate is removed in favor of | REQ-002 |
| `scripts/agent/orchestrator.py` | Already catches the client's class; confirms no consumer of the duplicate | REQ-002 |
| `scripts/agent/tool_runner.py` | The intent gate uses `database_unavailable` (line 86), which settles the error-code item | REQ-004 |
| `scripts/audit_store/events.py` | `ERROR_CODES` and the event contract that MUST stay unchanged | REQ-004 |
| `scripts/mcp_servers/github/github_service_security.py` | Keeps its own `server.audit_log_writable` check; MUST NOT be touched | REQ-003 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | INV-20 to INV-22 retire `/memory` data | REQ-005 |
| `skills/DESIGN.md` | "Docs content policy" and "Avoid implementation-reference duplication" govern the rewording | REQ-001 |
| `tools/check_compat_shims.py` | Acceptance check for removed names and documented symbols | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg -n -i "audit\.log|write_audit|delete_audit|jq .*audit" ` over the six documents returns no match for a retired audit file, and each document reads as the contract-record model.
- AC-2 (REQ-002): `rg -n "class AuditUnavailableError" scripts` returns exactly one line, in `scripts/audit_store/client.py`; `uv run python tools/generate_reference_table.py --check` reports no drift.
- AC-3 (REQ-003): `rg -n "AUDIT_LOG_PATH|audit_log_path_configured|_audit_log_path" scripts/mcp_servers/file scripts/shared/security tests/mcp_servers/file` returns no match, `server.audit_log_writable` appears only in the `github` contract entry and github-mcp code and tests, and the file-delete health posture tests pass.
- AC-4 (REQ-004): `git diff` shows no change to `scripts/audit_store/events.py`.
- AC-5 (REQ-005): `uv run pytest tests/docs/test_command_docs_sync.py` passes.
- AC-6 (REQ-006): `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`, `uv run python tools/run_validation_gates.py`, the full parallel suite and `diff-cover` at 90% pass, with no failure inherited from `34e285b12`.

## Tests
- REQ-002, REQ-003: the existing tests are edited, not added: `tests/mcp_servers/file/test_file_delete_health_posture.py`, `tests/mcp_servers/file/test_file_security_validation.py`, `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py` and `tests/shared/test_security_posture_contract.py`. A new assertion in the posture tests checks that the delete posture no longer contains `server.audit_log_writable` and that the view has no `audit_log_path_configured` key.
- REQ-005: `tests/docs/test_command_docs_sync.py` asserts `/memory` is not registered.
- REQ-001, REQ-004, REQ-006: documentation checkers and the `rg` checks in the Acceptance Criteria; no unit test.

## Documentation Impact
- Yes: the six documents of the Issue plus `mcp_06_01` (fallout) and the regenerated `agent_13` reference (REQ-001, REQ-002, REQ-003), each in the MCP, Agent or Security task-scope row of `docs/00_index.md` "Document References by Task". No new governance entry: `SHARED-003` already covers the memory mismatch.

## Assumptions
- Removing the file-delete check is the right reading of "remove or re-scope": no code reads the audit path, the file is retired, and ADR-018 INV-02 forbids a client store path key, so there is nothing meaningful to re-scope and no value is reintroduced. Falsifiable by an owner objection before the procedure is generated; the contract change is reported in this cycle's report.
- The `ERROR_CODES` item is closed without a code change: the refusal uses `database_unavailable` (`scripts/agent/tool_runner.py` line 86), a member of `ERROR_CODES`. Falsifiable by a later owner decision to add a dedicated code, which is a separate change to the contract.
- Aligning the `/memory` test now, not after `SHARED-003`, is justified because the retirement is decided by ADR-008 INV-20 to INV-22 and the registry has no `/memory`; the open part of `SHARED-003` is the Episodic Vector enablement condition. Falsifiable by an owner decision to restore `/memory`.
- The EventBus audit functions in `scripts/eventbus/audit.py` (JSON records through the standard logger) are a separate surface that the migrated model does not cover. They are not changed here; the finding is reported for the legacy cutover Issue's inventory.
- Plan-to-procedure re-check (2026-12-07): the shell audit statements in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (lines 80, 92, 101 and 108) and a fourth `audit.log` instruction in `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` (line 92) assert the same retired per-server files, so they are reworded inside the two target documents; `scripts/mcp_servers/shell/shell_service.py` appends through the client and never reads `_audit_log_path`. The shell configuration key `audit_log_path` is documented as parsed and unused, not removed; its removal stays with the legacy cutover Issue. The Related Tests cells of the test rows were changed to `itself` and two pipe characters inside Repository Evidence cells were removed, so the row table parses correctly; no row, path or order changed.
- Overlap judgment (Step 8b): the Frozen `auditsql004` Plan also modifies `mcp_04_02`, `mcp_06_06` and `delete_service.py`; its code and documentation edits are already at HEAD and concern the intent and completion records, not the paragraphs reworded here. Its procedures for those two documents are `Completed`. Judged compatible. Falsifiable by reading the current files at implementation time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any deployed `/opt/llm` configuration or operator runbook outside the repository reads the `server.audit_log_writable` check or `audit_log_path_configured` of file-delete-mcp | Deployed configuration and external runbooks are not in the repository | The owner confirms at deploy time; the health response simply omits the check, and a reader that required it would show it as missing | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_exceptions.py` | Modify | Low (no importer of the removed class) | 1 | High (83% single author) | not applicable (rsynced) |
| `scripts/shared/security/posture_contract.py` | Modify | Medium (shared health contract read by every server's posture tests) | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_service.py` | Modify | Medium (health posture of file-delete-mcp) | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Medium (published `/health` view) | 6 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_service.py` | Modify | Low (unread parameter) | 1 | High (92% single author) | not applicable (rsynced) |
| `tests/shared/test_security_posture_contract.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_delete_health_posture.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_security_validation.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_delete_service.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/docs/test_command_docs_sync.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low (generated) | 31 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (more than 3 target files and a change to the file-delete health contract). Steps 3 and 5 analysis:
- Architecture: `lint-imports` boundary is unaffected; the changes remove an unused constant and parameter, one class and one check. `scripts/shared/security/posture_contract.py` is a shared contract: only the `file_delete` tuple changes, the `github` tuple keeps its own entry, and `SecurityPosture.__post_init__` (cyclomatic C 12, pre-existing) is not touched.
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed <seed>`, once per seed; text search only, testmon stale at 8 days): `AuditUnavailableError` has no importer of the `tool_exceptions` copy (AST scan); `audit_log_writable` is read by the five test files, three documents and the contract listed in the target rows (github-mcp's use is `not affected: separate server check`); `AUDIT_LOG_PATH` is read by the file services, `delete_server.py` and four test files listed in the rows (`tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` imports `DeleteFileService` only: `not affected: constructor call without the removed argument`); `audit_log_path_configured` is read by one test. Other readers of the contract (`tests/agent/test_mcp_health_posture.py`, `tests/agent/test_security_audit_config_isolation.py`, `tests/shared/test_security_startup_flow.py`): `not affected: an `rg` over `tests/` finds the check id `server.audit_log_writable` only in the five test files named in the target rows and in the github tests, and `tests/mcp_servers/file/test_file_security_validation.py` reads the tuple through `REQUIRED_CHECK_IDS["file_delete"]`, so it follows the contract` (the full suite confirms).
- Predictable fallout check: module size: removals only, `delete_service.py` 17600 B, `delete_server.py` 13872 B, `write_service.py` 18995 B, all under the 32768 B gate, so `not affected`. Skill size: `not affected: no skill, rule, prompt or template file changes`. Pinned counts: `tests/shared/test_security_posture_contract.py` pins the `file_delete` tuple (target row 6). Tool inventory: `not affected: no tools/*.py change`. Generated blocks: `docs/23_agent/agent_13_reference-api-generated.md` regenerates after row 1 (target row 20).
- Historical analysis: `Churn (30d)` and `Bus Factor` come from `tools/fill_affected_areas.py`; `Blast Radius` is judged from the consumer scan above.
- Operational dependency inspection: not run for ports or locks, because the change touches no database and opens no socket; the health view change is checked by tests. `pip-audit`: not applicable, no dependency change.
- Persisted schema check: not applicable, no DDL, schema version or migration.
- Error-code decision (REQ-004): the intent gate refuses a side-effecting call whose intent record cannot be written with `error_code=database_unavailable` (`scripts/agent/tool_runner.py` line 86), already a member of `ERROR_CODES`, so no `audit_unavailable` code is added and the frozen vocabulary stays closed. This replaces the Issue's deferred item.
- Test alignment (REQ-005): the new assertion is `"/memory" not in registered`, with a docstring citing the ADR-008 retirement, so the test documents the decision instead of failing on it.

Validation quality baseline (`workflow.md` Step 5), Path B scope `scripts/` for vulture and bandit: `radon cc` per Python target reports one block above grade B, `SecurityPosture.__post_init__` C (12) in `scripts/shared/security/posture_contract.py`, pre-existing and untouched; `vulture scripts/ --min-confidence 80` reports pre-existing unused variables in `scripts/rag/ingestion/document_manager.py` and `scripts/shared/runtime_paths.py`, none in a target file; `bandit -r scripts/ -c pyproject.toml` reports pre-existing findings (severity totals Low 2, Medium 9, High 36) none attributable to the target files. diff-cover baseline: no changed lines exist yet, so the current number is `N/A: no diff`; the Plan requires 90% on changed lines (`rules/toolchain.md` section 7).

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order.
1. **Phase 1: Single exception definition**
   - [ ] Delete the duplicate `AuditUnavailableError` from `scripts/agent/tool_exceptions.py` (REQ-002; row 1)
2. **Phase 2: Retire the file-server audit path and its posture check**
   - [ ] Remove `server.audit_log_writable` from the `file_delete` tuple in `scripts/shared/security/posture_contract.py` (REQ-003; row 2)
   - [ ] Remove the constant, parameter, field and posture block from `scripts/mcp_servers/file/delete_service.py`, the import, parameters and view key from `scripts/mcp_servers/file/delete_server.py`, and the constant, parameter and field from `scripts/mcp_servers/file/write_service.py` (REQ-003; rows 3, 4, 5)
   - [ ] Update `tests/shared/test_security_posture_contract.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py`, `tests/mcp_servers/file/test_file_security_validation.py`, `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py` and `tests/mcp_servers/file/test_file_write_mcp_service.py` in the same phase, since the code change breaks them until they agree (REQ-003; rows 6, 7, 8, 9, 10, 11)
3. **Phase 3: Align the retired-command test**
   - [ ] Replace the `/memory` registration assertion in `tests/docs/test_command_docs_sync.py` (REQ-005; row 12)
4. **Phase 4: Documentation**
   - [ ] Reword `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` and update the posture sentence of `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` (REQ-001, REQ-003; rows 13, 14)
   - [ ] Reword `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md` and `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`, re-reading each file first because the `auditsql004` Plan also edited some of them (REQ-001; rows 15, 16, 17, 18, 19)
   - [ ] Regenerate `docs/23_agent/agent_13_reference-api-generated.md` with `uv run python tools/generate_reference_table.py` after Phase 1 (REQ-002; row 20)
5. **Phase 5: Verification and hand-off**
   - [ ] Run the targeted tests, the single full parallel suite with the coverage gate, `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`, `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py`; confirm `git diff` shows no change to `scripts/audit_store/events.py` (REQ-004, REQ-006; rows 1-20). Deploy hand-off: `scripts/` files change, so after the change is committed and pushed, deploying is the user's decision through `skills/deploy/SKILL.md`; deploy approval, not this Plan, restarts file-delete-mcp.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/write_service.py`, `scripts/shared/security/posture_contract.py` | Unit | `uv run pytest tests/mcp_servers/file tests/shared/test_security_posture_contract.py -q` | Passes with the check, constant and parameters removed |
| `scripts/agent/tool_exceptions.py` | Unit and static | `uv run pytest tests/agent -q -k "audit or tool_exceptions"`; `uv run mypy` | Passes; no importer of the removed class |
| `tests/docs/test_command_docs_sync.py` | Unit | `uv run pytest tests/docs/test_command_docs_sync.py -q` | Passes |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml` | No new finding versus the Step 5 baseline |
| Whole repository | Full suite and coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | No failure; diff-cover at least 90% |
| Documents and generated reference | Documentation consistency | `uv run python tools/check_docs_consistency.py` for the `mcp`, `agent` and `security` domains, `uv run pytest tests/docs/test_db_ownership_boundaries.py -q` (the test the `auditsql004` Plan pins to `mcp_04_02` and `mcp_06_06`), `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` | All pass |

## Risks
- **Risk**: Removing the check changes the published `file_delete` health contract and a reader or deployed monitor expecting `server.audit_log_writable` would see it missing (likelihood: low) → **Mitigation**: the check described a file nothing writes, so it carried no real signal; the change is listed in the report and in UNK-01 for the owner, and the contract tuple, tests and both documents change together so the repository stays consistent.
- **Risk**: The shared contract tuple edit disturbs another server's posture tests (likelihood: low) → **Mitigation**: only the `file_delete` tuple changes; Phase 2 runs the posture tests of every server through the targeted run and the full suite.
- **Risk**: The `auditsql004` Plan's edits to the same documents and `delete_service.py` are clobbered (likelihood: low) → **Mitigation**: the implementer re-reads each file before editing and edits only the cited lines; `git diff` is reviewed per file.
- **Risk**: The reworded documents drift from the code again as the Writer process lands (likelihood: medium) → **Mitigation**: the wording states the rule (one client entry point, one store) and points to the document that owns the record shape, instead of listing files, per `skills/DESIGN.md` "Avoid implementation-reference duplication".
- **Risk**: The `/memory` assertion is read as a decision beyond the test (likelihood: low) → **Mitigation**: the docstring cites ADR-008 INV-20 to INV-22; reversing it needs an owner decision recorded in `SHARED-003`.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Single exception definition in `scripts/agent/tool_exceptions.py` | Completed | — | 20261207-134725 |  |
| 2 | Phase 2: Retire the file-server audit path and its posture check in `scripts/shared/security/posture_contract.py`, `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/write_service.py` and their tests | Completed | — | 20261207-134725 |  |
| 3 | Phase 3: Align the retired-command test in `tests/docs/test_command_docs_sync.py` | Completed | — | 20261207-134725 |  |
| 4 | Phase 4: Documentation in the six documents, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` and the regenerated `docs/23_agent/agent_13_reference-api-generated.md` | Completed | — | 20261207-134725 |  |
| 5 | Phase 5: Verification and hand-off (deploy is the user's decision) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261207-094054_01_scripts_agent_tool_exceptions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-094054_02_scripts_shared_security_posture_contract.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_03_scripts_mcp_servers_file_delete_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_04_scripts_mcp_servers_file_delete_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_05_scripts_mcp_servers_file_write_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_07_tests_mcp_servers_file_test_file_delete_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_08_tests_mcp_servers_file_test_file_security_validation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_09_tests_mcp_servers_file_test_delete_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_10_tests_mcp_servers_file_test_file_delete_mcp_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-094054_12_tests_docs_test_command_docs_sync.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-094054_13_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-094054_14_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-094054_15_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-094054_16_docs_91_security_security_01_architecture-and-trust-boundaries.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-094054_17_docs_91_security_security_02_high-risk-tool-common-policy.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-094054_18_docs_23_agent_agent_10_03_operations-and-observability-workflow-observability.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-094054_19_docs_23_agent_agent_08_04_configuration-mcp-approval-obs.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-094054_20_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-093229
- **Evidence revision**: 0490a61b9402ed37f00ed7a3f6490bf2c88ba21e
- **Related target files**: `scripts/agent/tool_exceptions.py`, `scripts/shared/security/posture_contract.py`, `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/write_service.py`, `tests/shared/test_security_posture_contract.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py`, `tests/mcp_servers/file/test_file_security_validation.py`, `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `tests/docs/test_command_docs_sync.py`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md`, `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet 1; stale-line check of the six documents (Step 3) | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 4 | AC-1 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet 1; line 17-19, 36, 42 (Step 3) | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 4 | AC-1 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet 1; lines 65, 125 (Step 3) | `docs/91_security/security_01_architecture-and-trust-boundaries.md` | 4 | AC-1 | `uv run python tools/check_docs_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet 1; line 166 (Step 3) | `docs/91_security/security_02_high-risk-tool-common-policy.md` | 4 | AC-1 | `uv run python tools/check_docs_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet 1; lines 33, 58, 70 (Step 3) | `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md` | 4 | AC-1 | `uv run python tools/check_docs_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet 1; line 113 and `config/agent.toml` has no audit key (Step 3) | `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | 4 | AC-1 | `uv run python tools/check_docs_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet 2; duplicate class at `tool_exceptions.py:41` and `client.py:42`, AST scan (Step 3) | `scripts/agent/tool_exceptions.py` | 1 | AC-2 | `tests/agent/test_tool_approval_preflight.py`; `rg -n "class AuditUnavailableError" scripts` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet 2; generated row at line 210 (Step 3) | `docs/23_agent/agent_13_reference-api-generated.md` | 4 | AC-2 | `uv run python tools/generate_reference_table.py --check` | Derived from confirmed evidence |
| REQ-003 | Required Changes bullet 3; `server.audit_log_writable` in the `file_delete` tuple (Step 3) | `scripts/shared/security/posture_contract.py` | 2 | AC-3 | `tests/shared/test_security_posture_contract.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 3; unread `_audit_log_path`, check block (Step 3) | `scripts/mcp_servers/file/delete_service.py` | 2 | AC-3 | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 3; `audit_log_path_configured` view key (Step 3) | `scripts/mcp_servers/file/delete_server.py` | 2 | AC-3 | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 3; unread `_audit_log_path` (Step 3) | `scripts/mcp_servers/file/write_service.py` | 2 | AC-3 | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 3; contract tuple pinned at lines 76-81 (Step 3) | `tests/shared/test_security_posture_contract.py` | 2 | AC-3 | `uv run pytest tests/shared/test_security_posture_contract.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 3; consumer scan (Step 3) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | 2 | AC-3 | `uv run pytest tests/mcp_servers/file/test_file_delete_health_posture.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes bullet 3; consumer scan (Step 3) | `tests/mcp_servers/file/test_file_security_validation.py` | 2 | AC-3 | `uv run pytest tests/mcp_servers/file/test_file_security_validation.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes bullet 3; consumer scan (Step 3) | `tests/mcp_servers/file/test_delete_service.py` | 2 | AC-3 | `uv run pytest tests/mcp_servers/file/test_delete_service.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes bullet 3; consumer scan (Step 3) | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | 2 | AC-3 | `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes bullet 3; consumer scan (Step 3) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | 2 | AC-3 | `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes bullet 3; document names the check (Step 3) | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 4 | AC-1, AC-3 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 3; fallout, line 87 (Step 3) | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 4 | AC-3 | `uv run python tools/check_docs_consistency.py --domain mcp` | Derived from confirmed evidence |
| REQ-004 | Required Changes bullet 4; `database_unavailable` at `tool_runner.py:86`, Constraints (Step 3) | N/A: no file change; verified through `scripts/audit_store/events.py` (reference) | 5 | AC-4 | `git diff -- scripts/audit_store/events.py` is empty | Derived from confirmed evidence |
| REQ-005 | Required Changes bullet 5; the test fails at HEAD (Step 3) | `tests/docs/test_command_docs_sync.py` | 3 | AC-5 | `uv run pytest tests/docs/test_command_docs_sync.py` | Confirmed by repository evidence |
| REQ-006 | Acceptance Criteria bullets 1, 5; Testing Expectations | N/A: verification across all target files | 5 | AC-6 | `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols`; `uv run python tools/run_validation_gates.py`; full suite and `diff-cover` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261207-094054 -->
