---
title: "ADR-018: Audit Writer Process Boundary"
area: governance
tags:
  - audit
  - process-boundary
  - single-writer
  - unix-socket-ipc
  - caller-authentication
  - fail-closed
related:
  - db_10_audit_store.md
  - adr_02_05_008_db-sqlite-store-separation.md
  - adr_02_05_020_db-sqlite-store-recovery.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - adr_02_07_016_adr-authority-model.md
  - governance_01_documentation-policy.md
  - governance_03_issue-and-uncertainty-management.md
---

# ADR-018: Audit Writer Process Boundary

## Keywords

- audit writer
- process boundary
- single write owner
- unix domain socket
- caller authentication
- fail-closed
- logging separation

## Status

Accepted

## Summary

ADR-018 is the canonical record of the Audit Writer process boundary for `audit.sqlite`: one Writer
process is the only write owner, every other process reaches the store only as an IPC client with no
SQL access, Agent startup launches the Writer and the startup and shutdown ordering puts the Writer first
and last, caller identity comes from
kernel-supplied socket peer credentials checked against a configured allow-list, file permissions are
a recorded convention while the no-SQL API is the enforced boundary, availability follows the
fail-closed rule, and application logging carries no audit evidence. Store-level facts (DDL
authority, store identity, lifecycle, operator runbook) are owned by
[db_10](../41_db/db_10_audit_store.md); store separation and the recovery policy are owned by
ADR-008. The maintainer approved these decisions on 2026-12-03; the Audit Writer process, its IPC
surface, and the client call sites are implemented in `scripts/audit_store/` (see db_10), so the process
boundary described here is current behavior, including the launch by Agent startup (Decision 3,
approved 2026-12-09); the read path of the audit query interface is current behavior (see db_10).

## Context

### Problem

The audit domain has a store-level decision (an SQLite store of the Store Lifecycle Matrix) recorded in ADR-008, but no
record of who owns the write path. Without a process boundary, the audit evidence a store holds can
be written by any process that can open the file, which makes the store's system-of-record role
unenforceable: caller identity, write ordering, and refusal behavior would depend on which process
happened to open the file. The audit issues that follow this decision set need one place that states
the process boundary, the client contract, and the authentication rule, so implementation does not
invent them.

### Constraints

- Design and documentation only: no process, socket, DDL, client code, configuration file, or
  service unit is created by this decision set.
- Store separation and the recovery policy already have owners (ADR-008 and ADR-020); this ADR links to that
  owner instead of restating it.
- The Audit Writer transport is a Unix domain socket (`scripts/audit_store/socket_writer.py`,
  `client.py`, `ipc_protocol.py`), a purpose-built transport and not a pattern reused from another
  component.
- The failure and refusal behavior must agree with the platform failure policy (ADR-004), which is
  the owner of fail-closed boundaries and the component-mandatoriness criteria.

## Assumptions

- Single-operator deployment on one host; a cross-host client is out of scope (see Review Triggers).
- The decisions here were approved by the maintainer on 2026-12-03 (see Approval Record).
- The Audit Writer process and its IPC surface are implemented in `scripts/audit_store/` (see db_10),
  so the process-boundary statements below describe current behavior. The bounded read path and the
  export and backup commands are served on the maintenance connection inside that same process, and
  restore is the offline command that runs with the Writer stopped. The client still has no SQL access:
  it reaches the store only through the Writer's API, which is decision item 2.

## Decision

### Decision Details

1. One Audit Writer process is the only write owner of `audit.sqlite`. No other process opens the
   store for write, and no other component is given a write path to it.
2. The Agent and every MCP process are IPC clients only: they have no SQL access to the store, no
   store path key, and no direct connection. A client reaches the store only through the Writer's API.
3. Agent startup launches the Writer, and the startup and shutdown ordering is fixed. The Agent
   launcher starts the Writer first and waits for its readiness check; only then does the Agent
   process start, and the Agent starts the MCP servers whose startup mode is subprocess
   (`startup_mode = "subprocess"`) as it already does. A Writer that does not become ready aborts
   Agent startup. When a Writer already answers its readiness check, the launcher starts no second
   Writer and uses the running one, so one write owner holds whoever started it (INV-01). At
   shutdown the Agent stops the MCP servers it launched and exits, and the launcher then stops a
   Writer it started itself, last, so no client can send an audit event to a stopped Writer. A
   Writer that already answered at startup is left running.
4. The transport is a Unix domain stream socket with length-prefixed frames and a hard maximum frame
   size. One request and one commit acknowledgment form one event; each request carries a per-request
   timeout, and the server queue is bounded, answering an overflow with a typed `queue_full` reply
   instead of dropping the event silently.
