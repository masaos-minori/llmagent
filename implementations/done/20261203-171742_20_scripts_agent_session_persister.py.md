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
- The write entry this module owns is `persist_session_memories`, which reaches the Session and Message
  rows through `services.memory.on_session_stop`; `persist_session_diagnostics` is outside the guard (AC-4).
- Correction: the guard reads the level from the tracker by the store key `session`; the store-to-path map is
  not consulted here, because this path holds no path. The key is the same key the map and the tracker use.
- Correction: the guard needs a tracker instance, and no Plan row wires one into the persister, so the
  dependency is optional and `None` admits everything. With no tracker the path behaves exactly as before, and
  a caller that runs the collector must pass the tracker it feeds for the admission rule to have any effect.
- Correction on the failure shape: this path reports a write it did not perform through the warning sink as a
  non-fatal line, which is what the spent-deadline skip already does, so a refusal is reported the same way
  and no new exception type is introduced. The guard runs after the existing skip checks, so an already
  finalized history is not reported as a refusal.

### Execution notes
- `SESSION_STORE_KEY = "session"` is the module constant the guard reads; the tracker is supplied through the
  keyword-only `capacity` parameter so the three positional arguments existing callers pass are unchanged.
- A refusal does not call `record_memory_finalized`, so a later attempt after revalidation still writes the
  history that was refused.
- Correction to "the public signatures stay the same": `__init__` gained the keyword-only `capacity` parameter, so
  the constructor signature changed while existing callers keep working. `registry/manifests/agent_api.yaml`
  records class signatures only, so this row caused no manifest drift.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | Guard added at the Session and Message write entry (persist_session_memories); the tracker is an optional keyword-only dependency because no Plan row wires one. Refusal is reported through the existing non-fatal warning path. persist_session_diagnostics stays outside the guard. |
| 2 | Add or update tests per Validation plan (companion `tests/agent/test_session_persister.py`) | Completed | 2026-12-03 | 2026-12-03 | TestCapacityAdmission added (7 cases): refused at critical, refusal not recorded as finalized, diagnostics still written, warning level does not refuse, write resumes after revalidation, no tracker admits, existing stale-generation skip unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/agent/test_session_persister.py and tests/agent/workflow/test_session_diagnostics_wiring.py report 44 passed; ruff, mypy, check_config_comment_length.py and the validation gates pass; module 18912 B of 32768. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; the admission and readiness prose is Plan row 49 (docs/23_agent/agent_10_05_operations-and-observability-monitoring.md). |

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
