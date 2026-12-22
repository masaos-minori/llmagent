## Goal
Replace the `TurnBoundaryMissingError` pin with a construction case and pass the boundary to every `execute_turn` call (`REQ-003`; `REQ-006`).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 09.
- `test_adapter_guards.py:71` pinned that the exception never reaches `audit_stage_completed`; the retired-taxonomy note lives in the Plan (UNK-03).

## Design decisions
- The pin test_missing_boundary_raises_protocol_error (`:67-135`) is replaced by `test_execute_turn_requires_a_boundary` (new): calling `execute_turn` without `boundary` raises `TypeError`, and `audit_stage_completed` is not awaited.
- Other tests pass `boundary=MagicMock()` or the module's boundary stub.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`tests/agent/workflow/test_adapter_guards.py`

### Procedure
- Remove the import of TurnBoundaryMissingError (`:23`) and the ctx.turn.persistence_boundary = None line (`:115`).
- Add `boundary=` to each `execute_turn` call in the module (`:65` `:200` `:257` `:316` `:362` and the later ones).

### Method
- Edit `tests/agent/workflow/test_adapter_guards.py` only.

### Details
- The other guard tests keep their assertions.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/workflow/test_adapter_guards.py -q`
- ruff and the fast gates.

## Completion criteria
- No reference to the retired exception remains; the new case passes.

## Out of Scope
- Production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the pin and update the `execute_turn` calls | Completed | 20261222-173500 | 20261222-173900 | Files: tests/agent/workflow/test_adapter_guards.py. The TurnBoundaryMissingError import and the ctx.turn.persistence_boundary = None line are gone; the pin test_missing_boundary_raises_protocol_error is replaced by test_execute_turn_requires_a_boundary (missing boundary= fails at call binding with TypeError, audit_stage_completed never awaited). boundary=_BOUNDARY (module stub with awaitable save) added to the 7 remaining execute_turn calls; the patched _run_execute_stage stub takes *, boundary. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-173900 | 20261222-171556 | ruff format/check Pass. Targeted run: 7 passed on tests/agent/workflow/test_adapter_guards.py. Full validation deferred to the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-003` (construction case), `REQ-006`
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `tests/agent/workflow/test_adapter_guards.py`