5. Caller identity comes from kernel-supplied socket peer credentials (`SO_PEERCRED`) and is checked
   against a configured allow-list at the Writer. A caller-supplied identity is never trusted.
6. File permissions are recorded as a convention: the Writer's own account owns the store directory
   and file (`0700` and `0600`). The enforced boundary is the no-SQL API, not an OS-level prevention
   claim.
7. Availability is fail-closed: when the Writer cannot authenticate a caller, cannot accept a request,
   or cannot commit an event, the request is refused with a typed error and the caller treats the
   audit-required operation as denied. An audit-required operation is a side-effecting operation as
   `classify_operation_type` (`scripts/agent/tool_policy.py`) classifies it, so a read-only operation is
   not audit-required: its record is best-effort, counted, and reported, never a denial (owner approval
   of 2026-12-04). Health reporting uses the closed capability-state vocabulary
   (`ok`, `degraded`, `unavailable`) owned by the shared health contract.
8. Refusal conditions are stated individually: a missing database file, a refused identity stamp,
   schema drift, a corrupt file, and a Writer outage each refuse rather than degrade silently.
   Automatic migration, automatic empty recreation, and a JSON Lines fallback are prohibited.
   Resolution of a refused store stays an operator runbook action owned by
   [db_10](../41_db/db_10_audit_store.md).
9. Logging separation: `shared/logger.py` carries application logging only and holds no audit
   evidence; an application log line is never an audit record and never substitutes for one.
10. The Writer meets ADR-004's component-mandatoriness criteria as an auditability and persistence
    component. The registry row that records that classification is later implementation work; this
    ADR states the criteria match, not that a registry entry exists.

### Scope

- **Components**: the Audit Writer process, its IPC server, the client call sites in the Agent and
  MCP processes, and the Agent launcher's start and stop of the Writer.
- **Store**: `audit.sqlite` only. Store separation, backup, and recovery classification belong to
  ADR-008.

### Out of Scope

- The IPC implementation, DDL, client code, configuration files, and service-unit files.
- The `registry/component_mandatoriness.yaml` row for the Writer.
- Removal of legacy JSON Lines audit code and data.
- Audit query interfaces and retention thresholds.
- Cross-host or network transport.

## Rationale

### 1. A write owner is what makes the store a system of record

A system-of-record claim is only enforceable through an owner. Naming one process as the sole writer
gives audit evidence a single point where ordering, identity, and refusal behavior can be checked,
and it keeps the client side free of any path that could write the same rows from a different
assumption set.

### 2. Kernel-supplied identity instead of caller-supplied identity

An allow-list checked against an identity the caller declares can be spoofed by any process that can
reach the socket. `SO_PEERCRED` supplies the identity from the kernel at connect time, so the
authentication decision rests on a fact the client cannot choose.

### 3. Convention plus an enforced API, not an enforcement claim

The permission mode is a convention the Writer follows; a process that can still open the file is not
stopped by the mode alone. Stating the no-SQL API as the enforced boundary keeps the claim
verifiable: the boundary is the absence of a client-side open path, which a check can confirm.

### 4. Fail-closed availability matches the existing audit rule

The existing audit path already treats a missing audit destination as a denial for side-effecting
calls rather than skipping the record. Extending that to the process boundary keeps the behavior
consistent: an audit-required operation is denied when its evidence cannot be written.

### 5. Agent startup launches the Writer, as the Agent launches its subprocess MCP servers

The Agent already launches the MCP servers whose startup mode is subprocess and aborts startup when one
fails to start (ADR-004). Launching the Writer on the same startup path gives one startup sequence in
which the Writer is ready before any client starts, and a Writer that fails to start stops Agent startup
instead of leaving the Agent to refuse audit-required operations. Reusing a Writer that already answers
keeps the single write owner of Rationale 1 intact. The launcher, not the Agent process, owns the Writer
so that the Writer stays up until the Agent and its MCP servers have exited.

## Alternatives Considered

### Alternative A: Local HTTP transport

- **Advantages:** Reuses the transport shape the MCP layer already has, and a client implementation
  already exists for HTTP.
- **Disadvantages:** HTTP over loopback carries no kernel-supplied caller identity, so authentication
  would depend on a value the caller supplies.
- **Reason for Rejection:** Caller identity is the point of the boundary; a transport that cannot
  supply it cannot carry the authentication decision.

### Alternative B: An IPC section in ADR-008

- **Advantages:** One ADR would hold both the store decision and the process decision.
- **Disadvantages:** ADR-008 is `Accepted` and carries no amendment section; its owner is store
  separation, not process ownership.
- **Reason for Rejection:** A different authority owner needs its own decision record; ADR-008 keeps
  the store-level authority and links here.

