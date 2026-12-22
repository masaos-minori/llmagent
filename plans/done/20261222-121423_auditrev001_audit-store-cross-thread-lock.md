# Auditrev001: Serialize `AuditStore` connection use and open it for cross-thread use

## Classification
Path A (single-module implementation plus test reflection and doc claims; no API, schema, or
failure-semantics change; blast radius limited to `scripts/audit_store` consumers of the client seam).

## Goal
- Make `AuditStore` ship the documented cross-thread connection exception consistently with
  `StateStore`: open its connection `check_same_thread=False`, hold one private operation lock for
  the full duration of each public connection entry point, and reflect that shipped policy in the
  test suite and the `db` documentation. The append content, ordering contract, and failure
  semantics stay identical.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/audit_store/store.py` (`__init__` connect argument, private lock, lock
  wrapping at `append` and `close`); the policy pin in
  `tests/integration/test_audit_emission_migration.py` (rewrite `test_the_store_connection_is_single_worker_owned`
  into the new-policy pin); a new unit policy pin in `tests/audit_store/test_store.py`; the `db_10`
  claims at `:140` and `:383`; the `db_04` Threading boundary exception paragraph.
- **Out-of-Scope**: `MaintenanceStore` and its connection (unchanged); `writer_server.py` docstring
  claims that stay true for the Writer process (`audit-writer-store` worker still opens and uses
  the connections it owns in production); `scripts/audit_store/maintenance_backup.py:170` comment
  (its guarantee is the production queue path, not thread ownership); client, Writer protocol,
  queue, acknowledgment, or authorizer behavior.
- **Dependencies**: flowrev001 rows 01-04 landed (the dedicated `audit-append` executor that moved
  appends off the loop, and the `StateStore` exception precedent). Execute as memo3 Batch 8 before
  the Batch 7 batch-end gate; the Batch 7 row 08 contract suite is the unit-level companion and
  stays unchanged.

## Background
Issue: `issues/done/20261222-121348_auditrev001_audit-store-lock.md`. Reproduced
2026-12-22: the cross-layer integration run fails with `sqlite3.ProgrammingError` at
`agent.tool_audit.py:282` → `audit-append` worker → `AuditStore.append`, because the fixture
constructs the store on the main thread and the client seam delegates to it from the append worker
(`store.py:185` keeps the `check_same_thread=True` default). Production Writer posture is
single-threaded today: `writer_server.py` opens both connections inside the `audit-writer-store`
worker (`writer_server.py:288-296`), so the Writer process never crosses threads; the gap is the
policy, exposed by in-process consumers of the client seam backed by a real store.
Verification (2026-12-22): the public connection surface of `AuditStore` is `append` and `close`
plus `__init__` (`identity` reads stored state, no connection use); no `AuditStore` method calls
another `AuditStore` method inside a locked body, so entry-point locking cannot deadlock;
`_execute` is the patched append seam and must stay lock-free — per-statement locking would release
the lock between `BEGIN IMMEDIATE` and `COMMIT` and break the atomicity pinned by
`tests/audit_store/test_store.py::test_insert_and_head_update_are_atomic`; therefore serialization
is at transaction granularity, mirroring `StateStore` row 01. The only existing test pin of the old
ownership policy is the integration `test_the_store_connection_is_single_worker_owned` (checked: no
pin in `tests/audit_store/`). Doc claims: `db_10:140`, `db_10:383`, `db_04` exception paragraph.

## Problem
The shipped append-worker pattern and the audit-store connection policy contradict each other: any
in-process `AuditWriter` seam backed by a real `AuditStore` fails as soon as an append executes on
the append worker. The documentation presents single-thread ownership as the enforcement mechanism
while authorizing cross-thread reuse only under `check_same_thread=False` plus a lock — the
mechanism `AuditStore` lacks.

## Reason for Change
Owner decision (2026-12-22): introduce the internal lock and align tests and docs with the shipped
policy (cross-thread, serialized), so the append worker can use a real store through the client
seam and the two shipped instances of the authorized exception agree.

## Implementation Intent
Per the issue: connect with `check_same_thread=False`, add `self._op_lock`, wrap `append` and
`close` bodies in `with self._op_lock:` (`_execute` and the `identity` property stay lock-free),
rewrite the integration ownership pin into the new-policy pin, add the unit policy pin, and reword
the three documentation claims.

## Requirements
- `REQ-001`: `AuditStore.__init__` passes `check_same_thread=False` and creates one private
  `threading.Lock`; `append` and `close` acquire it for the full operation; the internal `_execute`
  helper and the `identity` property stay lock-free; no other behavior changes.
- `REQ-002`: The test suite reflects the policy. The integration file's single-worker ownership pin
  is replaced by the new-policy pin (connection cross-thread-capable; append from the append worker
  succeeds; concurrent use serializes behind the lock without overlapping connection intervals).
  `tests/audit_store/test_store.py` gains a unit policy pin in the file's existing style (no new
  marker).
- `REQ-003`: The documentation reflects the shipped policy: `db_10:140` and `db_10:383` are
  reworded from thread-ownership enforcement to lock-serialized sequential use (the Writer process
  runtime path itself is unchanged), and the `db_04` exception paragraph names `AuditStore` as the
  second instance shipping the exception.
- `REQ-004`: Every other audit-store test (`tests/audit_store/test_store.py` existing tests,
  `test_writer_server.py`, maintenance suites) passes unchanged; the Writer process runtime path
  (queue order, acknowledge-after-commit, authorizer) is byte-identical apart from the lock.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/store.py` | Modify: `check_same_thread=False` at connect, private `self._op_lock`, `with self._op_lock:` at `append` and `close`; module docstring gains one policy sentence | The shipped policy is cross-thread serialized use; `AuditStore` must ship the exception | REQ-001 | `scripts/audit_store/store.py:183-208` (`__init__`, `close`, `_execute`, `append` entry points) | row 02 unit pin | Verified |
