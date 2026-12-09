## Goal
- Add capacity monitoring to the Audit Writer and map it to a closed `healthy`, `degraded`, `critical` state that stops new side-effecting operations when the store is capacity-critical, leaves completion records and read-only calls alone, and reaches the health body through the existing availability field.

## Priority
Medium

## Scope
- **In-Scope**: The capacity model and sampler, the threshold configuration, the Writer's `status` readings and its refusal of intent appends at critical, the client and dispatch gate mapping, the health mapping, and their tests and documents.
- **Out-of-Scope**: Retention, the maintenance socket and integrity verification (the retention Plan); backup, restore, query and export; capacity monitoring for the other stores; any change to the capability-state vocabulary or the audit event contract; deploying.
- **Dependencies**: Shares files with the retention and integrity Plan (id `auditops001`): `scripts/audit_store/writer_server.py`, `scripts/audit_store/writer_config.py`, `scripts/audit_store/writer_main.py`, `config/audit_writer.toml` and their tests; this Plan lands after it and re-reads those files. The Writer itself is done and in the repository.
  - **Depends on**: plans/20261207-112218_auditops001_audit-retention-integrity.md | phase 3 | both Plans edit the Writer server, its configuration and entry point; this one lands after the retention Plan's Writer integration phase

## Background
- Re-verification at HEAD `b6761166f` (adversarial, against the Issue's claims):
  - `Confirmed` at `b6761166f`, superseded by the re-verification below: no capacity monitor exists for the SQLite stores; `disk_usage` and capacity appear only in `scripts/agent/commands/cmd_session.py`, the MCP dedup code and `scripts/eventbus/health_route.py`.
  - `Confirmed`: the Writer's `status` request returns the store state and queue depth only; the client reads `store_open` and caches it for one second; `dispatch.audit_client_available` gates side-effecting MCP calls and `health_response.audit_availability_state` maps availability to `ok` or `unavailable`.
  - `Corrected`: the Issue lists the shared health contract files as possible targets and asks whether a new reason code is needed. It is not: `ok`, `degraded` and `unavailable` exist, and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` already defines `degraded` as a state that leaves the path serviceable, so capacity maps into the existing vocabulary and `scripts/shared/mcp_health_contract.py` and `scripts/agent/shared/health_models.py` are not targets.
  - `Corrected (design finding)`: "critical stops new side-effecting operations" cannot be implemented by making the whole append path unavailable, because `AuditClient.append` refuses when the Writer reports unavailable and the completion record of an operation already started would then be lost (`applied_audit_failed`). The client therefore needs two notions: can append, and accepts new side-effecting operations.
  - `Corrected`: an intent record cannot be told apart by a `phase` key (the Agent's intent record has none); the common discriminator is a `tool_exec` or `mcp_tool_exec` row with `outcome` `allowed` (owner convention of 2026-12-05), which the Writer applies when it refuses an intent append at critical.
- Owner decisions of 2026-12-07 (degraded and critical): free space 20% and 5%, store size 1 GiB and 4 GiB, WAL size 64 MiB and 256 MiB.
- Re-verification at HEAD `9b1245a9c` (adversarial, against the claims above and the frozen table):
  - `Corrected`: the capacity vocabulary is not absent from the repository. `scripts/shared/capacity_metrics.py` owns the closed metric-name set (`db_size`, `wal_size`, `free_disk`, `growth_rate`, `backup_age`, `retention_lag`, `integrity_state`), the severity levels `ok`, `warning` and `critical`, one canonical unit per metric carried in the configuration key suffix (`*_mb`, `*_seconds`), `classify()`, and the revalidation rule (two consecutive normal samples plus one integrity confirmation). `scripts/db/maintenance.py` `CapacityCollector` (line 692, measurement section at line 622) measures the store file size, the `-wal` sidecar, free disk and the growth rate for the five `CAPACITY_STORE_PATH_KEYS` stores. What is absent is a capacity policy for `audit.sqlite`, because that store has no `DbConfig` path key and no reporting path of its own, not a capacity monitor in general.
  - `Confirmed`: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` lines 44-70 state that the filesystem-usage percentage is not a metric, that units are canonical and carried in the key name, that `critical` reports `degraded` with `capacity_critical`, and that leaving `critical` needs two normal samples. This Plan's percentage thresholds, GiB and MiB values, `healthy`/`degraded` naming and single-sample recovery diverge from that spec; recorded as a blocker.
  - `Corrected`: `docs/41_db/db_08_active_databases.md` line 27 names `scripts/shared/capacity_metrics.py` as the owner of the metric names, severity levels, classification and the revalidation rule, and states that `audit.sqlite` has no capacity policy "because no process opens it". That clause is stale: the audit entry in the same document (line 90) records that `scripts/audit_store/writer_main.py` opens the store. Row 22 must rewrite that sentence, not only add lines to the audit entry.
  - `Confirmed`: `scripts/mcp_servers/health_response.py` `capability_state_for_level()` (line 48) maps a `critical` level to `degraded` with `HEALTH_REASON_CAPACITY_CRITICAL`; this Plan maps the audit state to `unavailable`, which is the state `scripts/agent/services/mcp_tool_discovery.py` `_audit_unavailable_servers()` (line 383) reads to drop side-effecting tools. The two mappings give different answers for the same level name, recorded as a blocker.
  - `Confirmed`: `tests/integration/test_capacity_policy_invariant.py` (INV-23, `contract` and `integration` markers) asserts at lines 292-300 that every store it covers has a `CAPACITY_STORE_PATH_KEYS` entry. `audit.sqlite` has none, so an audit case cannot be added to that file; the file is not a target row of this Plan. Recorded as a blocker.
  - `Confirmed` line and size claims at HEAD `9b1245a9c`: `scripts/audit_store/client.py` 127 (`is_available` reads the Writer method) and 136 (`append` refuses); `scripts/mcp_servers/dispatch.py` 120 (`audit_client_available`) and 505 (the side-effecting gate); `scripts/shared/mcp_health_contract.py` 49-51; `tests/mcp_servers/test_health_response.py` 304; `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` 236-246; `tests/mcp_servers/test_mcp_dispatch.py` 35-47. Sizes: `scripts/audit_store/writer_server.py` 10246 B, `scripts/mcp_servers/dispatch.py` 24113 B, `scripts/audit_store/writer_config.py` 4170 B, `config/audit_writer.toml` 668 B with five keys.
  - `Confirmed`: `tests/audit_store/test_writer_config.py` lines 29 and 37 read the shipped file; the parametrized refusal case is at line 64. `tests/audit_store/test_socket_writer.py` covers the availability cache (line 219) through a one-thread stand-in Writer; `tests/audit_store/test_client.py` and `tests/audit_store/test_writer_main.py` exist and use stand-in writers; `tests/integration/test_audit_writer_roundtrip.py` starts a real Writer subprocess. `tests/audit_store/test_package_contract.py` reads the layer contract from `.importlinter`, so a new module in `scripts/audit_store/` is covered by the existing contract test without changing it.
  - `Corrected`: rows 3 and 4 named `tests/audit_store/test_writer_config.py` in `Related Tests` while that file is its own primary row (row 9), which `tools/check_workitem_traceability.py` reports as `companion-multi-row`; the same shape as the retention Plan, resolved the same way. Both cells now read `N/A: the test is its own row (row 9)`, and the assertions for the new keys live only in the procedure document of row 9. The frozen row order is unchanged.
  - `Confirmed`: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` line 246 carries a `Needs confirmation` marker stating that the Audit Writer process is not implemented. That contradicts `scripts/audit_store/writer_main.py`, and the file is a target row of this Plan, so the procedure for row 23 rewrites that marker as part of the same edit.

## Problem
- Unbounded growth, a runaway WAL, disk exhaustion and a saturated queue are not observable, and a capacity-critical store would be reported healthy until a write fails.

## Reason for Change
- `audit.sqlite` is the system of record; a capacity-critical state must stop new side-effecting operations before records are lost, and operators need the readings.

## Implementation Intent
- A sampler inside the Writer produces readings; a pure classification maps them to the state; the Writer refuses intent appends at critical with a typed code and reports the state in `status`.
- The client keeps `append` usable (completion records) and adds `accepts_new_operations`, which the MCP dispatch gate and the health mapping use; read-only operations are never refused (ADR-018 Decision 7).
- No new health format and no new vocabulary: capacity maps into `ok`, `degraded`, `unavailable`.

## Requirements
- `REQ-001`: A sampler task inside the Writer MUST record, every sampling interval, the store size, the WAL size, the free and total space of the data directory's filesystem, the queue depth, the last commit time, write latency percentiles and the timeout and busy counts; no new process is added.
- `REQ-002`: Readings MUST map to `healthy`, `degraded` or `critical` through configured thresholds, the worst reading deciding the state, with the approved initial values: free space 20% and 5%, store size 1 GiB and 4 GiB, WAL size 64 MiB and 256 MiB; latency and timeout counts are reported and decide no state.
- `REQ-003`: While the state is `critical` the Writer MUST refuse an intent append (a `tool_exec` or `mcp_tool_exec` row with `outcome` `allowed`) with the typed code `capacity_critical` and MUST keep accepting every other append; a full queue keeps answering `queue_full`; a critical state is never reported healthy.
- `REQ-004`: The client MUST separate "can append" from "accepts new side-effecting operations": the second is false when the Writer is unreachable or critical, the dispatch gate and the health body MUST use it, `append` MUST keep working at critical so completion records are written, and read-only calls MUST NOT be refused.
- `REQ-005`: The readings MUST be visible in the Writer's `status` reply and through a `--status` option, and the state MUST reach the health body through the existing `audit_availability` field using only the existing vocabulary (`ok`, `degraded`, `unavailable`).
- `REQ-006`: The audit event contract, `ERROR_CODES` and the capability-state vocabulary MUST be unchanged; only the private IPC reply set gains `capacity_critical`.
- `REQ-007`: The documents MUST describe the capacity behavior in current-behavior wording.
- `REQ-008`: The layer contract MUST hold, the validation gates MUST pass, and the Plan MUST NOT deploy.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-07, `issue-to-plan` Step 8; all rows `Verified`).
Amended 2026-12-07 (fallout): added tests/conftest.py — The AuditWriter protocol gains capacity_state and accepts_new_operations, so the shared stand-in writer must answer them or the fixture-based tests for rows 13, 14, 15 and 20 cannot express a capacity state (owner decision of 2026-12-07, Blocker Log rows 13 and 14)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/capacity.py` | Create the capacity model: thresholds, a reading, the classification into `healthy`, `degraded` and `critical` with reasons, file and filesystem sampling, and a bounded latency and counter window | No capacity monitor exists for any SQLite store | REQ-001, REQ-002; AC-1, AC-2 | `disk_usage` and capacity appear only in `scripts/agent/commands/cmd_session.py`, the MCP dedup code and `scripts/eventbus/health_route.py`; none reads a store's size, WAL size or free disk (checked in Step 3) | `tests/audit_store/test_capacity.py` | Verified |
| `scripts/audit_store/ipc_protocol.py` | Add the typed reply code `capacity_critical` to the closed reply set | A refusal for a critical store needs its own typed code | REQ-003, REQ-006; AC-3 | `REPLY_ERRORS` holds six codes and is pinned by `tests/audit_store/test_ipc_protocol.py::test_reply_set_is_exactly_the_typed_codes` (checked in Step 3) | `tests/audit_store/test_ipc_protocol.py` | Verified |
| `scripts/audit_store/writer_config.py` | Add the capacity thresholds and the sampling interval to `WriterConfig` and the loader | Approved values live in the Writer configuration | REQ-002; AC-2 | `WriterConfig` and `_KEYS` define the keys and unknown keys are refused (checked in Step 3) | N/A: the test is its own row (row 9), so no row owns it as a companion | Verified |
| `config/audit_writer.toml` | Add the threshold and interval keys with the approved values | Owner decisions of 2026-12-07 | REQ-002; AC-2 | the file holds the Writer keys; `tools/check_config_comment_length.py` allows blocks of at most 5 comment lines (checked in Step 3) | N/A: the test is its own row (row 9), so no row owns it as a companion | Verified |
| `scripts/audit_store/writer_server.py` | Run the sampler task, record write latency and counters in the worker, expose the state and readings in `status`, and refuse an intent append with `capacity_critical` while the state is critical | The Writer is where the store, the queue and the commit times are known | REQ-001, REQ-003, REQ-005; AC-1, AC-3, AC-5 | `AuditWriterServer.status_snapshot` returns `store_open`, `queue_depth` and `protocol_version` only; `_append` refuses only on a full queue; the worker commits in `_run_worker` (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/writer_main.py` | Add a `--status` option that prints the Writer's status readings as JSON | Operators read the readings without a new health format | REQ-005; AC-5 | `--check` returns only an exit code; the entry point already probes `status` through `_probe` (checked in Step 3) | `tests/audit_store/test_writer_main.py` | Verified |
| `tests/audit_store/test_capacity.py` | Create tests for classification at every boundary, file and filesystem sampling, and the latency window | Verifies REQ-001 and REQ-002 | REQ-001, REQ-002; AC-1, AC-2 | `tests/audit_store/test_writer_config.py` is the model for a configuration-driven module (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_ipc_protocol.py` | Update the pinned reply set to include `capacity_critical` | The test pins the closed set | REQ-006; AC-3 | the pinned set at `test_reply_set_is_exactly_the_typed_codes` lists six codes (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_config.py` | Cover the new keys, defaults and refusals | The loader gains keys | REQ-002; AC-2 | the module covers the existing keys (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_server.py` | Cover the sampler state in `status`, the refusal of intent appends at critical while completion appends continue, and the full-queue case | Verifies REQ-001 and REQ-003 | REQ-001, REQ-003; AC-1, AC-3 | the module drives the server over a real socket with injected collaborators (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_main.py` | Cover the `--status` option | Keeps the diff-coverage gate for the entry point | REQ-005; AC-5 | the module calls the entry-point functions in process (checked in Step 3) | itself | Verified |
| `scripts/audit_store/socket_writer.py` | Cache the capacity state from the `status` reply, expose it, and add `accepts_new_operations` (the Writer is available and the state is not critical) | The client must know the state to stop new side effects without refusing completion records | REQ-004; AC-4 | `is_available` caches the `status` answer for one second and reads only `store_open` (checked in Step 3) | `tests/audit_store/test_socket_writer.py` | Verified |
| `scripts/audit_store/client.py` | Add `accepts_new_operations` and `capacity_state` to `AuditClient`; `append` keeps the plain availability check | A completion record of an operation already started must still be appended at critical | REQ-004; AC-4 | `AuditClient.append` refuses when `is_available` is false (line 136) and `is_available` reads the Writer protocol method (line 127); `AuditWriter` has three methods (checked in Step 3) | `tests/audit_store/test_client.py` | Verified |
| `scripts/mcp_servers/dispatch.py` | Make `audit_client_available`, the gate for side-effecting calls, use `accepts_new_operations` | Critical must stop new side-effecting operations and leave read-only calls alone | REQ-004; AC-4 | `audit_client_available` at line 120 returns `client.is_available()` and the gate at line 505 refuses a side-effecting call when it is false; the file is 24113 B (checked in Step 3) | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `scripts/mcp_servers/health_response.py` | Map the client's capacity state into the closed vocabulary: `healthy` to `ok`, `degraded` to `degraded`, `critical` and unreachable to `unavailable` | The health body must not report a critical store as healthy | REQ-004, REQ-005; AC-4, AC-5 | `audit_availability_state` returns `ok` or `unavailable` from `audit_client_available`; the vocabulary `ok`, `degraded`, `unavailable` is in `scripts/shared/mcp_health_contract.py` lines 49-51 (checked in Step 3) | `tests/mcp_servers/test_health_response.py` | Verified |
| `tests/audit_store/test_socket_writer.py` | Cover the cached capacity state and `accepts_new_operations` | Verifies the client mapping | REQ-004; AC-4 | the module uses a threaded stand-in server and covers the availability cache (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_client.py` | Cover `accepts_new_operations` and `capacity_state`, and that `append` still works at critical | Verifies the client mapping | REQ-004; AC-4 | the module covers the client over stand-in writers (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Cover the gate: a side-effecting call is refused when the state is critical and a read-only call is not | Verifies the gate | REQ-004; AC-4 | the module binds a fixture client and drives `dispatch_tool` directly (line 35 to 47) (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_health_response.py` | Cover the three-way mapping | Verifies the health body | REQ-004, REQ-005; AC-4, AC-5 | `TestAuditAvailability` at line 304 covers the two-state mapping (checked in Step 3) | itself | Verified |
| `tests/integration/test_audit_capacity_roundtrip.py` | Create the real-process test: a Writer with an induced critical threshold refuses an intent append and accepts a completion append, reports the state in `status`, and the client gate closes | End-to-end evidence for the fail-closed mapping | REQ-003, REQ-004; AC-3, AC-4 | `tests/integration/test_audit_writer_roundtrip.py` starts a real Writer subprocess (checked in Step 3) | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | Describe the capacity readings, thresholds, states and the fail-closed rule | The store architecture owner | REQ-007; AC-6 | the document has no capacity section (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain db`) | Verified |
| `docs/41_db/db_08_active_databases.md` | Add capacity and readiness to the audit store entry and rewrite the stale sentence at line 27 that says the audit store has no capacity policy because no process opens it | The inventory owner; line 27 states the audit store has no capacity policy "because no process opens it", which contradicts the audit entry at line 90 | REQ-007; AC-6 | the audit entry names no capacity policy and line 27 carries the stale clause (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain db`) | Verified |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | State that a degraded store maps to `degraded` and a critical one to `unavailable` in `audit_availability` | The health reasons document owns the audit availability mapping | REQ-007; AC-6 | lines 236-246 define `ok`, `unavailable` and `degraded` for the append path (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain mcp`) | Verified |
| `tests/conftest.py` | Shared test fixture: the stand-in audit writer the client protocol is asserted through | The AuditWriter protocol gains capacity_state and accepts_new_operations, so the shared stand-in writer must answer them or the fixture-based tests for rows 13, 14, 15 and 20 cannot express a capacity state (owner decision of 2026-12-07, Blocker Log rows 13 and 14) | REQ-004 / AC-4 | tests/conftest.py defines _StandInAuditWriter and build_audit_fixture, which tests/mcp_servers/test_mcp_dispatch.py binds | `tests/audit_store/test_client.py` (row 13) | Verified |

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
| `scripts/audit_store/store.py` | Store and commit path whose size and timing are sampled; MUST NOT change | REQ-001 |
| `scripts/shared/mcp_health_contract.py` | Closed capability-state vocabulary the mapping uses; MUST NOT change | REQ-004, REQ-006 |
| `scripts/agent/shared/health_models.py` | Reader of the audit availability field on the Agent side; MUST NOT change | REQ-004 |
| `scripts/shared/capacity_metrics.py` | Canonical capacity vocabulary the new module must not duplicate: the closed metric-name set, the severity levels, the severity direction, the unit convention and `classify()`, which is also the revalidation owner; MUST NOT change | REQ-001, REQ-002, REQ-006 |
| `scripts/db/maintenance.py` | The existing `CapacityCollector` measurement for the path-key stores, read to confirm that `audit.sqlite` is outside it (`scripts/db/config.py`'s store-path map has no audit key); MUST NOT change | REQ-001 |
| `tests/integration/test_capacity_policy_invariant.py` | INV-23 invariant test whose store-key assertion excludes the audit store; read to record why audit coverage sits in this Plan's roundtrip test instead; MUST NOT change | REQ-003, REQ-004 |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Monitoring specification that owns the metric names, severities and the readiness mapping this Plan's health mapping must agree with; MUST NOT change | REQ-002, REQ-005 |
| `scripts/agent/services/mcp_tool_discovery.py` | Reader of `audit_availability` that drops side-effecting tools when the field reports `unavailable`; MUST NOT change | REQ-004 |
| `scripts/eventbus/health_route.py` | Existing capacity vocabulary for another store, read for naming consistency | REQ-002 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Decision 7: audit-required operations are side-effecting; read-only is never denied | REQ-003, REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): Each reading is sampled and exposed in `status`; the sampler is a task of the Writer process.
- AC-2 (REQ-002): A test per threshold shows the state changes exactly at the boundary for each of the three measures, the worst measure wins, and the shipped file loads with the approved values.
- AC-3 (REQ-003): At critical an intent append gets `capacity_critical` and a completion append succeeds; at queue-full the reply is `queue_full`.
- AC-4 (REQ-004): At critical `accepts_new_operations` is false, a side-effecting call is refused at the dispatch gate, a read-only call is not, `append` of a completion record still works, and the health body reports `unavailable`; at degraded it reports `degraded`.
- AC-5 (REQ-005): `status` and `--status` show the readings and state with no secret or path, and the health body carries only the existing vocabulary.
- AC-6 (REQ-007): The documents describe capacity and readiness and the docs checkers pass.
- AC-7 (REQ-008): `lint-imports`, the full suite, `diff-cover` at 90% and `uv run python tools/run_validation_gates.py` pass.

## Tests
- REQ-001, REQ-002: `tests/audit_store/test_capacity.py`, `tests/audit_store/test_writer_config.py`. REQ-003: `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_ipc_protocol.py`. REQ-004: `tests/audit_store/test_socket_writer.py`, `tests/audit_store/test_client.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_health_response.py`. REQ-005: `tests/audit_store/test_writer_main.py`. End to end: `tests/integration/test_audit_capacity_roundtrip.py`. REQ-007, REQ-008: documentation checkers, `lint-imports` and the gates.

## Documentation Impact
- Yes: `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (REQ-007), each in its `docs/00_index.md` row; state intent, the meaning of the thresholds, failure behavior and operational notes.

## Assumptions
- Sampling interval 10 seconds (the Issue's recommended value), a configuration key; write-latency and timeout counts are reported and decide no state until measured (the Issue's recommendation). Falsifiable by an owner naming other values.
- Percentages for free space are of the data directory's filesystem; sizes are bytes of the store file and its `-wal` file.
- `critical` refuses only intent appends; every other append keeps working until the disk is truly full, because a completion record must not be dropped for an operation that already ran.
- A reading that cannot be taken (for example the file is missing) counts as `critical`, never `healthy`.
- The two notions on `AuditClient` are additive; the `AuditWriter` protocol gains no required method (`SocketWriter` provides them and the client falls back to `is_available` for a writer without them).
- Overlap judgment (Step 8b), from the post-freeze overlap tool: with the retention and integrity Plan (id `auditops001`) on `config/audit_writer.toml`, `scripts/audit_store/writer_config.py`, `scripts/audit_store/writer_main.py`, `scripts/audit_store/writer_server.py`, their tests and the two `db` documents: a sequencing dependency, recorded as the structured `Depends on` bullet; the edits are to different functions and keys (capacity versus maintenance) and the implementer of this Plan re-reads each file after the other lands. With the intent-before-dispatch Plan (id `auditsql004`) on `scripts/mcp_servers/dispatch.py` and `tests/mcp_servers/test_mcp_dispatch.py`: compatible, its procedures for those files are Completed and it concerns the intent gate, while this Plan changes only which client method `audit_client_available` calls. Falsifiable by reading the current files at implementation time.
  - `Superseded (2026-12-07, procedure pass)`: the retention Plan is frozen and its procedure documents exist (`implementations/20261207-151253_*`), so the overlap is no longer a judgment but an order: this Plan's procedure documents for rows 3, 4, 5, 6, 9, 21 and 22 read those files after that pass lands, and the seven capacity keys this Plan adds must not collide with the four retention keys it adds.
- The state names, units and revalidation rule this Plan states are its own and diverge from the canonical vocabulary owned by `scripts/shared/capacity_metrics.py`; the procedure documents follow the Plan as frozen and record the divergence as an open owner decision, so no procedure implements the shared `classify()` or the two-sample revalidation until the owner decides.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an operator-facing monitoring description belongs in a document other than `db_10`, `db_08` and `mcp_06_10` | No operations monitoring guide for the audit store was found in `docs/00_index.md` | Document it in the three named documents now; a dedicated guide is a follow-up if the owner wants one | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/capacity.py` | Create | Medium (new module read only by the server) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/ipc_protocol.py` | Modify | Medium (shared frame protocol) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/writer_config.py` | Modify | Medium (Writer settings) | 1 | High (100% single author) | not applicable (rsynced) |
| `config/audit_writer.toml` | Modify | Medium (read by the Writer at start) | 1 | High (100% single author) | existing cp line at deploy/deploy.sh:168; no change needed |
| `scripts/audit_store/writer_server.py` | Modify | High (the single write owner; refusal rule) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/writer_main.py` | Modify | Low (adds an option) | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_capacity.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_ipc_protocol.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_config.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_main.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/socket_writer.py` | Modify | High (every audit append of every process) | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/client.py` | Modify | High (every process's audit client) | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/dispatch.py` | Modify | High (the gate of every side-effecting MCP call) | 10 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/health_response.py` | Modify | Medium (health body of every MCP server) | 4 | High (89% single author) | not applicable (rsynced) |
| `tests/audit_store/test_socket_writer.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_client.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Low | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_health_response.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_audit_capacity_roundtrip.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | 16 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/conftest.py` | Modify | Not assessed (amendment 2026-12-07) | N/A | N/A | Not assessed (amendment 2026-12-07) |

## Design
Path B (new module, a changed client contract, a closed IPC set change). Steps 3 and 5 analysis:
- Architecture: the new module `scripts/audit_store/capacity.py` uses the standard library only and the layer contract holds (`audit_store` imports `shared` only). `scripts/audit_store/writer_server.py` is 10246 B and grows when the retention Plan lands; the capacity logic lives in the new module and the server only calls it, keeping the server well under the 32768 B gate.
- Design decisions (narrow `python-design` use):
  - Pure core: `classify(reading, thresholds)` returns the state and the reasons; sampling functions return a reading; a bounded window keeps the last 256 write latencies and counters. The core has no I/O of its own except the file and filesystem reads in the sampling helper.
  - Sampler: an asyncio task started with the server runs the file reads in an executor, combines them with the queue depth and the worker's last commit time and latency window, classifies, and publishes the result; a sample is taken once before serving so the first `status` is never empty.
  - Refusal rule: at `critical` the Writer answers an `append` whose event is an intent with `capacity_critical` and enqueues everything else; the intent test is the owner convention (`tool_exec` or `mcp_tool_exec` with `outcome` `allowed`).
  - Client: `SocketWriter` caches the whole `status` reply; `accepts_new_operations` is `is_available` and the cached state not `critical`; `AuditClient.accepts_new_operations` forwards to it and falls back to `is_available`; `AuditClient.capacity_state` forwards the cached state or an empty string.
  - Gate and health: `dispatch.audit_client_available` uses `accepts_new_operations` so side-effecting MCP calls stop at critical; `health_response` maps `healthy` to `ok`, `degraded` to `degraded` and everything else to `unavailable`.
  - Persisted schema check (`rules/persisted-schema-change.md`): not applicable, no DDL or schema version change.
- Consumer scan (text search): `is_available` is read by `scripts/audit_store/client.py`, `scripts/audit_store/socket_writer.py`, `scripts/mcp_servers/dispatch.py` and the health mapping (target rows); `REPLY_ERRORS` by `scripts/audit_store/ipc_protocol.py` and its pinned test; `audit_client_available` by `tests/mcp_servers/test_health_response.py` (target row) and the dispatch tests.
- Predictable fallout check: module size: see Architecture; skill size: `not affected: no skill, rule, prompt or template change`; pinned counts: `tests/audit_store/test_ipc_protocol.py` pins the reply set (target row); tool inventory: `not affected: no tools/*.py change`; generated blocks: `not affected: no generated-reference domain covers these files`.
- Operational dependency inspection: no store is deployed, so no process holds it; `fuser` not applicable; `pip-audit` not applicable.

Validation quality baseline (`workflow.md` Step 5), Path B scope `scripts/`: `radon cc` reports no block above grade B in the audit modules touched, and one pre-existing grade C block, `make_health_response` (11) in `scripts/mcp_servers/health_response.py`, which this Plan does not restructure (it changes `audit_availability_state` only); `vulture scripts/ --min-confidence 80` reports only the pre-existing unused variables in `scripts/rag/ingestion/document_manager.py` and `scripts/shared/runtime_paths.py`; `bandit -r scripts/ -c pyproject.toml` severity totals Low 43, Medium 4, High 0; the new module MUST add none. diff-cover baseline: `N/A: no diff yet`; the Plan requires 90% on changed lines.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order.
1. **Phase 1: Capacity model and Writer integration**
   - [ ] Create `scripts/audit_store/capacity.py`, add `capacity_critical` in `scripts/audit_store/ipc_protocol.py`, add the keys in `scripts/audit_store/writer_config.py` and `config/audit_writer.toml`, integrate the sampler and refusal in `scripts/audit_store/writer_server.py`, add `--status` in `scripts/audit_store/writer_main.py`, and write `tests/audit_store/test_capacity.py`, `tests/audit_store/test_ipc_protocol.py`, `tests/audit_store/test_writer_config.py`, `tests/audit_store/test_writer_server.py` and `tests/audit_store/test_writer_main.py` (REQ-001, REQ-002, REQ-003, REQ-005, REQ-006; rows 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
2. **Phase 2: Client, gate and health mapping**
   - [ ] Update `scripts/audit_store/socket_writer.py`, `scripts/audit_store/client.py`, `scripts/mcp_servers/dispatch.py` and `scripts/mcp_servers/health_response.py`, with `tests/audit_store/test_socket_writer.py`, `tests/audit_store/test_client.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_health_response.py` and `tests/integration/test_audit_capacity_roundtrip.py` (REQ-003, REQ-004, REQ-005; rows 12, 13, 14, 15, 16, 17, 18, 19, 20)
   - [ ] Shared test fixture: the stand-in audit writer the client protocol is asserted through (REQ-004; `tests/conftest.py`) — amendment 2026-12-07
3. **Phase 3: Documentation**
   - [ ] Update `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (REQ-007; rows 21, 22, 23)
4. **Phase 4: Verification and hand-off**
   - [ ] Run the targeted tests, the single full parallel suite with the coverage gate, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml`, the docs checkers for the `db` and `mcp` domains and `uv run python tools/run_validation_gates.py` (REQ-008; rows 1-23). Deploy hand-off: `scripts/` and `config/` change, so after the change is committed and pushed, deploying is the user's decision through `skills/deploy/SKILL.md`.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/capacity.py` and the Writer | Unit | `uv run pytest tests/audit_store -q` | Classification, refusal and `status` cases pass |
| Client, gate, health | Unit | `uv run pytest tests/audit_store tests/mcp_servers/test_mcp_dispatch.py tests/mcp_servers/test_health_response.py -q` | The three-way mapping and the gate pass |
| End to end | Integration | `uv run pytest tests/integration/test_audit_capacity_roundtrip.py tests/integration/test_audit_writer_roundtrip.py -q` | A real Writer at critical refuses intents and accepts completions |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml` | No new finding versus the Step 5 baseline |
| Whole repository | Full suite and coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | No new failure; diff-cover at least 90% |
| Documents | Documentation consistency | `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/run_validation_gates.py` | All pass |

## Risks
- **Risk**: A wrong threshold stops side-effecting tools on a healthy host (likelihood: medium, values are unmeasured) → **Mitigation**: the values are configuration, `degraded` only warns, `critical` refuses only new intents, and the readings are visible in `status` so the values can be tuned from observation.
- **Risk**: A reading that cannot be taken is mistaken for healthy (likelihood: low) → **Mitigation**: an unreadable reading counts as `critical`, and a test covers a missing file.
- **Risk**: Refusing intents at critical while accepting completions leaves a window where evidence grows until the disk is full (likelihood: low) → **Mitigation**: the critical thresholds sit well below exhaustion (5% free), and completion records are small; the alternative loses records of operations already applied.
- **Risk**: The two client notions are confused by a future caller (likelihood: low) → **Mitigation**: `append` keeps the plain availability check, only the dispatch gate and the health body use the new method, and tests pin both.
- **Risk**: The sampler blocks the event loop (likelihood: low) → **Mitigation**: file and filesystem reads run in an executor and the interval is configuration.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Capacity model and Writer integration in `scripts/audit_store/capacity.py`, `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `scripts/audit_store/writer_server.py` and `scripts/audit_store/writer_main.py` | Completed | — | 20261208-004424 |  |
| 2 | Phase 2: Client, gate and health mapping in `scripts/audit_store/socket_writer.py`, `scripts/audit_store/client.py`, `scripts/mcp_servers/dispatch.py` and `scripts/mcp_servers/health_response.py` | Completed | — | 20261208-171648 | rows 17 and 24 generated procedure documents this cycle (20261208-092056). Row 17 is not a companion: the Plan names tests/audit_store/test_client.py in the Related Tests cell of rows 13 and 24, so it fails the condition that exactly one other row names it. tests/conftest.py (row 24) is not named in row 13's Related Tests cell, so it is not eligible either. Row 13's archived document companion section was corrected on 2026-12-08. |
| 3 | Phase 3: Documentation in `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Completed | — | 20261208-004424 |  |
| 4 | Phase 4: Verification and hand-off (deploy is the user's decision) | Completed | — | 20261209-144108 | Verified on 2026-12-09 at commit `cee63be12` with `uv run python tools/run_validation_gates.py --base 485816540aede993e7169941d82e27be0b021647 --full`: the full suite with coverage, `diff-cover`, `ruff`, `mypy`, the docs, ADR, governance, and generated-reference checkers pass; `lint-imports` keeps 10 contracts; the audit integration tests (writer, capacity, maintenance round trips and the recovery drill) pass; `tests/audit_store` passes except the known flaky `test_a_refused_run_leaves_nothing_behind`, which passes alone. Two gates fail for reasons outside this Plan: `bandit -ll` reports 4 B608 findings in `scripts/db/episodic_retention.py` (none in `scripts/audit_store/`), and `pre-commit --all-files` reformats two `tools/` files committed by another session in `2dafd17e0`. The runtime request set is still hello, append, and status; no `audit.sqlite`, `/opt/llm/run`, or backup generation exists under `/opt/llm`, so no production path was written. Hand-off: this Plan did not deploy (deploying is the user's decision through `skills/deploy/SKILL.md`); the code and `config/audit_writer.toml` reached `/opt/llm` on 2026-12-09 at 12:37 JST, and the Audit Writer is not started. The vocabulary alignment that closes Blockers A and B is tracked in the capacity vocabulary alignment Plan (`plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md`) and is not part of this verification. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| Phase 1 (rows 1, 3, 4) | The Plan states the states `healthy`, `degraded` and `critical`, a free-space percentage, GiB and MiB values, and a single-sample recovery, while `scripts/shared/capacity_metrics.py` owns the closed severity vocabulary (`ok`, `warning`, `critical`), one canonical unit per metric carried in the key suffix (`*_mb`), excludes the filesystem percentage as a metric, and owns the revalidation rule (two consecutive normal samples plus one integrity confirmation), which this Plan does not implement. `scripts/audit_store/` may import `scripts/shared/` under the layer contract, so reuse is possible without a contract change. Countermeasure: owner decision — either adopt `CapacityLevel`, `classify()`, `CapacityThresholds` and the `*_mb` key names, which renames AC-2's states and the configuration keys, or record an approved divergence in `docs/41_db/db_10_audit_store.md` and in `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, which is not a target row of this Plan. Resolution on 2026-12-07: the owner directed the batch to implement the frozen Plan and the procedures as written, so the divergence stays an open decision and is stated as such in `docs/41_db/db_10_audit_store.md` (row 21). Resolution on 2026-12-09: the owner chose option 1 (adopt `CapacityLevel`, `classify()`, and the `*_mb` key names from `scripts/shared/capacity_metrics.py`). The code keeps the Plan's own vocabulary until the rework lands; the rework is tracked in `issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md`. | Yes (owner decision; rework tracked in the Issue above) | 2026-12-09 |
| Phase 1 (row 3) | The seven key names the procedure proposes (`sampling_interval_seconds`, `free_disk_warning_percent`, `free_disk_critical_percent`, `store_size_warning_mb`, `store_size_critical_mb`, `wal_size_warning_mb`, `wal_size_critical_mb`) are this procedure's choice, not an owner decision, and depend on the vocabulary decision above. `config/audit_writer.toml` has no capacity key today, so no shipped value can be confirmed against the loader until the names are fixed. Resolution on 2026-12-09: the key names are replaced by the shared `*_mb` convention under the owner decision above; the new names and the free-disk threshold values are decided in `issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md`. | Yes (owner decision; rework tracked in the Issue above) | 2026-12-09 |
| Phase 2 (row 15) | `scripts/mcp_servers/health_response.py` `capability_state_for_level()` maps a `critical` capacity level to `degraded` with the `capacity_critical` reason code, and `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` states the same rule for readiness, while this Plan maps the audit state `critical` to `unavailable`. Both readings are defensible: `unavailable` is what `scripts/agent/services/mcp_tool_discovery.py` `_audit_unavailable_servers()` reads to drop side-effecting tools, which is the Plan's fail-closed intent, but the two mappings then disagree for the same level name. Countermeasure: owner decision; if the Plan's mapping is kept, the divergence must be stated in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (a target row) and the monitoring document needs a matching statement, which is not a target row. Resolution on 2026-12-07: the owner directed the batch to keep the Plan's mapping, so the divergence is stated in row 23's document; the monitoring document needed a matching statement, which `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` now carries (added 20261209). | Yes | 20261209 |
| Phase 2 (row 20) | `tests/integration/test_capacity_policy_invariant.py` (INV-23) asserts that every store it covers has a `CAPACITY_STORE_PATH_KEYS` entry, and `audit.sqlite` has none because the Writer owns its own configuration file, so an audit case cannot be added to that file. The audit fail-closed behavior is therefore covered only by `tests/integration/test_audit_capacity_roundtrip.py`. Countermeasure: state the exclusion in `docs/41_db/db_08_active_databases.md` (row 22), or add `tests/integration/test_capacity_policy_invariant.py` as a target row by reopening the Plan. Resolution on 2026-12-07: the exclusion is stated by row 22, which is the frozen Plan's countermeasure, so no target row is added. | Yes | 2026-12-07 |
| Phase 2 (rows 12, 13) | The Design section states that `capacity_state()` returns an empty string for no state, while rows 12 and 13 return `None`, which is what row 15 needs to tell "no state" from a healthy state. Countermeasure: pick one. Resolution on 2026-12-07: the owner decided on `str | None`; the Design sentence is superseded and the procedures govern the implementation. | Yes | 2026-12-07 |
| Phase 2 (rows 13, 14) | `tests/conftest.py` defines the shared stand-in writer `_StandInAuditWriter` (line 544) and `build_audit_fixture` (line 588), which `tests/mcp_servers/test_mcp_dispatch.py` binds; the two new `AuditWriter` protocol methods must be implemented there or mypy reports a protocol mismatch at the fixture call, but `tests/conftest.py` is not a target row of this Plan. Countermeasure: owner decision — add `tests/conftest.py` as a target row by reopening the Plan, or let the row 13 test build its own local stand-in and accept that the shared fixture cannot express a capacity state. Resolution: the owner decided on 2026-12-07 to add `tests/conftest.py` as a fallout target row (row 24), whose change lands with row 13. Re-verification at HEAD `485816540` corrects the stated mechanism: `pyproject.toml` `[tool.mypy].files` is `scripts/`, `tests/eventbus` and `tools`, so the fixture call is not type-checked and no protocol mismatch is reported; the row is still needed because the shared fixture is the only place rows 13, 14, 15 and 20 read a capacity state from. | Yes | 2026-12-07 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261207-160457_1_scripts_audit_store_capacity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-160457_2_scripts_audit_store_ipc_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-160457_3_scripts_audit_store_writer_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-160457_4_config_audit_writer.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-160457_5_scripts_audit_store_writer_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-160457_6_scripts_audit_store_writer_main.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-160457_9_tests_audit_store_test_writer_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-160457_12_scripts_audit_store_socket_writer.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-160457_13_scripts_audit_store_client.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-160457_14_scripts_mcp_servers_dispatch.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-160457_15_scripts_mcp_servers_health_response.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-160457_20_tests_integration_test_audit_capacity_roundtrip.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-160457_21_docs_41_db_db_10_audit_store.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-160457_22_docs_41_db_db_08_active_databases.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-160457_23_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-092056_17_tests_audit_store_test_client.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-092056_24_tests_conftest.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-100130_auditops002_audit-capacity-health.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-112511
- **Evidence revision**: 516fb4f1d0980d9a6a0feaf14861ec6c7b0fcfca
- **Related target files**: `scripts/audit_store/capacity.py`, `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/writer_main.py`, `tests/audit_store/test_capacity.py`, `tests/audit_store/test_ipc_protocol.py`, `tests/audit_store/test_writer_config.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_writer_main.py`, `scripts/audit_store/socket_writer.py`, `scripts/audit_store/client.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/health_response.py`, `tests/audit_store/test_socket_writer.py`, `tests/audit_store/test_client.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_health_response.py`, `tests/integration/test_audit_capacity_roundtrip.py`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `tests/conftest.py`
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: Sampler; Implementation Intent (Step 3) | `scripts/audit_store/capacity.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_capacity.py` | Explicit in issue |
| REQ-002 | Required Changes: threshold mapping; owner decisions of 2026-12-07 | `scripts/audit_store/capacity.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_capacity.py` | Explicit in issue |
| REQ-003 | Required Changes: Readiness; ADR-018 Decision 7; `AuditClient.append` completion path (Step 3) | `scripts/audit_store/ipc_protocol.py` | 1 | AC-3 | `tests/audit_store/test_ipc_protocol.py` | Derived from confirmed evidence |
| REQ-006 | Constraints: closed vocabulary and no contract change | `scripts/audit_store/ipc_protocol.py` | 1 | AC-3 | `tests/audit_store/test_ipc_protocol.py` | Explicit in issue |
| REQ-002 | Required Changes: threshold mapping; owner decisions of 2026-12-07 | `scripts/audit_store/writer_config.py` | 1 | AC-2 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-002 | Required Changes: threshold mapping; owner decisions of 2026-12-07 | `config/audit_writer.toml` | 1 | AC-2 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-001 | Required Changes: Sampler; Implementation Intent (Step 3) | `scripts/audit_store/writer_server.py` | 1 | AC-1, AC-3, AC-5 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-003 | Required Changes: Readiness; ADR-018 Decision 7; `AuditClient.append` completion path (Step 3) | `scripts/audit_store/writer_server.py` | 1 | AC-1, AC-3, AC-5 | `tests/audit_store/test_writer_server.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes: Exposure; existing `status` and health body (Step 3) | `scripts/audit_store/writer_server.py` | 1 | AC-1, AC-3, AC-5 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-005 | Required Changes: Exposure; existing `status` and health body (Step 3) | `scripts/audit_store/writer_main.py` | 1 | AC-5 | `tests/audit_store/test_writer_main.py` | Explicit in issue |
| REQ-001 | Required Changes: Sampler; Implementation Intent (Step 3) | `tests/audit_store/test_capacity.py` | 1 | AC-1, AC-2 | `uv run pytest tests/audit_store/test_capacity.py -q` | Explicit in issue |
| REQ-002 | Required Changes: threshold mapping; owner decisions of 2026-12-07 | `tests/audit_store/test_capacity.py` | 1 | AC-1, AC-2 | `uv run pytest tests/audit_store/test_capacity.py -q` | Explicit in issue |
| REQ-006 | Constraints: closed vocabulary and no contract change | `tests/audit_store/test_ipc_protocol.py` | 1 | AC-3 | `uv run pytest tests/audit_store/test_ipc_protocol.py -q` | Explicit in issue |
| REQ-002 | Required Changes: threshold mapping; owner decisions of 2026-12-07 | `tests/audit_store/test_writer_config.py` | 1 | AC-2 | `uv run pytest tests/audit_store/test_writer_config.py -q` | Explicit in issue |
| REQ-001 | Required Changes: Sampler; Implementation Intent (Step 3) | `tests/audit_store/test_writer_server.py` | 1 | AC-1, AC-3 | `uv run pytest tests/audit_store/test_writer_server.py -q` | Explicit in issue |
| REQ-003 | Required Changes: Readiness; ADR-018 Decision 7; `AuditClient.append` completion path (Step 3) | `tests/audit_store/test_writer_server.py` | 1 | AC-1, AC-3 | `uv run pytest tests/audit_store/test_writer_server.py -q` | Derived from confirmed evidence |
| REQ-005 | Required Changes: Exposure; existing `status` and health body (Step 3) | `tests/audit_store/test_writer_main.py` | 1 | AC-5 | `uv run pytest tests/audit_store/test_writer_main.py -q` | Explicit in issue |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `scripts/audit_store/socket_writer.py` | 2 | AC-4 | `tests/audit_store/test_socket_writer.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `scripts/audit_store/client.py` | 2 | AC-4 | `tests/audit_store/test_client.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `scripts/mcp_servers/dispatch.py` | 2 | AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `scripts/mcp_servers/health_response.py` | 2 | AC-4, AC-5 | `tests/mcp_servers/test_health_response.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes: Exposure; existing `status` and health body (Step 3) | `scripts/mcp_servers/health_response.py` | 2 | AC-4, AC-5 | `tests/mcp_servers/test_health_response.py` | Explicit in issue |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `tests/audit_store/test_socket_writer.py` | 2 | AC-4 | `uv run pytest tests/audit_store/test_socket_writer.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `tests/audit_store/test_client.py` | 2 | AC-4 | `uv run pytest tests/audit_store/test_client.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `tests/mcp_servers/test_mcp_dispatch.py` | 2 | AC-4 | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` | Confirmed by repository evidence |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `tests/mcp_servers/test_health_response.py` | 2 | AC-4, AC-5 | `uv run pytest tests/mcp_servers/test_health_response.py -q` | Confirmed by repository evidence |
| REQ-005 | Required Changes: Exposure; existing `status` and health body (Step 3) | `tests/mcp_servers/test_health_response.py` | 2 | AC-4, AC-5 | `uv run pytest tests/mcp_servers/test_health_response.py -q` | Explicit in issue |
| REQ-003 | Required Changes: Readiness; ADR-018 Decision 7; `AuditClient.append` completion path (Step 3) | `tests/integration/test_audit_capacity_roundtrip.py` | 2 | AC-3, AC-4 | `uv run pytest tests/integration/test_audit_capacity_roundtrip.py -q` | Derived from confirmed evidence |
| REQ-004 | Required Changes: Readiness and Exposure; `dispatch.audit_client_available` gate and `health_response` mapping (Step 3) | `tests/integration/test_audit_capacity_roundtrip.py` | 2 | AC-3, AC-4 | `uv run pytest tests/integration/test_audit_capacity_roundtrip.py -q` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact | `docs/41_db/db_10_audit_store.md` | 3 | AC-6 | `uv run python tools/check_docs_consistency.py` | Explicit in issue |
| REQ-007 | Documentation Impact | `docs/41_db/db_08_active_databases.md` | 3 | AC-6 | `uv run python tools/check_docs_consistency.py` | Explicit in issue |
| REQ-007 | Documentation Impact | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 3 | AC-6 | `uv run python tools/check_docs_consistency.py` | Explicit in issue |
| REQ-008 | Constraints; Acceptance Criteria (layer contract, gates) | N/A: verification across all target files | 4 | AC-7 | `uv run lint-imports`; `uv run python tools/run_validation_gates.py`; full suite and `diff-cover` | Explicit in issue |
| REQ-004 | Amendment 2026-12-07: The AuditWriter protocol gains capacity_state and accepts_new_operations, so the shared stand-in writer must answer them or the fixture-based tests for rows 13, 14, 15 and 20 cannot express a capacity state (owner decision of 2026-12-07, Blocker Log rows 13 and 14) | tests/conftest.py | Phase 2 | AC-4 | tests/audit_store/test_client.py (row 13) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-092056 -->
