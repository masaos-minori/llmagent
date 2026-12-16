## Goal

- Replace `tests/agent/test_turn_persistence.py`'s `_SCHEMA_SQL` literal, `_write_lock`, and `_FakeSQLiteHelper` with the shared fault-injecting shape (REQ-003, REQ-004), keeping the module importable by `tests/agent/test_orchestrator.py` until Phase 6 removes that sibling import (REQ-005).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_SCHEMA_SQL = """` spans `:45-61`; `_write_lock = threading.Lock()` is at `:63` with `import threading` at `:26`; the fake spans `:66-132` (`_initialized_conns` `:74`, `_guard` `:80-83`, auto-init block `:93-97`); manual executescript sites are `:147` and `:539`; the suite collects 27 tests.
- `tests/agent/test_orchestrator.py:47-51` imports `_SCHEMA_SQL`, `_FakeSQLiteHelper`, and `_write_lock` from this module until Phase 6; `tests/agent/test_orchestrator.py:3953` subclasses the imported fake and references `_FakeSQLiteHelper._initialized_conns` through the imported name - all three names must therefore remain importable from this module between Phase 5 and Phase 6.
- The `assert "DatabaseError" in text` style assertion at `:844` checks the exception type name in captured text, not the injected message string, so the shared guard message change is invisible here.

## Design decisions

- In the fault-group commit, replace the three module-level definitions with shared-name aliases: `_SCHEMA_SQL = session_ddl()`, `from tests.agent._session_test_store import FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper`, and `from tests.agent._session_test_store import write_lock as _write_lock` with a `# noqa: F401` comment marking the re-export as the orchestrator bridge (removed in Phase 6; REQ-005). This keeps `tests/agent/test_orchestrator.py` collectible at the Phase 5 gate the Plan's step 5 requires.
- The alias form keeps every use site (`_make` factories, `fake._state = state` installs, `fail_next` wiring) byte-identical (AC-3).

## Alternatives considered

- Deleting `_write_lock` outright in Phase 5: rejected - the orchestrator sibling import at `:50` would raise at collection time before Phase 6 can repoint it, breaking step 5's own gate (Plan step 5).
- Reordering Phase 6 before Phase 5: rejected - the Plan's commit structure (REQ-009) gates the import removal on the shared names having landed, and re-ordering would couple two units' reverts.

## Implementation

### Target file
`tests/agent/test_turn_persistence.py`

### Procedure

1. In the fault-injecting-group commit (Plan Phase 5): delete the `_SCHEMA_SQL` literal (`:45-61`) and bind `_SCHEMA_SQL = session_ddl()`; delete `class _FakeSQLiteHelper` (`:66-132`) and `_write_lock` (`:63`); add the shared alias imports (including the temporary `# noqa: F401` `_write_lock` re-export); drop `import threading` (`:26`) once nothing else in the module uses it.
2. Run `uv run pytest tests/agent/test_turn_persistence.py tests/agent/test_session_message_repo.py -q` at their baseline counts, then `uv run pytest tests/agent/test_orchestrator.py -q` at its baseline (Plan step 5 runs both suites plus the orchestrator at this point).
3. In the private-import-removal commit (Plan Phase 6, executed in the `test_orchestrator.py` document): delete the `# noqa: F401` `_write_lock` re-export from this module once the orchestrator imports the shared `write_lock` directly.

### Method

- Two commits touch this file: the group consolidation (definitions replaced by aliases) and the Phase 6 re-export deletion; every test body stays byte-identical.

### Details

- The deleted fake's auto-init used `executescript(_SCHEMA_SQL)` at `:96`; the shared core runs `executescript(session_ddl())` - identical strings by the guard test (REQ-006).
- The module keeps its own `state` dict installs (`fake._state = state`); the shared fault shape's `_state` starts `None` exactly as `:77` did, so `_make` wiring is unchanged.
- The `_guard` message changes from `injected turn-persistence failure` to the shared class's copy of the same string - no textual change for this module (Plan shared-module document, message choice).

## Compatibility considerations

- The orchestrator stays green across Phases 5 and 6 through the alias bridge (step 5 gate, AC-4).
- `created_at` round-trip tests at `:395-418` compare values written and read back in the same schema, so the `strftime` default switch does not affect them (REQ-007 verification).

## Security considerations

- Failure-injection semantics are preserved byte-for-byte except the class location; the atomicity tests keep exercising the same `sqlite3.DatabaseError` path.

## Rollback considerations

- The group commit reverts with the fault-injecting unit (Plan Release unit 2); the Phase 6 bridge deletion reverts with the private-import unit (Plan Release unit 3).

## Validation plan

- `uv run pytest tests/agent/test_turn_persistence.py -q` stays at its step-1 baseline (AC-5).
- `rg -n "CREATE TABLE IF NOT EXISTS sessions" tests/agent/test_turn_persistence.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_turn_persistence.py` report no match after step 1 (AC-2, AC-3).
- `rg -n "_write_lock" tests/agent/test_turn_persistence.py` reports only the temporary bridge line until step 3 deletes it, then nothing.
- `uv run pytest tests/agent/test_orchestrator.py -q` green at this phase boundary (Plan step 5).

## Completion criteria

- The file binds the shared names, keeps the orchestrator import surface alive until Phase 6, and contains no DDL text, fake class, or lock definition (REQ-003 to REQ-005; AC-2 to AC-5).

## Out of Scope

- the orchestrator's own import rewrite (its document), the shared class bodies (the shared-module document), and `begin_immediate` fidelity work (`UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the literal, lock, and fake with shared aliases keeping the orchestrator bridge | Completed | — | 2026-12-16 | REQ-003, REQ-004; Plan step 5 |
| 2 | Run the fault-group suites and the orchestrator suite at baselines | Completed | — | 2026-12-16 | 27/79+orchestrator 147 passed; commit 27a95de3e |
| 3 | Delete the temporary _write_lock re-export after Phase 6 repoints the orchestrator | Completed | — | 2026-12-16 | REQ-005; AC-4 |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-005
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/test_turn_persistence.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: literal `:45-61`, `_write_lock` `:63`, fake `:66-132` (`_guard` `:80-83`, auto-init `:93-97`), executescript sites `:147`/`:539` and the orchestrator bridge imports all matched; suite baseline 27.
- Landed in commit 27a95de3e (Phase 5): literal replaced by `_SCHEMA_SQL = session_ddl()`, fake and `_write_lock` deleted, shared fault alias plus temporary `write_lock as _write_lock  # noqa: F401` bridge added. Deviation from step 1's conditional: `import threading` was kept - the module uses `threading.get_ident`/`Event`/`Thread` in thread tests at `:561-612` - the condition 'once nothing else uses it' is not met. Guard message unified to `injected turn-persistence failure`; `test_turn_persistence.py:843`'s assertion still matches. Step 3 landed in commit 9b68728d8: the bridge re-export deleted after the orchestrator repointed.
- Gates: 27 + message_repo 79 + orchestrator 147 passed after each of the two commits; `rg "class _FakeSQLiteHelper"` and the `sessions` DDL grep 0 matches; all-Pass full gate run.
