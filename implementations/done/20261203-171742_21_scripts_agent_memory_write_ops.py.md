## Goal

Refuse Episodic writes at `critical` in the memory write path, while reads and retention continue (REQ-005, REQ-008, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/write_ops.py`.

## Assumptions
- The level is read from the shared revalidation tracker for `session.sqlite`; this module takes no measurement.
- Refusal reuses the failure shape this path already reports, so no new exception type is introduced.

## Design decisions
- Admission is a small decision at this owning write path, not in the shared helper or the write gate (ADR-008 DD-25 prohibits a generic capacity gate).
- Only the write functions are guarded: `add`, `upsert`, and `save_event`. Reads, retention, and purge paths keep running, which is what keeps a critical store recoverable.
- Retention is not treated as a capacity relief action at critical: it is a separate policy that continues regardless of the level.

## Alternatives considered
- Guarding the store accessor instead of the write functions — rejected: the accessor is shared by reads, which must stay available.
- Skipping the guard for a caller that already owns a transaction — rejected: a refusal must apply to both the supplied-connection and own-connection paths.

## Implementation
### Target file
`scripts/agent/memory/write_ops.py`
### Procedure
- Add a guard at the entry of each write function that consults the level for the memory store and returns before opening the transaction when the level is critical.
- Leave the read and retention functions unchanged.
### Method
- One guard call per write entry, reading the level from the tracker through the store-to-path map; the existing transaction code is unchanged.
- A refusal is reported through the path's existing failure path, so no caller sees a successful write.
### Details
- The guard applies to the caller-supplied connection case as well as the own-connection case, so a refusal cannot be bypassed by passing `db`.
- The guarded entries are `add`, `upsert`, and `save_event`; each calls `_refuse_if_critical()` at its entry,
  before any connection is opened.
- Correction on the failure shape: this path has no failure reporting of its own for `add`, `upsert`, and
  `save_event`, so the refusal raises the module's existing write-failure type `MemoryConsistencyError` and
  logs the reason. "Returns before opening the transaction" cannot satisfy "no caller sees a successful
  write" for a function that returns `None`, so the refusal raises; the exception type is the one this module
  already uses, so no new type is introduced.
- Correction on the store: the memory tables are the `session` store, which is what `SQLiteHelper("session", ...)`
  opens here, so the assumption reading the level for `session.sqlite` holds. The module constant
  `MEMORY_STORE_KEY` names that tracker key.
- Correction on wiring: the tracker is a keyword-only parameter, and the `MemoryStore` accessor that calls these
  functions is not a Plan target file, so it cannot pass one. Without a tracker the guard admits every write, so
  the rule has effect only for a caller that runs the collector and passes the tracker it feeds.
- Finding recorded during implementation: `write_relation` and `increment_recurrence` are write entries in this
  module but are not in this procedure's guarded list, so a critical store still accepts a relation insert and a
  recurrence update. The list is the procedure's decision, so nothing was added; the gap needs a follow-up issue.
- Correction on reads: this module has no read function, so "reads continue" holds by construction; the reads live
  in `agent.memory.count_ops` and `retriever`, which hold no guard. The test asserts the retention entry `delete`
  still runs at critical.

### Execution notes
- The test exercises the write functions directly, because the accessor path cannot pass the tracker.
- `MEMORY_STORE_KEY` names the same tracker key as `SESSION_STORE_KEY` in `scripts/agent/session_persister.py`; the
  two modules name it separately because the plan keeps one file per row.
- Correction to "the public signatures stay the same": the keyword-only `capacity` parameter is part of the
  public signature, so `registry/manifests/memory_api.yaml` and its generated doc
  `docs/23_agent/agent_11_04_memory-module-reference-generated.md` changed through
  `tools/generate_reference_table.py --manifests`; the compatibility claim holds only for existing callers, which
  keep working because the parameter defaults to `None`.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: add an admission case that asserts an Episodic write is refused at critical and that reads and retention still run.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py` reports the new case passing.

## Compatibility considerations
- The module has 3 importers; the guard is additive and the public signatures stay the same.

## Security considerations
- No new boundary; the guard only declines a write.

## Rollback considerations
- Revert the commit; the guard has no consumer outside the tests.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_layer.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A critical memory store refuses new Episodic writes and reports the refusal as a failure, while reads and retention continue (AC-4).

## Out of Scope
- The vocabulary, the collector, retention policy, and readiness reporting.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | _refuse_if_critical() added at the entry of add, upsert, and save_event; the refusal raises the module's existing MemoryConsistencyError and logs, because a function returning None cannot show a refusal. The tracker is a keyword-only parameter: no Plan row wires it, so the guard admits everything without a caller-supplied tracker. write_relation and increment_recurrence are outside the procedure's list and stay unguarded. |
| 2 | Add or update tests per Validation plan (companion `tests/agent/memory/test_memory_layer.py`) | Completed | 2026-12-03 | 2026-12-03 | TestCapacityAdmissionAtTheMemoryWritePath added (6 cases): entry and episodic writes refused, caller-supplied connection cannot bypass the guard, warning level admits, no tracker admits, retention continues at critical. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/agent/memory/test_memory_layer.py reports 53 passed (47 existing + 6 new); ruff, mypy and the validation gates pass; module 14716 B of 32768. Importer count 3 verified. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | prose documentation is out of scope; the new keyword-only parameter changed the public signature, so tools/generate_reference_table.py --manifests regenerated registry/manifests/memory_api.yaml and docs/23_agent/agent_11_04_memory-module-reference-generated.md. |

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
- **Requirement ID**: `REQ-005`, `REQ-008`, `AC-4`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/agent/memory/write_ops.py`, `tests/agent/memory/test_memory_layer.py`
