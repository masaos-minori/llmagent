# Procedure 03 — `tests/integration/test_audit_emission_migration.py`

## Goal

Replace the superseded single-thread-ownership pin with the new-policy pin (REQ-002): the
`AuditStore` connection is cross-thread-capable, and appends reaching the real store through the
client seam execute on `agent.tool_audit`'s dedicated `audit-append` worker, serialized under the
instance lock, in submission order. Plan row 03.

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 8): run after row 01 lands (red baseline: the standing integration failure recorded 2026-12-22 at `agent.tool_audit.py:282` -> `ProgrammingError`)
integration failure recorded 2026-12-22 at `agent.tool_audit.py:282` → `ProgrammingError`).

## Assumptions
- The file keeps the `integration` marker and its stand-in `_StoreWriter` seam backed by a real
  store on a temp path (SHARED-009); only the ownership test and the module docstring bullet change.
- The pinned pins follow the Batch 7 row 08 practice: patched seam records thread name and interval;
  the async entry (`append_event_async`) gathered twice exercises two concurrent submissions on the
  single append worker; no real Writer socket.

## Design decisions
- New test `test_the_store_connection_is_cross_thread_serialized` asserts:
  1. the connection is opened `check_same_thread=False` and the instance carries one private
     operation lock (the shipped exception);
  2. two gathered appends through the agent client run on a worker thread named with the
     `audit-append` prefix, not on the loop thread;
  3. the recorded connection intervals do not overlap (serialized), and completion order equals
     submission order (single worker, FIFO), so append arrival order stays deterministic.
- Failure semantics are not re-asserted here; they are already pinned in
  `tests/agent/test_turn_path_write_offload.py` (Batch 7 row 08) — this file pins the store side.

## Implementation
### Target file
`tests/integration/test_audit_emission_migration.py`

### Procedure
- Replace `test_the_store_connection_is_single_worker_owned` with the new pin; keep the adjacent
  `busy_timeout` and authorizer tests unchanged.
- Update the module docstring's policy bullet from single-thread ownership to the shipped
  cross-thread-serialized posture.
- Use `monkeypatch` on `store._execute`; import `threading`, `time`, `asyncio` as needed.

## Compatibility considerations
- The cross-layer equality test itself is unchanged and must still pass: the store side now runs the
  append on the append worker, which is what the reproduction exposed.
- `check_test_taxonomy.py` green (file already classified, marker policy unchanged).

## Security considerations
N/A.

## Rollback considerations
Restore the previous test body; no production dependency beyond row 01.

## Validation plan
- Green run after row 01: `uv run pytest tests/integration/test_audit_emission_migration.py -q -p no:randomly`;
  stability reruns x3.
- Per-file gates: `ruff format`/`check`, `mypy` on the test file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Added `TestCrossLayerEmission.test_the_store_connection_is_cross_thread_serialized` plus the module-docstring bullet. Deviation: the plan's evidence cited an existing `test_the_store_connection_is_single_worker_owned` at `:100-113`; that test is not present in the file (`git show HEAD` and a `tests/` grep find no ownership pin), so the pin was added, not replaced. Red baseline for the reproduction stands as recorded 2026-12-22 (`sqlite3.ProgrammingError` at `scripts/agent/tool_audit.py:282`, 1 failed / 81 passed). |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is the test itself. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Green: 2 passed, x3 stability reruns green (`-p no:randomly`, integration marker run). Gates green: ruff, `check_test_taxonomy.py`, `check_docstrings.py`, `check_module_size.py`, `check_mock_patch_targets.py`. `mypy` on this file reports only the pre-existing baseline findings (6 before the change: `SimpleNamespace`/`_StoreWriter` protocol shapes), which are outside the CI mypy scope (`scripts/ tests/eventbus tools`); no new suppression added. Shared batch-end run: Pass (exit 0, 2026-12-22, `/tmp/opencode/full_gate4.log`); `lint-imports` 10 kept. Deviation: cross-thread capability is proven by appends succeeding off the constructing thread (`sqlite3.Connection` exposes no `check_same_thread` attribute), and the ordering assertion compares the recorded `_execute` windows (15 across 3 appends) against submission order. |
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
- Asserting only the connection attribute (no execution proof): rejected — the reproduction is an execution-path failure, so the pin must exercise the append worker.

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002
- **Source issue**: `issues/done/20261222-121348_auditrev001_audit-store-lock.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-121423_auditrev001_audit-store-cross-thread-lock.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
