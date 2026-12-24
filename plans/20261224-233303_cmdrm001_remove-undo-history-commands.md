## Goal
- Remove the `/history` and `/undo` slash commands, the code and bookkeeping that only they use, and their documentation, without changing the persisted session schema.

## Priority
Medium

## Scope
- **In-Scope**: both commands and their handlers; the undo service, repository operations, and value types; the in-memory and persisted undo boundary bookkeeping; tests; documentation, manifests, and the related work items.
- **Out-of-Scope**: removing the `sessions.undo_floor_message_id` column or changing the session schema; adding a replacement command; implementing ADR-021; the configuration-reload undo tokens (`scripts/shared/config_undo.py`), which are unrelated.
- **Dependencies**: N/A: none. The ctxasm001 Plan is implemented after this one. The command-module changes that the Issue asked to commit first are committed (`513014bfe`).

## Background
The repository owner requested the removal. `/undo` delegates to `scripts/agent/services/undo_service.py`, and `sessions.undo_floor_message_id` records the compression boundary that gates it.

## Problem
Removing only the two command definitions would leave the undo service, repository operations, and boundary bookkeeping without a user.

## Reason for Change
The repository owner no longer wants these commands in the CLI contract.

## Implementation Intent
Remove `/history` first. Then remove `/undo` together with the boundary bookkeeping. Then update documents, manifests, and work items. Keep the database column, and keep compensation and session load behaviour.

