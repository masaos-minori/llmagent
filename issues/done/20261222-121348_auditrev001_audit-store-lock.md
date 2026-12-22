# Serialize `AuditStore` connection use and open it for cross-thread use

## Priority
Medium

## Summary

`AuditStore.__init__` opens its connection with `sqlite3.connect(db_path, isolation_level=None)`
(`scripts/audit_store/store.py:185`), so `check_same_thread` keeps its `True` default, and no
operation lock exists. Once `agent.tool_audit` routes turn-path appends through its dedicated
single-worker executor (flowrev001, landed), any consumer whose `AuditWriter` seam delegates to a
real store constructed on another thread executes `append` on the append worker and raises
`sqlite3.ProgrammingError` ("SQLite objects created in a thread can only be used in that same
thread"). The documented single authorized exception for cross-thread connection reuse
(`docs/41_db/db_04` Threading boundary) requires `check_same_thread=False` plus sequential use
under one lock; `StateStore` ships that exception, `AuditStore` does not.

## Background

Reproduced 2026-12-22 in the audit-correlation integration run:
`tests/integration/test_audit_emission_migration.py::TestCrossLayerEmission::test_one_run_records_both_consumers_and_the_store_agrees`
fails at `agent_append_event(ctx, agent_event)` → `scripts/agent/tool_audit.py:282` → append worker
→ `store.append` → `ProgrammingError`, because the test fixture constructs the store on the main
thread and the client seam (`_StoreWriter`) delegates to it from the `audit-append` worker.
Production Writer posture today is single-threaded: `scripts/audit_store/writer_server.py` opens
both connections inside the `audit-writer-store` worker that owns them (`writer_server.py:288-296`),
so the Writer process does not cross threads. The gap is the policy itself: an in-process consumer
of the client seam backed by a real store — the integration suite is that consumer today — cannot
execute appends on the dedicated append worker.

Existing pins of the old ownership policy:
- `tests/integration/test_audit_emission_migration.py::test_the_store_connection_is_single_worker_owned`
  asserts `getattr(store._conn, "check_same_thread", True)` is true (the only test pin; no pin in
  `tests/audit_store/`).
- `docs/41_db/db_10_audit_store.md:140` ("must never share a connection's thread") and `:383`
  ("One worker thread owns both connections, so the maintenance connection never shares the runtime
  connection's ...").
- `docs/41_db/db_04` Threading boundary names `StateStore` as the single instance shipping the
  authorized exception.

## Problem

The shipped append-worker pattern and the audit-store connection policy contradict each other:
whenever the client seam reaches a real `AuditStore` from the append worker, the append fails. The
documentation presents single-thread ownership as the enforcement mechanism, while the same document
authorizes cross-thread reuse only under `check_same_thread=False` plus a lock — the mechanism
`AuditStore` lacks.

## Reason for Change

Owner decision (2026-12-22): introduce the internal lock in `AuditStore` and align the test suite
and documentation with the shipped policy (cross-thread, serialized). `AuditStore` becomes the
second instance shipping the authorized exception, alongside `StateStore`.

## Implementation Intent

- `AuditStore.__init__` opens with `check_same_thread=False` and creates one private operation lock.
- The lock is held for the full duration of each public connection entry point (`append`, `close`);
  the internal `_execute` helper stays lock-free, because `append` must hold the lock across the
  whole `BEGIN IMMEDIATE` … `COMMIT` transaction — per-statement locking would let another writer
  interleave inside the transaction and break the atomicity `tests/audit_store/test_store.py` pins
  (`test_insert_and_head_update_are_atomic`).
- Test reflection: the ownership pin is replaced by a policy pin (cross-thread-capable connection,
  serialized use); a unit policy test is added in `tests/audit_store/test_store.py`.
- Documentation claims at `db_10` and `db_04` are reworded to the shipped policy.

## Target Files or Areas

- `scripts/audit_store/store.py` (`__init__`, `append`, `close`)
- `tests/audit_store/test_store.py`
- `tests/integration/test_audit_emission_migration.py`
- `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`

## Required Changes

- `check_same_thread=False` plus one per-instance lock; public connection entry points serialize
  behind it.
- The integration ownership test reflects the new policy; a unit policy pin is added.
- `db_10` claims and the `db_04` exception paragraph name `AuditStore` as a shipping instance.

## Constraints

- No append content, ordering contract, or failure semantics change (the same typed errors
  surface at the same call sites).
- The Writer process runtime path is unchanged: queue-in-order, single `audit-writer-store` worker,
  acknowledge-after-commit; the Writer process still opens its connections inside that worker.
- `MaintenanceStore`'s own connection and worker are out of scope; `scripts/audit_store/maintenance_backup.py:170`'s
  single-worker comment stays (its guarantee is the production queue path, not thread ownership).
- The test suite patches `AuditStore._execute` as the append seam; the seam must stay patchable.

## Acceptance Criteria

- Red baseline recorded before the production change: the existing integration failure stands as the
  baseline for the integration file; a new unit policy test is red before `store.py` lands.
- `uv run pytest tests/audit_store -q` and the targeted integration run are green after the change.
- Full gates and `uv run lint-imports` green; the Writer-process tests (`tests/audit_store/test_writer_server.py`
  and the maintenance suites) pass unchanged.

## Testing Expectations

Targeted pytest on `tests/audit_store/` and `tests/integration/test_audit_emission_migration.py`;
full suite and diff-cover once at the Batch 7 batch-end gate (the batch exception applies because
this fix is the row 08 contract's cause).

## Documentation Impact

`docs/41_db/db_10_audit_store.md` (maintenance-socket claim, `:140`, `:383`) and the `db_04`
Threading boundary exception paragraph; `check_docs_consistency --domain db` stays green.

## Out of Scope

`MaintenanceStore` connection handling; `writer_server.py` docstring claims that remain true for
the Writer process; `maintenance_backup.py` comment; audit-client or Writer protocol changes.

## Dependencies

Depends on flowrev001 landed rows 01-04 (the dedicated append executor and the `StateStore`
exception precedent). This issue is independent of the remaining flowrev001 rows; execute at the
first slot in memo3 Batch 8, before the Batch 7 batch-end gate.

## Unresolved Questions
- None: the enforcement mechanism (entry-point lock, transaction granularity) and the test
  reflection were decided by the owner on 2026-12-22; the Writer-process posture was verified
  against `writer_server.py` during filing and stays as documented.

## AI Implementation Instruction
Record the red baselines before the `store.py` edit (the standing integration failure plus the red
unit pin), then implement row order per the plan: `store.py`, the two pins, the two doc claims.
Run the audit-store and targeted integration suites, then fold the full-suite and diff-cover run
into the Batch 7 batch-end gate.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