| `tests/audit_store/test_store.py` | Modify: add the unit policy pin (connection opened cross-thread-capable, append succeeds from another thread, concurrent connection use serializes via recorded intervals) | Current suite has no pin of the connection policy; the new policy needs a unit home in the file's existing style | REQ-002 | `tests/audit_store/test_store.py` style (seam patching via `store._execute`, no pytestmark today); `rules/coding.md` | itself | Verified |
| `tests/integration/test_audit_emission_migration.py` | Modify: replace `test_the_store_connection_is_single_worker_owned` with the new-policy pin; update the module docstring bullet | The only test pin of the superseded ownership policy; the failure it exposed is this Plan's reproduction | REQ-002 | `tests/integration/test_audit_emission_migration.py:100-113`; failure recorded 2026-12-22 | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | Modify: reword `:140` and `:383` from ownership enforcement to lock-serialized sequential use | Doc claims must match the shipped mechanism | REQ-003 | `docs/41_db/db_10_audit_store.md:140`, `:383` | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify: the Threading boundary exception paragraph names `AuditStore` as the second shipping instance | The paragraph currently names only `StateStore` | REQ-003 | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` Threading boundary section (edited by Batch 7 row 09, same batch) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/writer_server.py` | Production single-worker posture; confirms no behavior change is required there and which claims stay true | REQ-004 |
| `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/maintenance_backup.py` | Maintenance connection and the `:170` comment; confirms out-of-scope | REQ-003 |
| `scripts/agent/tool_audit.py` | The dedicated `audit-append` executor and the awaited sync entry that make cross-thread append reachable (Batch 7 row 04) | REQ-002 |
| `tests/agent/test_turn_path_write_offload.py` | Batch 7 row 08 contract suite; its serialization-interval pattern is the model for the new pins; must stay unchanged | REQ-002 |

## Acceptance Criteria
- `AC-001` (REQ-001): after the change, `store._conn.check_same_thread` is False and `append`/`close`
  run behind `self._op_lock`; `_execute` and `identity` are lock-free.
- `AC-002` (REQ-002): red baselines recorded before the production edit — the standing integration
  failure and the red unit pin — then `uv run pytest tests/audit_store -q` and the targeted
  integration run are green; the pins prove non-loop worker execution, non-overlapping serialized
  intervals, and typed failures at the same call sites.
- `AC-003` (REQ-003): `tools/check_docs_consistency.py --domain db` green with the reworded claims.
- `AC-004` (REQ-004): `tests/audit_store/` and `tests/integration/test_audit_emission_migration.py`
  green; Writer-posture tests pass unchanged; `uv run lint-imports` green.
- `AC-005` (all): full suite and diff-cover pass once at the Batch 7 batch-end gate (batch
  exception), including this fix.

## Tests
- `T-001` (REQ-001, REQ-002): targeted pytest on `tests/audit_store/` and
  `tests/integration/test_audit_emission_migration.py`; red baseline recorded before the store edit.
- `T-002` (REQ-003): `tools/check_docs_consistency.py --domain db`, per-file gates (`ruff`, `mypy`,
  `check_docstrings.py`, `check_module_size.py`, `check_test_taxonomy.py`).
- `T-003` (REQ-004): `uv run lint-imports`; the Batch 7 batch-end full-suite + diff-cover run covers
  the whole batch including this Plan.

