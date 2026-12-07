# Implement the Audit Writer process and its IPC surface (ADR-018, SHARED-009)

## Priority
High

## Summary
Implement the single Audit Writer process that ADR-018 designs and that no code runs today: the process that owns `audit.sqlite`, its Unix domain socket IPC server, the client-side Writer binding that replaces `UnavailableWriter`, the service startup ordering, and the Writer's own configuration. The store-level module `scripts/audit_store/` already exists and is reused, not rewritten.

## Background
Evidence labels follow `skills/DESIGN.md`.

- `Explicit in code`: every consumer binds `UnavailableWriter()` at runtime. `scripts/agent/factory.py` builds the Agent's `AuditClient` with it, and `scripts/mcp_servers/server.py` builds the MCP processes' client with it. `scripts/audit_store/client.py` documents the class as the explicit unavailable state for a process with no Writer.
- `Explicit in code`: the store contract exists. `scripts/audit_store/` holds the event contract (`events.py`), the canonical DDL (`ddl.py`), store identity checks (`identity.py`) and the append-only connection (`store.py`, whose authorizer denies `DELETE`, `UPDATE` and DDL). No process opens `audit.sqlite`, so no store file is deployed.
- `Explicit in code`: no Unix domain socket server or client exists in `scripts/`, and the repository has no Audit Writer configuration file or service unit (a search of `scripts/`, `config/` and `deploy/` finds no socket or `SO_PEERCRED` use and no audit service entry).
- `Documentation only`: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` records the approved decisions: one write owner, clients with no SQL access and no store path key, Writer-first startup and Writer-last shutdown, a length-prefixed Unix stream socket with a bounded queue answered by a typed `queue_full`, caller identity from `SO_PEERCRED` checked against an allow-list, fail-closed availability for audit-required (side-effecting) operations, and a refusal (never an automatic migration, empty recreation or JSON Lines fallback) for a missing, drifted or corrupt store. The ADR lists the IPC implementation, configuration files and service units as out of its own scope, so this Issue is the implementation work.
- `Documentation only`: `SHARED-009` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is the open entry for this gap and says to remove it once the Writer exists.
- Source: the 2026-12-07 re-verification of the audit operations Issue (`issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`) and the legacy removal Issue (`issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`) found that both assume a Writer process that no Issue implements.

## Problem
Audit records are emitted as contract records but reach no durable store. Because the audit intent gate landed (a side-effecting tool call is refused when its intent record cannot be committed), every side-effecting call is refused in a deployment that runs the current code. `Needs confirmation`: this follows from the code paths above and has not been observed on a running deployment. The audit operations work (retention, capacity, backup and restore, query, integrity) and the legacy cutover cannot start without the Writer, and the blocked phase of the intent-before-dispatch work also waits for it.

## Reason for Change
The gate that fails closed is in place without the process it depends on, so the Writer is the missing prerequisite for any production use of side-effecting tools. It is High because it blocks side-effecting operations (production reliability) and is a precondition for the two Issues that follow it.

## Implementation Intent
- Implement the decisions of ADR-018 as written; do not reopen them. Where the ADR leaves a value open (frame size limit, queue bound, per-request timeout, allow-list entries, socket path), choose it in the Writer's own configuration and record the owner's approval before it is fixed.
- Reuse `scripts/audit_store/` for the store contract and the append-only connection. The Writer is a thin process around `append`; it adds the socket server, caller authentication, queueing and the refusal states, and nothing that decides audit content.
- Replace `UnavailableWriter` at the two binding sites with a client-side Writer that speaks the IPC protocol and implements the existing `AuditWriter` protocol (`append`, `is_available`, `caller_identity`), so no consumer changes. `UnavailableWriter` stays as the explicit state for an unreachable Writer.
- Keep the Writer's runtime connection append-only. Retention, backup, query and a maintenance socket belong to the audit operations Issue, not here.
- Make startup order explicit: the Writer starts before the Agent and every MCP server and stops after them.

## Target Files or Areas
- `scripts/audit_store/` (new Writer server module, IPC protocol, client-side Writer binding)
- `scripts/agent/factory.py` and `scripts/mcp_servers/server.py` (the two `UnavailableWriter` binding sites)
- A new Writer configuration file under `config/` and its ownership entry in `registry/manifests/config_ownership.yaml` (names `Unknown` until the design step fixes them)
- `deploy/setup_services.sh`, `deploy/deploy.sh` and `deploy/init_db.sh` (service unit, startup ordering, store directory and file permissions)
- `docs/41_db/db_10_audit_store.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` and `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (`SHARED-009` removal)

## Required Changes
- Writer process: open `audit.sqlite` through the existing append-only connection, run the identity check on open, refuse a missing, drifted or corrupt store with the typed states ADR-018 lists, and never migrate or recreate an empty store automatically.
- IPC server: Unix domain stream socket with length-prefixed frames and a hard maximum frame size, one request and one commit acknowledgment per event, a per-request timeout, a bounded queue that answers overflow with a typed `queue_full` reply, and caller identity taken from `SO_PEERCRED` checked against a configured allow-list.
- Client binding: a Writer implementation for `AuditClient` that sends one event per request, maps every refusal, timeout and transport failure to the typed `AuditUnavailableError`, and reports availability through the existing health capability vocabulary.
- Lifecycle: startup and shutdown ordering in the service scripts, store directory and file permissions as ADR-018 records them, and a health response for the Writer in the shared health shape.
- Configuration: the Writer's own configuration file and its ownership entry; no store path key is added to any client configuration.
- Documentation: current-behavior text for the Writer in `docs/41_db/db_10_audit_store.md`, the ADR status and verification lines, and removal of the resolved `SHARED-009` entry.

