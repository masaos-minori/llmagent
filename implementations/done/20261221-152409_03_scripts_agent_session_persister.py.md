## Goal

Rework `persist_session_memories` to gate on the recorded marker plus the persisted suffix, pass only the suffix to `on_session_stop`, and record the new marker only on success (REQ-002, REQ-003, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 3 of `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`. One file is modified: this module, the gate and the record point inside `persist_session_memories`. No companion section: `tests/agent/test_session_persister.py` fails companion condition 2 — named in `Related Tests` of two Plan rows (this row and row 1) — so the test row has its own procedure document (seq 05).

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): length gate `scripts/agent/session_persister.py:282-293`, persist flow `:327-347` with `record_memory_finalized(snap.session_id, len(snap.history))` at `:340-342` and containment `except` at `:343-346` confirmed; `_history_messages` `:262-280` and `_snapshot_is_live` `:192-198` unchanged.
- Citation-checker note: the Plan's `session_persister.py:343-346` citation was reported with symbol `on_session_stop` — content confirmed by manual read (the containment except block).
- Overlap judgment (Plan Assumptions): memrev004 also targets this file (completion-conditioned recording + callable forwarding). Judged compatible and complementary — memrev004 gates when the mark is recorded, this Plan defines what is recorded (suffix high-water) and what is passed (persisted suffix); both keep "record only on success". Whichever lands second, preserve the other's condition.
- Marker recorded only after a successful `on_session_stop`; suffix-read `sqlite3.Error` raises into the existing containment before any finalization, so a failed read cannot advance the marker (Plan Atomicity).
- Line numbers corrected in this cycle (post-freeze shift from the memrev004 landing): flow `:327-347` → `:316-347` at HEAD, record `:341-343`, containment `except` `:344-347`; the memrev004 completion check and `deadline_spent` forwarding were preserved inside the reworked try block, and the capacity-admission and facade checks moved inside the containment so the suffix read falls into it per the Plan gate ordering.

## Design decisions

- Gate ordering preserved: deadline skip -> stale-generation -> (new) marker + suffix read -> capacity admission -> memory facade check -> `on_session_stop` -> marker record; the suffix read is one bounded indexed read placed after the deadline check (Plan Design).
- `_already_finalized` is replaced by the marker gate; the INFO "already finalized" skip log is kept for the recorded-marker/empty-suffix case.

## Alternatives considered

- Keeping the length gate alongside the marker: rejected — the length key is the defective proxy the issue reports; the boundary test is "rows with `message_id > marker` exist" (REQ-002).

## Implementation
### Target file
`scripts/agent/session_persister.py`

### Procedure

In `persist_session_memories` (`:327-347`): read `memory_finalized_marker(snap.session_id)`; fetch the persisted suffix through the session delegation; recorded marker > 0 with empty suffix -> keep the INFO skip and return; otherwise convert suffix rows to `HistoryMessage` via `_history_messages` normalization and pass only the suffix to `on_session_stop`; on success `record_memory_finalized_marker(snap.session_id, new high-water)` inside the existing success block (`:340-342`); suffix-read `sqlite3.Error` falls into the existing containment (`:343-346`) without recording (REQ-002, REQ-003, REQ-005).

### Method

Gate replacement plus record-value change; ordering and all existing skip semantics preserved.

### Details

- First-time semantics: no recorded marker (0) -> the full persisted row set is finalized (REQ-003).
- The `session_transition.py:147` docstring reference update is row 4's document, same step.

## Compatibility considerations

- `on_session_stop`'s signature unchanged; `scripts/agent/memory/` untouched (REQ-004).
- `capture_snapshot` and `SessionPersistenceSnapshot` gain no fields (REQ-005).

## Security considerations

- N/A: no trust boundary or config change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Persister module (converted + new cases, document 05) | `uv run pytest tests/agent/test_session_persister.py` | Re-entry suffix-only finalize; compressed-shorter finalize; marker recorded only on success (AC-1, AC-2, AC-3) |
| Gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding |

## Completion criteria

- The gate is "rows beyond the recorded boundary exist", only the suffix is finalized, and the marker updates atomically with success (REQ-002, REQ-003, AC-1, AC-2, AC-3).

## Out of Scope

- The accessor rename and delegation (row 1); the repo query (row 2); test conversions and new cases (row 5); the transition docstring (row 4); memrev004's completion-conditioned forwarding.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 3 | Replace `_already_finalized` with the marker + suffix gate, pass only the suffix, record the marker on success per Procedure (REQ-002, REQ-003, REQ-005) | Completed | 20261221-174500 | 20261221-180335 | Changed: `scripts/agent/session_persister.py`; memrev004 completion gate preserved (see Assumptions); executed with documents 01, 04, 05 |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-174500 | 20261221-180335 | Gates Pass; `tests/agent/test_session_persister.py` 46 passed |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-152409
- **Related target files**: `scripts/agent/session_persister.py`