### Alternative C: A library writer inside each process

- **Advantages:** No socket, no acknowledgment round trip, no service unit.
- **Disadvantages:** Every process becomes a potential writer, and the single-owner claim collapses
  into a convention about who calls which function.
- **Reason for Rejection:** It removes the boundary the decision exists to create.

### Alternative D: Adding ADR-018 to the ADR authority model

- **Advantages:** The relationship to ADR-008 would be machine-checkable.
- **Disadvantages:** The model file is not part of this change set.
- **Reason for Rejection:** Deferred by the owner (2026-12-02) as later work; the front matter names
  no other ADR body until the model row is added. Superseded: the model row was added by the maintainer
  approval of 2026-12-04 (see Approval Record).

### Alternative E: An external launcher starts the Writer

- **Advantages:** The Writer's lifetime is independent of the Agent process.
- **Disadvantages:** The Agent depends on a process it does not start, and its startup is refused when
  that process was not started first.
- **Reason for Rejection:** The owner decided on 2026-12-09 that Agent startup launches the Writer.

## Consequences

### Positive Consequences

- Audit evidence has one write path, so ordering, identity, and refusal behavior have one place to be
  verified.
- Clients gain a stable contract: one request, one acknowledgment, typed refusals.
- The permission and availability claims stay verifiable because each names what is actually enforced.

### Negative Consequences

- One process becomes a dependency for every audit-required operation, and its outage denies those
  operations.
- The extra round trip and the bounded queue add latency and a new overflow case that clients must
  handle as a refusal.
- Permission modes cannot be presented as protection, so a reader must read the no-SQL API as the
  boundary.

### Operational Consequences

- The Writer needs startup ordering in the Agent startup path and a health entry that reports the
  capability state.
- The Agent launcher owns the lifecycle of a Writer it started, so an Agent restart restarts that Writer
  and interrupts audit appends meanwhile; a Writer that already answered at Agent startup is left running
  at Agent shutdown.
- Refused stores are resolved by the operator runbook, not by an automatic action.

### Security Consequences

- Authentication rests on kernel-supplied peer credentials, and no trusted caller-supplied identity
  path exists.
- No audit evidence enters application log output.

## Invariants

- INV-01: `audit.sqlite` has exactly one write owner, the Audit Writer process; no other process has
  a write path to it.
- INV-02: A client process has no SQL access to the store, no store path key, and reaches it only
  through the Writer's IPC API.
- INV-03: Caller identity is taken from kernel-supplied socket peer credentials and checked against
  the configured allow-list; caller-supplied identity is not trusted.
- INV-04: An audit-required request that cannot be authenticated, accepted, or committed is refused
  with a typed error, and the caller treats the operation as denied; no event is dropped silently.
- INV-05: A refused store is never automatically migrated, recreated empty, or replaced by a JSON
  Lines fallback.
- INV-06: Application logging carries no audit evidence.

## Failure Policy

### Fail-Fast Conditions

- Writer unavailable, unauthenticated caller, bounded queue overflow, missing database file, refused
  identity stamp, schema drift, or corrupt file: the request is refused with a typed error and the
  audit-required operation is treated as denied.

### Fail-Open or Degraded Conditions

- None for audit-required operations. A capability state of `degraded` reports a problem that does not
  make the writer unserviceable; it does not permit a write to be skipped.

### Retry Policy

Not applicable — a refused request is not retried automatically; the client reports the refusal.

### Fallback Policy

Prohibited — there is no alternate destination for audit evidence, including a JSON Lines file.

## Data Ownership and Persistence

`audit.sqlite` is the system of record for audit evidence. The store-level ownership, schema
authority, identity handling, and lifecycle are owned by [db_10](../41_db/db_10_audit_store.md);
store separation is owned by ADR-008 and the recovery classification by ADR-020. This ADR owns only the process
boundary: who writes, how a client reaches the store, and how a refusal is reported.

## Verification

### Automated Tests

Tests exist for the decision set, but the ADR index carries no invariant-matrix row for it yet, so no
matrix citation is claimed here. The tests are:

- `tests/audit_store/test_writer_server.py`: INV-03 (a peer not on the allow-list is refused, identity
  is derived from peer credentials and replaces a client-stamped value), INV-01 (only the store worker
  thread touches the store), the typed `queue_full` reply on a saturated queue, acknowledgment only after
  commit, and the store refusal states.
- `tests/audit_store/test_ipc_protocol.py` and `tests/audit_store/test_socket_writer.py`: the frame
  protocol and size limit, the closed request set (no delete, update or query), and INV-04 (every refusal,
  timeout and transport failure reaches the caller as the typed `AuditUnavailableError`).
