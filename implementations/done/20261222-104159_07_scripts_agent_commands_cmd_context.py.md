## Goal
Give `/compact` the turn path's commit behavior: refuse a degraded session, build the boundary before compressing, swap through `swap_history`, commit through the shared helper, and report a failed commit (`REQ-001`; `REQ-002`; `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 01 and `seq` 05.
- Order matters (Plan Background): the boundary is built before `force_compress`, so compensation restores the pre-compress history.
- The persist trigger `compressed_count > 0 or summary_added or is_fallback` stays as it is (Plan UNK-02).

## Design decisions
- Sequence: refuse when `ctx.session.is_degraded`; `boundary = await ctx.session.turn_boundary(ctx.conv)`; `base = ctx.conv.history`; `new_history, result = await hist_mgr.force_compress(base)`; `await ctx.conv.swap_history(new_history, base, len(base))`; when the trigger holds, `await commit_compressed_history(boundary, ctx.conv, ctx.conv.history)`.
- `HistoryCompressionError` keeps its message; `ConversationPersistenceError` is reported with `write_error(f"Compression failed: {e}")`; a degraded session gets `write_error("Compression refused: session is degraded")` before any compress.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-03, UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/commands/cmd_context.py`

### Procedure
- Replace the compress and commit block of `_cmd_compact` (`scripts/agent/commands/cmd_context.py:222-237`) as above; delete the `ctx.session.replace_messages(...)` call, the direct `ctx.conv.history, result = ...` assignment, the `undo_floor` assignment, and the "mirrors the manager path" comment.
- Import `ConversationPersistenceError` and `commit_compressed_history` from `agent.turn_persistence`.

### Method
- Keep the two early returns (`History manager not available.` and `Nothing to compact`) before the boundary is built, so no snapshot is taken when nothing will be compressed.

### Details
- `rg "replace_messages\(" scripts/agent/commands` must report nothing, and `rg "conv.history =" scripts/agent/commands/cmd_context.py` must report nothing.

## Compatibility considerations
N/A: no behavior of a successful turn or a successful `/compact` changes; only `/compact` failure handling and its in-memory swap change, as recorded in the Plan.

## Security considerations
N/A: no input, path, or trust boundary changes; compensation and audit behavior of the boundary stay unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_history_compression_consistency.py tests/agent/commands -q` (the registry owner pin at `test_command_registry_consistency.py:222` stays valid).
- mypy, ruff, fast gates; diff-scoped coverage `--fail-under=90`.

## Completion criteria
- `/compact` commits through the helper, swaps through `swap_history`, and reports a failed commit or a degraded session; the success pins stay green.

## Out of Scope
- The trigger condition, the compression algorithm, and removing the now unused `AgentSession.replace_messages` wrapper.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the compress and commit sequence of `_cmd_compact` | Completed | 20261222-165425 | 20261222-165425 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-165425 | 20261222-165425 | gates pass; mypy clean; lint-imports 10 kept; tests/agent 5969 passed; diff-cover 100% on changed scripts |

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
- **Requirement ID**: `REQ-001` (one helper), `REQ-002` (failure behavior), `REQ-004` (swap through `swap_history`)
- **Source issue**: issues/20261221-010542_replrev005_compressed-history-owner-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101918_replrev005_compressed-history-owner-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104159
- **Related target files**: `scripts/agent/commands/cmd_context.py`
