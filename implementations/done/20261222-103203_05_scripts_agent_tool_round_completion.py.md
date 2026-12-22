## Goal
Make `complete_round` take the turn boundary as a required parameter and drop its assert (`REQ-002`: explicit parameter; `REQ-003`: no assert contract).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- The only caller is `finish` inside `execute_all_tool_calls` (`scripts/agent/tool_runner.py:639`), changed in `seq` 06.
- Required keyword-only `*, boundary: TurnPersistence`, `TYPE_CHECKING` import.

## Design decisions
- Replace `boundary = ctx.turn.persistence_boundary` and the assert with the parameter; `boundary.save_phase_grouped(tool_msgs)` is unchanged.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/tool_round_completion.py`

### Procedure
- Add `*, boundary` after `collect` in the `complete_round` signature (`scripts/agent/tool_round_completion.py:89`); delete the two lines at `:132-133`.

### Method
- Edit `:89` and `:132-133` only.

### Details
- `RoundState` and the merge helpers are untouched.

### Companion test files
- `tests/agent/test_tool_round_completion.py`
  - Procedure: Remove the fixture assignment of the field and pass `boundary=` to every `complete_round` call (5 references to the field).
  - Validation: `uv run pytest tests/agent/test_tool_round_completion.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_round_completion.py -q` after `seq` 06 lands.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, ruff, fast gates.

## Completion criteria
- `complete_round` has no assert and no ambient read; the companion suite passes.

## Out of Scope
- `execute_all_tool_calls` (`seq` 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change `complete_round` to take the boundary and drop the assert | Completed | 20261222-163322 | 20261222-163700 | Files: scripts/agent/tool_round_completion.py. complete_round gained keyword-only boundary; assert and ambient read deleted. Sole production caller tool_runner.py:651 (seq 06). |
| 2 | Update the companion test | Completed | — | 20261222-163700 | Files: tests/agent/test_tool_round_completion.py. All eight complete_round calls pass boundary=; the two fixture field assignments and the atomicity ctx field assignment removed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-163700 | 20261222-171556 | ruff format/check Pass. Targeted run: 12 passed on tests/agent/test_tool_round_completion.py (companion suite green). mypy now reports only caller gaps created by seq 04-05 (adapter 359-360, tool_runner finish); full validation deferred to the end of the release unit per batch mode (Validation plan: after seq 06 lands). End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-002` (explicit parameter), `REQ-003` (no assert)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/tool_round_completion.py`, `tests/agent/test_tool_round_completion.py`
