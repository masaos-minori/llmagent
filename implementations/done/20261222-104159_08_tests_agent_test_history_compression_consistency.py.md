## Goal
Pin the compact-path behavior against a real database: failure compensation, degradation, degraded refusal, and the lock-guarded swap (`REQ-002`; `REQ-004`; `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 06 and `seq` 07.
- Sequencing: written against the post-replrev004 fixture shapes (`_compression_ctx` no longer carries an ambient boundary); re-read the cited lines when implementing.
- The turn-path failure test at `:336-405` is the shape to mirror (real session via `session_and_conn`, patched `SessionMessageRepository.replace_messages`).

## Design decisions
- Drive `_ContextMixin._cmd_compact` through `_compression_ctx(session, history, force=True)` with `mixin._out = MagicMock()`, as the existing compact pin does.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-03, UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`tests/agent/test_history_compression_consistency.py`

### Procedure
- Add `test_compact_failure_restores_rows_floor_and_memory` (new): patch `SessionMessageRepository.replace_messages` to raise `sqlite3.OperationalError`; assert `_out.write_error` received a `Compression failed` message, the row count and `undo_floor_message_id` equal their pre-compact values, and `ctx.conv.history` and `ctx.conv.undo_floor` equal the pre-compact values.
- Add `test_compact_failed_compensation_degrades_the_session` (new): also make the compensation write fail; assert `session.is_degraded` is true and the failure is reported.
- Add `test_compact_refuses_a_degraded_session` (new): call `session.mark_degraded()` first; assert `force_compress` was not awaited and `write_error` named the degraded session.
- Add `test_compact_keeps_rows_appended_during_force_compress` (new): a `force_compress` side effect appends a message to `ctx.conv.history`; assert it is present after the swap (mirror `test_append_during_compression_survives_swap` `:563`).

### Method
- Append the four tests after `test_compact_path_sets_undo_floor_to_snapshot_length` (`:316-331`); keep both undo-floor pins unchanged.

### Details
- No production code is touched.

## Compatibility considerations
N/A: no behavior of a successful turn or a successful `/compact` changes; only `/compact` failure handling and its in-memory swap change, as recorded in the Plan.

## Security considerations
N/A: no input, path, or trust boundary changes; compensation and audit behavior of the boundary stay unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_history_compression_consistency.py -q`
- ruff and the fast gates.

## Completion criteria
- The four cases pass, the first fails on the pre-change command path, and both undo-floor pins stay green.

## Out of Scope
- Production code; other suites.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four compact-path cases | Completed | 20261222-165425 | 20261222-165425 |  |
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
- **Requirement ID**: `REQ-002` (failure and degradation), `REQ-004` (swap), `REQ-006` (pins stay)
- **Source issue**: issues/20261221-010542_replrev005_compressed-history-owner-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101918_replrev005_compressed-history-owner-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104159
- **Related target files**: `tests/agent/test_history_compression_consistency.py`
