## Goal
Route every `TurnPersistence` repository write through public `AgentSession` methods (`REQ-004`: no `_message_repo` private reach).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 01: the public methods must exist first.
- The boundary keeps its own captured `self.session_id`; only the call target changes.

## Design decisions
- Replace each `self.session._message_repo.<name>` with `self.session.<name>` using the same arguments, so `_commit_write(expected, written)` keeps receiving the repository's count.
- `_rewrite_with_pre_image_capture` calls `self.session.replace_session_messages(self.session_id, messages)`, not the current-session `replace_messages`.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/turn_persistence.py`

### Procedure
- Edit the eight reaches: `get_valid_roles` (`:142`), `save` (`:179`), `save_many` (`:197`), `save_phase_grouped` (`:216`), `capture_session_image` (`:265`), `replace_session_messages` (`:266`), `restore_session_image` (`:285`), `delete_messages_from` (`:292`).
- Leave the module docstring sentence at `:22` unchanged.

### Method
- Change only the call targets inside `asyncio.to_thread(...)` and the two direct calls; do not touch error handling, compensation, or `_commit_write`.

### Details
- `rg "_message_repo" scripts/agent/turn_persistence.py` must report only the docstring mention at `:22`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_turn_persistence.py tests/agent/test_tool_round_completion.py tests/agent/test_history_compression_consistency.py -q` (the patches on `session._message_repo` keep working through delegation).
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts/agent/turn_persistence.py`, fast gates.

## Completion criteria
- No `_message_repo` attribute access remains in the module.
- Compensation and `_commit_write` behavior is unchanged.

## Out of Scope
- Signature changes of the consumers (`seq` 04 to 10) and the new source-scan test (`seq` 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Route the eight reaches through the public methods | Completed | 20261222-161131 | 20261222-161245 | Step 3b correction: AgentSession.save had to be widened to content: str or None (mypy reported "Argument 3 to to_thread has incompatible type str or None; expected str" once the boundary called the facade). Fallout per rules/workflow-lifecycle.md Plan Amendment Approval Classes: kept behavior, no TurnPersistence signature changed; also recorded in seq 01 row-1 Notes. Files: scripts/agent/turn_persistence.py, scripts/agent/session.py (save content type widened) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162532 | 20261222-162532 | Step 3e passed after the fix: ruff format/check, mypy 707 files, lint-imports 10 kept, bandit, run_validation_gates (all listed gates Pass, 3 gates need a runtime argument). Step 4 targeted run: 126 passed (test_turn_persistence, test_tool_round_completion, test_history_compression_consistency, test_agent_session); no test change here, the scan test lands in seq 03. Row held In Progress for the batch-end full-suite run (batch mode). End-of-batch filtered full suite: pytest rc=0, 20273 passed, 1 skipped (156 deselected of 20430 collected) at 20261222-161554; coverage measured at the release-unit end diff-cover run. |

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
- **Requirement ID**: `REQ-004` (no private reach)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/turn_persistence.py`
