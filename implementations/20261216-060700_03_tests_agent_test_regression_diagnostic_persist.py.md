## Goal

- Delete the second facade-calling suite the Issue's search missed: remove `TestSaveDiagnosticRoutesToDiagnosticsTable` (`tests/agent/test_regression_diagnostic_persist.py:154-213`, two tests) and the module docstring bullet naming `AgentSession.save_diagnostic()` (`:8`) (REQ-005).

## Scope

**Release unit**: facade deletion with its test replacement

## Assumptions

- Verified at HEAD 146f02001 (213 lines, 6 tests): the class starts at `:154` (tests at `:155` and `:184`); it runs `AgentSession` against a `_FakeSQLiteHelper` with the patch trio `agent.session.SQLiteHelper`, `agent.session_message_repo.SQLiteHelper`, `agent.diagnostic_store.SQLiteHelper` at `:171-173`; `save_diagnostic` calls at `:177` and `:206`; the class runs to EOF `:213`.
- The surviving coverage is `TestDiagnosticCrossSessionIsolation` (`:79-131`) and `TestDiagnosticNullSessionId` (`:133-151`) - the Plan cites the region as `:79-151` - plus the `_FakeSQLiteHelper` fixture (`:46`); all stay byte-identical (REQ-005).
- The module docstring bullets at `:6-7` (fetch isolation, `session_id=None` storage) stay; only the `:8` bullet naming the facade is removed.
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 combines phases 2 and 3 (production deletion plus the facade-test replacement) so the suite is green at every commit; commit 2 (phase 4) is the doc edit. Phase 1 is the baseline capture plus the REQ-003 stop-condition scan, phase 5 the gate run.
- Verified at HEAD 146f02001: no commits between evidence revision e18fd3440 and HEAD touch the four target files, the sole production `AgentSession` construction site is `scripts/agent/context.py:431` (no `diagnostics_cfg`), and the three live `DiagnosticStore` sites (`scripts/agent/orchestrator.py:91`, `scripts/agent/repl.py:83`, `scripts/agent/services/session_transition.py:97`) are absent from this Plan's diff.

## Design decisions

- Deletion without replacement in this file: the surviving two classes already own the `session_diagnostics` routing and null-session properties the deleted class pinned (Plan Design decision 2).

## Alternatives considered

- Re-home the two routing tests onto `DiagnosticStore.save` directly: rejected - they would duplicate the surviving classes' assertions for a deleted method (Plan Design decision 2 alternatives).

## Implementation

### Target file
`tests/agent/test_regression_diagnostic_persist.py`

### Procedure

1. In commit 1 (Plan phase 3): delete the whole class (`:154-213`) and the `:8` docstring bullet; no import edits are needed unless ruff flags a then-unused import.

### Method

- Delete one class plus one docstring bullet; net -2 tests in this file.

### Details

- Baseline: 6 at HEAD, 4 after this Plan (AC-4); re-capture at Plan step 1.
- The class-local `_SESSIONS_SCHEMA` block (`:161-167`) and its fixture usage disappear with the class; `_FakeSQLiteHelper` stays because the surviving classes use it.

## Compatibility considerations

- This file is also touched by the `sessrev013` procedure (pass 20261216-044110, schema repoint); this Plan lands after it and edits only the class region and docstring bullet (different lines, same file - Plan Assumptions records the sequencing).

## Security considerations

- Test changes only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `uv run pytest tests/agent/test_regression_diagnostic_persist.py -q`: 4 collected (execution-time baseline - 2), all pass (AC-4).
- `rg "save_diagnostic" scripts/ tests/`: no match after commit 1 (AC-1).

## Completion criteria

- The file covers only the live store properties; no test calls the deleted facade (REQ-005; AC-4).

## Out of Scope

- `TestDiagnosticCrossSessionIsolation`, `TestDiagnosticNullSessionId`, `_FakeSQLiteHelper`, and the `sessrev013` schema repoints already landed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete TestSaveDiagnosticRoutesToDiagnosticsTable and the docstring bullet in commit 1 | Pending | — | — | REQ-005; commit 1; Plan step 3 |
| 2 | Run the module at 4 collected and confirm the surviving classes are unchanged | Pending | — | — | AC-4 |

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
- **Source issue**: issues/20261214-111825_sessrev001_remove-save-diagnostic-facade.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-183513_sessrev001_remove-save-diagnostic-facade.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-060700
- **Related target files**: `tests/agent/test_regression_diagnostic_persist.py`
