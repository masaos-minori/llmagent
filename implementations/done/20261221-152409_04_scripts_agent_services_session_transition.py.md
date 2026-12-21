## Goal

Update the `memory_finalized_count` reference in `_finalize_old_session`'s docstring to the marker accessor and boundary semantics (REQ-001); no code change.

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 4 of `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`. One file is modified: this module, one docstring line.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `_finalize_old_session` at `scripts/agent/services/session_transition.py:143-175`, the docstring sentence naming `memory_finalized_count` at `:147`, the persister call at `:162` confirmed. Line numbers corrected in this cycle: the sessrev001 landing shifted this file by one line — at HEAD the method is `:144-176`, the sentence `:148`, the persister call `:163` (shift anticipated by the overlap judgment).
- Citation-checker note: the Plan's `:147` citation was reported under symbol `_already_finalized` — content confirmed by manual read (the docstring line reads "(``memory_finalized_count`` stops the same history being finalized again at exit)").
- Overlap judgment (Plan Assumptions): sessrev001 edits this file's module docstring line 13; judged compatible — comment-only, disjoint lines, either order shifts the other's citation by at most its own edit.
- The `:147` rewrite must name the marker accessor as renamed in row 1 (`memory_finalized_marker`) and the boundary semantics, so it stays consistent once Step 2 lands.

## Design decisions

- Docstring-only change: the finalize path already delegates to `persist_session_memories` (Plan row 4); no behavior change possible here.

## Alternatives considered

- N/A: docstring-only row.

## Implementation
### Target file
`scripts/agent/services/session_transition.py`

### Procedure

Rewrite the `:147` docstring sentence: `memory_finalized_count` -> `memory_finalized_marker`, "stops the same history being finalized again" -> the marker/boundary wording (not finalized again until persisted rows exist beyond the recorded boundary) (REQ-001).

### Method

One sentence; no code change.

### Details

- Land in the same step as the rename (plan Step 3) so the docstring never cites a stale accessor name.

## Compatibility considerations

- Tests mock the persister (`tests/agent/services/test_session_transition.py:95,191,198`); expected unchanged (REQ-007, AC-4).

## Security considerations

- N/A: docstring only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Transition module | `uv run pytest tests/agent/services/test_session_transition.py` | Finalization-order and containment locks pass unchanged |
| Gates | `uv run python tools/run_validation_gates.py` | No finding |

## Completion criteria

- The docstring cites the marker accessor with boundary semantics (REQ-001, AC-4).

## Out of Scope

- The warn-only finalization-failure decision; the retired persist step context (session_transition UNK-03 note); any code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 3 | Update the `:147` docstring reference per Procedure (REQ-001) | Completed | 20261221-174500 | 20261221-180335 | Docstring-only (`:148` at HEAD); same step as row 3 |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-174500 | 20261221-180335 | Gates Pass; `tests/agent/services/test_session_transition.py` green unchanged |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-152409
- **Related target files**: `scripts/agent/services/session_transition.py`
