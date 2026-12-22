## Goal
Make `handle_history_compression` commit through `commit_compressed_history` instead of repeating the write-then-undo-floor sequence (`REQ-001`: one helper; `REQ-004`: swap stays with the manager).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 01.
- Sequencing: replrev004 lands first, so `handle_history_compression` already receives the boundary as a keyword parameter; before it, the boundary is read from the ambient field. Use whichever name the method has at implementation time and re-read the cited lines.

## Design decisions
- Replace the two statements `await boundary.replace_messages(ctx.conv.history)` and `ctx.conv.undo_floor = len(ctx.conv.history)` (and their comment) with `await commit_compressed_history(boundary, ctx.conv, ctx.conv.history)`.
- The `swap_history` call and the `compressed_count > 0` trigger stay unchanged.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-03, UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
- Edit `scripts/agent/conversation_state_manager.py:330-341`; import `commit_compressed_history` from `agent.turn_persistence`.

### Method
- The new runtime import must not create a cycle (`agent.turn_persistence` imports neither this module nor `agent.commands`); if one appears, stop and report instead of moving the import into the function.

### Details
- Keep the explanatory comment that the undo boundary is the end of the new snapshot, now on the helper call.

## Compatibility considerations
N/A: no behavior of a successful turn or a successful `/compact` changes; only `/compact` failure handling and its in-memory swap change, as recorded in the Plan.

## Security considerations
N/A: no input, path, or trust boundary changes; compensation and audit behavior of the boundary stay unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_history_compression_consistency.py tests/agent/test_orchestrator.py -q` (the manager pins and the stand-in boundaries that provide `replace_messages`).
- mypy, ruff, fast gates.

## Completion criteria
- The manager no longer sets `undo_floor` itself; both undo-floor pins stay green.

## Out of Scope
- The command path (`seq` 07); the persist trigger condition.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the commit to the helper call | Completed | 20261222-165424 | 20261222-165424 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-165424 | 20261222-165424 | gates pass; mypy clean; lint-imports 10 kept; tests/agent 5969 passed; diff-cover 100% on changed scripts |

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
- **Requirement ID**: `REQ-001` (one helper), `REQ-004` (swap stays), `REQ-006` (undo floor unchanged)
- **Source issue**: issues/20261221-010542_replrev005_compressed-history-owner-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101918_replrev005_compressed-history-owner-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104159
- **Related target files**: `scripts/agent/conversation_state_manager.py`
