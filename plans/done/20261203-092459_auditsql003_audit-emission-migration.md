## Goal
- Move every audit consumer to the single audit-domain entry point: one client module, one record
  shape, one vocabulary, and an explicit unavailable state, so no consumer decides the record shape
  locally or treats a missing audit path as success. This Plan is the consumer-migration scope named by
  the issue; it does not create the store contract (Plan `auditsql002`) and does not decide field naming
  (Plan `auditsql004`).

## Priority
High

## Scope
- **In-Scope**: the consumer-facing client module; the per-consumer switch from JSON-lines writers and
  local record shapes to that client; the unavailable-state error type and its use at every emission
  site; the explicit failure state that replaces the silent skips in `scripts/agent/tool_audit.py`;
  retention of `outcome_unknown`; test-first pairing per release unit; the audit-availability coupling
  between `/health`, tool discovery, and the health contract; the audit-log file path and reader
  migration; documentation of the migrated emission model; the governance stale-claim entry.
- **Out-of-Scope**: the event DTO definition, canonical DDL, store identity, append-only store, and the
  inventory/manifest registration already row-scoped by Plan `auditsql002`; the IPC protocol, Writer process, caller authentication, permission boundary, and
  fail-closed policy (Plan `auditsql002` Unit B; its approval gate closed by the recorded maintainer
  approval of 2026-12-03, and the implementation itself recorded as not implemented by `SHARED-009`); field
  naming and semantic decisions owned by issue 004 (`turn_started`/`turn_completed`, `error_type` versus
  `error_code`, `task_linkage`→`task_id`, `request_id` versus `mcp_request_id`, timestamp meaning);
  retention, backup, query, export, maintenance, and legacy-log removal (issues 005 and 006); `DbConfig`
  and `SQLiteHelper`.
- **Dependencies**: depends on Plan `auditsql002` for the contract, the store, and the client transport,
  and on Plan `auditsql004` for the naming decisions this migration must apply. `AUDIT-PLAN-TARGET-
  PATHS-001` (`tests/tools/test_audit_plan_target_paths.py`) compares the paths cited here against
  `plan-to-implementation-procedure` rows, so this Plan cannot be executed before those Plans' rows are
  frozen.
  - **Depends on**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md` | all | the client
    module, the transport, the unavailable error type, and the record shape come from that Plan; this
    Plan only adds consumers.
  - **Depends on**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md` | `scripts/audit_store/events.py` |
    the closed vocabularies and `write_outcome` enum are read here as they are defined there, not redefined.

## Background
Evidence confirmed against current source (2026-12-03):

