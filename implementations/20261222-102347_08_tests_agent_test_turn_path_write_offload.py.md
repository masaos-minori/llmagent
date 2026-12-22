## Goal

Create the REQ-005 regression suite proving the shipped threading posture: turn-path store writes
and audit appends run on worker threads, the store connection is serialized, and append arrival
order follows submission order under a gathered tool group.

## Scope
**Release unit**: flowrev001 batch; run after rows 01-07 land (red-baseline first per AC-5).

## Assumptions
- New file in the classified area `tests/agent` → carries a taxonomy marker; the file asserts plan-specified contracts (REQ-005), so `pytestmark = pytest.mark.contract` (mirrors existing `contract` files, e.g. `tests/agent/test_repl_shutdown_machine.py`).
- Test doubles patch the store/append seams and record `threading.get_ident()` per the Plan Tests section; no real `workflow.sqlite` or Writer socket is required (unit-level seams).

## Design decisions
- Four test groups matching the Plan Tests section: (a) thread identity for each listed operation; (b) serialization via a barrier that would deadlock without the row 01 lock, asserting it does not deadlock; (c) FIFO append arrival order for a gathered group through the row 04 executor; (d) failure semantics — `AuditUnavailableError` and `IntentRecordUnavailableError` still surface at the same call sites after the await.
- AC-5 requires the thread-identity assertion to fail against the pre-change code: run the file once before the production edits land (red baseline), then again after.

## Alternatives considered
- Extending `tests/agent/test_tool_audit.py` instead of a new file: rejected — the plan freezes this as a new file (row 8), and the offload assertions span store, writers, and the runner.

## Implementation
### Target file
`tests/agent/test_turn_path_write_offload.py`

### Procedure
- Module docstring: state the contract proven and the plan linkage (REQ-005/AC-5), in English.
- `pytestmark = pytest.mark.contract`; deterministic seams only (no timing sleeps shorter than the observable threshold; use a fixed 100 ms sleep per AC-2 as the injected slow operation).
- Use `asyncio.run` for the gathered-group case; patch seams per group, restore state in fixtures.

### Method
Standard pytest unit style with function-scoped fixtures; follow existing `tests/agent` fixture conventions.

### Details
- Do not copy DDL or build real databases here; `rules/coding.md` session-schema rule applies only if a session DB is needed — for these seams it is not.
- Integration marker not needed: these are unit tests with fake seams; the audit-correlation integration tests stay separate (`-m integration` run per `rules/toolchain.md`).

## Compatibility considerations
- Must not depend on row-specific implementation details beyond the seams named in rows 01-07; keep assertions on observable contract (thread identity, order, exceptions).

## Security considerations
N/A.

## Rollback considerations
Delete the single new file; no pins elsewhere.

## Validation plan
- `uv run pytest tests/agent/test_turn_path_write_offload.py -q` (green after rows 01-07; red baseline recorded before).
- Batch-end full sequence per `rules/toolchain.md`: `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` (this row supplies the coverage for the changed `scripts/` lines), `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
All four groups pass; the red baseline was recorded against pre-change code; taxonomy gate clean.

## Out of Scope
Changes to existing test files (they must pass unchanged, REQ-007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-005
- **Source issue**: `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-22 10:23:47 JST
- **Related target files**: `tests/agent/test_turn_path_write_offload.py`
