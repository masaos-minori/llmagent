## Goal
Rewrite the UNK-01 paragraph of the module docstring to the resolved state: the ambient field is gone, a turn is active while `current_turn_id` is set or a workflow runs (`REQ-005`: UNK-01 resolved in source).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 11.
- The paragraph was reworded by commit 364714fa7 (the turn id is cleared in the `finally` of the turn-end emit); the new text keeps that statement.

## Design decisions
- Keep the idle-check rule and drop the sentence about the never-cleared field and the `(UNK-01)` open-question label.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/services/session_transition.py`

### Procedure
- Edit the `Idle check` paragraph at `scripts/agent/services/session_transition.py:11-15`.

### Method
- Docstring only.

### Details
- Do not change the `Finalization (UNK-02)` and `UNK-03` paragraphs.

### Companion test files
- `tests/agent/services/test_session_transition.py`
  - Procedure: Remove test_a_stale_persistence_boundary_does_not_block (`:360-369`), which sets the removed field; the neighboring `current_turn_id` tests already cover the idle check.
  - Validation: `uv run pytest tests/agent/services/test_session_transition.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/services/test_session_transition.py -q`; ruff and the docstring gate `uv run python tools/check_docstrings.py`.

## Completion criteria
- The docstring states the resolved rule without the open question; no test sets the removed field.

## Out of Scope
- Any behavior change of the transition guard.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the paragraph | Completed | 20261222-171400 | 20261222-171600 | Files: scripts/agent/services/session_transition.py. Idle check paragraph rewritten to the resolved state (UNK-01, resolved: no ambient field is consulted; active means current_turn_id set or a workflow runs). Finalization UNK-02/UNK-03 paragraphs unchanged. |
| 2 | Remove the stale-field test | Completed | — | 20261222-171600 | Files: tests/agent/services/test_session_transition.py. test_a_stale_persistence_boundary_does_not_block removed (it set the removed field); the neighboring current_turn_id and running-workflow tests still cover the idle check. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-171600 | 20261222-171556 | ruff format/check Pass. Targeted run: 24 passed on tests/agent/services/test_session_transition.py. check_docstrings Pass (no new violations). Full validation deferred to the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-005` (UNK-01 resolved), `REQ-006` (companion suite)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/services/session_transition.py`, `tests/agent/services/test_session_transition.py`
