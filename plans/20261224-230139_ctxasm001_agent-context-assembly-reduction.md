## Goal
- Implement ADR-021: the stored conversation is never rewritten by compression or reduction, one function builds every LLM payload, and the payload is reduced in stages before a turn would be refused.

## Priority
High

## Scope
- **In-Scope**: reduction state and assembly function; append-only compression; reduction stages with watermarks; token limits; memory extraction before coverage; assembly report; tests and documents; closing AGENT-014.
- **Out-of-Scope**: database schema changes; tool group selection; memory ranking; retention periods; going back with `/undo` into the summarized range.
- **Dependencies**: the working-tree changes uncommitted on 2026-12-24 must be committed before implementation starts. The open issues on preserving original messages (ltm003) and on the compression undo boundary (sess004) overlap this Plan and should be reconciled with it, not implemented separately.

## Background
ADR-021 was accepted on 2026-12-24. Request-level token measurement, the chat template rendering, and the refused-turn rollback already exist in the working tree.

## Problem
Compression deletes the session's rows; the send point removes nothing; compression runs only at turn entry; history and tool results are limited in characters.

## Reason for Change
Turns are refused while reducible content remains, and compressed messages are lost.

## Implementation Intent
Keep the full record in `ConversationState.history` and the database. Hold what has been reduced in a small reduction state. Build each payload from both with a pure function (tokenizer calls only). Summary creation is a separate step that runs before assembly.