## Risks
- Lock granularity: entry-point (transaction) locking is required for atomicity; per-statement
  locking was rejected during verification. No nested `AuditStore` call inside a locked body exists
  (verified), so no self-deadlock path.
- Deterministic serialization pins use recorded intervals with a short sleep; run repeated to confirm
  stability, consistent with the Batch 7 row 08 practice.
- `tool_runner.py` module-size watch continues through the batch; `store.py` gains well under 1 KB.

## Sequencing
Row order: 01 (production), then 02/03 (pins, red baselines recorded before 01), then 04/05 (docs).
Complete Batch 8 before returning to the Batch 7 batch-end gate; row 08 stays in Batch 7 and is not
re-executed by this Plan.

## Documentation Impact
- `docs/41_db/db_10_audit_store.md` (`:140`, `:383`) and `docs/41_db/db_04` Threading boundary
  exception paragraph: mechanism reworded from thread ownership to lock-serialized sequential use;
  `AuditStore` named as the second shipping instance of the authorized exception.

## Assumptions
- The integration reproduction stands as the red baseline for the rewritten pin.
- `tests/audit_store/test_store.py`'s style (seam patching, no pytestmark today) is retained for the
  new unit pin; taxonomy re-run confirms.
- No production Writer behavior changes; the lock is policy consistency, not a runtime redesign.

## Unknowns
- None open. The deployment's real `audit.sqlite` contention profile is unchanged by an
  entry-point lock on an already single-threaded Writer path.

## Affected areas
- `scripts/audit_store` (one file), `tests/audit_store`, `tests/integration`, `docs/41_db`.
- Unaffected: audit client and Writer protocol surface, queue and acknowledgment behavior,
  authorizer, maintenance path, `agent.tool_audit` executor behavior (Batch 7 row 04 already landed).

## Design
- Per-instance private `threading.Lock`; held for the full public connection operation (`append`
  transaction, `close`). Internal `_execute` lock-free, called under the held lock. Connect gains
  `check_same_thread=False`. Pins follow the Batch 7 row 08 pattern (thread identity, recorded
  intervals, submission order).

## Implementation steps
1. **Phase 1: Unit pin red baseline**
   - [ ] Add the unit policy pin in `tests/audit_store/test_store.py` (row 02), record red (REQ-002).
2. **Phase 2: Store policy**
   - [ ] Implement the connect with `check_same_thread=False` and the `self._op_lock` entry-point locking in `scripts/audit_store/store.py` (row 01); unit pin green (REQ-001).
3. **Phase 3: Integration pin**
   - [ ] Rewrite the pin in `tests/integration/test_audit_emission_migration.py` (row 03); targeted green plus stability reruns (REQ-002).
4. **Phase 4: Documentation claims**
   - [ ] Reword the claims in `docs/41_db/db_10_audit_store.md` (row 04) and the exception paragraph in `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` (row 05); docs gates (REQ-003).
5. **Phase 5: Batch-end gate**
   - [ ] Batch-end gate (shared with Batch 7): full suite + diff-cover, `lint-imports`.

### Release units
N/A: no release unit

## Validation plan
- `T-001`/`T-002`/`T-003` per the Tests section, plus the Batch 7 batch-end full run (AC-005).
- Stability reruns x3 on the serialization pins; single-thread behavior unchanged for existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Row 02 test body + red baseline recording | Completed | — | — | Row 01 archived; red baseline recorded before landing; unit pin green after landing. |
| 2 | Row 01 `scripts/audit_store/store.py` | Completed | — | — | Row 02 archived; 17 passed, x3 stability reruns green (-p no:randomly). |
| 3 | Row 03 integration pin rewrite | Completed | — | — | Row 03 archived; integration pin 2 passed, x3 green (marker run). |
| 4 | Rows 04-05 documentation | Completed | — | — | Rows 04 and 05 archived; docs gates green (check_docs_consistency --domain db, check_docs_structure). |
| 5 | Batch-end gate (shared with Batch 7) | Completed | — | — | Shared batch-end gate Pass with Batch 7 (exit 0, 2026-12-22, /tmp/opencode/full_gate4.log); lint-imports 10 kept. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-121522_01_scripts_audit_store_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-121522_02_tests_audit_store_test_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-121522_03_tests_integration_test_audit_emission_migration.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-121522_04_docs_41_db_db_10_audit_store.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-121522_05_docs_41_db_db_04_api_and_operations-module-boundaries-and-helper.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261222-121348_auditrev001_audit-store-lock.md`
- **Source requirement**: N/A: no standalone requirement document is generated
