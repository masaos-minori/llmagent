## Goal
Make `append_user_message` and `handle_history_compression` take the turn boundary as a required parameter and drop their asserts (`REQ-002`: explicit parameter; `REQ-003`: no assert contract).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- The only production caller of both is the adapter prepare stage (`scripts/agent/workflow_engine_adapter.py:347-348`), changed in `seq` 09.
- Parameter form (Plan UNK-04): required keyword-only `*, boundary: TurnPersistence`, typed through a `TYPE_CHECKING` import.

## Design decisions
- Both methods use the parameter in place of `ctx.turn.persistence_boundary`; the null check disappears because the signature requires the value.
- No new runtime import edge: `TurnPersistence` is imported under `TYPE_CHECKING`.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
- Change `append_user_message(self, line)` to `append_user_message(self, line, *, boundary)` and use `boundary.save("user", line)`; delete the assert.
- Change `handle_history_compression(self)` to `handle_history_compression(self, *, boundary)` and use `boundary.replace_messages(ctx.conv.history)`; delete the assert.

### Method
- Edit `scripts/agent/conversation_state_manager.py:126` `:150-151` and `:308` `:330-332`.

### Details
- The unrelated `ctx` reads in both methods stay as they are.

### Companion test files
- `tests/agent/test_history_compression_consistency.py`
  - Procedure: Replace the `SimpleNamespace(persistence_boundary=...)` fixtures (`:256` `:296` `:382` `:464`) by passing the boundary object as `boundary=` to `handle_history_compression`.
  - Validation: `uv run pytest tests/agent/test_history_compression_consistency.py -q`.
- `tests/agent/test_resource_shutdown_coordinator.py`
  - Procedure: Remove the fixture assignment at `:107` and pass the boundary to the `append_user_message` call.
  - Validation: `uv run pytest tests/agent/test_resource_shutdown_coordinator.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_history_compression_consistency.py tests/agent/test_resource_shutdown_coordinator.py -q` after `seq` 09 lands (the release unit validates as a whole).
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, ruff, fast gates.

## Completion criteria
- Neither method reads `ctx.turn.persistence_boundary` or asserts on it.
- Both companion suites pass with the parameter.

## Out of Scope
- The adapter caller (`seq` 09); replrev005's compression ownership split.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change both methods to take the boundary and drop the asserts | Completed | 20261222-163027 | 20261222-163400 | Files: scripts/agent/conversation_state_manager.py. Step 3b re-verify: caller lines moved (adapter calls at :359-360, not :347-348); assertion blocks carry noqa comments that the procedure did not quote; both removed as planned. |
| 2 | Update the two companion tests | Completed | — | 20261222-163400 | Files: tests/agent/test_history_compression_consistency.py, tests/agent/test_resource_shutdown_coordinator.py. Call sites at 306/394/471/587 and 89 now pass boundary=; SimpleNamespace turn stubs dropped. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-163400 | 20261222-171556 | ruff format/check Pass on the three changed files. mypy reports only the expected caller gap (workflow_engine_adapter.py:359-360, fixed by seq 09); full validation (mypy, companion suites, gates, full suite, diff-cover) is deferred to the end of the release unit per batch mode and this procedure Validation plan (after seq 09 lands). End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Requirement ID**: `REQ-002` (explicit parameter), `REQ-003` (no assert), `REQ-006` (companion suites)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_resource_shutdown_coordinator.py`