- Consumer inventory (the issue's Target Files or Areas, re-checked file by file):
  - `scripts/mcp_servers/audit.py` is the MCP-side consumer surface: `AuditRecord` (line 56),
    `_audit_log()` (line 139), `AuditEmission` (line 272) with a first-write-wins `emit()` (line 302)
    that logs and returns `False` on a second emission. It has no store, no identity, no caller
    identity, and no unavailable state.
  - Agent-side: `scripts/agent/audit_event_emitter.py` uses a local event shape and writes through
    `ctx.services_required.audit_logger` (lines 71, 73, 135, 139); `scripts/agent/tool_audit.py` writes
    its own shapes and skips silently at the five guards, re-measured 2026-12-04: lines 133, 172, 197, 258, 329
    returning at 134, 173, 198, 264, 330; the mandatory path already raises `AuditUnavailableError` (re-measured
    2026-12-04: raises at 260, 267, 273, 280; the recorded pair 254 and 261 is superseded; fail-closed implemented) and only
    the non-mandatory branch returns silently (line 264); `scripts/agent/tool_approval.py`
    and `scripts/agent/tool_result_audit.py` write their own shapes; `scripts/agent/commands/cmd_memory.py`
    (`_emit_memory_audit`, skip at line 56) and `scripts/agent/commands/session_title.py` (line 77)
    write audit records through the audit logger.
  - Direct JSON-Lines writers outside the audit module: `scripts/mcp_servers/file/write_service.py:134`
    (`_write_audit_log()`, `write_audit.log`; re-measured 2026-12-04), `scripts/mcp_servers/file/delete_service.py:91`
    (`_write_audit_log()`, `delete_audit.log`; re-measured 2026-12-04),
    `scripts/mcp_servers/shell/shell_service.py:411`, `scripts/mcp_servers/github/github_service_security.py:218`.
  - Best-effort wrappers that swallow audit failure: `scripts/mcp_servers/file/write_server.py:170`,
    `scripts/mcp_servers/file/delete_server.py:179`, `scripts/mcp_servers/git/git_server.py:192`.
  - `scripts/shared/logger.py` line 13 is the structured-log example named in the issue; the Agent's
    audit logger is built in `scripts/agent/factory.py::_build_audit_logger()` (line 78) from
    `ctx.cfg.obs.audit_log_file`, whose default is `/opt/llm/logs/audit.log`
    (`scripts/agent/config_dataclasses.py:364`, re-measured 2026-12-04, was 341; `scripts/agent/config_builders.py:212-213`,
    re-measured 2026-12-04, was 204-205, where the `audit_log_file` key is read).
  - Additional consumers not named by the issue but confirmed in the dependency scan:
    `scripts/agent/repository_gateway.py` (audit logger passed at `scripts/agent/factory.py:380`),
    `scripts/agent/services/mcp_tool_discovery.py`, `scripts/agent/shared/models.py` (the record shapes),
    `scripts/agent/orchestrator.py` (audit writes inside exception handling), `scripts/agent/context.py`
    (the `audit_logger` service slot, lines 361, 378, 388), `scripts/agent/resource_shutdown_coordinator.py`
    (shutdown flush), `scripts/mcp_servers/health_response.py`, `scripts/shared/mcp_health_contract.py`,
    `scripts/agent/shared/health_models.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/server.py`.
- Entry-point boundary: the MCP servers have no `main.py` files. The ten launcher entries in
  `deploy/build_binaries.sh` `ENTRIES` (lines 160-171) are the entry files, and all ten `*_server.py`
  files reference audit, so the shared path `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/dispatch.py`,
  `scripts/mcp_servers/server.py`, `scripts/mcp_servers/health_response.py` is the correct boundary to change.
- Vocabularies differ per consumer today: mdq reports exception class names, web_search uses snake-case
  values duplicated in `scripts/mcp_servers/web_search/web_search_server.py:181` (`_classify_dispatch_error()`), cicd uses
  `CICD_ERROR_CODES`; `scripts/shared/write_outcome.py` holds `WriteOutcome` and `AUDIT_PHASES` and the
  older flat `build_write_audit_fields()`.
- Health coupling: `/health` bodies are built by `scripts/mcp_servers/health_response.py` from
  `scripts/shared/mcp_health_contract.py`; tool readiness decisions are made in
  `scripts/agent/services/mcp_tool_discovery.py` (`degraded`/`unavailable` capability map, lines 115-146),
  which today decides from the tool catalog, not from audit availability. `cicd` reports
  `audit_failure_count` from a process-global counter (`scripts/mcp_servers/cicd/cicd_server.py:274-275`,
  incremented at lines 318-323), not from persisted state.
- Test layer: `tests/conftest.py` has no audit fixture. 131 test files contain audit-related assertions
  (recomputed 2026-12-03 as test files containing both `audit` and `assert`; the recorded figure of 65 was a
  narrower scan definition that cannot be reproduced from the retained evidence; re-measured 2026-12-04 as 133); the
  highest-impact consumers are listed in `## Tests`. `tests/tools/test_check_workitem_structure.py` pins
  the Plan filename pattern, so the filename form of this Plan is part of the test surface.
- Scan evidence retained per seed in `/tmp/opencode/scans/cycle3/` (one report per consumer scan seed:
  `audit_logger` 27 script candidates, `AuditRecord` 7, `AuditUnavailableError` 8, `AuditEmission`,
  `AuditRecord`, `emit_plan_blocked` 3, `_audit_log` 21).

## Problem
Three independent emission surfaces (Agent local shapes, the MCP audit module, four direct JSON-Lines
writers) produce records with different field names, vocabularies, and failure behavior. Five Agent
emission sites return without emitting anything when a service is unavailable, and three server wrappers
swallow audit-write failures, so absence of a record is indistinguishable from success. There is no
single entry point, no unavailable state, and no caller identity, so a record cannot be attributed to the
process that created it. Audit availability is decided separately at the health endpoint and at tool
discovery, so a tool can be reported ready while its audit record cannot be written.

## Reason for Change
The store and the contract already have a Plan; the value of the store depends on every consumer writing
through one entry point with one shape and one vocabulary. Without this migration the same facts continue
to be recorded under different names and values, and a missing record remains ambiguous. The path
migration also changes which readers see the records, so the tests and documentation that describe the
current file-based model must change at the same time as the consumers.

## Implementation Intent
- Change the boundary, not each call site's business logic: every consumer calls one client, and the
  client is the only place that decides the shape, the vocabulary, the identity, and the unavailable state.
- Read the record shape, the closed vocabularies, and `write_outcome` from the contract defined by Plan
  `auditsql002`; do not redefine them here, and do not rename fields, which is issue 004's decision.
- Replace every silent skip with an explicit failure state that the caller can see; keep best-effort only
  where an owner decision already records it, and reconcile that decision with the fail-closed policy.
- Couple audit availability with the health contract and the tool-readiness decision so the two decide
  from one source.
- Test-first pairing per release unit: one red line before each unit's production change, one completion
  test after it, and one cross-layer integration test at the end.
- Keep each release unit independently releasable: the client, the shared health coupling, the Agent
  emitters, the MCP servers, the test updates, and the documentation.

## Requirements
- `REQ-001`: One client module is the only path through which a consumer record is appended; no consumer
  builds a record shape locally and no consumer writes an audit file.
- `REQ-002`: Every consumer distinguishes success, write failure, and unavailability; absence of an
  audit path is an explicit failure state, never success. Approved exception (2026-12-04, option C): a READ tool's `tool_exec` event is best-effort, counted, and reported as `degraded` health, never a denial; no other event type is exempt.
- `REQ-003`: `outcome_unknown` is retained for the case where the operation happened and the audit write
  failed; the operation result and the audit result are reported separately.
- `REQ-004`: The consumer inventory is completed before code changes and every consumer is classified as
  emitter, consumer, or unrelated, with the highest-impact consumers row-scoped.
- `REQ-005`: One shape covers approval, request, execution, and readiness records; the local copies of the
  shape are removed.
- `REQ-006`: Consumers emit only values from the closed vocabularies; the per-server error vocabularies
  are resolved against the shared registry rather than duplicated.
- `REQ-007`: Field meanings are applied at emission without renaming: `task_id` stops receiving a turn ID,
  and the names themselves are not changed in this Plan.
- `REQ-008`: `occurred_at` is captured at the event and `recorded_at` at persistence; single-source
  events no longer carry a `ts` field.
- `REQ-009`: Correlation through session, task, request, tool call, and operation is preserved via caller
  identity supplied by the client, not re-derived inside each server.
- `REQ-010`: Audit availability is reported through the health contract and read by the tool-readiness
  decision, so `/health` and tool discovery decide from one source.
- `REQ-011`: Audit failure is not swallowed in exception handling; the counted-failure policy is
  reconciled with the fail-closed decision and its counter source is stated.
- `REQ-012`: Shutdown flush completes or is refused explicitly, with no silent failure at process end.
- `REQ-013`: Existing audit-log file paths and their readers are migrated or retired, including the
  `audit_log_file` config key and the documented reading procedure.
- `REQ-014`: Existing audit assertions are updated to the client model without weakening, and one
  cross-layer integration test covers client, consumer, and store.
- `REQ-015`: Documentation records the migrated emission model, and the stale claim in the governance
  issue-and-uncertainty record is resolved.
- `REQ-016`: ADR-018 states that an audit-required operation is a side-effecting operation (the `classify_operation_type` side-effecting classification), so READ tools are not audit-required and run without an audit event while the Writer is unavailable; the health wording reports the server `degraded` and side-effecting capabilities `unavailable`.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-04, `issue-to-plan` Step 8). All 61 rows are `Verified`, no path appears in
both `Implementation Target Files` and `Reference Files` (the three cross-section duplicates
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`,
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, and
`scripts/mcp_servers/mdq/mdq_server.py` were resolved by removing the reference rows, since each path is a
modification target), and every row is a file path. The three `Create:` rows state New file and their containing
directories exist. `UNK-01`, `UNK-02`, `UNK-03` and `UNK-06` are closed by the recorded decisions; every Unknown
row is non-blocking. Stale citations were re-measured at HEAD `dab39ffe8b2adf93ba039eaf952b56f08977d717` and the
Evidence revision line re-recorded. Pre-freeze checks (`check_workitem_structure.py --file`,
`check_plan_citations.py`, `check_plan_target_overlaps.py`) pass; target-row order matches the step sequence.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this table — no other
file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/conftest.py` | Create: the audit-client test fixture used by every release unit's test-first row | No audit fixture exists today, so each unit would otherwise build its own fake sink | REQ-014; AC-14 | `tests/conftest.py` exists and contains no audit fixture | itself | Verified |
| `tests/audit_store/test_client.py` | Create: test-first red line for the client — one append path, explicit unavailable state, caller identity | The client contract must be asserted before any consumer is migrated; New file (the path does not exist, `tests/audit_store/` exists) | REQ-001, REQ-002, REQ-009; AC-1, AC-2, AC-9 | `scripts/audit_store/` exists as a package (`__init__.py`, `ddl.py`, `events.py`, `identity.py`, `store.py`) but has no `client.py`; `AuditUnavailableError` is defined only in `scripts/agent/tool_exceptions.py:41` | itself | Verified |
| `scripts/audit_store/client.py` | Create: the consumer-facing client module, the only append path, the unavailable state, caller identity | New file: no consumer-facing entry point exists; each consumer writes its own shape | REQ-001, REQ-002, REQ-009; AC-1, AC-2, AC-9 | `scripts/mcp_servers/audit.py` `AuditRecord` (56), `_audit_log()` (139), `AuditEmission` (272) has no store, identity, or unavailable state; `rules/persisted-schema-change.md` applies | `tests/audit_store/test_client.py` | Verified |
| `scripts/shared/mcp_health_contract.py` | Modify: add the audit-availability field to the health body contract | Availability must reach the Agent through the contract, not through a per-server field | REQ-010; AC-10 | `scripts/mcp_servers/health_response.py` line 29 imports the contract (re-measured 2026-12-04; the earlier record read line 25, now a blank line) and `scripts/agent/shared/health_models.py:13` reads it; no availability field exists | `tests/mcp_servers/test_server_logging_sinks.py` | Verified |
| `scripts/agent/shared/health_models.py` | Modify: read the audit-availability field from the contract instead of deriving readiness from the tool catalog only | The contract-guaranteed fields are parsed here, so a new field changes this reader | REQ-010; AC-10 | `parse_health_body()` import at `scripts/agent/shared/health_models.py:13`, documented behavior at line 191 | `tests/agent/shared/test_mcp_health_interpretation.py` | Verified |
| `scripts/agent/services/mcp_tool_discovery.py` | Modify: the tool-readiness decision reads audit availability from the health contract | Readiness is decided from the tool catalog and the degraded-capability map only, so audit availability is invisible | REQ-010, REQ-011; AC-10, AC-11 | `scripts/agent/services/mcp_tool_discovery.py` lines 115-146 build the `degraded`/`unavailable` map; the doc states the fallback to `ready` (D-6) | `tests/agent/services/test_mcp_tool_discovery.py` | Verified |
| `scripts/agent/shared/models.py` | Modify: the approval, request, execution, and readiness record shapes are replaced by the contract shape | The shape cannot have a local copy; `ToolApprovalEvent` is a definition, not an exception | REQ-005, REQ-007; AC-5, AC-7 | `scripts/agent/shared/models.py` `ToolApprovalEvent` carries both `task_linkage` and `turn_id` | `tests/agent/test_audit_log_format.py` | Verified |
| `scripts/agent/context.py` | Modify: the `audit_logger` service slot becomes the client slot | Consumers resolve the sink through this slot, so the unavailable state must be representable | REQ-001, REQ-002; AC-1, AC-2 | `scripts/agent/context.py` lines 361, 378, 388 hold `audit_logger: Logger` | `tests/agent/test_context.py` | Verified |
| `scripts/agent/factory.py` | Modify: build the client instead of the audit logger, and pass it to the gateway | `_build_audit_logger()` is the current sink construction and is the only place the file path is used | REQ-001, REQ-002, REQ-013; AC-1, AC-2, AC-13 | `scripts/agent/factory.py` line 78 `_build_audit_logger()`, line 361 call, line 380 `RepositoryGateway(audit_logger=...)` | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify: retire the `audit_log_file` field, which named a file path the store does not use | A persisted-store consumer must not carry a log-file path key | REQ-013; AC-13 | `scripts/agent/config_dataclasses.py:364` default `/opt/llm/logs/audit.log` (re-measured 2026-12-04, was 341) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_builders.py` | Modify: remove the `audit_log_file` builder entry | The builder reads the key that is retired; leaving it keeps a stale config surface | REQ-013; AC-13 | `scripts/agent/config_builders.py` lines 212-213 (re-measured 2026-12-04) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/shared/logger.py` | Modify: the structured-log example no longer names an audit log file as an audit sink | Audit records move to the store; the example is the path the issue names | REQ-013; AC-13 | `scripts/shared/logger.py:13` example writes `/opt/llm/logs/audit.log` | `tests/shared/test_logger.py` | Verified |
| `scripts/agent/repository_gateway.py` | Modify: read the client through the service slot instead of an injected audit logger | It is a consumer that takes its own audit logger, contrary to the single-entry rule | REQ-001, REQ-005; AC-1, AC-5 | `scripts/agent/repository_gateway.py` `audit_logger` parameter and `self._audit_logger` | `tests/agent/test_repository_gateway.py` | Verified |
| `scripts/agent/audit_event_emitter.py` | Modify: emit through the client; `task_id` stops receiving a turn ID | It writes a local event shape and the wrong field meaning, and single-source events must not carry `ts` | REQ-005, REQ-007, REQ-008; AC-5, AC-7, AC-8 | lines 71-73 and 135-139 write through `audit_logger`; lines 77 and 88 put `current_turn_id` in `task_id` | `tests/agent/test_audit_log_format.py` | Verified |
| `scripts/agent/tool_audit.py` | Modify: the four remaining silent-skip branches become the explicit failure state, the non-mandatory branch is aligned with it, and emission goes through the client | A skipped emission is indistinguishable from success | REQ-002, REQ-003, REQ-005; AC-2, AC-3, AC-5 | `scripts/agent/tool_audit.py` skip guards re-measured 2026-12-04 at lines 133, 172, 197, 329 (four pure skips) and the mandatory-path guard at 258 with the non-mandatory silent return at 264; `AuditUnavailableError` raised at 260; the `return` statements sit at 134, 173, 198, 330 | `tests/agent/test_tool_audit.py` | Verified |
| `scripts/agent/tool_approval.py` | Modify: the approval record shape is replaced by the contract shape and the client | It builds its own shape | REQ-005, REQ-006, REQ-014; AC-5, AC-6, AC-14 | `scripts/agent/tool_approval.py` audit emission | `tests/agent/test_tool_approval_preflight.py` | Verified |
| `scripts/agent/tool_result_audit.py` | Modify: `record_tool_exec()` and `record_transport_failure()` write through the client | It is an emitter with its own shape and its own failure handling | REQ-001, REQ-003, REQ-005, REQ-009; AC-1, AC-3, AC-5, AC-9 | `scripts/agent/tool_result_audit.py` lines 24 and 51 (`record_transport_failure()` at 51, re-measured 2026-12-04, was 49), called from `scripts/agent/tool_runner.py:45` | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/orchestrator.py` | Modify: audit failure inside exception handling is reported, not swallowed | Exception handling currently hides audit failure | REQ-011, REQ-014; AC-11, AC-14 | `scripts/agent/orchestrator.py` audit write in `finally` blocks (lines 219, 229) | `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/commands/cmd_memory.py` | Modify: `_emit_memory_audit()` emits through the client and no longer skips on an unavailable service | It is an emitter with a silent skip at line 56 | REQ-002, REQ-005; AC-2, AC-5 | `scripts/agent/commands/cmd_memory.py` lines 54-56 | `tests/agent/commands/test_memory_consistency.py` | Verified |
| `scripts/agent/commands/session_title.py` | Modify: emits through the client | It writes an audit record through the audit logger | REQ-001, REQ-005; AC-1, AC-5 | `scripts/agent/commands/session_title.py` lines 76-77 | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/resource_shutdown_coordinator.py` | Modify: the shutdown flush completes or is refused explicitly | A silent failure at process end is the state the issue names | REQ-012; AC-12 | `scripts/agent/resource_shutdown_coordinator.py` shutdown path; 24618 B, 8150 B of headroom under the 32768 B module-size gate (re-measured 2026-12-04 at HEAD; was 24616 B / 8152 B) (raised from 24576 B by commit `8488752c6`, 2026-12-03); no grandfathered baseline entry remains for this file | `tests/agent/test_resource_shutdown_coordinator.py` | Verified |
| `scripts/mcp_servers/audit.py` | Modify: `AuditRecord` and `AuditEmission` become consumers of the client and the contract; `error_type` reads the shared vocabulary | The MCP-side shape and vocabulary must not be defined here | REQ-001, REQ-005, REQ-006, REQ-009; AC-1, AC-5, AC-6, AC-9 | `scripts/mcp_servers/audit.py` lines 56, 139, 272, 302 | `tests/mcp_servers/test_audit_redaction.py` | Verified |
| `scripts/mcp_servers/dispatch.py` | Modify: the call boundary reports the explicit unavailable state instead of logging and continuing | The boundary is where the record is created for every server | REQ-002, REQ-009, REQ-011; AC-2, AC-9, AC-11 | `scripts/mcp_servers/dispatch.py` call boundary; 19838 B | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `scripts/mcp_servers/server.py` | Modify: request and session identity are passed to the client as caller identity | Identity is re-derived per server today; the client must receive it once | REQ-009; AC-9 | `scripts/mcp_servers/server.py` reads `x-session-id`, `x-request-id`, `x-idempotency-key`; 21632 B | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `scripts/mcp_servers/health_response.py` | Modify: `/health` reports audit availability from the client state | Availability is decided here from nothing; the issue requires the coupling | REQ-010; AC-10 | `scripts/mcp_servers/health_response.py` line 29 imports the health contract (re-measured 2026-12-04, was 25, which is now a blank line); 47 importers within `max-bacon 2` | `tests/mcp_servers/test_server_logging_sinks.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: `error_type` reports the shared vocabulary instead of exception class names | Vocabulary is decided by the consumer today | REQ-006; AC-6 | mdq reports exception class names; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` states the closed snake-case set; the exception-class-name vocabulary here is the set to register in the shared registry (`scripts/audit_store/events.py`) | `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py` | Verified |
| `scripts/mcp_servers/mdq/audit_target.py` | Modify: the target value builder emits the contract shape through the client | It builds its own record fields | REQ-005, REQ-006; AC-5, AC-6 | `scripts/mcp_servers/mdq/audit_target.py` imports the audit module | `tests/mcp_servers/mdq/test_audit_target.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: `CICD_ERROR_CODES` values are registered in the shared vocabulary, and the counted-failure policy is stated against the fail-closed decision | The policy and the vocabulary are decided by this consumer | REQ-006, REQ-011, REQ-014; AC-6, AC-11, AC-14 | `CICD_ERROR_CODES`; `audit_failure_count` is a process-global counter at lines 274-275, 318-323 | `tests/mcp_servers/cicd/test_cicd_audit.py` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify: the duplicated vocabulary is read from the shared registry | The duplication is observable in `_classify_dispatch_error()`, not recorded in the file's docstring | REQ-006; AC-6 | `scripts/mcp_servers/web_search/web_search_server.py:181` returns values that are members of `ERROR_CODES` (`scripts/audit_store/events.py:61`), such as `validation_error`, `unknown_tool`, and `invalid_tool_name` | `tests/mcp_servers/web_search/test_web_search_audit.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: the call boundary reports the explicit unavailable state | It is one of the ten entry files and a consumer of the audit module | REQ-002, REQ-009; AC-2, AC-9 | `deploy/build_binaries.sh` `ENTRIES` line 167; imports the audit module | `tests/mcp_servers/github/test_github_server_endpoints.py` | Verified |
| `scripts/mcp_servers/github/github_service_security.py` | Modify: the dedicated JSON-Lines writer is replaced by a client append; `outcome_unknown` retained | It writes its own audit file and its own failure policy | REQ-001, REQ-003, REQ-013; AC-1, AC-3, AC-13 | `scripts/mcp_servers/github/github_service_security.py:218`; raises `GitHubAuditError` | `tests/mcp_servers/github/test_github_write_outcomes.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: the call boundary reports the explicit unavailable state | It is one of the ten entry files and a consumer of the audit module | REQ-002, REQ-009; AC-2, AC-9 | `deploy/build_binaries.sh` `ENTRIES` line 161; imports the audit module | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Verified |
| `scripts/mcp_servers/shell/shell_service.py` | Modify: the dedicated JSON-Lines writer is replaced by a client append | It writes its own audit file | REQ-001, REQ-003, REQ-013; AC-1, AC-3, AC-13 | `scripts/mcp_servers/shell/shell_service.py:411` | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify: `_audit_log_safe()` no longer swallows audit failure, and the optional condition fields move to `details_json` | A swallowed failure is a missing record; the shape is decided here | REQ-002, REQ-005, REQ-011; AC-2, AC-5, AC-11 | `scripts/mcp_servers/git/git_server.py:192` | `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: `_audit_log_safe()` no longer swallows audit failure | It is a consumer of the audit module with a swallowed failure | REQ-002, REQ-011, REQ-014; AC-2, AC-11, AC-14 | `scripts/mcp_servers/file/write_server.py:170` | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `scripts/mcp_servers/file/write_service.py` | Modify: the dedicated JSON-Lines writer becomes a client append, and `outcome_unknown` is retained | It writes `write_audit.log` after the write and the post-condition check | REQ-001, REQ-003, REQ-013; AC-1, AC-3, AC-13 | `scripts/mcp_servers/file/write_service.py:146` | `tests/mcp_servers/file/test_file_server_audit_records.py`; new failed-append test: an append failure returns `applied_audit_failed` and never success (decision of 2026-12-04, UNK-02) | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: `_audit_log_safe()` no longer swallows audit failure | It is a consumer of the audit module with a swallowed failure | REQ-002, REQ-011, REQ-014; AC-2, AC-11, AC-14 | `scripts/mcp_servers/file/delete_server.py:179` | `tests/mcp_servers/file/test_delete_service.py` | Verified |
| `scripts/mcp_servers/file/delete_service.py` | Modify: the dedicated JSON-Lines writer becomes a client append, with the intent phase owned by issue 004 | It writes `delete_audit.log` before the destructive call | REQ-001, REQ-003, REQ-013; AC-1, AC-3, AC-13 | `scripts/mcp_servers/file/delete_service.py:121` | `tests/mcp_servers/file/test_delete_service.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify: the call boundary reports the explicit unavailable state | It is one of the ten entry files and calls `_audit_log()` directly | REQ-002, REQ-009; AC-2, AC-9 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:263`; `deploy/build_binaries.sh` `ENTRIES` line 169 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `tests/agent/test_audit_log_format.py` | Modify: the test-first red line for the Agent unit, asserted against the client rather than a logger | Existing assertions must change without weakening | REQ-014, REQ-007; AC-14, AC-7 | 28 audit assertions; `tests/agent/` has no audit fixture | itself | Verified |
| `tests/agent/test_tool_audit.py` | Modify: assert the explicit failure state at each of the five sites instead of absence | The current tests assert `AuditUnavailableError` for the mandatory path only (`pytest.raises` at lines 707, 721, 747, 758, 775, re-measured 2026-12-04, was 659-727); the four pure skips (guards at 133, 172, 197, 329) and the non-mandatory branch under the mandatory-path guard at 258, which returns at 264, are still accepted as behavior | REQ-002, REQ-014; AC-2, AC-14 | 87 `assert` statements in the file, re-measured 2026-12-04 with the stated method (lines containing `assert`); the earlier figure of 36 audit assertions is not reproducible from the retained scan evidence; `pytest.raises` at lines 707, 721, 747, 758, 775 | itself | Verified |
| `tests/agent/test_agent_factory.py` | Modify: assert the client is built in place of the audit logger | Sink construction changes | REQ-001, REQ-014; AC-1, AC-14 | 20 audit assertions | itself | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify: assert the contract shape for approval records | The approval shape moves to the contract | REQ-005, REQ-014; AC-5, AC-14 | 31 audit assertions | itself | Verified |
| `tests/agent/test_orchestrator.py` | Modify: assert that an audit failure is reported inside exception handling | Failure is currently swallowed | REQ-011, REQ-014; AC-11, AC-14 | 72 audit assertions, the highest-impact consumer | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify: assert execution records through the client and the retained `outcome_unknown` | The execution record path changes | REQ-003, REQ-014; AC-3, AC-14 | 21 audit assertions | itself | Verified |
| `tests/mcp_servers/test_audit_redaction.py` | Modify: assert the client append path and the closed vocabulary | Redaction and the record shape are asserted against the current module | REQ-005, REQ-006, REQ-014; AC-5, AC-6, AC-14 | 2 audit assertions in the audit module test | itself | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify: assert the unavailable state at the call boundary | The boundary behavior changes | REQ-002, REQ-014; AC-2, AC-14 | the call-boundary test file for `scripts/mcp_servers/dispatch.py` | itself | Verified |
| `tests/mcp_servers/mdq/test_audit_target.py` | Modify: assert the contract shape and the registered vocabulary | The vocabulary decision changes | REQ-006, REQ-014; AC-6, AC-14 | 15 audit assertions | itself | Verified |
| `tests/mcp_servers/cicd/test_cicd_audit.py` | Modify: assert the registered vocabulary and the stated failure policy | The policy and vocabulary change together | REQ-006, REQ-011, REQ-014; AC-6, AC-11, AC-14 | 3 audit assertions in `tests/mcp_servers/cicd/test_cicd_audit.py` | itself | Verified |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify: assert the shared vocabulary instead of the duplicated set | The duplication is removed | REQ-006, REQ-014; AC-6, AC-14 | 31 audit assertions | itself | Verified |
| `tests/mcp_servers/file/test_file_server_audit_records.py` | Modify: assert a store record instead of a dedicated audit file | The file writer is replaced | REQ-001, REQ-003, REQ-014; AC-1, AC-3, AC-14 | 2 audit assertions; also the proven boundary test named in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | itself | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify: assert no swallowed audit failure and the `details_json` condition fields | The failure policy and the shape change | REQ-005, REQ-011, REQ-014; AC-5, AC-11, AC-14 | 50 audit assertions, the highest-impact MCP test | itself | Verified |
| `tests/agent/test_dedup_audit_correlation.py` | Modify: correlation is asserted through the client identity | Correlation fields move to the client identity | REQ-009, REQ-014; AC-9, AC-14 | 11 audit assertions | itself | Verified |
| `tests/agent/commands/test_memory_consistency.py` | Modify: memory emission asserted through the client, no silent skip | The skip at `scripts/agent/commands/cmd_memory.py:56` becomes a failure state | REQ-002, REQ-014; AC-2, AC-14 | 28 audit assertions | itself | Verified |
| `tests/integration/test_audit_emission_migration.py` | Create: one cross-layer integration test covering client, consumer, and store | New file (`tests/integration/` exists): no test covers the whole path today | REQ-014; AC-14 | `tests/integration/` exists; the marker `integration` is excluded from the default run | itself | Verified |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Modify: record the single entry point, the unavailable state, and the retired file-based Agent sink | The doc states that no event is issued when no audit logger is configured and names the silent return as current behavior | REQ-002, REQ-015; AC-2, AC-15 | lines 54 and 62 state the silent-return behavior; line 46 names `agent/tool_audit.py` as the audit writer | docs gate (`tools/run_validation_gates.py`) | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify: the three-layer audit table is replaced by the store model, the inventory outcome is recorded, and the per-server vocabulary note is resolved | The table describes per-server dedicated audit log writers, which the migration removes | REQ-004, REQ-001, REQ-005, REQ-006, REQ-015; AC-4, AC-1, AC-5, AC-6, AC-15 | lines 22-28 name the three layers and the four dedicated writers; line 60 records the cicd counted-failure decision | docs gate | Verified |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Modify: the reading procedure becomes the store query; the file paths are retired | Every documented reading command reads `<log_dir>/*.log` files | REQ-013, REQ-015; AC-13, AC-15 | lines 15-49 name `<log_dir>/audit.log`, `github_audit.log`, `shell_audit.log`, `delete_audit.log` | docs gate | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: update the audit entry `NC-004` when the consumers write through the client. Its approval half is recorded (2026-12-03); its remaining question, the canonical audit query interface, is owned by Plan `auditsql005`, so this Plan changes only the entry's evidence and the delegated reference, and MUST NOT close the entry | The entry records that the Agent still writes JSON-lines records and that no `audit.sqlite` code path exists | REQ-015; AC-15 | `NC-004` (Part 2, lines 406-423) cites `scripts/agent/factory.py` (`_build_audit_logger()`) in its Evidence field at governance line 413. `docs/00_index.md` maps this doc at line 87 as the inventory of unconfirmed claims and at line 174 as `MCP known bugs / inconsistencies` (Part 1, Area: MCP) (re-measured 2026-12-04; line 173 is the `mdq-mcp specifics` mapping); `NC-004` is a Part 2 entry and records no Area, so the doc-level mapping is the basis for the change, and the entry stays open until Plan `auditsql005` decides the query interface. `SHARED-009` (line 294, Part 1, Area: Shared/DB) is the audit entry created by the 2026-12-03 approval and is not a target of this Plan; `AAL-043` is removed from the ledger because its approval is recorded in ADR-018 (read-side purpose kept in this row, since the path is a target and not in `Reference Files`) | docs gate | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify: add the definition that an audit-required operation is a side-effecting operation, so READ tools are not audit-required; recorded as an amendment with the owner approval of 2026-12-04 (option C) in the Approval Record | Decision 7, INV-04 and the Failure Policy say "audit-required operations" without defining the term; the rationale of Decision 4 derives the rule from the existing side-effecting denial | REQ-016; AC-16 | `scripts/agent/tool_audit.py` `_MANDATORY_AUDIT_OP_TYPES` (lines 37-44) and the `audit_tool_exec` docstring keep read-only calls best-effort; ADR-018 Decision 4 rationale (lines 150-154, re-measured 2026-12-04 at HEAD `1beffd95c` after the rebase; was 146-151 at `c8afb2841`) names side-effecting calls (checked in Step 3). Read-side purpose kept here (the row is a target, so it is not in `Reference Files`): INV-01 single write owner and INV-02 no client store path key decide the client shape and the config-key retirement; Decision 4 (frame, per-request timeout, bounded queue with the typed `queue_full` reply), Decision 5 (`SO_PEERCRED` identity), and INV-04 (typed refusal, no silent drop) are the contract the client must satisfy; the approval gate is closed by the Approval Record of 2026-12-03 | docs gate | Verified |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify: state the READ-tool availability rule and the health wording (server `degraded`, side-effecting capabilities `unavailable`) that the document defers; also the audit boundary section that still names the JSON-lines carrier | The health-reason entry names `audit_log_file` as the record carrier and states no rule for a Writer outage | REQ-010, REQ-013, REQ-016; AC-16 | lines 222-233 (`Audit Boundary And Query Delegation`) describe the legacy file carrier (checked in Step 3) | docs gate | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, module names, file groups, or vague phrases.

Three paths that were recorded in both tables are removed from this table (Step 8b, 2026-12-04) because they
are modification targets: `scripts/mcp_servers/mdq/mdq_server.py`,
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, and
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`. Their read-side purpose stays in the
corresponding `Implementation Target Files` rows.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/events.py` | The typed event shape and the closed vocabularies Plan `auditsql002` defines; this Plan reads them and does not redefine or rename them | `scripts/audit_store/client.py`; REQ-005, REQ-006, REQ-007, REQ-008 |
| `scripts/shared/write_outcome.py` | The closed outcome enum and `AUDIT_PHASES` the consumers must read instead of redefining; `build_write_audit_fields()` is the third shape to remove | `scripts/audit_store/events.py`, `scripts/mcp_servers/audit.py`; REQ-003, REQ-005 |
| `scripts/agent/tool_exceptions.py` | The existing `AuditUnavailableError` definition (line 41) that the client state replaces | `scripts/audit_store/client.py`; REQ-002 |
| `scripts/mcp_servers/cicd/cicd_audit_codes.py` | `CICD_ERROR_CODES` values to register | `scripts/audit_store/events.py`; REQ-006 |
| `scripts/mcp_servers/mdq/error_taxonomy.py` | The closed snake-case code set mdq already defines | `scripts/audit_store/events.py`; REQ-006 |
| `scripts/mcp_servers/mdq/search.py` | An audit-module consumer whose values must be checked against the registry | `scripts/mcp_servers/mdq/audit_target.py`; REQ-006 |
| `scripts/mcp_servers/mdq/index_decision.py` | An audit-module consumer whose values must be checked against the registry | `scripts/mcp_servers/mdq/audit_target.py`; REQ-006 |
| `scripts/mcp_servers/file/read_server.py` | The one entry file that writes no audit record, recorded in the inventory as unrelated | REQ-004 |
| `scripts/mcp_servers/mdq/health_check.py` | The health body that must report audit availability through the contract | `scripts/mcp_servers/health_response.py`; REQ-010 |
| `scripts/agent/http_lifecycle_health_checker.py` | A health-body reader affected by the new contract field | `scripts/agent/shared/health_models.py`; REQ-010 |
| `scripts/agent/services/mcp_health.py` | A health-body reader affected by the new contract field | `scripts/agent/shared/health_models.py`; REQ-010 |
| `scripts/agent/commands/cmd_debug.py` | An audit consumer that only reads audit state; recorded in the inventory | REQ-004 |
| `scripts/agent/repl.py` | An audit consumer that reads audit-derived state, not an emitter | REQ-004 |
| `deploy/build_binaries.sh` | The `ENTRIES` table that names the ten MCP entry files | REQ-004 |
| `.importlinter` | The contract `scripts/audit_store/client.py` must satisfy; `shared` is a leaf and `audit_store` imports nothing from `agent`, `mcp_servers`, `rag`, or `db` | `scripts/audit_store/client.py`; REQ-001 |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | The audit-file retention statement that the path migration changes | `docs/22_mcp/mcp_06_05_reading-audit-logs.md`; REQ-013 |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | The statement that the audit domain is describable only once approved | `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; REQ-015 |
| `skills/DESIGN.md` | The import-layer contract the client must satisfy | REQ-001 |
| `rules/persisted-schema-change.md` | The checklist for the persisted store the client writes to | `scripts/audit_store/client.py`; REQ-001 |
| `routing.md` | The task-to-docs map that names the audit docs for this task | REQ-015 |

## Acceptance Criteria
- AC-1 (REQ-001): every audit record in the test run is written through the client; no test asserts a
  write through a logger or an audit file, and no `scripts/` file writes an audit file.
- AC-2 (REQ-002): each of the five `scripts/agent/tool_audit.py` sites returns an explicit failure state,
  and each call boundary reports unavailability instead of continuing silently. Only READ `tool_exec` events may skip with a counted failure; a test asserts that a READ call runs and is counted when the Writer is down, and that a side-effecting call is refused.
- AC-3 (REQ-003): a test shows the operation result and the audit result reported separately, with
  `outcome_unknown` when the audit write fails after the operation.
- AC-4 (REQ-004): the inventory table in Background is complete and each consumer is classified; no
  consumer outside the target table is modified.
- AC-5 (REQ-005): one shape is used by approval, request, execution, and readiness records, and the local
  copies in `scripts/agent/shared/models.py`, `scripts/mcp_servers/audit.py`, and
  `scripts/mcp_servers/mdq/audit_target.py` are gone.
- AC-6 (REQ-006): `error_type` values come from the registered vocabulary for mdq, web_search, and cicd;
  no test asserts an exception class name as a record value.
- AC-7 (REQ-007): `task_id` never holds a turn ID in the migrated path, and no field name is changed by
  this Plan.
- AC-8 (REQ-008): a test asserts `occurred_at` at the event and `recorded_at` at persistence, and single-
  source events carry no `ts`.
- AC-9 (REQ-009): correlation across session, task, request, tool call, and operation is asserted through
  the client identity, and every process that appends is identified.
- AC-10 (REQ-010): `/health` reports audit availability through the contract field, and the tool-readiness
  decision reads the same source.
- AC-11 (REQ-011): no test path swallows an audit failure; the cicd counted-failure policy is stated and
  its counter source is recorded.
- AC-12 (REQ-012): the shutdown flush is asserted as completed or refused.
- AC-13 (REQ-013): `audit_log_file` is removed from the config dataclass and builder, and the reading
  documentation names the store rather than log files.
- AC-14 (REQ-014): `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not
  production_paths_allowed and not repo_scan"` passes with no assertion weakened, the new integration test
  passes with `-m integration`, and diff coverage meets the 90 threshold in `rules/toolchain.md` §7.
- AC-15 (REQ-015): `uv run python tools/run_validation_gates.py` passes for the changed docs, and the
  governance audit entry no longer states that the Agent writes JSON-lines records.
- AC-16 (REQ-016): ADR-018 defines audit-required operations as side-effecting operations and the health document states the `degraded` server plus `unavailable` side-effecting capability rule; `uv run python tools/run_validation_gates.py` passes.

## Tests
- Unit tests, `tests/audit_store/test_client.py` (REQ-001, REQ-002, REQ-009): single append path,
  unavailable state, caller identity, no local shape, no file write.
- Unit tests, `tests/agent/test_audit_log_format.py` and `tests/agent/test_tool_audit.py` (REQ-002,
  REQ-007): the explicit failure state at each site; the field-meaning assertions are moved, not deleted.
- Unit tests, `tests/agent/test_agent_factory.py`, `tests/agent/test_context.py`,
  `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` (REQ-001, REQ-013):
  client construction and the retired config key.
- Unit tests, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_tool_runner.py`,
  `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_run_recorder.py`,
  `tests/agent/test_dedup_audit_correlation.py`, `tests/agent/test_safety_tier_single_source.py`,
  `tests/agent/test_orchestrator.py`, `tests/agent/test_repository_gateway.py`,
  `tests/agent/commands/test_memory_consistency.py`, `tests/agent/commands/test_memory_status.py`,
  `tests/agent/commands/test_agent_cmd_memory.py`, `tests/agent/commands/test_agent_cmd_session.py`
  (REQ-002, REQ-003, REQ-005, REQ-009, REQ-014): the enumerated highest-impact Agent consumers.
- Unit tests, `tests/mcp_servers/test_audit_redaction.py`, `tests/mcp_servers/test_mcp_dispatch.py`,
  `tests/mcp_servers/test_server_logging_sinks.py`, `tests/mcp_servers/test_mcp_server_base.py`,
  `tests/mcp_servers/mdq/test_audit_target.py`, `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py`,
  `tests/mcp_servers/mdq/test_mdq_exception_audit.py`, `tests/mcp_servers/cicd/test_cicd_audit.py`,
  `tests/mcp_servers/web_search/test_web_search_audit.py`, `tests/mcp_servers/file/test_file_server_audit_records.py`,
  `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/github/test_github_write_outcomes.py`,
  `tests/mcp_servers/github/test_service_security.py`, `tests/mcp_servers/git/test_git_security_compliance.py`,
  `tests/mcp_servers/shell/test_shell_mcp_service.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`
  (REQ-002, REQ-005, REQ-006, REQ-014): the enumerated highest-impact MCP consumers.
- Integration test, `tests/integration/test_audit_emission_migration.py` (REQ-014): Agent consumer, MCP
  consumer, client, and store in one run; excluded from the default run by the `integration` marker.
- Existing gates re-run unchanged: `tests/tools/test_audit_plan_target_paths.py`,
  `tests/tools/test_check_workitem_structure.py`, `tests/docs/test_db_ownership_boundaries.py`,
  `tests/deploy/test_init_db_schema_gate.py`, `tests/tools/test_check_db_separation.py`.
- `tests/conftest.py` provides the client fixture so no unit test builds its own fake sink (REQ-014).
- Full validation per `rules/toolchain.md` (format → lint → type → arch → security → test → coverage) and
  the taxonomy gate; migrated assertions are `contract` tests against the closed vocabularies, and the
  behavior that currently exists without a store is locked by `characterization` tests before migration.

## Documentation Impact
- Yes. Four docs change through `docs/00_index.md`'s task-scope mapping: the Agent operations doc is mapped by
  the Agent spec row (`23_agent/agent_00_document-guide.md` + `23_agent/agent_01_system-overview.md`); the MCP
  audit doc and the audit-log reading doc are mapped by the MCP server spec row
  (`22_mcp/mcp_00_document-guide.md` + `22_mcp/mcp_01_system_overview.md`); the governance doc is mapped by the
  MCP known-issues row (`00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/00_index.md`
  line 173, and the doc-level inventory row at line 87). The change this Plan makes to the governance doc lands
  in Part 2 (`NC-004`, lines 406-423), where only the evidence and the delegated reference are updated; the
  entry records no Area, so the doc-level mapping is the basis for the change, and the entry stays open until
  Plan `auditsql005` decides the audit query interface. `SHARED-009` (Part 1, line 294, Area: Shared/DB) is the
  audit entry created by the 2026-12-03 approval; this Plan cites it as evidence and does not change it. No new
  doc file is created by this Plan.

## Assumptions
- Step 8b overlap judgment (2026-12-04), `scripts/agent/config_dataclasses.py`: compatible with Plan `amem007`
  (context budget diagnostics), which adds the typed context-window, response-reserve, and safety-margin fields.
  This Plan retires the `audit_log_file` field only; no field, default, or semantic is shared, so the two designs
  do not contradict each other on that file.
- Step 8b overlap judgment (2026-12-04), `docs/00_governance/governance_03_issue-and-uncertainty-management.md`:
  compatible with Plan `amem007`, which removes `SHARED-007`; this Plan changes only the `NC-004` entry evidence
  and its delegated reference. Different ledger entries, no shared claim.
- Owner decision of 2026-12-04 (option C): a READ tool is not an audit-required operation. This Plan keeps the READ `tool_exec` best-effort path of `scripts/agent/tool_audit.py` (counted and reported, never a denial) and removes every other silent skip.
- The client lives in `scripts/audit_store/`, the package Plan `auditsql002` declares as a leaf that
  imports nothing from `agent`, `mcp_servers`, `rag`, or `db`; `agent` and `mcp_servers` may both import it.
  `scripts/shared/` cannot host the client because `shared` may not import `db`, and the client's store side
  depends on the `audit_store` store.
- Naming, spelling, and semantic decisions are taken by Plan `auditsql004`; this Plan only applies them at the
  emission sites and does not rename a field, so the test assertions that name a field are moved as a unit.
  Step 8b overlap judgment (2026-12-04): those decisions are now recorded and frozen in Plan `auditsql004`, so
  this Plan is not waiting on it; the shared paths are compatible, not conflicting, because each Plan owns a
  different responsibility on the same file — Plan `auditsql004` decides the intent-before-dispatch gate and the
  vocabulary, this Plan applies the vocabulary at the emission sites and moves the assertions that name a field as
  a unit (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `scripts/agent/tool_result_audit.py`,
  `scripts/mcp_servers/dispatch.py`, `tests/agent/test_dedup_audit_correlation.py`,
  `tests/agent/test_tool_runner.py`, `tests/mcp_servers/test_mcp_dispatch.py`). Plan `auditsql004` depends on this
  Plan for the client entry point, so the direction stays one-way and no cycle is created.
- The consumer inventory is complete for `scripts/`; values emitted outside `scripts/` are not assumed.
- Test-first pairing per release unit is applied in the Validation plan, and the red line is expected to
  fail before each unit's production change.
- The module-size gate is checked per changed file against the recorded baseline; no target row is expected
  to cross the gate by this change alone, which is recorded as UNK-04.
- The File write audit policy (mandatory versus best-effort) was decided on 2026-12-04 (UNK-02, closed):
  mandatory fail-closed audit evidence, inside ADR-018 INV-04 (a failed audit-required append is refused) and
  INV-06 with the Fallback Policy (no second destination for audit evidence, including a JSON-lines file); the
  dedicated file is audit evidence, not non-evidence observability. The archived policy issue recorded no
  approval and is not a decision source.
- `SHARED-009` records that the Audit Writer and `audit.sqlite` are not implemented, so the approved decision
  set is design only: the client has no runtime Writer to reach, its assertions run against a stand-in, and
  the emission path becomes real only after that entry resolves.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Closed 2026-12-03: the transport (Unix domain stream socket, length-prefixed frames, bounded queue with a typed `queue_full` reply), caller identity (`SO_PEERCRED` checked against a configured allow-list), permission convention plus the enforced no-SQL API, and fail-closed availability are recorded in ADR-018, whose Status is `Accepted` | The maintainer approval is recorded in ADR-018's Approval Record (2026-12-03); `AAL-043` is removed from the ledger and `NC-004` is narrowed to the audit query interface, which this Plan does not decide. The alternative identity source (an explicit handshake) is closed by Decision 5 and INV-03 | Closed by the recorded approval; the Plan applies the accepted decisions at the emission sites and cannot restate them | False |
| UNK-02 | Closed 2026-12-04. The File write audit policy: the dedicated audit write is mandatory audit evidence under the fail-closed policy, written through the single client to `audit.sqlite`, not non-evidence observability, so no second destination exists (ADR-018 INV-06, Fallback Policy). `scripts/mcp_servers/file/write_service.py` cannot report success when the append fails: it reports `applied_audit_failed`, a member of `NO_AUTO_RETRY_OUTCOMES` (no automatic retry), as `delete_service.py` already does (lines 163-165 and 176-184). The decision sits inside INV-04 and INV-06 and does not narrow them. Health: a dedicated-file failure is reported as `unavailable` for the audit capability; `UNK-05` still decides the field and its name | The decision is recorded on this Plan entry; `NC-004` stays open for the audit query interface owned by Plan `auditsql005` | Owner approval of 2026-12-04 (decider: repository owner; reference: session statement of 2026-12-04 through the question dialog). The archived policy issue recorded no approval and is not a decision source | False |
| UNK-03 | Closed 2026-12-03 for the migrated model: one fail-closed policy applies to every client, because a consumer writing through the single client cannot choose its failure behavior (ADR-018 Decision 7, INV-04, and the Failure Policy section, which records no fail-open or degraded condition for audit-required operations) | The per-server decisions recorded on 2026-11-27 (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 60) are not amended by the approval; they apply to the legacy JSON-lines path, which ADR-018 lists as out of scope, and they are superseded for a consumer once it writes through the client | Phase 7 updates the tests that assert the current per-server policies, and REQ-015 records the supersession in the audit doc; no further owner decision is needed for the migrated path | False |
| UNK-04 | Whether the changed files stay inside the module-size gate: the gate is 32768 B after commit `8488752c6` (2026-12-03), and the smallest measured headroom on 2026-12-03 is `8152 B` (`scripts/agent/resource_shutdown_coordinator.py`), `8220 B` (`scripts/mcp_servers/github/github_service_security.py`), `8781 B` (`scripts/agent/tool_runner.py`), `9426 B` (`scripts/mcp_servers/mdq/mdq_server.py`) | No measurement of the post-change size; a split decision is a scope decision | Run `uv run python tools/check_module_size.py` after the change; if a file crosses the gate, the split decision needs owner confirmation | False |
| UNK-05 | Whether the health contract gains one availability field or a per-server field, and which owner decides the field name | The contract has no audit field today; the health-reason doc names `audit_log_file` as the record carrier | Decision by the health-contract owner, recorded in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`; the generator source for the health manifest does not include an audit entry today | False |
| UNK-06 | Whether the retired `audit_log_file` config key is removed or repurposed as the store path. ADR-018 INV-02 (now `Accepted`) forbids a client store path key, so the repurpose option is closed and removal is the only remaining option | Nothing is missing for the direction of the decision; only the reading-documentation wording depends on it | Apply removal in Phase 4; the reading documentation changes accordingly | False |
| UNK-07 | Closed 2026-12-04: READ-tool availability when the Audit Writer is unavailable. The owner chose option C: READ tools are not audit-required operations, run without a committed audit event, health is `degraded`, side-effecting capabilities are `unavailable`, the READ `tool_exec` failure is counted and reported, and only READ `tool_exec` events are an approved silent-skip exception | The owner's explicit choice in the session of 2026-12-04; ADR-018 does not yet define the term, so REQ-016 amends it with that approval | Closed by the recorded decision; Phase 8 writes the ADR-018 definition and the health wording, the owner approval of the amendment is cited in the ADR Approval Record | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`' rows — this
table analyzes change-impact risk for those same files; it is not a separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/conftest.py` | Create | Medium (fixture shared by the whole suite) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_client.py` | Create | Low (new test file, no existing caller) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/client.py` | Create | Medium (new single entry point for the Agent and the ten server processes) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/shared/mcp_health_contract.py` | Modify | Medium (five readers across `shared`, `mcp_servers`, `agent`; pydeps reports no importer at max-bacon 2 because it is a leaf) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/shared/health_models.py` | Modify | Medium (health-body reader used by the lifecycle checker and the health service) | 1 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_tool_discovery.py` | Modify | Medium (pydeps: 189 internal importers within max-bacon 2) | 4 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/shared/models.py` | Modify | Medium (record shape read across `agent`; pydeps leaf, 0 importers within max-bacon 2) | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | High (pydeps: 372 internal importers within max-bacon 2; the service slot is read by every consumer) | 9 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | High (pydeps: 501 internal importers within max-bacon 2) | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | Medium (config dataclass read by every config consumer) | 16 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Medium (config builder path read by the loader gate) | 8 | High (94% single author) | not applicable (rsynced) |
| `scripts/shared/logger.py` | Modify | Medium (leaf, but the structured-log path every server uses) | 0 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/repository_gateway.py` | Modify | Low (one consumer, the gateway) | 3 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/audit_event_emitter.py` | Modify | Medium (pydeps: 119 internal importers within max-bacon 2) | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_audit.py` | Modify | Medium (pydeps: 126 internal importers within max-bacon 2) | 7 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/tool_approval.py` | Modify | Medium (pydeps: 149 internal importers within max-bacon 2) | 9 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/tool_result_audit.py` | Modify | Low (leaf, one importer: `scripts/agent/tool_runner.py`) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | High (pydeps: 236 internal importers within max-bacon 2) | 12 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_memory.py` | Modify | Low (command module, no cross-layer importer) | 2 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/session_title.py` | Modify | Low (command module, no cross-layer importer) | 1 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/resource_shutdown_coordinator.py` | Modify | Medium (shutdown path; 8150 B headroom under the 32768 B gate, re-measured 2026-12-04 at HEAD, was 8152 B; see UNK-04) | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/audit.py` | Modify | Medium (pydeps: 3 internal importers at max-bacon 2, but all ten servers reach the record through this boundary) | 6 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/dispatch.py` | Modify | Medium (pydeps: 41 internal importers within max-bacon 2) | 8 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/server.py` | Modify | High (pydeps: 62 internal importers within max-bacon 2; the ten entry files run through it) | 12 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/health_response.py` | Modify | Medium (pydeps: 47 internal importers within max-bacon 2) | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low (entry file; rebuild required, 9426 B headroom under the 32768 B gate, re-measured 2026-12-04; 1234 B was against the retired 24576 B gate) | 8 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/audit_target.py` | Modify | Low (value builder for one server) | 1 | High (80% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low (entry file; the counter behavior is process-local) | 6 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Low (entry file, vocabulary read only) | 5 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low (entry file) | 7 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_service_security.py` | Modify | Medium (28 B headroom against the gate, see UNK-04) | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low (entry file) | 5 | High (93% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_service.py` | Modify | Medium (3038 B headroom; the only shell-side writer) | 2 | High (90% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_server.py` | Modify | Low (entry file) | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | Low (entry file, wrapper change) | 7 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_service.py` | Modify | Low (one writer path) | 2 | High (91% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Low (entry file, wrapper change) | 7 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_service.py` | Modify | Low (one writer path) | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Low (entry file) | 7 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_audit_log_format.py` | Modify | Medium (28 audit assertions, the shape red line for the Agent unit) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_audit.py` | Modify | Medium (36 audit assertions over the five migrated sites) | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low (construction assertions) | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Medium (31 audit assertions) | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Medium (72 audit assertions, the highest-impact test consumer) | 19 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Medium (21 audit assertions on the execution record path) | 17 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_audit_redaction.py` | Modify | Low (2 audit assertions) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Medium (boundary assertions for all ten servers) | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_audit_target.py` | Modify | Low (15 audit assertions) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_cicd_audit.py` | Modify | Low (3 audit assertions) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify | Medium (31 audit assertions) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_server_audit_records.py` | Modify | Medium (the boundary test the MCP audit doc cites as proof) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Medium (50 audit assertions, the highest-impact MCP test) | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_dedup_audit_correlation.py` | Modify | Low (11 audit assertions) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_memory_consistency.py` | Modify | Low (28 audit assertions) | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_audit_emission_migration.py` | Create | Low (new test, excluded from the default run) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Modify | Low (one doc, read by the docs gates) | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Medium (the three-layer table other MCP docs point to instead of restating) | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Modify | Medium (the operational reading procedure operators use) | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium (read by the docs consistency gate for stale claims and NC markers) | 40 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Medium (an `Accepted` ADR; the amendment needs the recorded approval and is read by the ADR index check) | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify | Medium (the health-reason catalog other MCP docs cite) | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification. The change crosses the `agent`, `mcp_servers`, and `shared` layers, adds a new
module to an existing package, couples the health contract with a runtime availability state, and moves
persisted records from files to a store, so Path A is not applicable. The four Path B analyses were
completed before this section.

Architecture:
- One entry point per process. The client is the only place that knows the store, the shape, the
  vocabulary, and the unavailable state. A consumer builds no record and chooses no failure behavior.
- Failure behavior is a caller-visible state, not a log line. `AuditUnavailableError` in
  `scripts/agent/tool_exceptions.py` (line 41) is the precedent; the client state replaces it so both
  layers see the same distinction between wrote, failed, and unavailable.
- The health coupling is one source. The client state feeds `scripts/mcp_servers/health_response.py`
  through `scripts/shared/mcp_health_contract.py`, and `scripts/agent/services/mcp_tool_discovery.py`
  reads the contract rather than the tool catalog alone.
- Per-server vocabularies are registered in the shared registry, not duplicated, per the single-authority
  rule in `skills/DESIGN.md` Shared Vocabulary.

Import-layer analysis (`.importlinter`, 9 contracts, currently 0 broken):
- `shared-is-leaf`: `shared` may not import `agent`, `mcp_servers`, `rag`, or `db`. This is why the client
  cannot live in `scripts/shared/` if it uses the `audit_store` store.
- `db-only-uses-shared`: `db` may not import `agent`, `mcp_servers`, or `rag`.
- `mcp_servers-no-agent`: MCP consumers cannot import an Agent-side client, so the client must be
  reachable from both sides through `audit_store`.
- `agent-no-mdq`, `mdq-no-rag`, `rag_pipeline-no-mdq`, `eventbus-is-isolated`, `rag-no-agent-or-mcp_servers`
  are unaffected: the client imports nothing from any domain package.
- The `audit_store` contract added by Plan `auditsql002` is the contract the client must satisfy. No new
  contract is needed here.

Dependency graph (one consumer scan per seed, reports in `/tmp/opencode/scans/cycle3/`):
- `audit_logger`: 27 `scripts/` candidates — `agent/audit_event_emitter.py`, `agent/commands/cmd_memory.py`,
  `agent/commands/session_title.py`, `agent/context.py`, `agent/factory.py`, `agent/repository_gateway.py`,
  plus the MCP-side loggers; 290 `tests/` candidates.
- `AuditRecord`: 7 candidates, the definition in `scripts/mcp_servers/audit.py` plus `eventbus/audit.py`.
- `AuditUnavailableError`: 8 candidates, all Agent-side.
- `AuditEmission`: the definition plus the MCP servers.
- `_audit_log`: 21 candidates — the ten `*_server.py` entry files, the three `_audit_log_safe()` wrappers,
  `mdq/audit_target.py`, `mdq/search.py`, `mdq/index_decision.py`.
- `emit_plan_blocked`: 3 candidates.
- `audit_call_state`: zero consumers, because the table does not exist.
- Health side: `scripts/shared/mcp_health_contract.py` is read by `scripts/mcp_servers/health_response.py`,
  `scripts/mcp_servers/mdq/health_check.py`, `scripts/agent/shared/health_models.py`,
  `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/services/mcp_health.py`.
- Entry boundary: `deploy/build_binaries.sh` `ENTRIES` lines 160-171 list the ten entry files; no `main.py`
  exists; `scripts/mcp_servers/file/read_server.py` is the only entry file that is not an emitter.

Operational state (inspected 2026-12-03):
- The audit store database does not exist; no `AF_UNIX` usage exists anywhere in `scripts/`, so the
  transport decision in UNK-01 has no current code path.
- `ss -ltnp` shows one listening process: PID 249066 (`mcp_shell.bin`) on `127.0.0.1:8006`. `fuser` shows
  it holds `/opt/llm/db/mcp_dedup.sqlite`; `workflow.sqlite` is not held. Each of the ten server processes
  becomes a client of one writer, so concurrency and the single-writer rule are a deployment fact, not a
  test fact.
- `deploy/deploy.sh` rsyncs `scripts/`, `docs/`, `config/`, and `tools/`; the ten binaries are built by
  `deploy/build_binaries.sh`, so a client change requires a rebuild of all ten, and the `import pyan3`
  unavailability recorded in `rules/toolchain.md` means the import graph here comes from `pydeps`.
- Testmon-based suite: the recorded baseline was 1 failed / 17549 passed / 4 skipped. Re-checked 2026-12-03, the
  named failure (`tests/tools/test_check_workitem_structure.py`, 5 tests) does not reproduce and passes on its own,
  so the stale failure is not a baseline condition for this Plan; use the suite result at the time of the change
  as the red line, not the recorded 1 failed.
- Target-directory baseline, measured 2026-12-04: `tests/agent/workflow/`, `tests/mcp_servers/`, `tests/shared/`
  plus `tests/agent/test_tool_runner.py`, `tests/agent/test_dedup_audit_correlation.py`,
  `tests/agent/test_mcp_call_recovery.py`, `tests/agent/test_tool_preparation.py`: 6424 passed, 2 skipped, 0 failed.

Quality baseline (measured on the target files, 2026-12-03):
- radon, re-measured 2026-12-03 on the target rows: B for `scripts/mcp_servers/health_response.py` (7.5),
  `scripts/agent/tool_audit.py` (6.25), and C for `scripts/mcp_servers/mdq/audit_target.py` (13.0); every other
  target row is A, including `scripts/mcp_servers/dispatch.py` (4.375). Among the files cited as reference rows the
  non-A readings are `scripts/agent/http_lifecycle_health_checker.py` B (5.14), `scripts/audit_store/events.py`
  B (5.67), `scripts/mcp_servers/mdq/search.py` B (5.5). No F or D grade. Re-measured 2026-12-04 at HEAD:
  `scripts/mcp_servers/health_response.py` B (6.0), `scripts/agent/tool_audit.py` B (6.25),
  `scripts/mcp_servers/mdq/audit_target.py` C (13.0), `scripts/mcp_servers/dispatch.py` A (4.235); the reference-row
  readings are unchanged.
- vulture on the target files, re-measured 2026-12-03 at `--min-confidence 80`: 21 findings, all pre-existing
  and none created by this Plan — unused imports of `McpTool`
  (`scripts/mcp_servers/cicd/cicd_server.py:82`, `scripts/mcp_servers/github/github_server.py:73`,
  `scripts/mcp_servers/mdq/mdq_server.py:57`,
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:32`,
  `scripts/mcp_servers/shell/shell_server.py:34`,
  `scripts/mcp_servers/web_search/web_search_server.py:29`) and `Request`
  (`scripts/mcp_servers/github/github_server.py:42`), unused function parameters in
  `scripts/agent/context.py` (313-320), `scripts/agent/audit_event_emitter.py` (125-126),
  `scripts/mcp_servers/server.py` (89, 325, 327), `scripts/mcp_servers/github/github_server.py:138`,
  `scripts/mcp_servers/shell/shell_server.py:106`.
  The entry the plan names, `scripts/agent/context.py:316 unused variable 'retry_class'`, is one of them.
  Re-measured 2026-12-04 at HEAD with the same per-file method: 21 findings, the same set. A project-wide run at
  80% confidence reports 11 findings, of which only `scripts/mcp_servers/server.py:89` is on a target row, because
  vulture treats a name used in another file as used; the 21-finding figure is a per-file measurement.
- bandit on the target files, re-measured 2026-12-04 on the 37 script target rows (informational run, low
  severity included): 7 findings, all Low and all pre-existing — `B404` at
  `scripts/mcp_servers/shell/shell_service.py:48` (subprocess import), `B101` `assert_used` at
  `scripts/agent/commands/cmd_memory.py:142`, `scripts/mcp_servers/file/delete_server.py:264`,
  `scripts/mcp_servers/file/write_server.py:243`, `scripts/mcp_servers/git/git_server.py:392`, and `B105`
  `hardcoded_password_string` at `scripts/mcp_servers/cicd/cicd_server.py:439` and
  `scripts/mcp_servers/github/github_server.py:212`. 0 Medium or High findings across the target files, so the CI
  gate (`uv run bandit -q -r scripts/ -c pyproject.toml -ll`) reports nothing on them. The recorded claim of
  "1 Low-severity B404" counted only the B404 entry; the full informational run reports these seven.
- Module size: the gate is 32768 B after commit `8488752c6` (2026-12-03); the smallest measured headroom on
  2026-12-03 is 8152 B (`scripts/agent/resource_shutdown_coordinator.py`), previously recorded as `-40 B` against
  the retired 24576 B gate (see UNK-04). Re-measured 2026-12-04 at HEAD under the 32768 B gate:
  `scripts/agent/resource_shutdown_coordinator.py` 8150 B (was 8152 B; the file gained 2 B in `1d90c0ded`), `scripts/mcp_servers/mdq/mdq_server.py` 9426 B,
  `scripts/mcp_servers/github/github_service_security.py` 8220 B, `scripts/mcp_servers/shell/shell_service.py`
  11230 B; the 1234 B, 28 B, and 3038 B figures in `## Affected areas` were measured against the retired
  24576 B gate and are corrected in those rows.
- diff-cover: no covered diff lines at the time of this report; the threshold is 90 (`rules/toolchain.md` §7),
  so coverage must be measured after the first migrated consumer lands.
- `git-fame` churn and bus factor are recorded in `## Affected areas`.
- Assertion counts: the per-file counts in `## Tests` and `## Affected areas` are the test-scan analysis
  counts and are not reproducible from the retained scan evidence in `/tmp/opencode/scans/cycle3/`. Recomputed
  on 2026-12-03 as assert statements per file, they read: `test_audit_log_format.py` 62 (29 naming audit),
  `test_tool_audit.py` 70 (33), `test_agent_factory.py` 65 (1), `test_tool_approval_preflight.py` 113 (25),
  `test_orchestrator.py` 295 (8), `test_tool_runner.py` 251 (4), `test_audit_redaction.py` 41 (7),
  `test_audit_target.py` 35 (30), `test_cicd_audit.py` 51 (26), `test_web_search_audit.py` 81 (57),
  `test_file_server_audit_records.py` 36 (21), `test_git_security_compliance.py` 129 (19),
  `test_dedup_audit_correlation.py` 14 (12), `test_memory_consistency.py` 62 (1). The recorded counts must be
  re-measured with a stated method before they are used as a red-line baseline. Re-measured 2026-12-04 with the
  stated method (lines containing `assert`; the parenthetical is the lines that also name `audit` on the same line):
  `test_audit_log_format.py` 62 (4), `test_tool_audit.py` 87 (17), `test_agent_factory.py` 94 (1),
  `test_tool_approval_preflight.py` 129 (6), `test_orchestrator.py` 348 (5), `test_tool_runner.py` 313 (2),
  `test_audit_redaction.py` 41 (2), `test_audit_target.py` 35 (15), `test_cicd_audit.py` 52 (2),
  `test_web_search_audit.py` 81 (31), `test_file_server_audit_records.py` 47 (1),
  `test_git_security_compliance.py` 133 (4), `test_dedup_audit_correlation.py` 14 (9),
  `test_memory_consistency.py` 78 (0). Eight totals drifted from the 2026-12-03 record; the parenthetical
  sub-counts cannot be reproduced with this method, so only the per-file totals are usable as a baseline; the
  counts quoted in `## Tests` and `## Affected areas` are the unreproducible scan counts and the re-measured
  totals above supersede them.

## Implementation steps
Each step description cites rows of `Implementation Target Files` in 1-indexed row order.

1. **Phase 1: Test-first red line for the client** (Unit A)
   - [ ] Add the client fixture and the failing assertions for one append path, the unavailable state, and
     caller identity (REQ-001, REQ-002, REQ-009; `tests/conftest.py`, `tests/audit_store/test_client.py`)
2. **Phase 2: Client module** (Unit A; `UNK-01` and `UNK-03` closed by the recorded approval of 2026-12-03, `UNK-02` closed 2026-12-04)
   - [ ] Implement the client as the only append path, with the explicit failure state and caller identity,
     reading the shape and vocabularies from the contract defined by Plan `auditsql002` (REQ-001, REQ-002,
     REQ-005, REQ-006, REQ-009; `scripts/audit_store/client.py`)
3. **Phase 3: Health coupling** (Unit B)
   - [ ] Add the availability field to the health contract and read it in the Agent health reader and the
     tool-readiness decision (REQ-010; `scripts/shared/mcp_health_contract.py`,
     `scripts/agent/shared/health_models.py`, `scripts/agent/services/mcp_tool_discovery.py`)
4. **Phase 4: Agent shape, slot, and config** (Unit C)
   - [ ] Replace the local record shapes with the contract shape (REQ-005, REQ-007;
     `scripts/agent/shared/models.py`)
   - [ ] Replace the audit-logger service slot with the client slot (REQ-001, REQ-002;
     `scripts/agent/context.py`, `scripts/agent/factory.py`, `scripts/agent/repository_gateway.py`)
   - [ ] Retire the `audit_log_file` key and the audit-log example path (REQ-013;
     `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `scripts/shared/logger.py`)
5. **Phase 5: Agent emitters** (Unit C)
   - [ ] Migrate `scripts/agent/audit_event_emitter.py` (REQ-005, REQ-007, REQ-008) and
     `scripts/agent/tool_audit.py` (REQ-002, REQ-003, REQ-005), including the five skip sites
   - [ ] Migrate `scripts/agent/tool_approval.py` (REQ-005, REQ-006, REQ-014),
     `scripts/agent/tool_result_audit.py` (REQ-001, REQ-003, REQ-005, REQ-009), and
     `scripts/agent/orchestrator.py` (REQ-011, REQ-014)
   - [ ] Migrate `scripts/agent/commands/cmd_memory.py` (REQ-002, REQ-005),
     `scripts/agent/commands/session_title.py` (REQ-001, REQ-005), and
     `scripts/agent/resource_shutdown_coordinator.py` (REQ-012)
6. **Phase 6: MCP sink, boundary, and consumers** (Unit D)
   - [ ] Make `scripts/mcp_servers/audit.py` a consumer of the client and the contract (REQ-001, REQ-005,
     REQ-006, REQ-009)
   - [ ] Report the unavailable state at the call boundary and pass caller identity once
     (`scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/server.py`; REQ-002, REQ-009, REQ-011)
   - [ ] Report audit availability in the health body (`scripts/mcp_servers/health_response.py`; REQ-010)
   - [ ] Migrate the vocabulary consumers: `scripts/mcp_servers/mdq/mdq_server.py`,
     `scripts/mcp_servers/mdq/audit_target.py`, `scripts/mcp_servers/cicd/cicd_server.py`,
     `scripts/mcp_servers/web_search/web_search_server.py` (REQ-006)
   - [ ] Migrate the entry-file boundaries: `scripts/mcp_servers/github/github_server.py`,
     `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/git/git_server.py`,
     `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (REQ-002, REQ-009, REQ-011)
   - [ ] Replace the four dedicated file writers with client appends and retain `outcome_unknown`:
     `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/shell/shell_service.py`,
     `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/file/delete_service.py`
     (REQ-001, REQ-003, REQ-013); the `_audit_log_safe()` wrappers in
     `scripts/mcp_servers/file/write_server.py` and `scripts/mcp_servers/file/delete_server.py` stop
     swallowing the failure (REQ-002, REQ-011, REQ-014)
7. **Phase 7: Test completion** (Unit E)
   - [ ] Update the enumerated Agent assertions without weakening them (REQ-014;
     `tests/agent/test_audit_log_format.py`, `tests/agent/test_tool_audit.py`,
     `tests/agent/test_agent_factory.py`, `tests/agent/test_tool_approval_preflight.py`,
     `tests/agent/test_orchestrator.py`, `tests/agent/test_tool_runner.py`,
     `tests/agent/test_dedup_audit_correlation.py`, `tests/agent/commands/test_memory_consistency.py`)
   - [ ] Update the enumerated MCP assertions (REQ-014; `tests/mcp_servers/test_audit_redaction.py`,
     `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/mdq/test_audit_target.py`,
     `tests/mcp_servers/cicd/test_cicd_audit.py`, `tests/mcp_servers/web_search/test_web_search_audit.py`,
     `tests/mcp_servers/file/test_file_server_audit_records.py`,
     `tests/mcp_servers/git/test_git_security_compliance.py`)
   - [ ] Add the cross-layer integration test (REQ-014; `tests/integration/test_audit_emission_migration.py`)
8. **Phase 8: Documentation** (Unit F)
   - [ ] Rewrite the audit model in the Agent and MCP docs, retire the log-file reading procedure, and
     resolve the governance entry, and amend ADR-018 and the health document for the READ-tool rule (REQ-013, REQ-015, REQ-016; `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`,
     `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`,
     `docs/00_governance/governance_03_issue-and-uncertainty-management.md`,
     `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`)
9. **Phase 9: Validation** (validation only, no target row)
   - [ ] Run the toolchain sequence, the import-layer contract check, the docs gates, the module-size gate,
     the taxonomy gate, and the testmon suite recorded in the Validation plan (AC-14, AC-15)

### Release units
**Unit**: A client | **Phases**: 1, 2 | **Reason**: the test-first row and the module it tests; releasable on its own (`UNK-01`, `UNK-02` closed 2026-12-04, and `UNK-03` closed)
**Unit**: B health coupling | **Phases**: 3 | **Reason**: the contract field, its reader, and the readiness decision move together; no store dependency
**Unit**: C Agent emitters | **Phases**: 4, 5 | **Reason**: the Agent shape, service slot, config key, and emission sites move together; a shape change cannot release without its assertions
**Unit**: D MCP consumers | **Phases**: 6 | **Reason**: the sink, the call boundary, the vocabularies, and the four file writers move together; each entry file must be rebuilt
**Unit**: E tests | **Phases**: 7 | **Reason**: completion tests per unit plus the cross-layer integration test
**Unit**: F documentation | **Phases**: 8 | **Reason**: the docs that describe the file-based model are stale as soon as Unit D lands
## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/audit_store/test_client.py` | Unit, test-first red line | `uv run pytest tests/audit_store/test_client.py -q` | Fails before Phase 2, passes after |
| `scripts/audit_store/client.py` | Unit against the red line | `uv run pytest tests/audit_store/ -q` | Passes; asserts one append path, unavailable state, caller identity |
| `scripts/shared/mcp_health_contract.py`, `scripts/agent/shared/health_models.py`, `scripts/agent/services/mcp_tool_discovery.py` | Unit | `uv run pytest tests/mcp_servers/test_server_logging_sinks.py tests/agent/shared/test_mcp_health_interpretation.py -q` | Availability reported through one source |
| Health manifest consistency | Gate | `uv run python tools/generate_reference_table.py --type health && uv run python tools/check_docs_quality.py` | No drift for the health-contracts manifest |
| Agent consumers | Unit | `uv run pytest tests/agent/ -q` | Passes with no assertion weakened |
| MCP consumers | Unit | `uv run pytest tests/mcp_servers/ -q` | Passes; no test asserts a dedicated audit file; `tests/mcp_servers/file/test_delete_service.py` stays green and the new failed-append test in `tests/mcp_servers/file/test_file_server_audit_records.py` passes (decision of 2026-12-04, UNK-02) |
| Cross-layer path | Integration | `uv run pytest tests/integration/test_audit_emission_migration.py -q -m integration` | Client, consumer, and store agree in one run |
| Import-layer contract | Architecture gate | `PYTHONPATH=scripts uv run lint-imports` | 10 or more contracts, 0 broken |
| All changed files | Toolchain sequence | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy scripts`, `uv run python tools/check_module_size.py`, `uv run python tools/check_architecture.py`, `uv run bandit -q -r scripts`, `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run diff-cover --compare-branch origin/main .coverage-report.xml --fail-under 90` | Pass; module-size gate re-checked for the five files with little headroom (UNK-04) |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` after `git add -N` for new docs | Pass; no stale claim, no unregistered NC marker |
| Plan structure | Workitem gates | `uv run python tools/check_workitem_structure.py plans/20261203-092459_auditsql003_audit-emission-migration.md` and `uv run python tools/check_workitem_traceability.py --insert` | Pass; `tests/tools/test_check_workitem_structure.py` reports no finding for this file |

## Risks
- **Risk**: migrating the shape before issue 004's naming decisions are frozen moves assertions twice, so a
  test can be weakened by accident → **Mitigation**: freeze issue 004's Plan before Phase 4 and Phase 5, and
  move assertions as a unit rather than deleting them.
- **Risk**: the ten MCP entry files each become a client of one writer; a writer failure becomes a
  tool-execution failure for every server, which changes production behavior for currently best-effort
  servers → **Mitigation**: the fail-closed decision was approved on 2026-12-03, so every client reports the
  refusal rather than swallowing it; the per-server policies recorded on 2026-11-27 stay only for legacy
  JSON-lines code until a consumer is migrated, and the tests that assert them are updated in Phase 7. The
  residual exposure is that one Writer outage denies tool execution for all ten servers, which is reported
  through the health contract as a capability state.
- **Risk**: five target files are close to the module-size gate, and an import plus an error path can push
  one over → **Mitigation**: run `tools/check_module_size.py` after each phase; split only with owner
  confirmation (UNK-04).
- **Risk**: the health coupling can make a tool report `ready` while audit is unavailable, or refuse a tool
  that does not emit audit records, such as file-read-mcp → **Mitigation**: the readiness decision reads the
  contract field only for servers that emit records; the inventory states which entry files are emitters.
- **Risk**: the path migration makes documented reading procedures wrong before the store query exists
  (issue 005 owns query and export) → **Mitigation**: the reading doc change is limited to naming the store
  as the source and removing the retired file paths; query implementation is out of scope.
- **Risk**: the client is in a package whose contract exists only on paper (no store, no Writer, recorded as
  `SHARED-009`), so Unit A cannot be executed as written against a real store → **Mitigation**: run Unit A's
  assertions against a stand-in writer; the Plan stays `Draft` and is reported as blocked until the naming
  decisions owned by issue 004 are frozen.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Test-first red line for the client: `tests/conftest.py`, `tests/audit_store/test_client.py` | Completed | 20261206-091653 | 20261206-091653 | gap recorded: no procedure doc for `tests/audit_store/test_client.py`; its 12 assertions ran through the row 01 fixture. `tests/conftest.py` names no test case, so the measured count is the test file's: 12 passed |
| 2 | Client module: `scripts/audit_store/client.py` | Completed | 20261206-091653 | 20261206-091653 | `UNK-01`, `UNK-02` (closed 2026-12-04), and `UNK-03` closed; measured 12 passed for `tests/audit_store/test_client.py` |
| 3 | Health coupling: `scripts/shared/mcp_health_contract.py`, `scripts/agent/shared/health_models.py`, `scripts/agent/services/mcp_tool_discovery.py` | Completed | — | 20261206-091219 |  |
| 4 | Agent shape, slot, config: `scripts/agent/shared/models.py`, `scripts/agent/context.py`, `scripts/agent/factory.py`, `scripts/agent/repository_gateway.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `scripts/shared/logger.py` | Completed | — | 20261206-091219 |  |
| 5 | Agent emitters: `scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_audit.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/orchestrator.py`, `scripts/agent/commands/cmd_memory.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/resource_shutdown_coordinator.py` | Completed | — | 20261206-091219 |  |
| 6 | MCP sink, boundary, consumers: `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/server.py`, `scripts/mcp_servers/health_response.py`, and the enumerated `scripts/mcp_servers/` rows | Completed | — | 20261206-091219 |  |
| 7 | Test completion: the enumerated `tests/agent/`, `tests/mcp_servers/`, and `tests/integration/` rows | Completed | 20261206-091653 | 20261206-091653 | measured per file: test_audit_log_format.py 32, test_file_server_audit_records.py 7, test_dedup_audit_correlation.py 1, test_audit_emission_migration.py 1 (integration marker); gap recorded: no procedure doc for the other enumerated test files, so they received minimal updates only; the row's own Procedure doc for `tests/integration/test_audit_emission_migration.py` (row 55) is what closed the file |
| 8 | Documentation: `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Completed | — | 20261206-091219 |  |
| 9 | Validation and deployment, no target row | Completed | 20261206-092620 | 20261206-092620 | full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate; fast gates pass; mypy CI invocation clean; tests/tools/ 3226 passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | UNK-01: the ADR-018 transport, caller authentication, permission, and fail-closed decisions were `Proposed` | Yes | 2026-12-03, maintainer approval recorded in ADR-018's Approval Record; `AAL-043` removed from the ledger |
| — | UNK-02: the File write audit policy was an open owner decision. Decided 2026-12-04: mandatory fail-closed audit evidence written through the single client to `audit.sqlite`, not non-evidence observability; `write_service.py` reports `applied_audit_failed` on a failed append, never success; inside ADR-018 INV-04 and INV-06 | Yes | 2026-12-04, owner approval recorded in UNK-02 |
| — | UNK-03: whether the counted-failure and raise-on-failure policies are replaced by one fail-closed policy | Yes | 2026-12-03, ADR-018 Decision 7 and INV-04 in the accepted decision set; the per-server decisions recorded on 2026-11-27 stay only for legacy JSON-lines code |
| — | Dependency: the naming and semantic decisions owned by issue 004 and Plan `auditsql004` are not frozen, so this Plan cannot be executed before that Plan's rows freeze (`AUDIT-PLAN-TARGET-PATHS-001`) | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261204-112240_01_tests_conftest.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-112240_03_scripts_audit_store_client.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-112240_04_scripts_shared_mcp_health_contract.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-112240_05_scripts_agent_shared_health_models.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-112240_06_scripts_agent_services_mcp_tool_discovery.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-112240_07_scripts_agent_shared_models.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-112240_08_scripts_agent_context.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-112240_09_scripts_agent_factory.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-112240_10_scripts_agent_config_dataclasses.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-112240_11_scripts_agent_config_builders.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-112240_12_scripts_shared_logger.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-112240_13_scripts_agent_repository_gateway.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-112240_14_scripts_agent_audit_event_emitter.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_15_scripts_agent_tool_audit.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_16_scripts_agent_tool_approval.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_17_scripts_agent_tool_result_audit.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_18_scripts_agent_orchestrator.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_19_scripts_agent_commands_cmd_memory.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_20_scripts_agent_commands_session_title.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_21_scripts_agent_resource_shutdown_coordinator.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-112240_22_scripts_mcp_servers_audit.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_23_scripts_mcp_servers_dispatch.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_24_scripts_mcp_servers_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_25_scripts_mcp_servers_health_response.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_26_scripts_mcp_servers_mdq_mdq_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_27_scripts_mcp_servers_mdq_audit_target.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_28_scripts_mcp_servers_cicd_cicd_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_29_scripts_mcp_servers_web_search_web_search_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_30_scripts_mcp_servers_github_github_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_31_scripts_mcp_servers_github_github_service_security.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_32_scripts_mcp_servers_shell_shell_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_33_scripts_mcp_servers_shell_shell_service.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_34_scripts_mcp_servers_git_git_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_35_scripts_mcp_servers_file_write_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_36_scripts_mcp_servers_file_write_service.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_37_scripts_mcp_servers_file_delete_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_38_scripts_mcp_servers_file_delete_service.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_39_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-112240_40_tests_agent_test_audit_log_format.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-112240_51_tests_mcp_servers_file_test_file_server_audit_records.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-112240_53_tests_agent_test_dedup_audit_correlation.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-112240_55_tests_integration_test_audit_emission_migration.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-112240_56_docs_23_agent_agent_10_02_operations-and-observability-audit-and-otel.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-112240_57_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-112240_58_docs_22_mcp_mcp_06_05_reading-audit-logs.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-112240_59_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-112240_60_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-112240_61_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 8 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in `issue-to-plan`
- **Evidence revision**: dab39ffe8b2adf93ba039eaf952b56f08977d717
- **Revision note**: re-recorded 2026-12-04. The claims marked `re-measured 2026-12-04` were verified at this revision; the rest were verified at `c8afb2841e896262ad1b3ea9deb59deb6e649ea2`. A rebase brought commits (`1d90c0ded`, `23ac5048d`) that changed four cited files, so `check_evidence_freshness.py check` reports them as changed; each was re-read at HEAD `1beffd95c` and the claim holds: `NC-004` still spans lines 406-423 with its Evidence field at 413, `SHARED-009` is still at line 294, `docs/00_index.md` still maps the governance doc at lines 87 and 174, and `AAL-043` is absent from the ledger. ADR-018's Decision 4 rationale moved to lines 150-154 and the target-row citation was corrected.

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/conftest.py` | 1 | AC-14 | N/A | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `tests/audit_store/test_client.py` | 1 | AC-1, AC-2, AC-9 | N/A | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `tests/audit_store/test_client.py` | 1 | AC-1, AC-2, AC-9 | N/A | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `tests/audit_store/test_client.py` | 1 | AC-1, AC-2, AC-9 | N/A | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/audit_store/client.py` | 2 | AC-1, AC-2, AC-9 | `tests/audit_store/test_client.py` | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/audit_store/client.py` | 2 | AC-1, AC-2, AC-9 | `tests/audit_store/test_client.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `scripts/audit_store/client.py` | 2 | AC-1, AC-2, AC-9 | `tests/audit_store/test_client.py` | Explicit in issue |
| REQ-010 | Required Changes (audit availability coupled with health and tool discovery) | `scripts/shared/mcp_health_contract.py` | 3 | AC-10 | `tests/mcp_servers/test_server_logging_sinks.py` | Explicit in issue |
| REQ-010 | Required Changes (audit availability coupled with health and tool discovery) | `scripts/agent/shared/health_models.py` | 3 | AC-10 | `tests/agent/shared/test_mcp_health_interpretation.py` | Explicit in issue |
| REQ-010 | Required Changes (audit availability coupled with health and tool discovery) | `scripts/agent/services/mcp_tool_discovery.py` | 3 | AC-10, AC-11 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `scripts/agent/services/mcp_tool_discovery.py` | 3 | AC-10, AC-11 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/shared/models.py` | 4 | AC-5, AC-7 | `tests/agent/test_audit_log_format.py` | Explicit in issue |
| REQ-007 | Unresolved Questions (field meanings, naming owned by issue 004) | `scripts/agent/shared/models.py` | 4 | AC-5, AC-7 | `tests/agent/test_audit_log_format.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/agent/context.py` | 4 | AC-1, AC-2 | `tests/agent/test_context.py` | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/agent/context.py` | 4 | AC-1, AC-2 | `tests/agent/test_context.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/agent/factory.py` | 4 | AC-1, AC-2, AC-13 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/agent/factory.py` | 4 | AC-1, AC-2, AC-13 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/agent/factory.py` | 4 | AC-1, AC-2, AC-13 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/agent/config_dataclasses.py` | 4 | AC-13 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/agent/config_builders.py` | 4 | AC-13 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/shared/logger.py` | 4 | AC-13 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/agent/repository_gateway.py` | 4 | AC-1, AC-5 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/repository_gateway.py` | 4 | AC-1, AC-5 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/audit_event_emitter.py` | 5 | AC-5, AC-7, AC-8 | `tests/agent/test_audit_log_format.py` | Explicit in issue |
| REQ-007 | Unresolved Questions (field meanings, naming owned by issue 004) | `scripts/agent/audit_event_emitter.py` | 5 | AC-5, AC-7, AC-8 | `tests/agent/test_audit_log_format.py` | Explicit in issue |
| REQ-008 | Unresolved Questions (timestamp meaning) | `scripts/agent/audit_event_emitter.py` | 5 | AC-5, AC-7, AC-8 | `tests/agent/test_audit_log_format.py` | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/agent/tool_audit.py` | 5 | AC-2, AC-3, AC-5 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `scripts/agent/tool_audit.py` | 5 | AC-2, AC-3, AC-5 | `tests/agent/test_tool_audit.py` | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/tool_audit.py` | 5 | AC-2, AC-3, AC-5 | `tests/agent/test_tool_audit.py` | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/tool_approval.py` | 5 | AC-5, AC-6, AC-14 | `tests/agent/test_tool_approval_preflight.py` | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `scripts/agent/tool_approval.py` | 5 | AC-5, AC-6, AC-14 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `scripts/agent/tool_approval.py` | 5 | AC-5, AC-6, AC-14 | `tests/agent/test_tool_approval_preflight.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/agent/tool_result_audit.py` | 5 | AC-1, AC-3, AC-5, AC-9 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `scripts/agent/tool_result_audit.py` | 5 | AC-1, AC-3, AC-5, AC-9 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/tool_result_audit.py` | 5 | AC-1, AC-3, AC-5, AC-9 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-009 | Required Changes (correlation fields) | `scripts/agent/tool_result_audit.py` | 5 | AC-1, AC-3, AC-5, AC-9 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `scripts/agent/orchestrator.py` | 5 | AC-11, AC-14 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `scripts/agent/orchestrator.py` | 5 | AC-11, AC-14 | `tests/agent/test_orchestrator.py` | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/agent/commands/cmd_memory.py` | 5 | AC-2, AC-5 | `tests/agent/commands/test_memory_consistency.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/commands/cmd_memory.py` | 5 | AC-2, AC-5 | `tests/agent/commands/test_memory_consistency.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/agent/commands/session_title.py` | 5 | AC-1, AC-5 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/agent/commands/session_title.py` | 5 | AC-1, AC-5 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-012 | Required Changes (shutdown flush completed or refused) | `scripts/agent/resource_shutdown_coordinator.py` | 5 | AC-12 | `tests/agent/test_resource_shutdown_coordinator.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/mcp_servers/audit.py` | 6 | AC-1, AC-5, AC-6, AC-9 | `tests/mcp_servers/test_audit_redaction.py` | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/mcp_servers/audit.py` | 6 | AC-1, AC-5, AC-6, AC-9 | `tests/mcp_servers/test_audit_redaction.py` | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `scripts/mcp_servers/audit.py` | 6 | AC-1, AC-5, AC-6, AC-9 | `tests/mcp_servers/test_audit_redaction.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `scripts/mcp_servers/audit.py` | 6 | AC-1, AC-5, AC-6, AC-9 | `tests/mcp_servers/test_audit_redaction.py` | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/mcp_servers/dispatch.py` | 6 | AC-2, AC-9, AC-11 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `scripts/mcp_servers/dispatch.py` | 6 | AC-2, AC-9, AC-11 | `tests/mcp_servers/test_mcp_dispatch.py` | Explicit in issue |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `scripts/mcp_servers/dispatch.py` | 6 | AC-2, AC-9, AC-11 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `scripts/mcp_servers/server.py` | 6 | AC-9 | `tests/mcp_servers/test_mcp_server_base.py` | Explicit in issue |
| REQ-010 | Required Changes (audit availability coupled with health and tool discovery) | `scripts/mcp_servers/health_response.py` | 6 | AC-10 | `tests/mcp_servers/test_server_logging_sinks.py` | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `scripts/mcp_servers/mdq/mdq_server.py` | 6 | AC-6 | `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/mcp_servers/mdq/audit_target.py` | 6 | AC-5, AC-6 | `tests/mcp_servers/mdq/test_audit_target.py` | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `scripts/mcp_servers/mdq/audit_target.py` | 6 | AC-5, AC-6 | `tests/mcp_servers/mdq/test_audit_target.py` | Confirmed by repository evidence |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `scripts/mcp_servers/cicd/cicd_server.py` | 6 | AC-6, AC-11, AC-14 | `tests/mcp_servers/cicd/test_cicd_audit.py` | Confirmed by repository evidence |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `scripts/mcp_servers/cicd/cicd_server.py` | 6 | AC-6, AC-11, AC-14 | `tests/mcp_servers/cicd/test_cicd_audit.py` | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `scripts/mcp_servers/cicd/cicd_server.py` | 6 | AC-6, AC-11, AC-14 | `tests/mcp_servers/cicd/test_cicd_audit.py` | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `scripts/mcp_servers/web_search/web_search_server.py` | 6 | AC-6 | `tests/mcp_servers/web_search/test_web_search_audit.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/mcp_servers/github/github_server.py` | 6 | AC-2, AC-9 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `scripts/mcp_servers/github/github_server.py` | 6 | AC-2, AC-9 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/mcp_servers/github/github_service_security.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/github/test_github_write_outcomes.py` | Explicit in issue |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `scripts/mcp_servers/github/github_service_security.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/github/test_github_write_outcomes.py` | Explicit in issue |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/mcp_servers/github/github_service_security.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/github/test_github_write_outcomes.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/mcp_servers/shell/shell_server.py` | 6 | AC-2, AC-9 | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `scripts/mcp_servers/shell/shell_server.py` | 6 | AC-2, AC-9 | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/mcp_servers/shell/shell_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Explicit in issue |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `scripts/mcp_servers/shell/shell_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Explicit in issue |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/mcp_servers/shell/shell_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/mcp_servers/git/git_server.py` | 6 | AC-2, AC-5, AC-11 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `scripts/mcp_servers/git/git_server.py` | 6 | AC-2, AC-5, AC-11 | `tests/mcp_servers/git/test_git_security_compliance.py` | Explicit in issue |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `scripts/mcp_servers/git/git_server.py` | 6 | AC-2, AC-5, AC-11 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/mcp_servers/file/write_server.py` | 6 | AC-2, AC-11, AC-14 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `scripts/mcp_servers/file/write_server.py` | 6 | AC-2, AC-11, AC-14 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `scripts/mcp_servers/file/write_server.py` | 6 | AC-2, AC-11, AC-14 | `tests/mcp_servers/file/test_call_tool_validation.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/mcp_servers/file/write_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Explicit in issue |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `scripts/mcp_servers/file/write_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Explicit in issue |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/mcp_servers/file/write_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/file/test_file_server_audit_records.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/mcp_servers/file/delete_server.py` | 6 | AC-2, AC-11, AC-14 | `tests/mcp_servers/file/test_delete_service.py` | Confirmed by repository evidence |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `scripts/mcp_servers/file/delete_server.py` | 6 | AC-2, AC-11, AC-14 | `tests/mcp_servers/file/test_delete_service.py` | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `scripts/mcp_servers/file/delete_server.py` | 6 | AC-2, AC-11, AC-14 | `tests/mcp_servers/file/test_delete_service.py` | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `scripts/mcp_servers/file/delete_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/file/test_delete_service.py` | Explicit in issue |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `scripts/mcp_servers/file/delete_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/file/test_delete_service.py` | Explicit in issue |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `scripts/mcp_servers/file/delete_service.py` | 6 | AC-1, AC-3, AC-13 | `tests/mcp_servers/file/test_delete_service.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (failure and unavailability states) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 6 | AC-2, AC-9 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (correlation fields) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 6 | AC-2, AC-9 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/test_audit_log_format.py` | 7 | AC-14, AC-7 | N/A | Explicit in issue |
| REQ-007 | Unresolved Questions (field meanings, naming owned by issue 004) | `tests/agent/test_audit_log_format.py` | 7 | AC-14, AC-7 | N/A | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `tests/agent/test_tool_audit.py` | 7 | AC-2, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/test_tool_audit.py` | 7 | AC-2, AC-14 | N/A | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `tests/agent/test_agent_factory.py` | 7 | AC-1, AC-14 | N/A | Explicit in issue |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/test_agent_factory.py` | 7 | AC-1, AC-14 | N/A | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `tests/agent/test_tool_approval_preflight.py` | 7 | AC-5, AC-14 | N/A | Explicit in issue |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/test_tool_approval_preflight.py` | 7 | AC-5, AC-14 | N/A | Explicit in issue |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `tests/agent/test_orchestrator.py` | 7 | AC-11, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/test_orchestrator.py` | 7 | AC-11, AC-14 | N/A | Explicit in issue |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `tests/agent/test_tool_runner.py` | 7 | AC-3, AC-14 | N/A | Explicit in issue |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/test_tool_runner.py` | 7 | AC-3, AC-14 | N/A | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `tests/mcp_servers/test_audit_redaction.py` | 7 | AC-5, AC-6, AC-14 | N/A | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `tests/mcp_servers/test_audit_redaction.py` | 7 | AC-5, AC-6, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/mcp_servers/test_audit_redaction.py` | 7 | AC-5, AC-6, AC-14 | N/A | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `tests/mcp_servers/test_mcp_dispatch.py` | 7 | AC-2, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/mcp_servers/test_mcp_dispatch.py` | 7 | AC-2, AC-14 | N/A | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `tests/mcp_servers/mdq/test_audit_target.py` | 7 | AC-6, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/mcp_servers/mdq/test_audit_target.py` | 7 | AC-6, AC-14 | N/A | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `tests/mcp_servers/cicd/test_cicd_audit.py` | 7 | AC-6, AC-11, AC-14 | N/A | Confirmed by repository evidence |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `tests/mcp_servers/cicd/test_cicd_audit.py` | 7 | AC-6, AC-11, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/mcp_servers/cicd/test_cicd_audit.py` | 7 | AC-6, AC-11, AC-14 | N/A | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `tests/mcp_servers/web_search/test_web_search_audit.py` | 7 | AC-6, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/mcp_servers/web_search/test_web_search_audit.py` | 7 | AC-6, AC-14 | N/A | Explicit in issue |
| REQ-001 | Required Changes (single audit-domain entry point) | `tests/mcp_servers/file/test_file_server_audit_records.py` | 7 | AC-1, AC-3, AC-14 | N/A | Explicit in issue |
| REQ-003 | Required Changes (`outcome_unknown` retained) | `tests/mcp_servers/file/test_file_server_audit_records.py` | 7 | AC-1, AC-3, AC-14 | N/A | Explicit in issue |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/mcp_servers/file/test_file_server_audit_records.py` | 7 | AC-1, AC-3, AC-14 | N/A | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `tests/mcp_servers/git/test_git_security_compliance.py` | 7 | AC-5, AC-11, AC-14 | N/A | Explicit in issue |
| REQ-011 | Adversarial Verification (audit failure inside exception handling) | `tests/mcp_servers/git/test_git_security_compliance.py` | 7 | AC-5, AC-11, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/mcp_servers/git/test_git_security_compliance.py` | 7 | AC-5, AC-11, AC-14 | N/A | Explicit in issue |
| REQ-009 | Required Changes (correlation fields) | `tests/agent/test_dedup_audit_correlation.py` | 7 | AC-9, AC-14 | N/A | Explicit in issue |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/test_dedup_audit_correlation.py` | 7 | AC-9, AC-14 | N/A | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `tests/agent/commands/test_memory_consistency.py` | 7 | AC-2, AC-14 | N/A | Confirmed by repository evidence |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/agent/commands/test_memory_consistency.py` | 7 | AC-2, AC-14 | N/A | Explicit in issue |
| REQ-014 | Testing Expectations (test-first pairing per unit) | `tests/integration/test_audit_emission_migration.py` | 7 | AC-14 | N/A | Explicit in issue |
| REQ-002 | Required Changes (failure and unavailability states) | `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | 8 | AC-2, AC-15 | N/A | Confirmed by repository evidence |
| REQ-015 | Documentation Impact | `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | 8 | AC-2, AC-15 | N/A | Explicit in issue |
| REQ-004 | Target Files or Areas (consumer inventory) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 8 | AC-4, AC-1, AC-5, AC-6, AC-15 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes (single audit-domain entry point) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 8 | AC-4, AC-1, AC-5, AC-6, AC-15 | N/A | Explicit in issue |
| REQ-005 | Required Changes (one record shape for approval/request/exec/readiness) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 8 | AC-4, AC-1, AC-5, AC-6, AC-15 | N/A | Explicit in issue |
| REQ-006 | Unresolved Questions (vocabularies decided by consumers) | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 8 | AC-4, AC-1, AC-5, AC-6, AC-15 | N/A | Confirmed by repository evidence |
| REQ-015 | Documentation Impact | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 8 | AC-4, AC-1, AC-5, AC-6, AC-15 | N/A | Explicit in issue |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | 8 | AC-13, AC-15 | N/A | Confirmed by repository evidence |
| REQ-015 | Documentation Impact | `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | 8 | AC-13, AC-15 | N/A | Explicit in issue |
| REQ-015 | Documentation Impact | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 8 | AC-15 | N/A | Explicit in issue |
| REQ-016 | Unresolved Questions (read-only start when the Writer is unavailable) | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 8 | AC-16 | docs gate | Confirmed by repository evidence |
| REQ-016 | Unresolved Questions (read-only start when the Writer is unavailable) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 8 | AC-16 | docs gate | Confirmed by repository evidence |
| REQ-010 | Required Changes (audit availability coupled with health and tool discovery) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 8 | AC-10, AC-16 | docs gate | Confirmed by repository evidence |
| REQ-013 | Target Files or Areas (audit-log path and reader migration) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 8 | AC-13, AC-16 | docs gate | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261204-112240 -->
