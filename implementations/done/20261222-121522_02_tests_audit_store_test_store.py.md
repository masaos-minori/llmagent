# Procedure 02 — `tests/audit_store/test_store.py`

## Goal

Add the unit policy pin for the shipped connection policy (REQ-002, AC-002): the connection is
opened for cross-thread use and connection use serializes behind the instance lock. Plan row 02.

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 8): the test body is written before row 01 lands so the red baseline is recorded; it goes green after row 01
baseline is recorded; it goes green after row 01.

## Assumptions
- The file carries no pytestmark today and `check_test_taxonomy.py` passes as-is; the new test stays
  in the file's existing class style, no marker is added (taxonomy re-run confirms).
- Deterministic pins follow the Batch 7 row 08 practice: patch `store._execute` as the seam, record
  `(thread name, start, end)` intervals with a short sleep, assert non-overlap; no real Writer socket.

## Design decisions
- Three assertions in one test group:
  1. `store._conn.check_same_thread` is False and the instance has one private operation lock;
  2. `append` from a helper thread succeeds (cross-thread use is the shipped posture);
  3. two concurrent `append` calls from two helper threads serialize: both threads reach the seam
     entrance at a `threading.Barrier` before entering the recorded window, then the recorded
     intervals (inside the lock) do not overlap; both appends complete, so serialization — not a
     failure or a skipped call — is the observed outcome. A barrier inside the window would deadlock
     under the lock and is not used.
- Threads are plain `threading.Thread` workers, not the append executor: this is the unit-level
  policy pin; the executor-path pin already exists in `tests/agent/test_turn_path_write_offload.py`
  and must not be duplicated.

## Implementation
### Target file
`tests/audit_store/test_store.py`

### Procedure
- Add one test following the existing class style (join the class that owns `append` behavior); use
  the `monkeypatch` fixture to wrap `store._execute` recording thread name and interval, launch two
  threads that synchronize on a `threading.Barrier` before entering the recorded window, then assert
  the recorded intervals do not overlap and both appends completed.
- Add no marker; keep imports to the file's existing set plus `threading` (and `time`).

## Compatibility considerations
- Existing tests in the file pass unchanged; the seam patch pattern is already used here.
- `check_test_taxonomy.py` and per-file gates must pass with the addition.

## Security considerations
N/A.

## Rollback considerations
Remove the added test; no production dependency.

## Validation plan
- Red baseline: run the new test before row 01 lands — it fails on `check_same_thread` (and the
  cross-thread `append` raises `ProgrammingError`); record the failure as evidence.
- After row 01: `uv run pytest tests/audit_store/test_store.py -q` green; stability reruns x3
  (single run plus two repeats) to confirm the serialization assertion is not timing-sensitive.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | `TestAppend.test_connection_is_cross_thread_serialized` added in the file's existing seam-patch style, no new marker. Red baseline recorded before row 01: the pin failed at the connection-policy assertion (`assert True is False`); the pin asserts the policy by behavior instead, because `sqlite3.Connection` exposes no `check_same_thread` attribute at runtime. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is the test itself. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Green after row 01 landed: 17 passed, x3 stability reruns green (`-p no:randomly`). Gates green: ruff (the thread-capture `except Exception` carries a `BLE001` justification), `check_test_taxonomy.py`, `check_docstrings.py`, `check_module_size.py`, suppression-justification checker. Shared batch-end run: Pass (exit 0, 2026-12-22, `/tmp/opencode/full_gate4.log`); `lint-imports` 10 kept. Deviation: the recorded-window assertion counts 5 `_execute` statements per append transaction (BEGIN, head SELECT, INSERT, head upsert, COMMIT) and asserts no overlap plus 5 windows per thread, rather than one window per append. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Out of scope for this row; rows 04-05 own the doc claims. |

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

## Alternatives considered
- Single-thread ownership retained with consumers rerouted to the append worker only: rejected by the owner decision; the policy is cross-thread serialized use, and a unit pin in the seam style keeps the deterministic shape.

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002
- **Source issue**: `issues/done/20261222-121348_auditrev001_audit-store-lock.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-121423_auditrev001_audit-store-cross-thread-lock.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
