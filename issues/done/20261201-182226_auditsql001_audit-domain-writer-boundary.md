# design(audit): define audit.sqlite as the seventh persistence domain and establish the Audit Writer boundary

## Priority
High

## Summary
Approve `audit.sqlite` as an independent seventh SQLite persistence domain, and define the single Audit Writer process as its only write owner, before any implementation starts. The Agent and MCP servers are limited to typed IPC clients with no SQL access. Design and documentation decisions only; no implementation. This is work package 1 of 6 of the source memo and the prerequisite for the other five.

## Background
Evidence (Explicit in memo, `memo-issue.md`, 2026-12-01): the owner confirmed these decisions: a dedicated `audit.sqlite` is the system of record for audit evidence; ordinary application logs from `shared/logger.py` stay as file output; legacy JSON Lines audit data and all related functionality are deleted with no migration, retention, archive, or compatibility reader; the Agent and MCP servers never write the same SQLite file directly, and a single Audit Writer process is the only write owner.

Evidence (Confirmed by repository reads, 2026-12-01):
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` exists and its title says six stores; `docs/41_db/db_08_active_databases.md` lists six stores.
- `scripts/db/helper.py` applies `PRAGMA synchronous=NORMAL` to every connection (lines 44-70, 335), so the existing helper does not give the `synchronous=FULL` the memo requires for the audit store.
- No `scripts/audit_store/` package exists yet.
- `scripts/eventbus/` holds a service implementation (candidate reference for service, client, and lifecycle patterns).

Not confirmed: the memo's file list names `scripts/shared/subprocess_manager.py` and `scripts/agent/services/mcp_process_manager.py`; neither path exists. No ADR whose title names process separation was found under `docs/10_adr/` (only the DB store separation ADR and a RAG FTS5 ADR matched).

## Problem
The architecture documents assume six stores, each with an owner, schema authority, lifecycle, backup, recovery, retention, capacity, and health policy. Audit evidence (approvals, execution intent, outcomes, rejections, failures across the Agent and all MCP servers) has no such domain. Letting several processes open one SQLite file would split ownership of connection policy, transaction ordering, schema validation, retention, shutdown, and failure classification, and a shared library cannot give one authoritative durable acknowledgment before a side-effecting dispatch. The existing `DbConfig` / `SQLiteHelper` are built for RAG, Session, Workflow, and `sqlite-vec`; adding an `AUDIT` target to them would blur domain ownership.

## Reason for Change
Every later issue (event contract, emission migration, intent-before-dispatch, operations, legacy removal) encodes decisions made here. Implementing first would fix inconsistent ownership into schema and code. This issue gates the other five; it is not otherwise time-sensitive.

## Implementation Intent
- Decide and document, as one coherent set: domain and database names; system-of-record scope; schema authority; Audit Writer ownership, startup and shutdown ordering; the IPC mechanism (a Unix domain socket as the initial preferred design unless deployment constraints require another local transport), request and response contracts, message-size limits, timeouts, caller authentication, and backpressure; file permissions that stop Agent and MCP processes from opening the SQLite file; configuration ownership; backup and recovery ownership; retention and capacity ownership; health and readiness effects; schema-mismatch, corruption, and missing-database behavior; the prohibition of cross-store transactions; deletion of legacy JSON Lines without migration, retention, or fallback; and continued application logging.
- Keep the decision text in the ADR and canonical inventory documents; do not duplicate it across documents (point to the canonical source).
- Decide READ-tool and side-effecting-tool availability when the Audit Writer is unavailable.
- Prohibit automatic migration, automatic empty recreation, and fallback to JSON Lines, and state that legacy audit data is not migrated or retained.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (six to seven stores; the filename contains `six`, see Unresolved Questions)
- Source Markdown under `docs/41_db/` for the Recovery Policy Matrix and `docs/41_db/db_08_active_databases.md` (Active Database Inventory)
- The process-separation ADR (`Unknown`, not located)
- A new Audit Writer architecture document (location `Unknown`)
- Read-only evidence: service, client, and lifecycle code under `scripts/eventbus/`, the real MCP and subprocess lifecycle modules (the two memo-named paths do not exist), the shared service health-response implementation, and systemd unit files or container service definitions

## Required Changes
- Update the SQLite store separation ADR from six stores to seven and approve `audit.sqlite` as the seventh domain.
- Add `audit.sqlite` to the Recovery Policy Matrix and to the Active Database Inventory with owner, system-of-record scope, and lifecycle, as one new store section in `db_08_active_databases.md` that uses the classification vocabulary and scope-qualified counts established by `dbdocs001` (for example, seven active SQLite stores system-wide); the other `docs/41_db/` documents link to it rather than restating it.
- Define Audit Writer process ownership, startup ordering, and shutdown ordering.
- Select the IPC mechanism and define its request and response contracts, size limits, timeouts, caller authentication, and backpressure.
- Define file permissions that prevent the Agent and MCP processes from opening the SQLite file directly.
- Define READ and side-effecting tool availability when the Writer is unavailable.
- Prohibit automatic migration, automatic empty recreation, and JSON Lines fallback; state that legacy audit data is neither migrated nor retained.
- Separate the responsibilities of application logging and audit evidence in the documentation.

## Constraints
- Design and documentation only; no code, schema, or configuration change.
- Follow the ADR governance process (approval ledger, structure and preservation checks); do not hand-edit generated guard blocks.
- Documentation is written in English (`skills/DESIGN.md` Output language); current-specification-only wording, with no migration narrative.
- The memo's confirmed decisions are inputs, not open questions; do not reopen them.

## Acceptance Criteria
- `audit.sqlite` is approved in the ADR as the seventh persistence domain.
- The Audit Writer is defined as the only write owner; Agent and MCP processes have no SQL API and operate only as IPC clients.
- The Recovery Policy Matrix and Active Database Inventory include `audit.sqlite`.
- Schema mismatch, corruption, missing database, and Writer outage behavior are each stated unambiguously.
- Fallback to legacy JSON Lines is prohibited, and application logging and audit evidence have separated responsibilities.
- ADR structure, preservation, and approval checks and the docs consistency checks pass.

## Testing Expectations
Not required for behavior (design and documentation only). Run `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_invariant_matrix.py`, `uv run python tools/check_docs_consistency.py --domain db`, and `uv run python tools/run_validation_gates.py` for the changed files.

## Documentation Impact
This issue is the documentation change: ADR decision and approval record, seven-store inventory and recovery matrix, Audit Writer ownership and IPC boundary, failure and availability behavior, and any Needs Confirmation items registered per `rules/tool-gates.md`.

## Out of Scope
- Implementing the Writer, IPC, DDL, or any client (later issues).
- Removing legacy audit code or data.
- Changing `DbConfig` or `SQLiteHelper`.

## Dependencies
- Blocks every later issue of this memo: depended on by issues/20261201-182227_auditsql002_audit-event-store-contract.md, issues/20261201-182228_auditsql003_audit-emission-migration.md, issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md, issues/20261201-182230_auditsql005_audit-ops-recovery-query.md, issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md.
- Depends on `issues/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`, which lands first: it makes `db_08_active_databases.md` the single canonical inventory, defines the persistence-role and operational-status vocabulary, and qualifies every database count with its scope. This issue then adds `audit.sqlite` as one new store section in `db_08` using that vocabulary and scope-qualified counts, and does not restate the inventory in `db_01`, `db_03`, or `db_07` (coordination decision, 2026-12-01). Re-read the files before editing.
- Related: `issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md` already reserves an explicit boundary for a future approved `audit.sqlite` in the Agent persistence documents; after this issue approves the domain, those documents may describe the Agent-to-Audit-Writer access boundary, which is the only audit text they may carry.

## Unresolved Questions
- 不明: which ADR is the "process-separation ADR" the memo names; none was located by title. If none exists, whether the Audit Writer boundary belongs in a new ADR.
- 不明: whether to rename `adr_02_05_008_db-six-sqlite-store-separation.md` (its name says `six`) or keep the filename and amend the content; renaming affects inbound links and the generated reference manifests. `dbdocs001` limits its own ADR-008 edit to wording and cross-references, so the title and count wording must be re-read after it lands.
- 不明: the real module paths for subprocess and MCP process lifecycle; `scripts/shared/subprocess_manager.py` and `scripts/agent/services/mcp_process_manager.py` do not exist.
- 不明: whether an existing Unix domain socket server and client implementation can be reused (the memo says one exists; not verified).
- 不明: whether Agent start in read-only mode is permitted when the Writer is down (the memo leaves it to be decided here and in the emission issue).

## AI Implementation Instruction
- Edit only the listed ADR, inventory, matrix, and new architecture documents; no code changes.
- Derive facts from current files; do not invent approvals or ledger entries; stop and report when governance requires an owner approval you cannot record.
- Do not duplicate decision text across documents; link to the canonical source.

## Adversarial Verification (2026-12-02)
Each claim was re-read against the repository; results:
- Confirmed: no `scripts/audit_store/`; `scripts/db/helper.py` sets `synchronous=NORMAL` (lines 44-70, 335); ADR-008 file `adr_02_05_008_db-six-sqlite-store-separation.md` exists with status `Accepted`.
- Resolved (was 不明): `scripts/shared/subprocess_manager.py` and `scripts/agent/services/mcp_process_manager.py` do not exist. The real lifecycle modules are `scripts/agent/http_lifecycle*.py` (launch spec, subprocess launcher, health checker, process terminator, shutdown coordinator), `scripts/agent/startup_mcp_starter.py`, `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/services/mcp_health.py`, and `scripts/agent/services/mcp_tool_discovery.py`.
- Resolved (was 不明): no existing Unix domain socket server or client exists in `scripts/` (searched `AF_UNIX`, `start_unix_server`, `open_unix_connection`, `.sock`). `scripts/eventbus/` is an HTTP/SSE service, so it is a reference only for service lifecycle, health, and schema-source handling, not for IPC. The memo's "an existing UDS implementation" is false; the IPC layer is new work (issue 002).
- Resolved (was 不明): no process-separation ADR exists (only ADR-008 and `adr_02_06_009_rag-fts5-text-separation.md` match). The Audit Writer boundary needs its own ADR.
- Defect in the issue text: "seventh persistence domain" conflicts with ADR-008 taxonomy. ADR-008 separates four platform-domain databases (`rag`, `session`, `workflow`, `eventbus`) from two non-domain stores (`mcp_dedup`, `mdq`), and its Summary calls the total "six stores". `audit.sqlite` is a system-of-record domain, so the correct wording is "seventh store; fifth platform domain". The ADR text, the `Derived Stores Outside the Four Domains` section, and INV references must be re-derived from the file, not assumed.
- Defect in the dependency claim: `dbdocs001` is archived (`issues/done/`) but `db_08_active_databases.md` as it stands has no persistence-role/operational-status vocabulary and no scope-qualified count (the file git history shows only link and wording commits). Its plan exists; its documentation change is not in `db_08`. "Lands first" is therefore not yet satisfied in the file. Re-read `db_08` at edit time and, if the vocabulary is absent, stop and report instead of inventing it.
- Not confirmed and risky: file-permission separation presupposes the Agent and each MCP server run as different OS users from the Writer. `init.d/` and `conf.d/` were inspected and show no per-service user separation evidence (`command_user`, `chown`, `User=` not found in `init.d`, `conf.d`, `deploy`). If all processes run as one OS user, directory and file modes cannot prevent an Agent or MCP process from opening the file. This is the central open decision of this issue (see Unresolved Questions).
- Governance constraint: ADR-008 is `Accepted`; ADR amendments in this repository carry a named `Current Decision Approval (amendment, date)` record by the repository owner (example: ADR authority model, 2026-11-20). An AI cannot record that approval; the issue's instruction "stop and report when governance requires an owner approval" will trigger for the ADR-008 edit and for the new ADR.
- Rename risk confirmed: commit `c412f44bf` (`adrren001`) shows ADR-008 was already renamed once with all live references updated; a second rename repeats that cost. Recommended: keep the filename, amend title and content.

## Proposed Realization Approach
Decision set to propose to the owner (this issue records them; it does not implement):
1. Documents. (a) Amend ADR-008: title and summary to seven stores (the four existing platform domains plus `audit.sqlite` as the fifth platform domain, plus the two non-domain stores), keep the filename. (b) New ADR "Audit Writer process boundary and IPC" (next free number in `docs/10_adr/`), the canonical decision owner for ownership, IPC, authentication, availability, and failure behavior. (c) New architecture document under `docs/41_db/` (for example `db_10_audit_store.md`) for DDL authority, identity, lifecycle, and recovery policy; `db_08` gets one `## audit.sqlite` section that links to it. (d) Recovery Policy Matrix row for `audit.sqlite` in ADR-008 and `db_07`.
2. Process and ownership. One Writer process (`audit-writer`), started before the Agent and all MCP servers and stopped after them; added as a new `init.d/audit-writer` unit; the store is opened only by it. Reuse the identity pattern of `mcp_dedup` (`store_meta` UUID plus generation, `PRAGMA user_version`, schema fingerprint, external installation marker) so a missing, replaced, or drifted file is refused rather than recreated.
3. IPC. Unix domain socket, stream, length-prefixed frames (4-byte big-endian length, `orjson` body, hard maximum frame size), one request and one commit acknowledgment per event, per-request timeout, bounded server queue with a typed `queue_full` reply (no silent drop). Caller identity from `SO_PEERCRED` (kernel-supplied UID/PID), checked against an allow-list of service identities in configuration; no caller-supplied identity is trusted. Socket path under a directory whose mode permits only the service group.
4. Permissions. Database directory `0700` and files `0600` owned by the Writer user; socket group-writable by an `llm-audit-clients` group. Requires distinct OS users for the Writer versus Agent and MCP; if deployment cannot provide that, the owner must decide between (i) introducing a dedicated user for the Writer, or (ii) recording in the ADR that separation is by convention plus an enforced no-SQL API only, which weakens the stated acceptance criterion. Do not claim OS-level prevention under (ii).
5. Availability. Side-effecting tools: unavailable whenever the Writer is down, queue-full, or the store is refused (fail closed). READ tools: proposed to remain available because they leave no side effect, but their audit events are then dropped; recommend that the Agent may start in read-only mode with the Writer down only if the owner accepts unaudited READ calls, otherwise Agent start is refused. Recorded as an owner decision with a recommendation (read-only start allowed, side-effecting tools removed from the Runtime Tool Registry, health `degraded`).
6. Failure behavior (one row each in the new ADR): missing database at Writer start and no installation marker is a first install, so create; missing database with an installation marker present is `lost` and refused; schema fingerprint or `user_version` mismatch is refused; corruption (integrity failure) is refused and never auto-recreated; empty recreation is an explicit operator command only. Mirrors the `mcp_dedup` states `lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`.
7. Configuration ownership: a dedicated `config/audit_writer.toml` (socket path, db path, limits, allow-list) registered in `registry/manifests/config_ownership.yaml`; `DbConfig` and `SQLiteHelper` are untouched.
8. Logging separation: one paragraph in the new ADR; `shared/logger.py` is application logging only; no audit evidence goes through it.
Validation unchanged from Testing Expectations; additionally run `tools/check_docs_consistency.py` for the `adr` domain.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182226
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/41_db/db_08_active_databases.md`