- `tests/integration/test_audit_writer_roundtrip.py`: a real Writer process serves the Agent and MCP
  bindings, refuses a corrupt store and a missing store whose marker exists without recreating it
  (INV-05), replaces only a stale socket, and drains on SIGTERM.

### Manual Review

- INV-02 and INV-06 have no automated check: that no client path opens the store or carries a store
  path key, and that no audit evidence enters application logs, are verified by review. A static check
  that no client module opens the store is the remaining expected evidence.
- The launch order of Decision 3 is covered by `tests/deploy/test_setup_services_audit_writer.py` (start
  and wait for readiness, reuse of an answering Writer, abort on a Writer that never becomes ready, stop
  of a Writer the launcher started) and `tests/deploy/test_start_agent_preflight.py` (the Writer section
  sits after the binary check and before the Agent launch). No automated check covers the Agent stopping
  its MCP servers before the Writer stops; that ordering follows from the launcher stopping the Writer
  only after the Agent process exits, and is verified by review.
- INV-01, INV-03, INV-04 and INV-05 are covered by the tests above; review confirms that no other
  process is given a write path to the store.

## Implementation Notes

See Implementation References for the current file/symbol list.

## Known Deviations

None open for the Writer process and its IPC contract, including the read path it serves and its
launch by Agent startup.

## Review Triggers

- A client other than the Agent or an MCP process is added, or a client is placed on another host.
- A launcher other than Agent startup is proposed for the Writer, or a Writer the launcher started is to
  outlive the Agent.
- A caller-supplied identity, a shared socket group, or a network transport is proposed.
- The permission convention is presented as an enforcement mechanism, or an automatic migration,
  recreation, or JSON Lines fallback is proposed.
- The `registry/component_mandatoriness.yaml` row for the Writer is added (the classification then
  belongs to the registry, not to this ADR).

## Approval

### Required Reviewers

- Documentation Governance Owner
- Security Reviewer

### Approval Record

- **Approved By**: Task-level approval decision (maintainer; individual reviewer names are not recorded)
- **Approval Date**: 2026-12-03 (date the maintainer statement was given)
- **Approval Reference**: Maintainer statement, session of 2026-12-03 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard)
- **Current Decision Approval (2026-12-03)**: The decision set recorded above (single write owner, IPC contract, kernel-supplied caller identity, permission convention plus the enforced no-SQL API, fail-closed availability, and logging separation). Same approver and reference. Was AAL-043.
- **Current Decision Approval (amendment, 2026-12-04)**: Registering this ADR in the ADR authority model (primary authority for the decision target `audit.writer-process-boundary`, with ADR-004 and ADR-008 as limited supplemental authorities and Reference edges to ADR-004, ADR-008 and ADR-016), together with the matching front matter `related` entries and the Related ADRs update, is a decision-metadata change approved by the maintainer. Approval Reference: Maintainer statement, session of 2026-12-04. The decisions recorded above do not change.
- **Current Decision Approval (amendment, 2026-12-04, option C)**: Defining an audit-required operation as a side-effecting operation, so a read-only operation is not audit-required and its record is best-effort, counted, and reported rather than a denial, is approved by the owner. Approval Reference: Maintainer statement, session of 2026-12-04 (Plan `auditsql003`). Decision 7 carries the definition.
- **Current Decision Approval (amendment, 2026-12-09)**: Decision 3 is changed so that Agent startup launches the Writer (the Writer starts first and is waited for before any MCP server starts, an already-answering Writer is reused and not started twice, and the launcher stops a Writer it started last, after the Agent and its MCP servers have exited), as the maintainer instructed. Approval Reference: Maintainer statement, session of 2026-12-09. The reuse rule and the stop order were chosen by the maintainer in the same session; the launch is implemented in the Agent launcher script and covered by the tests named in Verification.

## Related ADRs

- ADR-008: store separation and lifecycle
- ADR-020: recovery policy and the `audit.sqlite` recovery column
- ADR-004: fail-closed boundary and component-mandatoriness criteria
- ADR-016: the authority model in which this ADR is registered (decision target `audit.writer-process-boundary`)

## Implementation References

The store module, the Writer process, the IPC surface, the client call sites, and the audit query
interface are implemented in `scripts/audit_store/` (see db_10). Only the `registry/component_mandatoriness.yaml`
row for the Writer is later work (Decision 10).

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [x] Each Invariant has a corresponding Verification (gaps: Verification > Manual Review)
- [x] Automatable verification does not rely only on Manual Review — the Writer, protocol, client and integration tests cover INV-01, INV-03, INV-04 and INV-05; INV-02 and INV-06 stay under Manual Review
- [x] Discrepancies with the current implementation are registered as Known Issues (none open for the Writer)
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
