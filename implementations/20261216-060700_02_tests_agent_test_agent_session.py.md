## Goal

- Replace the facade coverage with an absence guard: delete `TestSaveDiagnosticIsolation` (`tests/agent/test_agent_session.py:868-900`, two `MagicMock`-based tests) and add `test_save_diagnostic_absent_from_facade` (new) beside `test_delete_last_turn_absent_from_facade` (`:863-865`) in its style (REQ-004).

## Scope

**Release unit**: facade deletion with its test replacement

## Assumptions

- Verified at HEAD 146f02001 (944 lines, 68 tests): the precedent guard is `:863-865` (`assert not hasattr(AgentSession, "delete_last_turn")` with a one-line comment); `TestSaveDiagnosticIsolation` spans `:868-900` (tests at `:871` and `:885`; `diag_mock = MagicMock()` at `:877` and `:891`; `session._diagnostic_store = diag_mock` at `:878` and `:892`; `save_diagnostic` calls at `:879` and `:893`); the next section comment (`# ── turn_boundary()`) starts at `:903`.
- The guard test goes inside the same class-region slot the deleted class occupied, immediately after the `delete_last_turn` guard, so the two absence guards sit together.
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 combines phases 2 and 3 (production deletion plus the facade-test replacement) so the suite is green at every commit; commit 2 (phase 4) is the doc edit. Phase 1 is the baseline capture plus the REQ-003 stop-condition scan, phase 5 the gate run.
- Verified at HEAD 146f02001: no commits between evidence revision e18fd3440 and HEAD touch the four target files, the sole production `AgentSession` construction site is `scripts/agent/context.py:431` (no `diagnostics_cfg`), and the three live `DiagnosticStore` sites (`scripts/agent/orchestrator.py:91`, `scripts/agent/repl.py:83`, `scripts/agent/services/session_transition.py:97`) are absent from this Plan's diff.

## Design decisions

- Absence guard, not behavior re-pin (Plan Design decision 2): the isolation property is owned by the `DiagnosticStore`/`LLMTurnRunner` suites and the surviving regression file; the guard only prevents silent resurrection of the method.
- Every other test in the file stays byte-identical (REQ-004).

## Alternatives considered

- Move the routing assertions into a `DiagnosticStore`-level test: rejected - that would test the facade's contract after the facade is deleted (Plan Design decision 2).

## Implementation

### Target file
`tests/agent/test_agent_session.py`

### Procedure

1. In commit 1 (Plan phase 3): delete the whole `TestSaveDiagnosticIsolation` class (`:868-900`) and add `test_save_diagnostic_absent_from_facade` (new) asserting `not hasattr(AgentSession, "save_diagnostic")` with a comment in the precedent's wording.

### Method

- Delete one class, add one guard test; net -1 test in this file.

### Details

- Baseline: 68 at HEAD `e18fd3440`, 67 at HEAD-relative execution (-2 deleted, +1 guard); re-capture at Plan step 1 after the predecessor passes land.

## Compatibility considerations

- The `patch("agent.session.SQLiteHelper")` convention users elsewhere in the file are untouched (Constraints bullet 3).

## Security considerations

- Test changes only.

## Rollback considerations

- Commit 1 reverts as one unit; reverting only this file would restore calls to a deleted method.

## Validation plan

- `uv run pytest tests/agent/test_agent_session.py -q`: execution-time baseline - 1 test, all pass (AC-4).
- `git diff` shows the deleted class and the added guard only (REQ-004).

## Completion criteria

- No test in the file references `save_diagnostic`, and the guard fails loudly if the method is ever reintroduced without a plan (REQ-004; AC-4).

## Out of Scope

- every other test class in the file, the fixtures, and the regression-persist file (sibling procedure).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete TestSaveDiagnosticIsolation and add the absence guard in commit 1 | Pending | — | — | REQ-004; commit 1; Plan step 3 |
| 2 | Run the module at baseline - 1 and confirm byte-identical siblings | Pending | — | — | AC-4 |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261214-111825_sessrev001_remove-save-diagnostic-facade.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-183513_sessrev001_remove-save-diagnostic-facade.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-060700
- **Related target files**: `tests/agent/test_agent_session.py`