## Constraints
- ADR-018 invariants INV-01 to INV-06 hold: one write owner, no client SQL access or store path key, kernel-supplied identity, fail-closed refusal, no automatic migration or empty recreation or JSON Lines fallback, and no audit evidence in application logs.
- No change to the frozen audit event contract (29 `AuditEvent` fields, `OUTCOMES`, `DETAIL_KEYS`, `MAX_EVENT_BYTES`) or to the `ERROR_CODES` vocabulary.
- Persisted schema changes, if any, follow `rules/persisted-schema-change.md`; the canonical DDL already exists and is expected to be reused unchanged.
- Deploying the Writer to `/opt/llm` is the user's decision through `skills/deploy/SKILL.md` and needs its approval gate; this Issue's plan does not deploy.
- Documentation is written in English and states current behavior only.

## Acceptance Criteria
- A running Writer process is the only process that opens `audit.sqlite` for write, and the Agent and every MCP server append through it with no SQL access and no store path key.
- An authenticated side-effecting tool call commits its intent and completion records to the store, and a read-only call's record is best-effort as ADR-018 states.
- A caller whose peer credentials are not on the allow-list is refused; a full queue answers `queue_full`; a Writer that is down, a missing or corrupt store and an identity mismatch each refuse with the typed error and the audit-required operation is denied.
- The store is never recreated empty or migrated automatically, and no JSON Lines fallback exists.
- Service startup starts the Writer first and stops it last.
- `SHARED-009` is removed from the governance document and `docs/41_db/db_10_audit_store.md` describes the running Writer; the docs checkers pass.

## Testing Expectations
- Unit tests for frame parsing and the size limit, the bounded queue and `queue_full`, allow-list authentication with a stand-in peer credential, and each refusal state.
- Integration tests with a real socket and a temporary store: append and acknowledge, concurrent clients, Writer restart, Writer down, corrupt and missing store, and the client-side `AuditUnavailableError` mapping through the intent gate.
- Full validation per `rules/toolchain.md`, diff-cover at the repository threshold, and `uv run python tools/run_validation_gates.py`; a manual startup-order check in a scratch deployment.

## Documentation Impact
Yes: `docs/41_db/db_10_audit_store.md` (Writer behavior, configuration ownership, startup order), `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` (status and verification), and `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (`SHARED-009` removal). Record intent, boundaries, constraints and failure behavior; do not copy implementation details that `skills/DESIGN.md` "Avoid implementation-reference duplication" forbids. The audit query interface stays tracked by `NC-004`.

## Out of Scope
- Retention, capacity monitoring, backup and restore, the query and export interface, hash-chain verification commands and the maintenance socket (the audit operations Issue).
- Removing the legacy JSON Lines audit remnants (the legacy cutover Issue).
- Changing the audit event contract, the `ERROR_CODES` vocabulary, the intent gate, or the generic recovery code for the other stores.
- Cross-host or network transport.

## Dependencies
- Depends on `issues/done/20261201-182226_auditsql001_audit-domain-writer-boundary.md` and `issues/done/20261201-182227_auditsql002_audit-event-store-contract.md` (done: the ADR and the store contract this Issue builds on) and on the emission migration and intent gate that already landed.
- Blocks `issues/20261201-182230_auditsql005_audit-ops-recovery-query.md` (it extends the Writer with maintenance, query and capacity) and, through it, `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md`.
- Unblocks the phase of the audit intent-before-dispatch Plan (id `auditsql004`) that its Execution Status records as waiting for the Writer.
- Related, no order: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md` emits shell audit events through the client and does not need the Writer to be planned.

## Unresolved Questions
- 不明: the values ADR-018 leaves to configuration: maximum frame size, queue bound, per-request timeout, socket path and permissions, and the allow-list entries per service account.
- 不明: the name and location of the Writer configuration file and its owner entry, and the service unit and account the Writer runs under (no audit service exists in `deploy/` today).
- 不明: whether the Writer runs as its own account (ADR-018 records the convention `0700` and `0600` for the Writer's account) or as the existing service account on this single-operator host.
- `Needs confirmation`: that a deployment running the current code refuses every side-effecting tool call, as the code paths imply; not observed on a running stack.
- `Needs confirmation`: whether `registry/component_mandatoriness.yaml` needs the Writer row now (ADR-018 states the criteria match and defers the row to implementation).

## AI Implementation Instruction
- Implement ADR-018 as approved and reuse `scripts/audit_store/`; do not redesign the transport or the store contract.
- Keep the Writer append-only; add no delete, query or maintenance path.
- Stop and report when a configuration value is needed and not approved, and when a consumer would need a store path key or SQL access.
- Do not deploy, restart a service, or touch `/opt/llm`; hand deployment to the user through `skills/deploy/SKILL.md`.
- Keep documentation edits inside each document's `docs/00_index.md` task-scope row and write them in English.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-093603
- **Related target files**: `scripts/audit_store/`, `scripts/agent/factory.py`, `scripts/mcp_servers/server.py`, `registry/manifests/config_ownership.yaml`, `deploy/setup_services.sh`, `deploy/deploy.sh`, `deploy/init_db.sh`, `docs/41_db/db_10_audit_store.md`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