## Requirements
- `REQ-001`: One assembly function builds messages and tools for every LLM call, in the order of ADR-021 DD-03, with no side effect other than tokenizer calls.
- `REQ-002`: Compression and reduction delete and rewrite no stored message. The summary and reduction state are appended as `system` rows without a schema change and survive session load and switch.
- `REQ-003`: `/undo` cannot go back into the summarized range, removes no summary or state row, and the turn that triggered compression stays undoable. A failed turn restores the previous state and floor.
- `REQ-004`: The stages of ADR-021 DD-06 run between the high and low watermarks, before every LLM call, monotonically, without touching content protected by ADR-021 DD-07.
- `REQ-005`: Budgets and tool result caps are in tokens; the retired character and message-count keys are removed; low watermark below high is validated at startup.
- `REQ-006`: There is one current summary with the headings of ADR-021 DD-12, built from the previous summary and newly covered turns including tool names and arguments; memories are extracted from those turns before they are covered.
- `REQ-007`: Each assembly reports tokens per section and removals per stage without content; `/context` shows it; a large difference from the server's prompt token count is logged.
- `REQ-008`: Documents, manifests, ADR-021 Verification, and AGENT-014 match the implementation.
- `REQ-009`: Invariants INV-01 to INV-06 of ADR-021 and each new branch have tests.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/reduction_state.py` | Create the reduction state value (covered row count, placeholder tool call ids) and its `system` row encoding. | No state exists for a monotonic, persisted reduction. | REQ-002 / AC-3 | `scripts/agent/history.py:43` `is_conversation_summary` is the only marked row shape (checked in Step 3) | `tests/agent/test_reduction_state.py` | Verified |
| `scripts/agent/context_assembly.py` | Create the single assembly function: order, placeholders, stages, watermarks, report. | The record and the payload are one list. | REQ-001, REQ-004, REQ-007 / AC-2, AC-5, AC-8 | `scripts/agent/llm_turn_runner.py:311`, `:365` send `ctx.conv.history` (checked in Step 3) | `tests/agent/test_context_assembly.py` | Verified |
| `scripts/agent/context.py` | Modify `ConversationState` and `TurnState` to hold the reduction state, injected entry lists, and the last assembly report. | Assembly inputs must be turn and session state. | REQ-001, REQ-002 / AC-2 | `scripts/agent/context.py:98` `ConversationState`, `:116` `undo_floor`, `:249` `TurnState` (checked in Step 3) | `tests/agent/test_context.py` | Verified |
| `tests/agent/test_reduction_state.py` | Create tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | no file at this path (checked in Step 3) | itself | Verified |
| `tests/agent/test_context_assembly.py` | Create tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | no file at this path (checked in Step 3) | itself | Verified |
| `tests/agent/test_context.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `scripts/agent/session_message_repo.py` | Modify to append summary and state rows with the undo floor, keep `system` rows on undo, restore the floor on compensation, and remove the rewrite and image methods. | `replace_messages` deletes every row of the session. | REQ-002, REQ-003 / AC-1, AC-4 | `scripts/agent/session_message_repo.py:133` `replace_messages`, `:303` `undo_deleted_rows` (checked in Step 3) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/session.py` | Modify the facade to match the repository methods. | It exposes the removed methods. | REQ-002 / AC-1 | `scripts/agent/session.py:171` `capture_session_image`, `:175` `restore_session_image` (checked in Step 3) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/turn_persistence.py` | Modify compression persistence to append rows and to compensate without a session image. | `commit_compressed_history` rewrites the session and counts ephemeral rows into the floor. | REQ-002, REQ-003 / AC-1, AC-4 | `scripts/agent/turn_persistence.py:233`, `:253` `_compensate`, `:337` `commit_compressed_history` (checked in Step 3) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/history.py` | Modify into a summary producer with fixed headings and tool names and arguments, returning the summary and covered count without editing the list. | `compress` rewrites the list, truncates it on failure, and omits tool calls. | REQ-002, REQ-006 / AC-1, AC-7 | `scripts/agent/history.py:258` `_build_history_text`, `:272` `compress`, `:322` `_fallback_truncate` (checked in Step 3) | `tests/agent/test_history_manager.py`, `tests/agent/test_history_manager_new.py`, `tests/agent/test_history_compression_consistency.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify injection to store entry lists as turn inputs and compression to record a summary. | Injected blocks are appended whole, so entries cannot be dropped. | REQ-001, REQ-004 / AC-2, AC-5 | `scripts/agent/conversation_state_manager.py:125`, `:165`, `:187` (checked in Step 3) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/llm_turn_runner.py` | Modify every `llm.stream()` call to send the assembled payload, running the summary step when stage 4 asks for it. | Both call sites send the history directly. | REQ-001, REQ-004 / AC-2, AC-6 | `scripts/agent/llm_turn_runner.py:304`, `:336` (checked in Step 3) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/agent/services/session_restore.py` | Modify restore to rebuild the reduction state from the latest state row and map it to the rebuilt history. | Restore knows only the summary row and the floor id. | REQ-002, REQ-003 / AC-3 | `scripts/agent/services/session_restore.py:121`, `:152`, `:212` (checked in Step 3) | `tests/agent/test_session_restore.py` | Verified |
| `scripts/agent/services/undo_service.py` | Modify the in-memory tail match to ignore state and summary rows. | Undo compares deleted rows with the memory tail. | REQ-003 / AC-4 | `scripts/agent/services/undo_service.py:85` `undo_last_turn` (checked in Step 3) | `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify the snapshot and reset to carry the reduction state. | A session switch copies only the undo floor. | REQ-002 / AC-3 | `scripts/agent/services/session_transition.py:54`, `:182`, `:199` (checked in Step 3) | `tests/agent/services/test_session_transition.py` | Verified |
| `scripts/agent/services/conversation_service.py` | Modify the reset to clear the reduction state. | The reset clears only the undo floor. | REQ-002 / AC-3 | `scripts/agent/services/conversation_service.py:52` (checked in Step 3) | `tests/agent/services/test_conversation_service.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify `/compact` to record a summary and `/context` to show the assembly report. | `/compact` swaps and rewrites the history. | REQ-001, REQ-007 / AC-2, AC-8 | `scripts/agent/commands/cmd_context.py:234` `_cmd_compact` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py` | Verified |
| `tests/agent/test_session_message_repo.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_agent_session.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_turn_persistence.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_history_manager.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_history_manager_new.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_regression_history_compress_reload.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_restore.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_undo_db_memory_parity.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_regression_undo_artifact.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_session_transition.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_conversation_service.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_cmd_context_refactor.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `scripts/agent/history_selection_policy.py` | Modify selection to protect recent turns by token amount. | Protection is counted in messages. | REQ-004 / AC-5 | `scripts/agent/history_selection_policy.py:39`, `:132` `protect_tail_start` (checked in Step 3) | `tests/agent/test_history_selection_policy.py` | Verified |
| `scripts/agent/session_persister.py` | Modify to add extraction of rows about to be covered, advancing the existing memory marker. | Extraction runs only at session stop or switch. | REQ-006 / AC-7 | `scripts/agent/session_persister.py:279`, `:311` `fetch_messages_after` (checked in Step 3) | `tests/agent/test_session_persister.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify the ingestion caps from characters to exact tokens. | Results are limited in characters. | REQ-005 / AC-6 | `scripts/agent/tool_runner.py:200` `_truncate_for_llm`, `:315` `_apply_turn_char_limit` (checked in Step 3) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/repository_reference.py` | Modify to return the selected sections and read its own budget key. | Its budget is `context_token_limit`, which is retired. | REQ-004, REQ-005 / AC-5 | `scripts/agent/repository_reference.py:59` (checked in Step 3) | `tests/agent/test_repository_reference.py` | Verified |
| `scripts/agent/context_budget.py` | Modify `REDUCTION_ORDER` to the order of ADR-021 DD-06. | It names memory first and tool results last. | REQ-004, REQ-007 / AC-5 | `scripts/agent/context_budget.py:90` `REDUCTION_ORDER` (checked in Step 3) | `tests/agent/test_context_budget.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify the fields: add watermarks, protected tokens, tool token caps, and the Repository Context budget; remove the retired keys. | Limits are counts of characters and messages. | REQ-005 / AC-6 | `scripts/agent/config_dataclasses.py:170`, `:240` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify the builders for the new and retired keys. | They read the retired keys. | REQ-005 / AC-6 | `scripts/agent/config_section_builders.py:75`, `:96` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify validators, including low watermark below high. | ADR-021 Startup Validation requires it. | REQ-005 / AC-6 | `scripts/agent/services/config_validators.py:481`, `:496` (checked in Step 3) | `tests/agent/services/test_typed_validators.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify the registered fields. | It registers the retired keys. | REQ-005 / AC-6 | `scripts/agent/services/config_field_registry.py:33`, `:199` (checked in Step 3) | `tests/agent/services/test_config_reload.py` | Verified |
| `scripts/agent/services/config_reload.py` | Modify the history manager rebuild list. | It names the retired keys. | REQ-005 / AC-6 | `scripts/agent/services/config_reload.py:326` (checked in Step 3) | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `scripts/agent/services/config_outcome_classification.py` | Modify the text that names a retired key. | It names `context_char_limit`. | REQ-005 / AC-6 | `scripts/agent/services/config_outcome_classification.py:35` (checked in Step 3) | `tests/agent/services/test_config_pending_state.py` | Verified |
| `config/agent.toml` | Modify: replace the retired keys with the new ones. | The values are configuration. | REQ-005 / AC-6 | `config/agent.toml:101`, `:115`, `:118`, `:131` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/test_history_selection_policy.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_persister.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_repository_reference.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_context_budget.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/test_config_builders.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_typed_validators.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_pending_state.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `scripts/agent/factory.py` | Modify history manager construction and warn when reported prompt tokens differ from the assembled count by more than the margin. | It passes the retired keys and receives the usage callback. | REQ-005, REQ-007 / AC-6, AC-8 | `scripts/agent/factory.py:71` `_on_llm_usage`, `:123` (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/services/context_view.py` | Modify the view model to show the new limits and the report. | It shows character and token limits being retired. | REQ-007 / AC-8 | `scripts/agent/services/context_view.py:255`, `:263` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/commands/cmd_config_display.py` | Modify the displayed keys. | It displays a retired key. | REQ-005 / AC-6 | `scripts/agent/commands/cmd_config_display.py:47` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify the displayed limits. | It reads retired keys. | REQ-005 / AC-6 | `scripts/agent/commands/cmd_config_stats.py:88`, `:91` (checked in Step 3) | `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `tests/agent/test_agent_factory.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_cmd_config_char.py` | Modify tests for the changed module. | Behavior pinned here changes. | REQ-009 / AC-10 | existing test of the module (checked in Step 3) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify by regeneration. | New and removed symbols. | REQ-008 / AC-9 | generated reference manifest (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `registry/manifests/config_ownership.yaml` | Modify by regeneration or hand edit as its tool requires. | New and removed fields. | REQ-008 / AC-9 | `registry/manifests/config_ownership.yaml:102` (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify the context description. | Names retired behavior. | REQ-008 / AC-9 | `rg` hit on the retired keys (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the history state model. | Record and payload separate. | REQ-008 / AC-9 | state model owner of history (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Rewrite compression persistence, triggers, and fallback. | Describes rewriting. | REQ-008 / AC-9 | section `Compression Persistence Model` at `:97` (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify key references. | Names retired keys. | REQ-008 / AC-9 | `rg` hit (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_08_02_configuration-llm-rag.md` | Modify the key table. | New and retired keys. | REQ-008 / AC-9 | `rg` hit (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify tool result limit keys. | Character limits retired. | REQ-008 / AC-9 | `rg` hit (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | Modify troubleshooting. | Names retired keys. | REQ-008 / AC-9 | `rg` hit (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify monitoring with the report and warning. | ADR-021 Runtime Monitoring. | REQ-008 / AC-9 | `rg` hit (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_12_reference-api.md` | Modify API descriptions. | Names retired behavior. | REQ-008 / AC-9 | `rg` hit (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify by regeneration. | Generated from code. | REQ-008 / AC-9 | `rg` hit (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Modify Verification, Implementation Notes, and Known Deviations. | The decision becomes implemented. | REQ-008 / AC-9 | rows read `Not verified` (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: close AGENT-014. | The deviation ends. | REQ-008 / AC-9 | entry `AGENT-014` (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | The decision being implemented | all |
| `scripts/agent/context_budget_gate.py` | The pre-send check that stays unchanged | REQ-001 |
| `scripts/agent/message_schema.py` | Allowed keys and ephemeral sources | REQ-001 |
| `scripts/agent/workflow_engine_adapter.py` | Turn entry order | REQ-001 |
| `scripts/agent/mode_classification.py` | Writes an ephemeral hint | REQ-001 |
| `scripts/agent/services/export_formatter.py` | Already skips `system` rows | REQ-002 |
| `scripts/agent/memory/extract.py` | Already ignores `system` rows | REQ-006 |
| `scripts/agent/memory/snippet_filter.py` | Builds the memory block from ranked snippets | REQ-004 |
| `scripts/db/schema_sql.py` | The schema that must not change | REQ-002 |
| `scripts/shared/runtime_tool_registry.py` | Source of tool definitions | REQ-001 |
| `scripts/shared/token_counter.py` | Exact token counting | REQ-005 |

## Acceptance Criteria
- `AC-1` (`REQ-002`): After compression, every earlier row of the session is still in the database, unchanged.
- `AC-2` (`REQ-001`): Normal calls, the final-answer call, and tool-loop calls send the assembled payload, in the DD-03 order.
- `AC-3` (`REQ-002`): A loaded session produces the same payload as before it was closed; a session compressed by the previous release loads and continues.
- `AC-4` (`REQ-003`): `/undo` removes the turn after and the turn that triggered compression, and refuses to go further back into the summary.
- `AC-5` (`REQ-004`): A tool loop with large results completes within the budget; protected content is never removed; calls and results stay paired.
- `AC-6` (`REQ-005`): No character or message-count limit remains; an invalid watermark pair aborts startup.
- `AC-7` (`REQ-006`): A fact stated before compression appears in extracted memories, and the next summary keeps the fixed headings.
- `AC-8` (`REQ-007`): `/context` shows per-section tokens and per-stage removals and no content.
- `AC-9` (`REQ-008`): Documentation and reference checks pass and AGENT-014 is closed.
- `AC-10` (`REQ-009`): Each invariant has a test cited in ADR-021.

## Tests
- `REQ-001`: order per section, including control messages last and hints before the current input.
- `REQ-002`: rows unchanged after compression; load round trip; legacy summary row without a state row.
- `REQ-003`: undo across coverage; state rows kept; compensation restores state and floor.
- `REQ-004`: one test per stage; watermark stop; monotonic on repeat; protected content; over-budget refusal.
- `REQ-005`: watermark validation; token caps per result and per turn.
- `REQ-006`: summary input contains tool names and arguments; extraction runs before coverage; summarizer failure reaches stage 5.
- `REQ-007`: report holds counts only; warning above the margin.
- `REQ-008`: documentation, manifest, and ADR checks pass.
- `REQ-009`: a test that the tool set stays the same across reductions (ADR-021 DD-10; no code change is planned).

## Documentation Impact
Required: the agent documents listed in Implementation Target Files (`REQ-008`).

## Assumptions
- Initial values: high watermark 0.8 and low watermark 0.6 of the variable budget, 4000 protected tokens for recent turns. ADR-021 leaves values open; they are configuration.
- `tool_call_id` values are unique within a session.
- Only the agent writes `system` rows, so user content cannot imitate a state row.
- No Repository Context section is marked mandatory today, so the mandatory slot stays empty and all selected sections are optional in stage 3.
- A state row stores the count of covered conversation rows; the covered range is never deleted by `/undo`, so the count stays valid. The repository derives the undo floor message id from it.
- The tool set is already stable within a session except for an operator configuration reload, which ADR-021 DD-10 is read as not forbidding.
- The frozen plan for placeholder and weak assertions (taudit002) also targets `tests/agent/services/test_config_reload.py`; it only strengthens assertions, so the two are compatible. Whichever lands second re-reads the file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the server reports prompt token usage on every streamed call | No live check of the streamed usage field | Check during Phase 4; without usage the warning stays silent | False |
| UNK-02 | Whether the first watermark values avoid repeated tool calls | No measurement with placeholders | Observe after deployment (ADR-021 Review Triggers) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/reduction_state.py` | Create | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/context_assembly.py` | Create | High | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/context.py` | Modify | High | N/A | N/A | Ships with `scripts/` |
| `tests/agent/test_reduction_state.py` | Create | Low | N/A | N/A | None |
| `tests/agent/test_context_assembly.py` | Create | High | N/A | N/A | None |
| `tests/agent/test_context.py` | Modify | High | N/A | N/A | None |
| `scripts/agent/session_message_repo.py` | Modify | High | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/session.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/turn_persistence.py` | Modify | High | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/history.py` | Modify | High | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/llm_turn_runner.py` | Modify | High | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/session_restore.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/undo_service.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/session_transition.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/conversation_service.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/commands/cmd_context.py` | Modify | High | N/A | N/A | Ships with `scripts/` |
| `tests/agent/test_session_message_repo.py` | Modify | High | N/A | N/A | None |
| `tests/agent/test_agent_session.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_turn_persistence.py` | Modify | High | N/A | N/A | None |
| `tests/agent/test_history_manager.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_history_manager_new.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_regression_history_compress_reload.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_conversation_state_manager.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_llm_turn_runner.py` | Modify | High | N/A | N/A | None |
| `tests/agent/test_session_restore.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_undo_db_memory_parity.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_regression_undo_artifact.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/services/test_session_transition.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/services/test_conversation_service.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | High | N/A | N/A | None |
| `tests/agent/commands/test_cmd_context_refactor.py` | Modify | Low | N/A | N/A | None |
| `scripts/agent/history_selection_policy.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/session_persister.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/tool_runner.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/repository_reference.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/context_budget.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/config_dataclasses.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/config_section_builders.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/config_validators.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/config_reload.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/config_outcome_classification.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `config/agent.toml` | Modify | Medium | N/A | N/A | Ships with `config/`; host config must drop retired keys |
| `tests/agent/test_history_selection_policy.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_session_persister.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_tool_runner.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_repository_reference.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_context_budget.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_config_dataclasses.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_config_builders.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/services/test_typed_validators.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/services/test_config_reload.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/services/test_config_pending_state.py` | Modify | Low | N/A | N/A | None |
| `scripts/agent/factory.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/services/context_view.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/commands/cmd_config_display.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Medium | N/A | N/A | Ships with `scripts/` |
| `tests/agent/test_agent_factory.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Low | N/A | N/A | None |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | None |
| `registry/manifests/config_ownership.yaml` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_08_02_configuration-llm-rag.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Low | N/A | N/A | None |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | None |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Modify | Low | N/A | N/A | None |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | None |

## Design
- **Record and state**: `history` holds the system prompt, conversation rows, and the current turn's ephemeral entries. The reduction state holds `covered_rows`, the current summary text, and `placeholder_ids`. Memory snippets and Repository Context sections are turn inputs, not history entries.
- **Persistence**: compression appends the summary row (existing `[CONVERSATION SUMMARY]` shape) and a state row, and sets `undo_floor_message_id` to the last covered row, in one transaction. Placeholder-only changes append a state row. The latest row of each kind wins. No DDL changes, so the schema fingerprint and ADR-021 Deployment Validation are unaffected.
- **Rows with old meaning**: a summary row without a state row means nothing before it is covered; its originals were already deleted. An older release reading new data keeps the last summary, drops state rows, and sends all conversation rows.
- **Undo**: the existing floor gate is reused; the delete statement skips `system` rows.
- **Assembly**: ephemeral entries before the current user input are reference material; those after it are control messages. Stages 1 and 6 build placeholders from the paired `tool_calls` entry (name, arguments, size, "call again to fetch"). Stage 4 returns a request for a summary; the runner performs it and assembles again; on failure stage 5 advances coverage without new summary text.
- **Gate**: `check_final_payload_budget` stays the last step and removes nothing.
- **Consumer scan**: `tools/scan_change_consumers.py` with seeds `replace_messages`, `capture_session_image`, the retired keys, `REDUCTION_ORDER`, `force_compress`, `undo_floor`. Its text hits include tests such as `tests/agent/test_session_memory_boundary.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_orchestrator.py`, `tests/integration/test_session_recovery.py`, and `tests/integration/test_capacity_policy_invariant.py`; they are run in every phase, and one that fails is added by a Plan amendment.

## Implementation steps
1. **Phase 1: State and assembly**
   - [ ] Add the reduction state and the assembly function with ordering and coverage (REQ-001; `scripts/agent/reduction_state.py`, `scripts/agent/context_assembly.py`, `scripts/agent/context.py`, `tests/agent/test_reduction_state.py`, `tests/agent/test_context_assembly.py`, `tests/agent/test_context.py`)
2. **Phase 2: Append-only compression**
   - [ ] Change persistence, restore, undo, transition, `/compact`, injection, and both send points (REQ-001, REQ-002, REQ-003; `scripts/agent/session_message_repo.py`, `scripts/agent/session.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/history.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/undo_service.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_history_manager.py`, `tests/agent/test_history_manager_new.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_regression_history_compress_reload.py`, `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py`)
3. **Phase 3: Stages, token limits, summary**
   - [ ] Implement the stages, token protection, summary headings, early extraction, and configuration (REQ-004, REQ-005, REQ-006; `scripts/agent/history_selection_policy.py`, `scripts/agent/session_persister.py`, `scripts/agent/tool_runner.py`, `scripts/agent/repository_reference.py`, `scripts/agent/context_budget.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/services/config_reload.py`, `scripts/agent/services/config_outcome_classification.py`, `config/agent.toml`, `tests/agent/test_history_selection_policy.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_repository_reference.py`, `tests/agent/test_context_budget.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_typed_validators.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/agent/services/test_config_pending_state.py`)
4. **Phase 4: Report and diagnostics**
   - [ ] Add the report display and the token difference warning (REQ-007; `scripts/agent/factory.py`, `scripts/agent/services/context_view.py`, `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/cmd_config_stats.py`, `tests/agent/test_agent_factory.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py`)
5. **Phase 5: Verification, documents, deployment**
   - [ ] Update manifests and documents, cite tests in ADR-021, close AGENT-014 (REQ-008, REQ-009; `registry/manifests/agent_api.yaml`, `registry/manifests/config_ownership.yaml`, `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_02_configuration-llm-rag.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `docs/23_agent/agent_12_reference-api.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Run the Validation plan, then hand off deployment to `skills/deploy/SKILL.md` after commit and push, on the user's decision (REQ-009)

### Release units
**Unit**: context-assembly | **Phases**: 1, 2 | **Reason**: the assembly function has no caller until compression stops rewriting history, and the rewritten callers need it.
**Unit**: token-limits | **Phases**: 3, 4 | **Reason**: displays read the keys that Phase 3 removes.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/` | Unit and integration | `uv run pytest tests/agent tests/integration` | pass | Not run on host: working tree changes after the last full run; hand off to the implementer |
| all | Full suite and diff coverage | `uv run pytest` then diff-cover per `rules/toolchain.md` section 7 | pass at its threshold | Not run on host: same; hand off to the implementer |
| `scripts/` | Static | `uv run mypy scripts/` and `uv run lint-imports` | clean | Not run on host: same; hand off to the implementer |
| `docs/` | Consistency | `uv run python tools/run_validation_gates.py` | pass | Not run on host: same; hand off to the implementer |

## Risks
- **Risk**: A summary or state row is treated as conversation somewhere (counts, title, export). → **Mitigation**: one shared predicate in `scripts/agent/reduction_state.py`; tests for restore, export, and undo.
- **Risk**: Early prefix changes force the server to reprocess the prompt. → **Mitigation**: watermarks and monotonic reduction (`REQ-004`); log reduction events.
- **Risk**: The model repeats tool calls because of placeholders. → **Mitigation**: the placeholder names the tool and arguments; earlier turns are reduced first; existing tool loop guard.
- **Risk**: Retired configuration keys remain in the host configuration and abort startup or are ignored. → **Mitigation**: deployment step lists the removed and added keys.
- **Risk**: The session database grows because rows are kept. → **Mitigation**: existing session retention and purge stay in force.
- **Risk**: `scripts/agent/history.py`, `context.py`, `session_message_repo.py`, and `tool_runner.py` are already large. → **Mitigation**: new logic goes into the two new modules; run the module size gate in each phase.
- **Risk**: Evidence was read from a working tree with uncommitted changes. → **Mitigation**: commit first and run `tools/check_evidence_freshness.py check` on this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | State and assembly | Pending | — | — | |
| 2 | Append-only compression | Pending | — | — | |
| 3 | Stages, token limits, summary | Pending | — | — | |
| 4 | Report and diagnostics | Pending | — | — | |
| 5 | Verification, documents, deployment | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-225956_ctxasm001_agent-context-assembly-reduction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-230139
- **Evidence revision**: e30cd6a5b98db9f23950259cc7fb4224cb00da5b
- **Related target files**: `scripts/agent/reduction_state.py`, `scripts/agent/context_assembly.py`, `scripts/agent/context.py`, `tests/agent/test_reduction_state.py`, `tests/agent/test_context_assembly.py`, `tests/agent/test_context.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/session.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/history.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/undo_service.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_history_manager.py`, `tests/agent/test_history_manager_new.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_regression_history_compress_reload.py`, `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py`, `scripts/agent/history_selection_policy.py`, `scripts/agent/session_persister.py`, `scripts/agent/tool_runner.py`, `scripts/agent/repository_reference.py`, `scripts/agent/context_budget.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/services/config_reload.py`, `scripts/agent/services/config_outcome_classification.py`, `config/agent.toml`, `tests/agent/test_history_selection_policy.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_repository_reference.py`, `tests/agent/test_context_budget.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_typed_validators.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/agent/services/test_config_pending_state.py`, `scripts/agent/factory.py`, `scripts/agent/services/context_view.py`, `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/cmd_config_stats.py`, `tests/agent/test_agent_factory.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py`, `registry/manifests/agent_api.yaml`, `registry/manifests/config_ownership.yaml`, `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_02_configuration-llm-rag.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `docs/23_agent/agent_12_reference-api.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes; Constraints | `scripts/agent/reduction_state.py` | 1 | AC-3 | `tests/agent/test_reduction_state.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/context_assembly.py` | 1 | AC-2, AC-5, AC-8 | `tests/agent/test_context_assembly.py` | Explicit in issue |
| REQ-004 | Required Changes | `scripts/agent/context_assembly.py` | 1 | AC-2, AC-5, AC-8 | `tests/agent/test_context_assembly.py` | Explicit in issue |
| REQ-007 | Required Changes | `scripts/agent/context_assembly.py` | 1 | AC-2, AC-5, AC-8 | `tests/agent/test_context_assembly.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/context.py` | 1 | AC-2 | `tests/agent/test_context.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/context.py` | 1 | AC-2 | `tests/agent/test_context.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_reduction_state.py` | 1 | AC-10 | `tests/agent/test_reduction_state.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_context_assembly.py` | 1 | AC-10 | `tests/agent/test_context_assembly.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_context.py` | 1 | AC-10 | `tests/agent/test_context.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/session_message_repo.py` | 2 | AC-1, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/session_message_repo.py` | 2 | AC-1, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/session.py` | 2 | AC-1 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/turn_persistence.py` | 2 | AC-1, AC-4 | `tests/agent/test_turn_persistence.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/turn_persistence.py` | 2 | AC-1, AC-4 | `tests/agent/test_turn_persistence.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/history.py` | 2 | AC-1, AC-7 | `tests/agent/test_history_manager.py`, `tests/agent/test_history_manager_new.py`, `tests/agent/test_history_compression_consistency.py` | Explicit in issue |
| REQ-006 | Required Changes | `scripts/agent/history.py` | 2 | AC-1, AC-7 | `tests/agent/test_history_manager.py`, `tests/agent/test_history_manager_new.py`, `tests/agent/test_history_compression_consistency.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/conversation_state_manager.py` | 2 | AC-2, AC-5 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-004 | Required Changes | `scripts/agent/conversation_state_manager.py` | 2 | AC-2, AC-5 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/llm_turn_runner.py` | 2 | AC-2, AC-6 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-004 | Required Changes | `scripts/agent/llm_turn_runner.py` | 2 | AC-2, AC-6 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/services/session_restore.py` | 2 | AC-3 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/services/session_restore.py` | 2 | AC-3 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/services/undo_service.py` | 2 | AC-4 | `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/services/session_transition.py` | 2 | AC-3 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/services/conversation_service.py` | 2 | AC-3 | `tests/agent/services/test_conversation_service.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_context.py` | 2 | AC-2, AC-8 | `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-007 | Required Changes | `scripts/agent/commands/cmd_context.py` | 2 | AC-2, AC-8 | `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_session_message_repo.py` | 2 | AC-10 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_agent_session.py` | 2 | AC-10 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_turn_persistence.py` | 2 | AC-10 | `tests/agent/test_turn_persistence.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_history_manager.py` | 2 | AC-10 | `tests/agent/test_history_manager.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_history_manager_new.py` | 2 | AC-10 | `tests/agent/test_history_manager_new.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_history_compression_consistency.py` | 2 | AC-10 | `tests/agent/test_history_compression_consistency.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_regression_history_compress_reload.py` | 2 | AC-10 | `tests/agent/test_regression_history_compress_reload.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_conversation_state_manager.py` | 2 | AC-10 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_llm_turn_runner.py` | 2 | AC-10 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_session_restore.py` | 2 | AC-10 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_undo_db_memory_parity.py` | 2 | AC-10 | `tests/agent/test_undo_db_memory_parity.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_regression_undo_artifact.py` | 2 | AC-10 | `tests/agent/test_regression_undo_artifact.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/services/test_session_transition.py` | 2 | AC-10 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/services/test_conversation_service.py` | 2 | AC-10 | `tests/agent/services/test_conversation_service.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/commands/test_agent_cmd_context.py` | 2 | AC-10 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/commands/test_cmd_context_refactor.py` | 2 | AC-10 | `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-004 | Required Changes | `scripts/agent/history_selection_policy.py` | 3 | AC-5 | `tests/agent/test_history_selection_policy.py` | Explicit in issue |
| REQ-006 | Required Changes | `scripts/agent/session_persister.py` | 3 | AC-7 | `tests/agent/test_session_persister.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/tool_runner.py` | 3 | AC-6 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-004 | Required Changes | `scripts/agent/repository_reference.py` | 3 | AC-5 | `tests/agent/test_repository_reference.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/repository_reference.py` | 3 | AC-5 | `tests/agent/test_repository_reference.py` | Explicit in issue |
| REQ-004 | Required Changes | `scripts/agent/context_budget.py` | 3 | AC-5 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-007 | Required Changes | `scripts/agent/context_budget.py` | 3 | AC-5 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/config_dataclasses.py` | 3 | AC-6 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/config_section_builders.py` | 3 | AC-6 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/services/config_validators.py` | 3 | AC-6 | `tests/agent/services/test_typed_validators.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/services/config_field_registry.py` | 3 | AC-6 | `tests/agent/services/test_config_reload.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/services/config_reload.py` | 3 | AC-6 | `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/services/config_outcome_classification.py` | 3 | AC-6 | `tests/agent/services/test_config_pending_state.py` | Explicit in issue |
| REQ-005 | Required Changes | `config/agent.toml` | 3 | AC-6 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_history_selection_policy.py` | 3 | AC-10 | `tests/agent/test_history_selection_policy.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_session_persister.py` | 3 | AC-10 | `tests/agent/test_session_persister.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_tool_runner.py` | 3 | AC-10 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_repository_reference.py` | 3 | AC-10 | `tests/agent/test_repository_reference.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_context_budget.py` | 3 | AC-10 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_config_dataclasses.py` | 3 | AC-10 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_config_builders.py` | 3 | AC-10 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/services/test_typed_validators.py` | 3 | AC-10 | `tests/agent/services/test_typed_validators.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/services/test_config_reload.py` | 3 | AC-10 | `tests/agent/services/test_config_reload.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/services/test_config_reload_parity.py` | 3 | AC-10 | `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/services/test_config_pending_state.py` | 3 | AC-10 | `tests/agent/services/test_config_pending_state.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/factory.py` | 4 | AC-6, AC-8 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-007 | Required Changes | `scripts/agent/factory.py` | 4 | AC-6, AC-8 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-007 | Required Changes | `scripts/agent/services/context_view.py` | 4 | AC-8 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/commands/cmd_config_display.py` | 4 | AC-6 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/commands/cmd_config_stats.py` | 4 | AC-6 | `tests/agent/commands/test_cmd_config_char.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/test_agent_factory.py` | 4 | AC-10 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/commands/test_agent_cmd_config.py` | 4 | AC-10 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-009 | Testing Expectations | `tests/agent/commands/test_cmd_config_char.py` | 4 | AC-10 | `tests/agent/commands/test_cmd_config_char.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `registry/manifests/agent_api.yaml` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `registry/manifests/config_ownership.yaml` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_02_runtime-architecture.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_08_02_configuration-llm-rag.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_12_reference-api.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 5 | AC-9 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
