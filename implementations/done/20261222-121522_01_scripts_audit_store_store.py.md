# Procedure 01 — `scripts/audit_store/store.py`

## Goal

Ship the documented cross-thread connection exception in `AuditStore`: open the connection
`check_same_thread=False`, add one private per-instance operation lock, and hold it for the full
duration of each public connection entry point (`append`, `close`). Plan row 01, REQ-001.

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 8): execute first, before rows 02-03 go green

## Assumptions
- The public connection surface is `append` and `close` only; `identity` reads stored state and
  `__init__` runs before any other thread can use the instance (verified 2026-12-22).
- `tests/audit_store/test_store.py` patches `store._execute` as the append seam; patching an
  instance method is unaffected by the internal lock, so the seam stays patchable.
- The Writer process still opens and uses its connections inside the `audit-writer-store` worker
  (`writer_server.py:288-296`); the lock is defense consistent with the policy, not a production
  behavior change there.

## Design decisions
- Lock at entry-point (transaction) granularity, not statement granularity: `append` holds the lock
  from `BEGIN IMMEDIATE` through `COMMIT`/`ROLLBACK`, preserving the atomicity pinned by
  `test_insert_and_head_update_are_atomic` (REQ-001, verified during planning).
- `_execute` stays lock-free as the internal helper called under the caller's held lock (mirrors
  `StateStore` row 01, where `interrupt_when` stays lock-free).
- `check_same_thread=False` at connect; no other connect arguments change (`isolation_level=None`).
- Module docstring gains one sentence stating the shipped pattern (mirrors `rules/coding.md`).

## Alternatives considered
- `threading.RLock` on `_execute`: rejected — releasing between statements breaks transaction
  atomicity; entry-point locking is required regardless, so a plain Lock plus lock-free helper is
  the smaller, consistent shape.
- Keeping single-thread ownership and routing test consumers through the append worker only:
  rejected by the owner decision — the policy is cross-thread serialized use.

## Implementation
### Target file
`scripts/audit_store/store.py`

### Procedure
- In `__init__`: `sqlite3.connect(db_path, isolation_level=None, check_same_thread=False)`; add
  `self._op_lock = threading.Lock()`; import `threading`.
- Wrap `close` and the `append` body (after `validate_event`) with `with self._op_lock:`.
- Add one module-docstring sentence: the connection is the second shipped instance of the
  authorized cross-thread exception, used sequentially under the operation lock.

### Method
Direct argument addition, one private field, `with` wrapping at the two public entry points; no
signature changes, no new public symbols. Keep the lock private to the instance.

### Details
- Verify no locked body calls another `AuditStore` method (none exists) before wrapping.
- `validate_event` may stay outside the lock (pure validation, reduces contention); the transaction
  itself is fully inside.

## Compatibility considerations
- Existing `tests/audit_store/test_store.py` tests pass unchanged (REQ-004): single-thread behavior
  is identical; the seam patching still works.
- `tests/audit_store/test_writer_server.py` and maintenance suites pass unchanged.
- Typed failures (`AuditStoreError`, `AuditPersistedDuplicateError`, validation refusals) surface at
  the same call sites; `busy_timeout` and pragmas unchanged.

## Security considerations
N/A: no new trust boundary; same process-local SQLite connection and authorizer, lock is internal.

## Rollback considerations
Single-file revert: restore the connect argument, remove the lock field and wrapping; no persisted
or config change.

## Validation plan
- Red baseline (before this row): the standing integration failure recorded 2026-12-22
  (`TestCrossLayerEmission::test_one_run_records_both_consumers_and_the_store_agrees`,
  `ProgrammingError` at `tool_audit.py:282`), plus the row 02 unit pin red before this edit.
- Per-file gates: `ruff format`/`check`, `mypy`, `check_docstrings.py`, `check_module_size.py`.
- `uv run pytest tests/audit_store -q` green; targeted integration run green after row 03.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | `check_same_thread=False` and `self._op_lock` at `__init__`; `with self._op_lock:` covers the whole `append` transaction and `close`; `_execute` and `identity` stay lock-free and run under the held lock; module docstring gained the policy sentence. Executed after row 02's red baseline. |
| 2 | Add or update tests per Validation plan | N/A | — | — | The test home is row 02; this row changes no test file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Per-file gates green on the changed file (ruff, mypy, `check_docstrings.py`, `check_module_size.py`); `uv run pytest tests/audit_store -q -p no:randomly` 17 passed, x3 stability reruns green. Shared batch-end full suite + diff-cover run: Pass (exit 0, 2026-12-22, `/tmp/opencode/full_gate4.log`); `lint-imports` 10 kept. Deviation: `sqlite3.Connection` exposes no `check_same_thread` attribute at runtime, so AC-001's attribute check is pinned by behavior (cross-thread append succeeds) rather than by attribute. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The doc claims are rows 04 and 05. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Completion criteria
See row Validation plan; plus the shared Batch 8 gate: targeted suites green, per-file gates green, batch-end full suite + diff-cover pass once with Batch 7.

## Out of Scope
Per the plan's Out-of-Scope list: Writer-process runtime path, maintenance path and its comment, client/Writer protocol behavior. 

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001
- **Source issue**: `issues/done/20261222-121348_auditrev001_audit-store-lock.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-121423_auditrev001_audit-store-cross-thread-lock.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
