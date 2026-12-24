# Remove the /undo and /history slash commands

## Priority
Medium

## Summary
Remove the `/history` and `/undo` slash commands, the code that only they use, and their documentation, without changing the persisted session schema.

## Background
The repository owner requested the removal of both commands.

- `Explicit in code`: both commands are defined in `scripts/agent/commands/command_defs_list.py` and handled in `scripts/agent/commands/cmd_context.py`.
- `Explicit in code`: `/undo` delegates to `scripts/agent/services/undo_service.py`, and `sessions.undo_floor_message_id` records the compression boundary that gates it.

## Problem
Removing only the two command definitions would leave the undo service, the repository operations, and the boundary bookkeeping without a user.

## Reason for Change
The repository owner no longer wants these commands in the CLI contract.

## Implementation Intent
Follow these steps in order.

- Step 0, before any code change: revise the Plan `plans/20261224-230139_ctxasm001_agent-context-assembly-reduction.md`, whose `REQ-003` requires `/undo` behaviour. Commit the changes that are uncommitted in the working tree.
- Step 1: remove `/history`. This step is independent and can be committed alone.
- Step 2: remove the `/undo` command and its service.
- Step 3: remove the `undo_floor` bookkeeping. Commit Steps 2 and 3 together.
- Step 4: update the tests.
- Step 5: update the documentation and the related work items.
- Step 6: regenerate the manifests and validate.

## Target Files or Areas
- `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_context.py`
- `scripts/agent/services/undo_service.py`, `scripts/agent/services/models.py`
- `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`
- `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/context.py`
- `scripts/agent/services/session_restore.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`
- `tests/agent/`, `tests/agent/commands/`
- `docs/23_agent/`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/90_deployment/deployment_01_deployment.md`
- `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `registry/manifests/`

## Required Changes
- Remove both `CommandDef` entries, `_cmd_history`, `_cmd_undo`, and `CONTEXT_PREVIEW_LENGTH`.
- Delete `scripts/agent/services/undo_service.py`, `UndoResult`, and `DeletedRow`.
- Remove `AgentSession.undo_last_turn` and `SessionMessageRepository.undo_deleted_rows`.
- Stop reading and writing the undo boundary; remove `count_messages_up_to` if the boundary is its only use.
- Keep `delete_messages_from`, which compensation of a failed turn uses (`scripts/agent/turn_persistence.py`).
- Delete or rewrite the tests that pin undo behaviour. Inspect `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`, and `tests/agent/test_history_compression_consistency.py` first, so that checks of other behaviour are kept.
- Add `/undo` and `/history` to the removed-command tests.
- Update `agent_03_01`, `agent_04_01`, `agent_04_02`, `agent_07_03`, `agent_07_07`, `agent_09_01`, `agent_09_02`, the DB schema reference, and the deployment document.
- Update the Out of Scope item of ADR-021 that names `/undo`, following the ADR Change Protocol, and the recommended action of `AGENT-014`.
- Close `issues/20261224-211808_sess003_undo-reload-restore-repair.md` and `issues/20261224-211809_sess004_compression-undo-boundary.md` as obsolete, and remove the undo wording from `issues/20261224-211815_ltm003_compression-preserves-original-messages.md`.
- Regenerate the manifests with `uv run python tools/generate_reference_table.py --manifests`.

## Constraints
- Keep the `sessions.undo_floor_message_id` column, unused, until another schema change requires recreating `session.sqlite`. Recreating it loses all stored sessions and Episodic Memory (ADR-020 DD-09).
- Add no compatibility alias. A removed command is reported as an unknown command.
- Compensation of a failed turn and `/session load` keep their current behaviour.

## Acceptance Criteria
- `/undo` and `/history` are reported as unknown commands and appear in neither `/help` nor completion.
- A search of `scripts/` for `undo` finds only the retained schema column and code that names it for that reason.
- Sessions stored before the change load with the existing schema.
- Tests of turn compensation and session loading pass.
- The documentation no longer describes either command.

## Testing Expectations
The agent, DB, and tools test packages pass, `uv run lint-imports` passes, and `uv run python tools/run_validation_gates.py` reports no failure.

## Documentation Impact
Remove both commands from the CLI contract. State that `/session export` shows the conversation history and that no command removes a single turn. State that the boundary column is retained and unused.

## Out of Scope
- Removing the database column or changing the session schema.
- Adding a replacement command.
- Implementing ADR-021.

## Dependencies
- `plans/20261224-230139_ctxasm001_agent-context-assembly-reduction.md` must be revised first.
- The changes uncommitted on 2026-12-24, including the command argument validation and the generated `/help`, must be committed first.

## Unresolved Questions
- Needs confirmation: retaining the column is the proposed default; the repository owner has not explicitly confirmed it.
- Needs confirmation: the loss of single-turn removal is accepted. `/clear` discards the whole in-memory conversation and is not an equivalent.

## AI Implementation Instruction
Do not start before the dependencies are met. Search for every consumer before removing a symbol, and do not change the persisted schema.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-231222
- **Related target files**: `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/services/undo_service.py`, `scripts/agent/services/models.py`, `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/context.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`
