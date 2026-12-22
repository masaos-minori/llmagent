## Goal
Remove the persistence_boundary field from `TurnState` (`REQ-001`: no ambient field; `REQ-005`: UNK-01 resolved by removal).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 04 to 10: no reader or writer of the field remains afterwards.
- Removing the field also removes the `TYPE_CHECKING` import of `TurnPersistence` if nothing else in the module uses it.

## Design decisions
- Delete the field line and its comment; keep the field order of the other `TurnState` members.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure
- Delete `persistence_boundary: TurnPersistence | None = None` at `scripts/agent/context.py:265`; remove an import that becomes unused.

### Method
- Edit `TurnState` only.

### Details
- `rg "persistence_boundary" scripts` must report only the (rewritten) paragraph of `session_transition.py` if it still names it in prose, otherwise nothing.

### Companion test files
- `tests/agent/test_agent_repl_tool_exec.py`
  - Procedure: Remove the fixture assignment at `:442` and rewrite the prose pin at `:450` to the parameter shape; pass `boundary=` to the calls.
  - Validation: `uv run pytest tests/agent/test_agent_repl_tool_exec.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_agent_repl_tool_exec.py -q` and `uv run python tools/check_module_size.py`.
- mypy, ruff, fast gates.

## Completion criteria
- `TurnState` has no persistence_boundary field; the companion suite passes.

## Out of Scope
- The `session_transition.py` record (`seq` 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the field | Completed | 20261222-170900 | 20261222-171300 | Files: scripts/agent/context.py. The persistence_boundary field and its four-line comment are deleted from TurnState; the TYPE_CHECKING import of TurnPersistence became unused and was removed (procedure Assumptions). rg persistence_boundary scripts now reports only the session_transition.py prose line, which seq 12 rewrites. |
| 2 | Update the companion test | Completed | — | 20261222-171300 | Files: tests/agent/test_agent_repl_tool_exec.py. Fixture assignment replaced by the test-only ctx.boundary handle, the prose pin in _persistence_boundary_mock now names the boundary= parameter, and all three execute_all_tool_calls calls pass boundary=ctx.boundary (48 passed). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-171300 | 20261222-171556 | ruff format/check Pass; check_module_size Pass; targeted run 48 passed on tests/agent/test_agent_repl_tool_exec.py. mypy over scripts/, tests/eventbus and tools stays clean. Remaining field readers/writers live in the test suites seq 12, 20 and 25 update. Full validation deferred to the end of the release unit. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-001` (no ambient field), `REQ-005` (UNK-01 resolved), `REQ-006` (companion suite)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/context.py`, `tests/agent/test_agent_repl_tool_exec.py`
