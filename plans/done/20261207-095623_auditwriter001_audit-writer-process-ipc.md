## Goal
- Implement the Audit Writer process and its Unix domain socket IPC of ADR-018, bind the Agent and every MCP process to it through a socket-backed client Writer instead of `UnavailableWriter`, start it first in the service scripts, and document the running behavior, so audit-required side-effecting calls can commit their records to `audit.sqlite` without any client SQL access or store path key.

## Priority
High

## Scope
- **In-Scope**: A new frame protocol, Writer configuration (file and loader), Writer server and entry point, a socket-backed client Writer, the two binding sites, the service scripts (start order, run directory, preflight, config copy) with their tests, the documents that describe the Writer, and the removal of the resolved `SHARED-009` entry.
- **Out-of-Scope**: Retention, capacity monitoring, backup and restore, the query and export interface, hash-chain verification commands and any maintenance socket (the audit operations work); removal of legacy JSON Lines remnants (the legacy cutover work); any change to the audit event contract (29 `AuditEvent` fields, `OUTCOMES`, `DETAIL_KEYS`, `MAX_EVENT_BYTES`), the `ERROR_CODES` vocabulary, the canonical DDL or the intent gate; cross-host transport; a `registry/component_mandatoriness.yaml` row for the Writer (see Unknowns); deploying to `/opt/llm`.
- **Dependencies**: Blocks the audit operations Plan work (id `auditsql005`) and, through it, the legacy cutover (id `auditsql006`); both extend or follow the Writer. Unblocks the Writer-dependent phase recorded in the intent-before-dispatch Plan (id `auditsql004`). No open Plan or Issue is a prerequisite: the ADR and the store contract are done. Overlap with the Plan whose procedures are generated for the file-server audit path cleanup (id `auditsql003followup`) on no file in this Plan.

