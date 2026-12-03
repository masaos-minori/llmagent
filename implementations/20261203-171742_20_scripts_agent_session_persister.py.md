## Goal

Refuse new Session and Message writes at `critical` in the persister that owns them, while the diagnostic write path stays available (REQ-005, REQ-008, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/session_persister.py`.

## Assumptions
- The level is read from the shared revalidation tracker for `session.sqlite`; no measurement is taken here.
- Refusal reuses the failure shape this path already reports, so no new exception type is introduced.

## Design decisions
- Admission sits at this owning write path rather than in `scripts/db/helper.py` or `scripts/db/write_gate.py`, because ADR-008 DD-25 prohibits a generic capacity gate.
- `persist_session_diagnostics` stays writable at critical: the diagnostics store is the safe path the Plan keeps available, and `scripts/agent/diagnostic_store.py` is not modified.
- Revalidation is respected because the level comes from the tracker, so a store that has not produced two consecutive normal samples plus an integrity confirmation stays critical here.

## Alternatives considered
- Adding the check inside the shared write gate — rejected: the Plan records that decision as prohibited, and the gate's shutdown semantics must not be reused as a capacity gate.
- Refusing the diagnostics write as well — rejected: AC-4 requires the safe diagnostic path to remain available.

## Implementation
### Target file
`scripts/agent/session_persister.py`
### Procedure
- Add a guard at the Session and Message write entry that consults the level for `session.sqlite` and returns before opening the write when the level is critical.
- Leave `persist_session_diagnostics` outside the guard.
### Method
- The guard takes the store level from the tracker through the store-to-path map; the write itself is unchanged.
- A refusal is reported through the path's existing failure path, so a caller cannot read a refusal as a successful persist.
### Details
- The guard must not change the skip behavior that already exists for a stale snapshot or a session that was never started.

### Companion test files
- `tests/agent/test_session_persister.py`
  - Procedure: add an admission case that asserts the write is refused at critical and that the diagnostics path is still written.
  - Validation: `uv run pytest tests/agent/test_session_persister.py` reports the new case passing.

## Compatibility considerations
- The module has 2 importers; the guard is additive and the public signatures stay the same.
- `tests/agent/workflow/test_session_diagnostics_wiring.py` is the existing test that the diagnostics path stays available; it must keep passing.

## Security considerations
- No new boundary; the guard only declines a write.

## Rollback considerations
- Revert the commit; the guard has no consumer outside the tests.

## Validation plan
- `uv run pytest tests/agent/test_session_persister.py tests/agent/workflow/test_session_diagnostics_wiring.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A critical session store refuses new Session and Message writes, reports the refusal as a failure, and still writes diagnostics (AC-4).

## Out of Scope
- The vocabulary, the collector, the readiness mapping, and the diagnostics store.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1 and 18 |
| 2 | Add or update tests per Validation plan (companion `tests/agent/test_session_persister.py`) | Pending | — | — | — |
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
- **Related target files**: `scripts/agent/session_persister.py`, `tests/agent/test_session_persister.py`
