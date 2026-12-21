## Goal

Correct the `session_transition.py` module docstring sentence that defines "turn active" so it matches the post-fix clear semantics (REQ-005: docstring statements about the clear remain accurate).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 2 of `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`. One file is modified: this module, comment-only.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580`: the sentence is the module docstring at `scripts/agent/services/session_transition.py:13` (manually verified; the recorded citation resolves "far" to the idle-check function, so the wording claim is by manual read).
- Overlap candidate judged compatible: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md` targets the same file but only the `_finalize_old_session` docstring (`:147`), a different sentence; no contradiction.

## Design decisions

- Wording-only change; no behavior or `_ensure_idle` change (REQ-002, REQ-005).

## Alternatives considered

- N/A: comment-only row.

## Implementation
### Target file
`scripts/agent/services/session_transition.py`

### Procedure

Rewrite the docstring sentence to state that `current_turn_id` is cleared by the turn-end emit in its `finally` whether or not the audit append is accepted.

### Method

Single-sentence docstring edit; must be made in the same commit as the emitter change (row 1), otherwise the sentence describes the pre-fix behavior.

### Details

- Post-fix sentence, as proposed: "A turn is active while `current_turn_id` is set, cleared by the turn-end emit's `finally` whether or not the audit append is accepted."

## Compatibility considerations

- N/A: comment-only.

## Security considerations

- N/A: comment-only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Gates | `uv run python tools/run_validation_gates.py` | Pass on the changed file (ruff format/check) |
| Existing refusal tests | `uv run pytest tests/agent/services/test_session_transition.py` | Green, unchanged |

## Completion criteria

- The docstring sentence matches the post-fix clear semantics (REQ-005, AC-5).

## Out of Scope

- `_ensure_idle` and all behavior; the emitter change (row 1); the test rows (rows 3, 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Correct the module docstring sentence per Procedure (REQ-005) | Completed | 20261221-155514 | 20261221-155514 | Files changed: `scripts/agent/services/session_transition.py`. Stale check clean; full re-verification confirmed the sentence at `:13` (module docstring). Landed after row 1's emitter change (same plan batch), so the sentence describes post-fix semantics. |
| 3 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-155514 | 20261221-155514 | Gates fast mode Pass (docstring, metadata field policy, ruff format/check on the changed file); existing tests `tests/agent/services/test_session_transition.py` 23 passed. |
| 5 | Documentation update per `docs/00_index.md` task-scope mapping | Completed | 20261221-155514 | 20261221-155514 | N/A: no docs/00_index.md task-scope mapping for `scripts/agent/services/session_transition.py` |
| 6 | Validate documentation | Completed | 20261221-155514 | 20261221-155514 | N/A: no documentation changes to validate |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: `issues/20261221-012931_sessrev001_audit-failure-stuck-turn.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-102818_sessrev001_audit-failure-stuck-turn.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-144742
- **Related target files**: `scripts/agent/services/session_transition.py`