## Background
- Owner decisions of 2026-12-07 for this Plan (recorded in the Issue's open questions): Writer configuration in `config/audit_writer.toml`; the store at `/opt/llm/db/audit.sqlite` and the socket at `/opt/llm/run/audit_writer.sock`; initial limits frame 16384 bytes, queue 256, request timeout 5 seconds; the existing single service account with a uid allow-list.
- Step 2/3 re-verification at HEAD `e2c779098` (adversarial, against the Issue's claims):
  - `Confirmed`: the Agent and every MCP process bind `UnavailableWriter()`: `scripts/agent/factory.py` (`_build_audit_client`) and `scripts/mcp_servers/server.py` (`build_audit_client`, called at line 483). No Unix domain socket or `SO_PEERCRED` code exists in `scripts/`, and `config/` and `deploy/` have no audit service entry.
  - `Confirmed`: the store contract is current code: `scripts/audit_store/store.py` `AuditStore(db_path)` with `append(event)` returning the record hash (insert-only authorizer, `BUSY_TIMEOUT_MS = 5000`), `identity.py` `verify_identity` with the refusal states, `ddl.py` canonical DDL, and `client.py` with the `AuditWriter` protocol (`append`, `is_available`, `caller_identity`).
  - `Confirmed`: `AuditClient.append` stamps the identity fields (`service`, `stream_id`, `actor_id_hash`) from the Writer's `caller_identity`, so the client needs the peer identity from the Writer.
  - `Corrected`: the Issue lists `registry/manifests/config_ownership.yaml` for a Writer ownership entry. That manifest lists `config/agent.toml` fields (`field`, `section`, `validator`), not per-server files, so no entry is added there. Configuration ownership is stated by `docs/41_db/db_08_active_databases.md` (Config source) and the deployment copy line.
  - `Corrected`: the Issue's `deploy/init_db.sh` row. That script creates and validates other stores and does not touch audit; the Writer creates the store on first open (`_stamp_fresh_store`), so `init_db.sh` is not a target.
  - `Corrected`: process start. There is no stop script; `deploy/setup_services.sh` starts resident processes in the background with a readiness gate and `deploy/start_agent.sh` runs the Agent, so the Writer is started in `setup_services.sh` and checked in `start_agent.sh`.
  - `Needs confirmation (carried)`: that a deployment of the current code refuses every side-effecting tool call, as the code paths imply; it was not observed on a running stack.

## Problem
Audit records are emitted as contract records but reach no durable store. With the audit intent gate in place, every side-effecting tool call is refused for lack of a Writer, and the append-only guarantee has no process boundary around it. The audit operations work and the legacy cutover cannot start without the Writer.

## Reason for Change
The fail-closed gate exists without the process it depends on, so the Writer is the missing prerequisite for any production use of side-effecting tools.

## Implementation Intent
- Implement ADR-018 as written and reuse `scripts/audit_store/`: the Writer is a thin process around `AuditStore.append`. It adds a frame protocol, an asyncio Unix socket server, `SO_PEERCRED` authentication against an allow-list, a bounded queue, a single store worker thread, typed refusals and a stale-socket-safe entry point. It adds nothing that decides audit content.
- Replace `UnavailableWriter` at the two binding sites with a socket-backed Writer that implements the existing `AuditWriter` protocol, so no consumer changes. A missing or unreachable Writer keeps today's behavior: every append raises `AuditUnavailableError`.
- Keep the runtime connection append-only: no query, retention or maintenance request exists in this protocol.
- Make start order explicit in the scripts: the Writer first, gated on a readiness check, before the Event Bus and the Agent.

## Requirements
- `REQ-001`: A frame protocol in `scripts/audit_store/` MUST define length-prefixed frames with a configured maximum size, the request kinds `hello`, `append` and `status`, and typed replies including `queue_full`, `unauthorized`, `frame_too_large`, `invalid_event` and `store_refused`; one `append` request and its commit acknowledgment MUST form one event.
- `REQ-002`: The Writer MUST read its own configuration (`config/audit_writer.toml`) for the store path, maximum frame size, queue bound, request timeout and allowed uids, with the approved initial values; the socket path is a fixed constant shared by client and server (overridable by environment for tests and sandboxes), and no client configuration file gets a store path key.
- `REQ-003`: The Writer server MUST be the only code that opens `audit.sqlite` for write, MUST take caller identity from kernel peer credentials checked against the allow-list, MUST answer a full queue with `queue_full`, MUST acknowledge an event only after its commit, and MUST own identity-derived fields (a client-stamped value is ignored).
- `REQ-004`: The Writer entry point MUST refuse to start on a missing, drifted or corrupt store with the typed state and never migrate or recreate it, MUST create the socket with owner-only permissions in an owner-only directory, MUST remove only a stale socket, MUST drain on SIGTERM, and MUST offer a readiness check mode.
- `REQ-005`: A socket-backed client Writer MUST implement `AuditWriter`, learn the caller identity from the Writer, bound every call by the request timeout, and map every refusal, timeout and transport failure to `AuditUnavailableError`.
- `REQ-006`: `scripts/agent/factory.py` and `scripts/mcp_servers/server.py` MUST bind the socket-backed Writer, with the socket path resolved in one function (environment override, otherwise the default path).
- `REQ-007`: The service scripts MUST create the run directory with owner-only permissions, start the Writer before the Event Bus with a readiness gate, make the Agent start fail fast when the Writer is unreachable, and copy `config/audit_writer.toml` on deploy.
- `REQ-008`: The documents MUST describe the running Writer in current-behavior wording, `SHARED-009` MUST be removed, and `NC-004` MUST stay open.
- `REQ-009`: The audit event contract, `ERROR_CODES`, the canonical DDL and the intent gate MUST be unchanged; the new modules MUST respect the `audit_store` layer contract (no import of `agent`, `mcp_servers`, `rag` or `db`); the Plan MUST NOT deploy.

## Implementation Target Files
**Freeze status**: Frozen (2026-12-07, `issue-to-plan` Step 8; all rows `Verified`).
Amended 2026-12-07 (fallout): added tests/deploy/test_setup_services_eventbus.py — setup_services.sh will start and gate on the Writer before the Event Bus; this sandbox test runs the shipped script and must not start a Writer
Amended 2026-12-07 (fallout): added docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md — Removing the SHARED-009 entry leaves this reference dangling and the sentence stale once the Writer exists
Amended 2026-12-07 (fallout): added docs/22_mcp/mcp_06_05_reading-audit-logs.md — Removing the SHARED-009 entry leaves this reference dangling
Amended 2026-12-07 (fallout): added docs/22_mcp/mcp_02_03_audit-logging-and-errors.md — Removing the SHARED-009 entry leaves this reference dangling and the row stale
Amended 2026-12-07 (fallout): added docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md — ADR-008 lists SHARED-009 as a Known Issue that is resolved by this Plan
Amended 2026-12-07 (fallout): added scripts/audit_store/client.py — The docstring cites a Known Issue this Plan removes; the file was a Reference Files row and becomes a target row (docstring only)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/ipc_protocol.py` | Create the frame codec and the typed request and reply messages | No protocol exists; client and server must share one definition | REQ-001; AC-1 | `scripts/audit_store/` has `client.py`, `ddl.py`, `events.py`, `identity.py`, `store.py` and no protocol or socket module; `MAX_EVENT_BYTES = 8192` at `scripts/audit_store/events.py` (checked in Step 3) | `tests/audit_store/test_ipc_protocol.py` | Verified |
| `scripts/audit_store/writer_config.py` | Create the Writer configuration dataclass and loader (store path, frame bound, queue bound, timeout, allowed uids) | The Writer needs its own settings; clients have no store path key | REQ-002; AC-2 | `rg -n "audit_writer" scripts config deploy` finds nothing; `scripts/eventbus/config.py:27` is the precedent for an environment-overridable config path (checked in Step 3) | `tests/audit_store/test_writer_config.py` | Verified |
| `config/audit_writer.toml` | Create the Writer configuration with the approved initial values | Owner decision of 2026-12-07 | REQ-002; AC-2 | `config/` holds one `*.toml` per component and none for audit; `deploy/deploy.sh` copies each one by an explicit line (checked in Step 3) | `tests/audit_store/test_writer_config.py` | Verified |
| `scripts/audit_store/writer_server.py` | Create the asyncio Unix socket server, peer-credential check, bounded queue and single store worker | The only process allowed to write the store | REQ-003; AC-3, AC-4 | `AuditStore.append` runs `BEGIN IMMEDIATE` and returns the record hash; the SQLite connection is created in `AuditStore.__init__` and is thread-bound, so it must be opened in the worker thread (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/writer_main.py` | Create the Writer entry point (`python -m audit_store.writer_main`) with startup refusal, socket lifecycle, SIGTERM drain and `--check` | The process boundary of ADR-018 needs a runnable unit | REQ-004; AC-5 | `verify_identity` raises `AuditStoreIdentityError` with a state from `REFUSAL_STATES`; `socket.SO_PEERCRED` exists on this host (checked in Step 3) | `tests/integration/test_audit_writer_roundtrip.py` | Verified |
| `scripts/audit_store/socket_writer.py` | Create the socket-backed `AuditWriter` and the socket path resolver | The client side of the protocol; replaces `UnavailableWriter` at the binding sites | REQ-005, REQ-006; AC-6 | `AuditWriter` protocol at `scripts/audit_store/client.py` lines 73-86 (`append`, `is_available`, `caller_identity`); `AuditClient.append` stamps identity from `caller_identity` (checked in Step 3) | `tests/audit_store/test_socket_writer.py` | Verified |
| `scripts/agent/factory.py` | Bind the socket-backed Writer in `_build_audit_client` | Today it binds `UnavailableWriter()` | REQ-006; AC-6 | `_build_audit_client` at line 67 returns `AuditClient(UnavailableWriter(), service="agent", ...)`; the file is 8710 B (checked in Step 3) | `tests/integration/test_audit_writer_roundtrip.py` | Verified |
| `scripts/mcp_servers/server.py` | Bind the socket-backed Writer in `build_audit_client` | Today it binds `UnavailableWriter()` | REQ-006; AC-6 | `build_audit_client` at line 266 returns the client bound to `UnavailableWriter()`; called at line 483; the file is 24275 B so the added lines stay under the 32768 B gate (checked in Step 3) | `tests/integration/test_audit_writer_roundtrip.py` | Verified |
| `tests/audit_store/test_ipc_protocol.py` | Create tests for framing, the size limit and the typed replies | Verifies REQ-001 | REQ-001; AC-1 | `tests/audit_store/` has per-module test files for the existing modules (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_config.py` | Create tests for the loader, defaults and the shipped file | Verifies REQ-002 | REQ-002; AC-2 | the shipped file is the new `config/audit_writer.toml` (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_server.py` | Create tests for authentication, `queue_full`, commit-then-acknowledge and refusal states | Verifies REQ-003 | REQ-003; AC-3, AC-4 | `tests/audit_store/test_store.py` is the model for a temporary store (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_socket_writer.py` | Create tests for the client Writer, timeouts and error mapping | Verifies REQ-005 | REQ-005; AC-6 | `tests/audit_store/test_client.py:146` builds a client over `UnavailableWriter` (checked in Step 3) | itself | Verified |
| `tests/integration/test_audit_writer_roundtrip.py` | Create the real-socket integration test: append and acknowledge, concurrent clients, restart, Writer down, corrupt and missing store, intent gate mapping | The ADR's expected evidence | REQ-003, REQ-004, REQ-006; AC-3, AC-5, AC-6 | `tests/integration/` holds `test_audit_emission_migration.py` and cross-process tests as the pattern (checked in Step 3) | itself | Verified |
| `deploy/setup_services.sh` | Create the run directory, start the Writer before the Event Bus and gate on `--check` | Start order of ADR-018 Decision 3 | REQ-007; AC-7 | the Event Bus start (background process, PID, readiness loop, kill on failure) at lines 168-255 is the pattern; no stop script exists (checked in Step 3) | `tests/deploy/test_setup_services_audit_writer.py` | Verified |
| `deploy/start_agent.sh` | Fail fast when the Writer is unreachable before launching the Agent | The Agent must not start without the Writer | REQ-007; AC-7 | `check_agent_binary` is the existing pre-flight and the script is sourceable by tests (checked in Step 3) | `tests/deploy/test_start_agent_preflight.py` | Verified |
| `deploy/deploy.sh` | Add the copy line for `config/audit_writer.toml` | New config files are copied by explicit lines (`rules/env.md`) | REQ-007; AC-7 | `cp "${REPO_ROOT}/config/..." "${DEPLOY_CONFIG}/"` lines 152-164 (checked in Step 3) | `tests/deploy/test_setup_services_audit_writer.py` | Verified |
| `tests/deploy/test_setup_services_audit_writer.py` | Create tests for the start order, run directory permissions and the copy line | Verifies REQ-007 | REQ-007; AC-7 | `tests/deploy/test_setup_services_eventbus.py` is the model (checked in Step 3) | itself | Verified |
| `tests/deploy/test_start_agent_preflight.py` | Add the Writer reachability pre-flight cases | Verifies REQ-007 | REQ-007; AC-7 | the module drives `check_agent_binary` through a sourcing driver (checked in Step 3) | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | State the running Writer: process, socket, configuration owner, refusal states and start order | The store architecture owner | REQ-008; AC-8 | the intro says the Writer and its IPC are not implemented and "no deployed store file exists yet" (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain db`) | Verified |
| `docs/41_db/db_08_active_databases.md` | Change the `audit.sqlite` status and config source | Inventory owner | REQ-008; AC-8 | the `audit.sqlite` section says Status "unavailable database" (checked in Step 3) | `tools/check_docs_consistency.py` (run with `--domain db`) | Verified |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Update the verification and implementation lines and remove the known deviation | The ADR records evidence once the implementation lands | REQ-008; AC-8 | `## Verification` says no test exists and `## Known Deviations` names `SHARED-009` (checked in Step 3) | `tools/check_docs_consistency.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Remove the `SHARED-009` entry and keep `NC-004` | The Known Issue is resolved | REQ-008; AC-8 | `#### SHARED-009` at line 214 with `Recommended Action` to remove it after the Writer exists (checked in Step 3) | `tools/check_docs_consistency.py` | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Add the Writer to the startup order and health check procedure | The deployment procedure owner | REQ-008; AC-8 | `rules/env.md` line 33 sends resident-service startup procedure to this document (checked in Step 3) | `tools/check_docs_consistency.py` | Verified |
| `tests/deploy/test_setup_services_eventbus.py` | Modify the sandbox environment of the Event Bus readiness gate test so the Writer start is disabled | setup_services.sh will start and gate on the Writer before the Event Bus; this sandbox test runs the shipped script and must not start a Writer | REQ-007 / AC-7 | _run_setup builds a minimal env for the shipped script at lines 142-165 and sets only DEPLOY_* and EVENTBUS_* overrides; the script runs in a tmp_path sandbox (checked in Step 3a of the procedure pass) | itself | Verified |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Reword the sentence that says the Writer is approved and not implemented (SHARED-009) | Removing the SHARED-009 entry leaves this reference dangling and the sentence stale once the Writer exists | REQ-008 / AC-8 | line 55 names SHARED-009 and says the Writer is not implemented (checked in Step 3a of the procedure pass) | tools/check_docs_consistency.py | Verified |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Reword the sentence that says the Writer is approved and not implemented (SHARED-009) and keep the statement that the query interface is not defined | Removing the SHARED-009 entry leaves this reference dangling | REQ-008 / AC-8 | line 22 names SHARED-009 (checked in Step 3a of the procedure pass) | tools/check_docs_consistency.py | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Reword the Unavailable state row that says the Writer process is approved and not implemented (SHARED-009) | Removing the SHARED-009 entry leaves this reference dangling and the row stale | REQ-008 / AC-8 | the Unavailable state row at line 31 names SHARED-009 (checked in Step 3a of the procedure pass) | tools/check_docs_consistency.py | Verified |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Remove the Known Issue entry for SHARED-009 and reword the lines that describe the Writer as not implemented | ADR-008 lists SHARED-009 as a Known Issue that is resolved by this Plan | REQ-008 / AC-8 | lines 316 and 380 name SHARED-009 (checked in Step 3a of the procedure pass) | tools/check_docs_consistency.py | Verified |
| `scripts/audit_store/client.py` | Reword the UnavailableWriter docstring so it no longer cites the closed SHARED-009; behavior unchanged | The docstring cites a Known Issue this Plan removes; the file was a Reference Files row and becomes a target row (docstring only) | REQ-008 / AC-8 | the UnavailableWriter docstring at line 51 cites SHARED-009; AuditWriter, AuditClient and AuditUnavailableError stay as the evidence the other rows cite (checked in Step 3a of the procedure pass) | `tests/audit_store/test_client.py` | Verified |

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
| `scripts/audit_store/store.py` | `AuditStore` and its append-only connection that the Writer wraps | REQ-003 |
| `scripts/audit_store/identity.py` | Refusal states the entry point reports | REQ-004 |
| `scripts/audit_store/events.py` | Event contract and `MAX_EVENT_BYTES` that bound the frame size | REQ-001 |
| `scripts/eventbus/config.py` | Precedent for an environment-overridable configuration path | REQ-002 |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | The approved decisions and invariants INV-01 to INV-06 | REQ-001 to REQ-004 |
| `.importlinter` | The `audit_store` layer contract the new modules must respect | REQ-009 |
| `rules/env.md` | The rule that a new config file needs a copy line in the deploy script | REQ-007 |

## Acceptance Criteria
- AC-1 (REQ-001): Round-trip tests of the codec pass; a frame above the configured maximum is refused with `frame_too_large` without reading its body; every typed reply is covered.
- AC-2 (REQ-002): The shipped `config/audit_writer.toml` loads with the approved values (store `/opt/llm/db/audit.sqlite`, frame 16384, queue 256, timeout 5, uid allow-list defaulting to the Writer's own uid), the shared socket constant is `/opt/llm/run/audit_writer.sock`, and an invalid value is refused at load; no client configuration file gains a store path key.
- AC-3 (REQ-003): A peer whose uid is not on the allow-list is refused with `unauthorized`; a full queue answers `queue_full`; an event is acknowledged only after its commit; a client-stamped `actor_id_hash` is replaced by the one derived from the peer credentials.
- AC-4 (REQ-003): Only the Writer worker thread opens the store; the runtime connection stays insert-only (a `DELETE` or `UPDATE` request does not exist in the protocol).
- AC-5 (REQ-004): A missing marker-backed store, a drifted or corrupt store each stop the entry point with the typed state and create no empty store; a stale socket is replaced and a live one is not; SIGTERM drains the queue; `--check` exits 0 only when a Writer answers `status`.
- AC-6 (REQ-005, REQ-006): With a Writer running, the Agent and an MCP process append through it and receive the record hash; with the Writer down, every append raises `AuditUnavailableError` and a side-effecting call is refused by the intent gate.
- AC-7 (REQ-007): The service script starts the Writer before the Event Bus, creates the run directory with mode 0700, gates on `--check`, and aborts the stack when the Writer is not ready; `start_agent.sh` refuses to launch when the Writer is unreachable; `deploy.sh` copies the configuration.
- AC-8 (REQ-008): The documents describe the running Writer in current-behavior wording, `SHARED-009` no longer exists, `NC-004` remains, and the docs checkers pass.
- AC-9 (REQ-009): `git diff` shows no change to `scripts/audit_store/events.py`, `scripts/audit_store/ddl.py` or `ERROR_CODES`; `lint-imports` passes; the full suite, `diff-cover` at 90% and `uv run python tools/run_validation_gates.py` pass.

## Tests
- REQ-001: `tests/audit_store/test_ipc_protocol.py` (framing, size limit, typed replies, malformed payload).
- REQ-002: `tests/audit_store/test_writer_config.py` (defaults, invalid values, the shipped file).
- REQ-003: `tests/audit_store/test_writer_server.py` (allow-list with an injected peer credential, `queue_full`, commit-then-acknowledge, identity override, refusal states, single worker thread).
- REQ-004: `tests/integration/test_audit_writer_roundtrip.py` (corrupt and missing store, stale and live socket, SIGTERM drain, `--check`).
- REQ-005: `tests/audit_store/test_socket_writer.py` (identity from hello, timeout, every failure mapped to `AuditUnavailableError`, availability cache).
- REQ-006: the integration test builds the Agent client and an MCP client through the two binding functions and appends to a real Writer; with the Writer down it asserts the intent gate refuses a side-effecting call.
- REQ-007: `tests/deploy/test_setup_services_audit_writer.py` and `tests/deploy/test_start_agent_preflight.py`.
- REQ-008, REQ-009: documentation checkers, `lint-imports`, and the AC-9 checks; no unit test.

## Documentation Impact
- Yes: `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and `docs/90_deployment/deployment_01_deployment.md` (REQ-008), each in its `docs/00_index.md` "Document References by Task" row; state intent, boundaries, failure behavior and operational notes, and no implementation detail that `skills/DESIGN.md` "Avoid implementation-reference duplication" forbids. `NC-004` stays open for the query interface.

## Assumptions
- The socket path is not a store path key: ADR-018 INV-02 forbids a client store path key, and the client needs only the socket to reach the Writer. It is a fixed constant (`/opt/llm/run/audit_writer.sock`) resolved in one function that also honors an `AUDIT_WRITER_SOCKET` environment override for tests and sandboxes, so no client configuration file changes. MCP subprocesses build their environment from a fixed allow-list (`scripts/agent/http_lifecycle_command_validator.py`, `_DEFAULT_ALLOWED_ENV_VARS`) that does not include the variable, so a child always uses the constant; the override therefore reaches only the Agent and test processes, and the socket path is deliberately not a Writer configuration key, because a client view of it could diverge from the Writer. The request timeout is likewise a shared constant in the protocol module (default 5 seconds) that the Writer's configuration value defaults to. Falsifiable by an owner reading INV-02 as covering the socket path.
- With one service account, `SO_PEERCRED` authenticates the uid only, so the `service` value in an event stays client-asserted while `actor_id_hash` is Writer-derived; the ADR already records this boundary as a convention plus an enforced API, not an OS isolation claim. The default allow-list is the Writer's own uid, so no production uid is guessed.
- The Writer's SQLite connection is created and used only in one worker thread because the connection is thread-bound; the asyncio loop never touches it.
- Availability for the client is a cached `status` exchange (a short cache window), so `AuditClient.is_available()` stays cheap on the call boundary and the health body.
- A refused store at startup stops the Writer, so the Agent start gate fails with an actionable message instead of every call being refused one by one.
- The two new test files for the deploy scripts follow the existing sourcing-driver pattern (`tests/deploy/test_setup_services_eventbus.py`); if a script cannot be exercised that way, the procedure records `Not run` for the live part.
- Fallout amendment (2026-12-07, procedure pass): row 24 `tests/deploy/test_setup_services_eventbus.py` was appended under the fallout class. That test runs the shipped `deploy/setup_services.sh` in a sandbox with a minimal environment, so the Writer start the script gains must be switchable: the script reads an `AUDIT_WRITER_START` sandbox override (only the exact value `0` skips the Writer section, like the other sandbox overrides), and the existing test sets it. Production never sets it.
- Second fallout amendment (2026-12-07): removing `SHARED-009` leaves references that would dangle or state the Writer is not implemented, so rows 25 to 29 were appended under the fallout class: `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` and the docstring of `scripts/audit_store/client.py` (moved from Reference Files). `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` is also edited by the frozen intent-before-dispatch Plan (id `auditsql004`, procedures Completed) and was edited by the follow-up procedures of the Plan with id `adrfu003`; compatible, each implementer re-reads the file first. Comments in tests that still say the Writer is open (`tests/conftest.py`, `tests/audit_store/test_client.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_mcp_call_recovery.py`, `tests/integration/test_audit_emission_migration.py`) describe the stand-in Writer and are left unchanged; they are reported as a follow-up.
- Overlap judgment (Step 8b), from the post-freeze overlap tool: the Frozen RAG embedding validation Plan (id `ragrem009`) lists `deploy/deploy.sh` as `Verify only` (no entry or copy-line change), while this Plan adds one copy line for the new configuration file; compatible. The Frozen intent-before-dispatch Plan (id `auditsql004`) lists `docs/00_governance/governance_03_issue-and-uncertainty-management.md` to file Needs Confirmation items, which its code already did, while this Plan removes the `SHARED-009` entry; different entries, compatible. Each implementer re-reads the file first. Falsifiable by reading those Plans' current rows.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `registry/component_mandatoriness.yaml` needs a Writer row now (ADR-018 says the criteria match and defers the row; the registry lists MCP servers and feeds a generated table and a startup validation against `config/agent.toml`) | An owner decision on whether the Writer is a registry component and on the validation impact | A follow-up Issue after this Plan; this Plan leaves the registry unchanged | False |
| UNK-02 | Whether a deployment of the current code refuses every side-effecting tool call (carried from the Issue) | No observation on a running stack | The Phase 5 verification in a scratch deployment | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/ipc_protocol.py` | Create | Low (new module, two importers) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/writer_config.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `config/audit_writer.toml` | Create | Medium (read by the Writer at start) | N/A (new) | N/A (new) | add cp line |
| `scripts/audit_store/writer_server.py` | Create | High (the single write owner of the audit store) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/writer_main.py` | Create | Medium (process entry point) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/audit_store/socket_writer.py` | Create | High (every audit append of every process goes through it) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Medium (Agent audit client construction) | 8 | High (93% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/server.py` | Modify | High (shared by every MCP server) | 13 | High (98% single author) | not applicable (rsynced) |
| `tests/audit_store/test_ipc_protocol.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_writer_config.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/audit_store/test_socket_writer.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/integration/test_audit_writer_roundtrip.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `deploy/setup_services.sh` | Create | High (start order of resident services) | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `deploy/start_agent.sh` | Modify | Medium (Agent launch pre-flight) | 1 | High (100% single author) | not applicable (not rsynced) |
| `deploy/deploy.sh` | Modify | Medium (deployment copy list) | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/deploy/test_setup_services_audit_writer.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/deploy/test_start_agent_preflight.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | 60 | High (100% single author) | not applicable (rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/deploy/test_setup_services_eventbus.py` | Modify | Low (sandbox test of the service script) | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` | Modify | Low (documentation or docstring only) | N/A | N/A | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Modify | Low (documentation or docstring only) | N/A | N/A | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low (documentation or docstring only) | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Low (documentation or docstring only) | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/client.py` | Modify | Low (documentation or docstring only) | N/A | N/A | not applicable (rsynced) |

## Design
Path B (more than 3 files, new modules, a new runtime interface and a new process). Step 3 and Step 5 analysis:
- Architecture: `.importlinter` allows `audit_store` to import `shared` only and lets `agent` and `mcp_servers` import it; the new modules use the standard library and `orjson` (already used by `store.py`), so the layer contract holds. `scripts/mcp_servers/server.py` is 24275 B and `scripts/agent/factory.py` is 8710 B; the added lines keep both under the 32768 B module-size gate. The new Writer modules are split (protocol, config, server, entry point, client) so none approaches it.
- Design decisions (narrow `python-design` use):
  - Transport: ADR-018 fixes a Unix stream socket with length-prefixed frames. Frame: a 4-byte big-endian unsigned length followed by an `orjson` payload; the length is checked against the configured maximum before the body is read. Alternatives (HTTP, a library writer, a threaded server) are rejected by the ADR or by the thread-bound connection rule below.
  - Messages: `hello` returns the peer identity string the Writer derived (`uid:<n>`) and the protocol version; `append` carries one validated event and is answered with the record hash after commit or a typed refusal; `status` returns whether the store is open and the queue depth. There is no delete, update, query or maintenance request, which keeps the runtime path append-only.
  - Identity: the Writer derives identity from `SO_PEERCRED` and checks the uid against the allow-list (default the Writer's own uid). It recomputes `actor_id_hash` from the peer identity and overwrites the client's stamp, so a client cannot assert another identity; the client uses the `hello` identity only to stamp its own copy for validation.
  - Concurrency: an asyncio server accepts connections and puts each request on a bounded queue; one worker thread owns the `AuditStore` (created in that thread) and commits requests in order, acknowledging after commit. A full queue answers `queue_full` immediately, so an intent write fails closed instead of waiting.
  - Refusal states: a store that fails `verify_identity` stops the entry point with the state name and a non-zero exit; the socket is never created in that case, so clients see an unreachable Writer and refuse as today.
  - Socket lifecycle: the run directory is mode 0700 and the socket 0600; on start the entry point removes an existing socket only when no listener answers a `status` probe (stale), and refuses to start when a live Writer owns it.
  - Client: connect on demand, per-request timeout from the shared protocol constant, and every failure mapped to `AuditUnavailableError`; availability is a `status` exchange cached for a short window.
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed <seed>`; text search, testmon stale): `UnavailableWriter` is read by `scripts/agent/factory.py`, `scripts/mcp_servers/server.py` (target rows) and `tests/audit_store/test_client.py` (`not affected: it constructs the unavailable state on purpose`); `AuditWriter` is read by `scripts/audit_store/client.py` only (`not affected: the protocol is unchanged`); `build_audit_client` and `_build_audit_client` are read by the target rows and by tests that replace the client through `configure_audit_client` (`not affected: fixtures bypass the binding`).
- Predictable fallout check: module size: see Architecture; skill size: `not affected: no skill, rule, prompt or template changes`; pinned counts: `not affected: no test pins the audit_store module list` (`tests/audit_store/test_package_contract.py` reads the layer contract, which holds); tool inventory: `not affected: no tools/*.py change`; generated blocks: `not affected: no generated-reference domain covers scripts/audit_store` (confirmed by `rg -l "scripts/audit_store" docs --glob "*generated*"` returning nothing).
- Operational dependency inspection: no process holds `audit.sqlite` because no store exists yet; `fuser` is not applicable. The socket and run directory are new; `ss -lx` is used in the verification phase to confirm one listener. `pip-audit`: not applicable, no dependency change.
- Persisted schema check (`rules/persisted-schema-change.md`): not applicable. The canonical DDL, `AUDIT_USER_VERSION` and the identity stamp are reused unchanged.
- Failure behavior unchanged for callers: a missing Writer keeps today's `AuditUnavailableError` and gate refusal, so the change cannot make an unaudited side effect possible.

Validation quality baseline (`workflow.md` Step 5), Path B scope `scripts/` for vulture and bandit: `radon cc` on the Python modify targets reports `MCPServer.run_http` grade C (11) in `scripts/mcp_servers/server.py`, pre-existing and untouched, and no block above B in `scripts/agent/factory.py`; the new files have no baseline. `vulture scripts/ --min-confidence 80` reports pre-existing unused variables in `scripts/rag/ingestion/document_manager.py` and `scripts/shared/runtime_paths.py`, none in a target file. `bandit -r scripts/ -c pyproject.toml` reports pre-existing findings (Low 2, Medium 9, High 36) not attributable to the target files; the new modules MUST add none (a Unix socket and a `chmod` are expected review points). diff-cover baseline: `N/A: no diff yet`; the Plan requires 90% on changed lines (`rules/toolchain.md` section 7).

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order.
1. **Phase 1: Protocol and configuration**
   - [ ] Create `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/writer_config.py` and `config/audit_writer.toml` with `tests/audit_store/test_ipc_protocol.py` and `tests/audit_store/test_writer_config.py` (REQ-001, REQ-002; rows 1, 2, 3, 9, 10)
2. **Phase 2: Writer server and entry point**
   - [ ] Create `scripts/audit_store/writer_server.py` and `scripts/audit_store/writer_main.py` with `tests/audit_store/test_writer_server.py` (REQ-003, REQ-004; rows 4, 5, 11)
3. **Phase 3: Client Writer and bindings**
   - [ ] Create `scripts/audit_store/socket_writer.py` with `tests/audit_store/test_socket_writer.py`, then bind it in `scripts/agent/factory.py` and `scripts/mcp_servers/server.py` and add `tests/integration/test_audit_writer_roundtrip.py` (REQ-005, REQ-006; rows 6, 7, 8, 12, 13)
   - [ ] Reword the UnavailableWriter docstring so it no longer cites the closed SHARED-009; behavior unchanged (REQ-008; `scripts/audit_store/client.py`) — amendment 2026-12-07
4. **Phase 4: Service scripts**
   - [ ] Update `deploy/setup_services.sh`, `deploy/start_agent.sh` and `deploy/deploy.sh` with `tests/deploy/test_setup_services_audit_writer.py` and `tests/deploy/test_start_agent_preflight.py` (REQ-007; rows 14, 15, 16, 17, 18)
   - [ ] Modify the sandbox environment of the Event Bus readiness gate test so the Writer start is disabled (REQ-007; `tests/deploy/test_setup_services_eventbus.py`) — amendment 2026-12-07
5. **Phase 5: Documentation**
   - [ ] Update `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (remove `SHARED-009`) and `docs/90_deployment/deployment_01_deployment.md` (REQ-008; rows 19, 20, 21, 22, 23)
   - [ ] Reword the sentence that says the Writer is approved and not implemented (SHARED-009) (REQ-008; `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`) — amendment 2026-12-07
   - [ ] Reword the sentence that says the Writer is approved and not implemented (SHARED-009) and keep the statement that the query interface is not defined (REQ-008; `docs/22_mcp/mcp_06_05_reading-audit-logs.md`) — amendment 2026-12-07
   - [ ] Reword the Unavailable state row that says the Writer process is approved and not implemented (SHARED-009) (REQ-008; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`) — amendment 2026-12-07
   - [ ] Remove the Known Issue entry for SHARED-009 and reword the lines that describe the Writer as not implemented (REQ-008; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`) — amendment 2026-12-07
6. **Phase 6: Verification and hand-off**
   - [ ] Run the targeted tests, the single full parallel suite with the coverage gate, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml`, `uv run python tools/check_docs_consistency.py` for the `db`, `agent` and `mcp` domains and `uv run python tools/run_validation_gates.py`; confirm `git diff` shows no change to `scripts/audit_store/events.py`, `scripts/audit_store/ddl.py` or `ERROR_CODES` (REQ-009; rows 1-23). Deploy hand-off: `scripts/`, `config/` and `deploy/` change, so after the change is committed and pushed, deploying and restarting services is the user's decision through `skills/deploy/SKILL.md` (it has an approval gate); this Plan does not deploy.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/writer_config.py` | Unit | `uv run pytest tests/audit_store/test_ipc_protocol.py tests/audit_store/test_writer_config.py -q` | Passes with at least one collected test |
| `scripts/audit_store/writer_server.py`, `scripts/audit_store/writer_main.py` | Unit and integration | `uv run pytest tests/audit_store/test_writer_server.py tests/integration/test_audit_writer_roundtrip.py -q` | Authentication, `queue_full`, commit-then-acknowledge and refusal cases pass |
| `scripts/audit_store/socket_writer.py`, `scripts/agent/factory.py`, `scripts/mcp_servers/server.py` | Unit and integration | `uv run pytest tests/audit_store tests/integration/test_audit_writer_roundtrip.py tests/mcp_servers -q` | The bindings append to a real Writer and refuse when it is down |
| `deploy/setup_services.sh`, `deploy/start_agent.sh`, `deploy/deploy.sh` | Behavior tests | `uv run pytest tests/deploy -q` | Start order, run directory mode and pre-flight cases pass |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml` | No new finding versus the Step 5 baseline |
| Whole repository | Full suite and coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`, then the integration marker run for `tests/integration/test_audit_writer_roundtrip.py` | No failure; diff-cover at least 90% |
| Documents | Documentation consistency | `uv run python tools/check_docs_consistency.py` for the `db`, `agent` and `mcp` domains, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` | All pass |

## Risks
- **Risk**: A client refuses every append when the Writer is not running, so side-effecting tools stay denied after the change is deployed without the Writer (likelihood: medium) → **Mitigation**: the behavior equals today's; `setup_services.sh` starts the Writer first and gates on `--check`, and `start_agent.sh` refuses to launch without it, so the failure is explicit at startup instead of per call.
- **Risk**: A stale socket file blocks the Writer or a live Writer's socket is removed (likelihood: low) → **Mitigation**: the entry point removes a socket only when a `status` probe finds no listener and refuses to start when one answers; covered by the integration test.
- **Risk**: With one account, the uid check does not separate the Agent from the MCP processes (likelihood: high by design) → **Mitigation**: stated as the ADR's convention-plus-API boundary; `actor_id_hash` is Writer-derived; a dedicated Writer account stays possible through the allow-list and the permissions without code change.
- **Risk**: A full queue under load fails closed for intent writes and slows side-effecting tools (likelihood: low at the approved bound of 256 on a single-operator host) → **Mitigation**: the limits are configuration values; `queue_full` is a typed, counted refusal and the status request exposes the queue depth.
- **Risk**: Draining on SIGTERM loses an event that was queued but not acknowledged (likelihood: low) → **Mitigation**: acknowledge only after commit; an unacknowledged request is seen by the client as a failed append and mapped to `AuditUnavailableError`, so no operation proceeds on the assumption that it was recorded.
- **Risk**: A bug in the frame parser lets an oversized or malformed frame stall the server (likelihood: low) → **Mitigation**: the length is checked before the body is read, a per-request timeout bounds every read, and malformed payloads get `invalid_event` and close the connection; the protocol tests cover each case.
- **Risk**: Deploying the Writer changes the whole stack's start order (likelihood: medium) → **Mitigation**: deploying is the user's decision through the deploy skill's approval gate; Phase 6 runs the verification in a scratch deployment first.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Protocol and configuration in `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/writer_config.py` and `config/audit_writer.toml` | Completed | — | 20261207-110845 |  |
| 2 | Phase 2: Writer server and entry point in `scripts/audit_store/writer_server.py` and `scripts/audit_store/writer_main.py` | Completed | — | 20261207-110845 |  |
| 3 | Phase 3: Client Writer and bindings in `scripts/audit_store/socket_writer.py`, `scripts/agent/factory.py` and `scripts/mcp_servers/server.py` | Completed | — | 20261207-110845 |  |
| 4 | Phase 4: Service scripts `deploy/setup_services.sh`, `deploy/start_agent.sh` and `deploy/deploy.sh` | Completed | — | 20261207-110845 |  |
| 5 | Phase 5: Documentation in the five documents of the target table | Completed | — | 20261207-110845 |  |
| 6 | Phase 6: Verification and hand-off (deploy is the user's decision) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261207-102141_01_scripts_audit_store_ipc_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-102141_02_scripts_audit_store_writer_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-102141_03_config_audit_writer.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-102141_04_scripts_audit_store_writer_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-102141_05_scripts_audit_store_writer_main.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261207-102141_06_scripts_audit_store_socket_writer.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-102141_07_scripts_agent_factory.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-102141_08_scripts_mcp_servers_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-102141_10_tests_audit_store_test_writer_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261207-102141_13_tests_integration_test_audit_writer_roundtrip.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261207-102141_14_deploy_setup_services.sh.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-102141_15_deploy_start_agent.sh.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-102141_16_deploy_deploy.sh.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-102141_17_tests_deploy_test_setup_services_audit_writer.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-102141_19_docs_41_db_db_10_audit_store.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_20_docs_41_db_db_08_active_databases.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_21_docs_10_adr_adr_02_01_018_platform-audit-writer-process-boundary.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_22_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_23_docs_90_deployment_deployment_01_deployment.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_24_tests_deploy_test_setup_services_eventbus.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261207-102141_25_docs_23_agent_agent_10_02_operations-and-observability-audit-and-otel.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_26_docs_22_mcp_mcp_06_05_reading-audit-logs.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_27_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_28_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261207-102141_29_scripts_audit_store_client.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-095623
- **Evidence revision**: e2c779098ccc60a4b7415cb4eb31716e071948c7
- **Related target files**: `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/writer_main.py`, `scripts/audit_store/socket_writer.py`, `scripts/agent/factory.py`, `scripts/mcp_servers/server.py`, `tests/audit_store/test_ipc_protocol.py`, `tests/audit_store/test_writer_config.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_socket_writer.py`, `tests/integration/test_audit_writer_roundtrip.py`, `deploy/setup_services.sh`, `deploy/start_agent.sh`, `deploy/deploy.sh`, `tests/deploy/test_setup_services_audit_writer.py`, `tests/deploy/test_start_agent_preflight.py`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/90_deployment/deployment_01_deployment.md`, `tests/deploy/test_setup_services_eventbus.py`, `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `scripts/audit_store/client.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: IPC server frames, bounded queue and typed replies; ADR-018 Decision 4 | `scripts/audit_store/ipc_protocol.py` | 1 | AC-1 | `tests/audit_store/test_ipc_protocol.py` | Explicit in issue |
| REQ-002 | Required Changes: Configuration; owner decisions of 2026-12-07 | `scripts/audit_store/writer_config.py` | 1 | AC-2 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-002 | Required Changes: Configuration; owner decisions of 2026-12-07 | `config/audit_writer.toml` | 1 | AC-2 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-003 | Required Changes: Writer process and IPC server; ADR-018 Decisions 1 and 5; `AuditStore.append` (Step 3) | `scripts/audit_store/writer_server.py` | 2 | AC-3, AC-4 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-004 | Required Changes: refusal states, lifecycle; `verify_identity` refusal states (Step 3) | `scripts/audit_store/writer_main.py` | 2 | AC-5 | `tests/integration/test_audit_writer_roundtrip.py` | Explicit in issue |
| REQ-005 | Required Changes: Client binding; `AuditWriter` protocol (Step 3) | `scripts/audit_store/socket_writer.py` | 3 | AC-6 | `tests/audit_store/test_socket_writer.py` | Explicit in issue |
| REQ-006 | Required Changes: Client binding; binding sites in `factory.py` and `server.py` (Step 3) | `scripts/audit_store/socket_writer.py` | 3 | AC-6 | `tests/audit_store/test_socket_writer.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes: Client binding; binding sites in `factory.py` and `server.py` (Step 3) | `scripts/agent/factory.py` | 3 | AC-6 | `tests/integration/test_audit_writer_roundtrip.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes: Client binding; binding sites in `factory.py` and `server.py` (Step 3) | `scripts/mcp_servers/server.py` | 3 | AC-6 | `tests/integration/test_audit_writer_roundtrip.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: IPC server frames, bounded queue and typed replies; ADR-018 Decision 4 | `tests/audit_store/test_ipc_protocol.py` | 1 | AC-1 | `uv run pytest tests/audit_store/test_ipc_protocol.py -q` | Explicit in issue |
| REQ-002 | Required Changes: Configuration; owner decisions of 2026-12-07 | `tests/audit_store/test_writer_config.py` | 1 | AC-2 | `uv run pytest tests/audit_store/test_writer_config.py -q` | Explicit in issue |
| REQ-003 | Required Changes: Writer process and IPC server; ADR-018 Decisions 1 and 5; `AuditStore.append` (Step 3) | `tests/audit_store/test_writer_server.py` | 2 | AC-3, AC-4 | `uv run pytest tests/audit_store/test_writer_server.py -q` | Explicit in issue |
| REQ-005 | Required Changes: Client binding; `AuditWriter` protocol (Step 3) | `tests/audit_store/test_socket_writer.py` | 3 | AC-6 | `uv run pytest tests/audit_store/test_socket_writer.py -q` | Explicit in issue |
| REQ-003 | Required Changes: Writer process and IPC server; ADR-018 Decisions 1 and 5; `AuditStore.append` (Step 3) | `tests/integration/test_audit_writer_roundtrip.py` | 3 | AC-3, AC-5, AC-6 | `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q` | Explicit in issue |
| REQ-004 | Required Changes: refusal states, lifecycle; `verify_identity` refusal states (Step 3) | `tests/integration/test_audit_writer_roundtrip.py` | 3 | AC-3, AC-5, AC-6 | `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q` | Explicit in issue |
| REQ-006 | Required Changes: Client binding; binding sites in `factory.py` and `server.py` (Step 3) | `tests/integration/test_audit_writer_roundtrip.py` | 3 | AC-3, AC-5, AC-6 | `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q` | Confirmed by repository evidence |
| REQ-007 | Required Changes: Lifecycle; `setup_services.sh` Event Bus start pattern and `deploy.sh` copy lines (Step 3) | `deploy/setup_services.sh` | 4 | AC-7 | `tests/deploy/test_setup_services_audit_writer.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes: Lifecycle; `setup_services.sh` Event Bus start pattern and `deploy.sh` copy lines (Step 3) | `deploy/start_agent.sh` | 4 | AC-7 | `tests/deploy/test_start_agent_preflight.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes: Lifecycle; `setup_services.sh` Event Bus start pattern and `deploy.sh` copy lines (Step 3) | `deploy/deploy.sh` | 4 | AC-7 | `tests/deploy/test_setup_services_audit_writer.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes: Lifecycle; `setup_services.sh` Event Bus start pattern and `deploy.sh` copy lines (Step 3) | `tests/deploy/test_setup_services_audit_writer.py` | 4 | AC-7 | `uv run pytest tests/deploy/test_setup_services_audit_writer.py -q` | Derived from confirmed evidence |
| REQ-007 | Required Changes: Lifecycle; `setup_services.sh` Event Bus start pattern and `deploy.sh` copy lines (Step 3) | `tests/deploy/test_start_agent_preflight.py` | 4 | AC-7 | `uv run pytest tests/deploy/test_start_agent_preflight.py -q` | Derived from confirmed evidence |
| REQ-008 | Required Changes: Documentation; Documentation Impact; `SHARED-009` entry (Step 3) | `docs/41_db/db_10_audit_store.md` | 5 | AC-8 | `uv run python tools/check_docs_consistency.py`; `uv run python tools/check_docs_structure.py docs/41_db/db_10_audit_store.md` | Confirmed by repository evidence |
| REQ-008 | Required Changes: Documentation; Documentation Impact; `SHARED-009` entry (Step 3) | `docs/41_db/db_08_active_databases.md` | 5 | AC-8 | `uv run python tools/check_docs_consistency.py`; `uv run python tools/check_docs_structure.py docs/41_db/db_08_active_databases.md` | Confirmed by repository evidence |
| REQ-008 | Required Changes: Documentation; Documentation Impact; `SHARED-009` entry (Step 3) | `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | 5 | AC-8 | `uv run python tools/check_docs_consistency.py`; `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` | Confirmed by repository evidence |
| REQ-008 | Required Changes: Documentation; Documentation Impact; `SHARED-009` entry (Step 3) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 5 | AC-8 | `uv run python tools/check_docs_consistency.py`; `uv run python tools/check_docs_structure.py docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Confirmed by repository evidence |
| REQ-008 | Required Changes: Documentation; Documentation Impact; `SHARED-009` entry (Step 3) | `docs/90_deployment/deployment_01_deployment.md` | 5 | AC-8 | `uv run python tools/check_docs_consistency.py`; `uv run python tools/check_docs_structure.py docs/90_deployment/deployment_01_deployment.md` | Confirmed by repository evidence |
| REQ-009 | Constraints; Out of Scope; Acceptance Criteria (contract unchanged, layer contract) | N/A: verification across all target files | 6 | AC-9 | `git diff -- scripts/audit_store/events.py scripts/audit_store/ddl.py`; `uv run lint-imports`; `uv run python tools/run_validation_gates.py`; full suite and `diff-cover` | Explicit in issue |
| REQ-007 | Amendment 2026-12-07: setup_services.sh will start and gate on the Writer before the Event Bus; this sandbox test runs the shipped script and must not start a Writer | tests/deploy/test_setup_services_eventbus.py | Phase 4 | AC-7 | itself | Confirmed by repository evidence |
| REQ-008 | Amendment 2026-12-07: Removing the SHARED-009 entry leaves this reference dangling and the sentence stale once the Writer exists | docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md | Phase 5 | AC-8 | tools/check_docs_consistency.py | Confirmed by repository evidence |
| REQ-008 | Amendment 2026-12-07: Removing the SHARED-009 entry leaves this reference dangling | docs/22_mcp/mcp_06_05_reading-audit-logs.md | Phase 5 | AC-8 | tools/check_docs_consistency.py | Confirmed by repository evidence |
| REQ-008 | Amendment 2026-12-07: Removing the SHARED-009 entry leaves this reference dangling and the row stale | docs/22_mcp/mcp_02_03_audit-logging-and-errors.md | Phase 5 | AC-8 | tools/check_docs_consistency.py | Confirmed by repository evidence |
| REQ-008 | Amendment 2026-12-07: ADR-008 lists SHARED-009 as a Known Issue that is resolved by this Plan | docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md | Phase 5 | AC-8 | tools/check_docs_consistency.py | Confirmed by repository evidence |
| REQ-008 | Amendment 2026-12-07: The docstring cites a Known Issue this Plan removes; the file was a Reference Files row and becomes a target row (docstring only) | scripts/audit_store/client.py | Phase 3 | AC-8 | tests/audit_store/test_client.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261207-102141 -->