## Requirements
- `REQ-001`: `/history` is removed and is reported as an unknown command.
- `REQ-002`: `/undo`, its service, its repository operation, and its value types are removed; no alias is added.
- `REQ-003`: No code reads or writes the undo boundary; the column stays in the schema; turn compensation and `/session load` keep their behaviour.
- `REQ-004`: Tests pin the removal and keep every check of unrelated behaviour.
- `REQ-005`: Documents, manifests, ADR-021, `AGENT-014`, and the related issues match the implementation.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | Modify: remove the `/history` and `/undo` `CommandDef` entries. | Both commands are declared here. | REQ-001, REQ-002 / AC-1 | `name="/undo"` at line 68, `name="/history"` at line 169 (checked in Step 3) | `tests/agent/commands/test_command_def_sync.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify: remove `_cmd_history`, `_cmd_undo`, `CONTEXT_PREVIEW_LENGTH`, and call `boundary.replace_messages` in `_cmd_compact`. | Both handlers and the `/compact` floor helper live here. | REQ-001, REQ-002, REQ-003 / AC-1, AC-4 | `_cmd_undo` line 186, `_cmd_history` line 210, `CONTEXT_PREVIEW_LENGTH` line 40 (checked in Step 3) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify: remove the tests of both handlers and add both names to `_REMOVED_COMMAND_NAMES`. | It pins both handlers. | REQ-004 / AC-1, AC-5 | `_REMOVED_COMMAND_NAMES` line 412 (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_command_defs.py` | Modify: replace the `/history` usage example with a remaining command. | It reads the `/history` definition. | REQ-004 / AC-5 | `command_def("/history")` near line 140 (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_command_def_sync.py` | Modify: replace the `/history` argument cases with a remaining command. | Argument validation cases use `/history`. | REQ-004 / AC-5 | lines 295, 296, 320 (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_removed_commands.py` | Modify: add `/history` and `/undo` to `_REMOVED_REJECTION_NAMES`. | Removed commands must be rejected. | REQ-004 / AC-1 | `_REMOVED_REJECTION_NAMES` line 130 (checked in Step 3) | itself | Verified |
| `scripts/agent/services/undo_service.py` | Delete: remove the whole module. | Only `_cmd_undo` imports it. | REQ-002 / AC-2 | `rg undo_service scripts/`: one import, in `scripts/agent/commands/cmd_context.py` (checked in Step 3) | `tests/agent/test_undo_db_memory_parity.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify: remove `undo_deleted_rows`, `count_messages_up_to`, and every read and write of the boundary. | The repository owns the boundary statements. | REQ-002, REQ-003 / AC-2, AC-3, AC-4 | `replace_messages` line 133, `capture_session_image` 220, `restore_session_image` 248, `undo_deleted_rows` 303, `count_messages_up_to` 396, `fetch_messages` 412 (checked in Step 3) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/session.py` | Modify: remove `undo_last_turn` and `count_messages_up_to`, and narrow the image and fetch delegations. | It delegates the changed repository methods. | REQ-002, REQ-003 / AC-2, AC-4 | `restore_session_image` line 175, `fetch_messages` 201, `count_messages_up_to` 221, `undo_last_turn` 312 (checked in Step 3) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/turn_persistence.py` | Modify: remove the floor snapshot, restores, and `commit_compressed_history`. | It maintains the in-memory floor. | REQ-003 / AC-3, AC-4 | `_undo_floor_at_turn_start` line 129, `_compensate` 253, `commit_compressed_history` 337 (checked in Step 3) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify: persist a compression with `boundary.replace_messages`. | It calls `commit_compressed_history`. | REQ-003 / AC-4 | `commit_compressed_history` call near line 210 (checked in Step 3) | `tests/agent/test_history_compression_consistency.py` | Verified |
| `scripts/agent/context.py` | Modify: remove `ConversationState.undo_floor`. | No reader remains. | REQ-003 / AC-2 | `undo_floor` line 116 (checked in Step 3) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/services/session_restore.py` | Modify: remove the boundary computation, clamp, and `RestoredSessionState.undo_floor`. | The computation only feeds the floor. | REQ-003 / AC-2, AC-3 | `_boundary_to_index` line 121, `_clamp_boundary` 194, floor use 222-272, `repair_orphan_tool_calls` 72 (checked in Step 3) | `tests/agent/test_session_restore.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify: remove `undo_floor` from the snapshot, commit, reset, and rollback. | It copies the floor on a session switch. | REQ-003 / AC-2, AC-3 | lines 54, 65, 182, 190, 199 (checked in Step 3) | `tests/agent/services/test_session_transition.py` | Verified |
| `scripts/agent/services/conversation_service.py` | Modify: remove the floor reset and its docstring text. | `/clear` resets the floor. | REQ-003 / AC-2 | `ctx.conv.undo_floor = 0` line 52 (checked in Step 3) | `tests/agent/services/test_conversation_service.py` | Verified |
| `scripts/agent/services/models.py` | Modify: remove `UndoResult` and `DeletedRow`. | They are undo-only types. | REQ-002 / AC-2 | `class DeletedRow` line 150, `class UndoResult` line 172 (checked in Step 3) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/services/exceptions.py` | Modify: remove `NothingToUndoError`. | It has no user. | REQ-002 / AC-2 | `rg NothingToUndoError scripts tests`: only the definition at line 105 (checked in Step 3) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/commands/registry.py` | Modify: remove both names from the module docstring. | It lists the commands of each mixin. | REQ-002 / AC-2 | line 14 (checked in Step 3) | `tests/agent/commands/test_command_modules_import.py` | Verified |
| `scripts/agent/message_schema.py` | Modify: remove the undo wording from the ephemeral-message comment. | The comment names a removed feature. | REQ-002 / AC-2 | line 99 (checked in Step 3) | `tests/agent/test_ephemeral_filtering_security.py` | Verified |
| `scripts/agent/session_store_repo.py` | Modify: remove the `/undo`-boundary sentence from the module docstring. | The statements it describes are removed. | REQ-003 / AC-2 | line 9 (checked in Step 3) | `tests/agent/test_agent_session.py` | Verified |
| `tests/agent/test_session_message_repo.py` | Modify: drop boundary assertions and adapt to the new fetch and image shapes. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | lines 457, 723, 736, 807 (checked in Step 3) | itself | Verified |
| `tests/agent/test_agent_session.py` | Modify: remove the undo tests and adapt the delegations. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | lines 664-774 (checked in Step 3) | itself | Verified |
| `tests/agent/test_turn_persistence.py` | Modify: remove floor assertions and `commit_compressed_history` use, and keep compensation checks. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | lines 148-193, 345-364, 528-546, 932-943 (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_restore.py` | Modify: remove boundary tests and keep repair and summary tests. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | lines 30-55, 181-215, 270-323 (checked in Step 3) | itself | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify: remove the undo tests and keep the compression and compensation checks. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | undo tests at lines 145-231; other tests share the floor assertions (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_correlation_refresh.py` | Modify: return the 2-tuple from the mocks. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | 3-tuple `fetch_messages` mocks at lines 24, 52, 66 (checked in Step 3) | itself | Verified |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify: unpack the 2-tuple. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | 3-tuple unpacking at line 394 (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_memory_boundary.py` | Modify: remove the undo case and keep the other memory boundary cases. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | `undo_last_turn` at lines 176-219 (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_session_transition.py` | Modify: remove the floor setup and assertions. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | lines 74, 112, 163, 408 (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_conversation_service.py` | Modify: remove the floor assertion. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | lines 66-72 (checked in Step 3) | itself | Verified |
| `tests/agent/test_undo_db_memory_parity.py` | Delete: every test pins undo. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | every test class is an `Undo` class (checked in Step 3) | itself | Verified |
| `tests/agent/test_regression_undo_artifact.py` | Delete: every test pins undo. | It pins removed behaviour or signatures. | REQ-004 / AC-5 | every test class is an `Undo` class (checked in Step 3) | itself | Verified |
| `tools/test_taxonomy_baseline.txt` | Modify: remove the rows of the two deleted test files. | The baseline lists files that will not exist. | REQ-004 / AC-6 | lines 114 and 165 (checked in Step 3) | `tests/tools/test_check_test_taxonomy.py` | Verified |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify: remove the `/undo` sentence. | It describes a removed command or symbol. | REQ-005 / AC-6 | line 97 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify: remove the undo floor behaviour and state that the column is retained and unused. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 44-161 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Modify: remove the boundary and command statements. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 107-139 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify: remove both commands and state that `/session export` shows history and no command removes one turn. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 47, 53 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify: remove both command descriptions. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 37-90 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify: describe the column as retained and unused. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 39, 63 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_09_02_data-layer-access-patterns.md` | Modify: remove the undo access pattern. | It describes a removed command or symbol. | REQ-005 / AC-6 | line 60 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify: remove `undoing` from the lifecycle sentence. | It describes a removed command or symbol. | REQ-005 / AC-6 | line 32 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify by regeneration. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 79, 260 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify by regeneration. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 177-245 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify: describe the column as retained and unused. | It describes a removed command or symbol. | REQ-005 / AC-6 | line 36 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Modify: remove the undo wording. | It describes a removed command or symbol. | REQ-005 / AC-6 | line 341 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Modify: remove the `/undo` Out of Scope item by the ADR Change Protocol. | It describes a removed command or symbol. | REQ-005 / AC-6 | line 127 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: remove the `/undo` clause from the recommended action of `AGENT-014`. | It describes a removed command or symbol. | REQ-005 / AC-6 | line 111 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `registry/manifests/agent_api.yaml` | Modify by regeneration. | It describes a removed command or symbol. | REQ-005 / AC-6 | lines 325-340, 1320-1322, 1506-1516, 1668-1676, 2324 (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `issues/20261224-211808_sess003_undo-reload-restore-repair.md` | Delete: archive to `issues/done/` as obsolete. | Its subject is the removed reload path. | REQ-005 / AC-7 | Summary and Required Changes are about the `/undo` reload (checked in Step 3) | N/A | Verified |
| `issues/20261224-211809_sess004_compression-undo-boundary.md` | Delete: archive to `issues/done/` as obsolete. | Its subject is the removed boundary. | REQ-005 / AC-7 | Summary and Required Changes are about the undo boundary (checked in Step 3) | N/A | Verified |
| `issues/20261224-211815_ltm003_compression-preserves-original-messages.md` | Modify: remove the undo wording. | It asks to decide undo semantics. | REQ-005 / AC-7 | line 37 (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | Declares the retained column at line 102 | REQ-003 |
| `tests/db/test_create_schema.py` | Pins the retained column; stays unchanged | REQ-003 |
| `tools/_docs_consistency_lib.py` | Its slash-command pattern keeps `undo` and `history`, so stale references are reported | REQ-005 |
| `docs/10_adr/adr_00_document-guide.md` | ADR Change Protocol | REQ-005 |
| `tests/agent/test_orchestrator.py` | Exercises compensation end to end | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `/undo` and `/history` are reported as unknown commands and appear in neither `/help` nor completion.
- `AC-2` (`REQ-002`, `REQ-003`): `rg 'undo_floor|undo_last_turn|undo_service|UndoResult|DeletedRow|/undo' scripts/` finds only the column in `scripts/db/schema_sql.py`.
- `AC-3` (`REQ-003`): A session stored with a non-zero boundary loads with the existing schema and the same history as before.
- `AC-4` (`REQ-003`): A failed turn, including one that compressed, restores the turn-start rows and in-memory history.
- `AC-5` (`REQ-004`): The agent, DB, and tools tests pass, and the compression and compensation tests remain.
- `AC-6` (`REQ-004`, `REQ-005`): Documentation, manifest, ADR, and taxonomy checks pass, and no document describes either command.
- `AC-7` (`REQ-005`): sess003 and sess004 are archived as obsolete, and ltm003 names no undo semantics.

## Tests
- `REQ-001`, `REQ-002`: the removed-command tests reject `/history` and `/undo`.
- `REQ-003`: compensation after a compression restores the pre-image; loading a session with a non-zero column value succeeds.
- `REQ-004`: the existing agent, DB, and tools suites.
- `REQ-005`: `tools/run_validation_gates.py`.

## Documentation Impact
Required (`REQ-005`): the documents listed in Implementation Target Files. State that `/session export` shows the history, that no command removes a single turn, and that the column is retained and unused.

## Assumptions
- The ctxasm001 Plan shares target files with this Plan. It records that it follows this Plan, so the overlap is a sequencing order and not a conflict.
- Nothing outside the REPL calls the removed symbols: `rg` over `scripts/` and `tools/` finds no other consumer.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the unused column retained. The Issue states retention as a Constraint and also marks it as a proposed default | No explicit confirmation | Ask at Plan review; this Plan follows the Constraint | False |
| UNK-02 | Whether losing single-turn removal is accepted | No explicit confirmation | Ask at Plan review | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/commands/test_command_defs.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/commands/test_command_def_sync.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/commands/test_removed_commands.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/undo_service.py` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/session_message_repo.py` | Modify | High | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/session.py` | Modify | High | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/turn_persistence.py` | Modify | High | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/session_restore.py` | Modify | High | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/conversation_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/models.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/exceptions.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/commands/registry.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/message_schema.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/session_store_repo.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_turn_persistence.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_session_restore.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_session_correlation_refresh.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_session_memory_boundary.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_session_transition.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_conversation_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_undo_db_memory_parity.py` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_regression_undo_artifact.py` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `tools/test_taxonomy_baseline.txt` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_09_02_data-layer-access-patterns.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `issues/20261224-211808_sess003_undo-reload-restore-repair.md` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `issues/20261224-211809_sess004_compression-undo-boundary.md` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `issues/20261224-211815_ltm003_compression-preserves-original-messages.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- **Repository shapes**: `fetch_messages` returns `(messages, session_found)`. `SessionImage` becomes the list of rows, and `restore_session_image` loses the floor argument.
- **`replace_messages`**: keeps its return value (the largest stored `message_id`, or `None` when nothing was stored), which `TurnPersistence.replace_messages` checks. Only the floor update is removed.
- **Compression persistence**: `commit_compressed_history` is removed; both callers call `boundary.replace_messages(conv.history)`.
- **Restore**: `repair_orphan_tool_calls` keeps repairing; its boundary argument and synthesized-before count are removed.
- **Kept**: `delete_messages_from` (compensation) and `ConversationState.replace_history` (startup and restore).
- **Schema**: no DDL change. New sessions get the column default `0`; stored values are ignored. `rules/persisted-schema-change.md` does not apply.
- **Consumer scan** (`undo_floor`, `undo_last_turn`, `count_messages_up_to`, `UndoResult`, image methods): every code and test hit is a target or reference row above. `deploy/deploy.sh` syncs `scripts/` with `--delete`, so the deleted module needs no extra step.
- **Predictable fallout**: the taxonomy baseline needs two rows removed. No module grows. No tool is added or removed.

## Implementation steps
1. **Phase 1: Remove `/history`**
   - [ ] Remove the command and its tests (REQ-001, REQ-004; `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_command_defs.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_removed_commands.py`)
   - [ ] Run `uv run pytest tests/agent/commands` and regenerate the manifests with `tools/generate_reference_table.py --manifests` (REQ-001)
2. **Phase 2: Remove `/undo` and the boundary**
   - [ ] Remove the service, repository operation, value types, and boundary bookkeeping (REQ-002, REQ-003; `scripts/agent/services/undo_service.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/session.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/context.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/services/models.py`, `scripts/agent/services/exceptions.py`, `scripts/agent/commands/registry.py`, `scripts/agent/message_schema.py`, `scripts/agent/session_store_repo.py`)
   - [ ] Update the tests and the taxonomy baseline (REQ-004; `tests/agent/test_session_message_repo.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_session_correlation_refresh.py`, `tests/agent/test_ephemeral_filtering_security.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`, `tools/test_taxonomy_baseline.txt`)
3. **Phase 3: Documents, work items, verification**
   - [ ] Update the documents and regenerate the manifests (REQ-005; `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_09_02_data-layer-access-patterns.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `registry/manifests/agent_api.yaml`)
   - [ ] Remove the obsolete issues and update ltm003 (REQ-005; `issues/20261224-211808_sess003_undo-reload-restore-repair.md`, `issues/20261224-211809_sess004_compression-undo-boundary.md`, `issues/20261224-211815_ltm003_compression-preserves-original-messages.md`)
   - [ ] Run the Validation plan, then hand off deployment to `skills/deploy/SKILL.md` after commit and push, on the user's decision (REQ-005)

### Release units
**Unit**: undo-removal | **Phases**: 2, 3 | **Reason**: the generated manifests and command documents pass the drift checks only together with the code.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/` | Unit and integration | `uv run pytest tests/agent tests/db/test_create_schema.py` | pass | 6018 passed |
| `scripts/` | Static | `uv run mypy scripts/` and `uv run lint-imports` | clean | mypy: 475 files clean; lint-imports: 10 kept |
| `scripts/` | Coverage of changed lines | `rules/toolchain.md` section 7 | at least 90% of changed lines | no changed lines at plan time (no diff against `master`) |
| `registry/manifests/` | Drift | `uv run python tools/generate_reference_table.py --check` | no drift | No drift found |
| `docs/` | Consistency | `uv run python tools/run_validation_gates.py` | pass | Not run on host: other sessions have uncommitted ADR changes; hand off to the implementer |

## Risks
- **Risk**: The compression or compensation path breaks while the floor is removed from it. → **Mitigation**: keep the compensation tests and run them in Phase 2 (`AC-4`).
- **Risk**: A test deletion drops a check of unrelated behaviour. → **Mitigation**: delete only the two files whose classes are all undo classes; edit the others per test.
- **Risk**: A rollback to the previous release reads a stale or zero boundary and lets its `/undo` go past a summary made by the new release. → **Mitigation**: state this in the deployment hand-off.
- **Risk**: Users lose single-turn removal; `/clear` discards the whole in-memory conversation. → **Mitigation**: confirm at Plan review (UNK-02).
- **Risk**: Other sessions change the same files before implementation. → **Mitigation**: run `tools/check_evidence_freshness.py check` on this Plan first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove `/history` | Completed | 2026-12-24 | 2026-12-25 | |
| 2 | Remove `/undo` and the boundary | Completed | 2026-12-24 | 2026-12-25 | |
| 3 | Documents, work items, verification | Completed | 2026-12-24 | 2026-12-25 | |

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
- **Source issue**: issues/20261224-231222_cmdrm001_remove-undo-history-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-233303
- **Evidence revision**: d8ba3143f2db63337e97c320b1bb3ec5ac10ab2a
- **Related target files**: `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_command_defs.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_removed_commands.py`, `scripts/agent/services/undo_service.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/session.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/context.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/services/models.py`, `scripts/agent/services/exceptions.py`, `scripts/agent/commands/registry.py`, `scripts/agent/message_schema.py`, `scripts/agent/session_store_repo.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_session_correlation_refresh.py`, `tests/agent/test_ephemeral_filtering_security.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/test_regression_undo_artifact.py`, `tools/test_taxonomy_baseline.txt`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_09_02_data-layer-access-patterns.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/90_deployment/deployment_01_deployment.md`, `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `registry/manifests/agent_api.yaml`, `issues/20261224-211808_sess003_undo-reload-restore-repair.md`, `issues/20261224-211809_sess004_compression-undo-boundary.md`, `issues/20261224-211815_ltm003_compression-preserves-original-messages.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/commands/command_defs_list.py` | 1 | AC-1 | `tests/agent/commands/test_command_def_sync.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/commands/command_defs_list.py` | 1 | AC-1 | `tests/agent/commands/test_command_def_sync.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_context.py` | 1 | AC-1, AC-4 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/commands/cmd_context.py` | 1 | AC-1, AC-4 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/commands/cmd_context.py` | 1 | AC-1, AC-4 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/commands/test_agent_cmd_context.py` | 1 | AC-1, AC-5 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/commands/test_command_defs.py` | 1 | AC-5 | `tests/agent/commands/test_command_defs.py` | Derived from confirmed evidence |
| REQ-004 | Testing Expectations | `tests/agent/commands/test_command_def_sync.py` | 1 | AC-5 | `tests/agent/commands/test_command_def_sync.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/commands/test_removed_commands.py` | 1 | AC-1 | `tests/agent/commands/test_removed_commands.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/services/undo_service.py` | 2 | AC-2 | `tests/agent/test_undo_db_memory_parity.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/session_message_repo.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/session_message_repo.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/session.py` | 2 | AC-2, AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/session.py` | 2 | AC-2, AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/turn_persistence.py` | 2 | AC-3, AC-4 | `tests/agent/test_turn_persistence.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/conversation_state_manager.py` | 2 | AC-4 | `tests/agent/test_history_compression_consistency.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/context.py` | 2 | AC-2 | `tests/agent/test_turn_persistence.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/services/session_restore.py` | 2 | AC-2, AC-3 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/services/session_transition.py` | 2 | AC-2, AC-3 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/services/conversation_service.py` | 2 | AC-2 | `tests/agent/services/test_conversation_service.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/services/models.py` | 2 | AC-2 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/services/exceptions.py` | 2 | AC-2 | `tests/agent/test_session_message_repo.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/registry.py` | 2 | AC-2 | `tests/agent/commands/test_command_modules_import.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes | `scripts/agent/message_schema.py` | 2 | AC-2 | `tests/agent/test_ephemeral_filtering_security.py` | Derived from confirmed evidence |
| REQ-003 | Constraints | `scripts/agent/session_store_repo.py` | 2 | AC-2 | `tests/agent/test_agent_session.py` | Derived from confirmed evidence |
| REQ-004 | Testing Expectations | `tests/agent/test_session_message_repo.py` | 2 | AC-5 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/test_agent_session.py` | 2 | AC-5 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/test_turn_persistence.py` | 2 | AC-5 | `tests/agent/test_turn_persistence.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/test_session_restore.py` | 2 | AC-5 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/test_history_compression_consistency.py` | 2 | AC-5 | `tests/agent/test_history_compression_consistency.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/test_session_correlation_refresh.py` | 2 | AC-5 | `tests/agent/test_session_correlation_refresh.py` | Derived from confirmed evidence |
| REQ-004 | Testing Expectations | `tests/agent/test_ephemeral_filtering_security.py` | 2 | AC-5 | `tests/agent/test_ephemeral_filtering_security.py` | Derived from confirmed evidence |
| REQ-004 | Testing Expectations | `tests/agent/test_session_memory_boundary.py` | 2 | AC-5 | `tests/agent/test_session_memory_boundary.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/services/test_session_transition.py` | 2 | AC-5 | `tests/agent/services/test_session_transition.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/services/test_conversation_service.py` | 2 | AC-5 | `tests/agent/services/test_conversation_service.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/test_undo_db_memory_parity.py` | 2 | AC-5 | `tests/agent/test_undo_db_memory_parity.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/agent/test_regression_undo_artifact.py` | 2 | AC-5 | `tests/agent/test_regression_undo_artifact.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tools/test_taxonomy_baseline.txt` | 2 | AC-6 | `tests/tools/test_check_test_taxonomy.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_09_02_data-layer-access-patterns.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/90_deployment/deployment_01_deployment.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `registry/manifests/agent_api.yaml` | 3 | AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `issues/20261224-211808_sess003_undo-reload-restore-repair.md` | 3 | AC-7 | N/A | Explicit in issue |
| REQ-005 | Documentation Impact | `issues/20261224-211809_sess004_compression-undo-boundary.md` | 3 | AC-7 | N/A | Explicit in issue |
| REQ-005 | Documentation Impact | `issues/20261224-211815_ltm003_compression-preserves-original-messages.md` | 3 | AC-7 | N/A | Explicit in issue |
