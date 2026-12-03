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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1 and 18 |
| 2 | Add or update tests per Validation plan (companion `tests/agent/memory/test_memory_layer.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
