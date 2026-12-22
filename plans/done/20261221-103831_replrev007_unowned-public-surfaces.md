## Goal
- Resolve each reviewed turn-runtime public member to one recorded decision — delete the members kept alive only by tests together with the declarations and imports that die with them, record the helpers that stay as intentional contracts with their real enforcement points, and correct the one member the Issue's claim about production call sites disproves at current source.

## Priority
Low

## Scope
- **In-Scope**: the per-member decision record; the confirmed-zero-caller deletions; the protocol-shape pin update for the deleted pair; the enforcement assertion through the production filter path; the docstring intentional-contract note; the declarations and imports that become dead with the deleted members (`ReductionCandidate`, three imports); the API-reference rows and the generated inventory; the title-pending claim correction.
- **Out-of-Scope**: test-side consolidation (duplicate test class names, tracked separately as an unadjudicated review observation); `CommitPhase.HISTORY` itself (adjacent finding recorded below, not in the member list); `/undo` semantics; the repository filter rule itself (`session_message_repo.py:223-234`, the entry point's own rule, unchanged).
- **Dependencies**: `implementations/20261220-213855_*` (precedent, landed) — the delete-or-record decision style this Plan follows (the recorded removal branch of the dead `LatencySnapshot` surface). `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — the fan-in evidence these members distort. Overlaps with other Plans are recorded under Assumptions (replrev001 on the progress pair; replrev004 and replrev005 on `conversation_state_manager.py`).

## Background
Verified at current source (Step 2, `rg` over `scripts/`):
- `HistoryManager.count_tokens_async` (`scripts/agent/history.py:242`): no `scripts/` caller; kept alive by `tests/agent/test_history_manager.py:923-952` whose sole subject is the member. The live token path uses the sync `count_tokens`.
- `HistorySelectionPolicy.ordered_reduction_candidates` (`scripts/agent/history_selection_policy.py:147`): no caller at all; the module docstring sentence (`:8-9`) promises a caller that applies the order; kept alive by `tests/agent/test_history_selection_policy.py:395-477` (sole subject).
- `HistoryManager.snapshot_config`/`restore_config` (`scripts/agent/history.py:153` `:172`): zero `scripts/` callers. The production reload never registers a HistoryManager step — the recorded decision at the comment in `scripts/agent/services/config_reload.py` (the `No HistoryManager step` block) states every history value is startup-only, so no step (and no undo token) can use the pair. The `shared.config_undo.ServiceSnapshot` import at `history.py:15` exists only for `snapshot_config`'s return type. Pins: `test_history_manager.py:1704-1766` (sole subject) and two cases in `tests/agent/services/test_config_reload_transaction.py:489-533` whose subject is the transaction mechanism, not the members.
- `CliOutputPort.write_progress`/`clear_progress` (`scripts/agent/output_port.py:67` `:71` protocol, `:192` `:196` implementation): no production caller; the only `scripts/` reference is the `CLIView.write_progress` forwarder (`cli_view.py:109-112`), itself uncalled. Pins: the protocol-shape parametrize list (`tests/test_output_port.py:41-42`), behavior cases (`test_output_port.py:116-122` `:265-278`), `tests/test_cli_view.py:141-147`. `docs/23_agent/agent_12_reference-api.md:169` lists `write_progress()` as a primary API.
- `is_trusted_source`/`get_allowed_ephemeral_keys` (`scripts/agent/message_schema.py:87` `:92`): no `scripts/` caller.
  - The enforcement trace (the Issue's required step, done in Step 2): the helpers are two-line wrappers over the `TRUSTED_SOURCES` dict, which production does read directly: `validate_message` (`scripts/agent/message_schema.py:46`, called from `conversation_state_manager.py:117`, `llm_turn_runner.py:85` `:500`, `context.py:153`) gates ephemeral keys by source at append time, and `context.py:88` reads the same dict when sanitizing.
  - Persistence-time filtering is a second, source-independent rule (the inline filter at `scripts/agent/session_message_repo.py:223-234`).
  - Neither consults the two helpers.
  - The security suite (`tests/agent/test_ephemeral_filtering_security.py`) already exercises the append-time gate through the production `validate_message` and pins the two helpers (`:279-297`), but has no case through the persistence filter.
  - Manifest rows `registry/manifests/agent_api.yaml:543-552`, generated inventory `docs/23_agent/agent_13_reference-api-generated.md:122-123`.
- Title-pending trio (`scripts/agent/session.py:162` `:266` `:274`): the Issue's claim is false at current source.
  - `set_title_pending(True)` is called in production from `scripts/agent/commands/session_title.py:98` (reached through the first-turn callback).
  - `is_title_pending` has a production call site at `scripts/agent/commands/cmd_session.py:119`, and the pending set gains entries in production.
  - The first-turn callback is wired at `scripts/agent/startup_component_init.py:124`.
  - Decision: keep, live surface; correction recorded here.
- `ConversationStateManager.tool_override` (`scripts/agent/conversation_state_manager.py:340-341`, the Issue's Unresolved Question): confirmed genuinely uncovered — zero call sites in `scripts/` and zero in `tests/`; the live path uses the adapter's own private copy, `_tool_override` (`scripts/agent/workflow_engine_adapter.py:443`, entered at `:222`), a separate implementation with the same body. Decision recorded below; the confirmation resolves the Issue's `Needs confirmation` gate.
- `docs/23_agent/agent_12_reference-api.md:143` lists `count_tokens_async` as a primary API.

Step 3a findings that change the Plan (each verified at current source):
- Dead by consequence, not named by the Issue: deleting `ordered_reduction_candidates` leaves `ReductionCandidate` (`scripts/agent/history_selection_policy.py:32`) with no producer; it appears only in the deleted member and in one shape pin (`tests/agent/test_history_selection_policy.py:481`). Unlike the methods, it is a class, so it is listed in `registry/manifests/agent_api.yaml:362` and `docs/23_agent/agent_13_reference-api-generated.md:87`: the first draft's claim that no deleted member appears in the manifest is false, and the regeneration rows are required. Likewise deleting `count_tokens_async` leaves the `get_token_count` import (`history.py:25`) unused (`ruff` F401, and two `agent.history.get_token_count` patches in the sole-subject tests), deleting the pair leaves `ServiceSnapshot` (`history.py:15`) unused, and deleting `tool_override` leaves `Iterator` and `contextmanager` (`conversation_state_manager.py:18-19`) unused.
- Missed sole-subject test: `tests/test_cli_view.py:202-206` (`test_delegates_write_progress_to_outputport`) exercises the forwarder and fails after its deletion; the first draft cited only `:141-147`.
- The two `test_config_reload_transaction.py` cases (`:490-533`) test the deleted `restore_config` semantics through a transaction fixture; the transaction mechanism itself stays pinned by the parametrized rollback cases (`:209-230`) and the runtime-tools and LLM restore cases, none of which use a HistoryManager. Decision (replacing "re-anchor or remove"): delete both cases and the helper `_make_history_manager` plus the two imports only they use (`HistoryManager`, `HistorySelectionPolicy`).
- Overlap with replrev001: its procedures edit `CliOutputPort.clear_progress` and `CLIView.stop_spinner` to share `PROGRESS_CLEAR_WIDTH`, and keep `tests/test_cli_view.py::test_clear_progress` green. This Plan deletes `clear_progress` and `write_progress` and those tests; the constant stays because `CLIView.stop_spinner` still reads it (recorded in Assumptions).
- Adjacent findings, outside the member list and not changed here: `HistoryManager.apply_config` (`history.py:132`) has no production caller either (its only users are tests and the deleted `snapshot_config` docstring; `config_service_sync.py:67` calls the LLM client's `apply_config`); `shared.token_counter.get_token_count` has no `scripts/` caller once `count_tokens_async` is gone (kept alive by `tests/shared/test_token_counter.py`); both are candidate separate Issues.

## Problem
Six members are contracts maintainers must honor while no production failure path can exercise them; the security pair additionally shows enforcement living in the repository filter while the tested helpers gate on a source-id vocabulary nothing uses. One member the Issue lists is in fact live, so acting on its claim would delete a working surface.

## Reason for Change
The repository already settled this decision style for the dead `LatencySnapshot` surface; the reviewed modules carry the same shape, and ADR-019 fan-in readings plus the generated inventory overstate live coupling built on the uncalled members.

## Implementation Intent
Recorded decisions (proceeding on recommendations; owner may override — see Unknowns):
- Delete (zero production callers confirmed at `9f687a55e`, re-confirmed at `0c3ef3784`): `count_tokens_async` (plus the `get_token_count` import), `ordered_reduction_candidates` (plus the docstring sentence that promises its caller, and `ReductionCandidate`, which has no other producer), the `snapshot_config`/`restore_config` pair (plus the now-unused `ServiceSnapshot` import), the `CliOutputPort` progress write/clear pair plus the uncalled `CLIView` forwarder, and the dead `ConversationStateManager.tool_override` duplicate (plus its `Iterator`/`contextmanager` imports; the adapter's private copy stays as the live implementation).
- Record as intentional contract: the `is_trusted_source`/`get_allowed_ephemeral_keys` pair stays, with an owner note in the module docstring naming both real enforcement points — the append-time source gate (`validate_message` over `TRUSTED_SOURCES`) and the persistence-time filter (`session_message_repo.py:223-234`) — and stating that the pair wraps the same dict and is not itself on either path. The security suite gains one assertion through the persistence filter path, so it proves both enforcement points. Deletion is the owner-override route; wiring the helpers into the filter would change live behavior (the filter's rule is source-independent) and is not done.
- No change: the title-pending trio (live production surface; the Issue's claim corrected above).
- Each member is one change-step per the Issue's instruction, with the decision recorded in the commit message. Deletions are re-verified with `rg` at implementation time.

## Requirements
- `REQ-001`: Every listed member carries one recorded decision: absent from source (delete) or named intentional-contract/live record; the title-pending trio is recorded as live with the corrected claim.
- `REQ-002`: Deletions are limited to members with confirmed zero production callers at implementation time (re-verify with `rg`; `agent_12` is not evidence of liveness). A declaration or import whose only user is a deleted member is deleted in the same step (`ReductionCandidate`, the `get_token_count`, `ServiceSnapshot`, `Iterator`, and `contextmanager` imports).
- `REQ-003`: Test removal only where the case's sole subject is the removed member (including `test_cli_view.py::test_delegates_write_progress_to_outputport`); the protocol-shape parametrize list is updated, not deleted; the two `test_config_reload_transaction.py` history cases and their helper are removed because their subject is the deleted pair.
- `REQ-004`: The ephemeral pair is not touched before the enforcement trace; the trace result (recorded in Background) drives the decision, the docstring note names both enforcement points, and the security suite proves the persistence filter path under the recorded decision.
- `REQ-005`: The API inventory shows no stale entries: `agent_12` primary-API rows updated for deleted members; the manifest and `agent_13` are regenerated (`ReductionCandidate` is removed from both) and report no drift.
- `REQ-006`: Targeted tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/history.py` | Delete: `count_tokens_async` and the `snapshot_config`/`restore_config` pair, plus the `get_token_count` and `ServiceSnapshot` imports that only they use | REQ-001; REQ-002; zero `scripts/` callers confirmed in Step 3a | REQ-001; REQ-002 | `scripts/agent/history.py:15` `:25` `:153` `:172` `:242` (checked in Step 3a) | `tests/agent/test_history_manager.py`, `tests/agent/services/test_config_reload_transaction.py` | Verified |
| `tests/agent/test_history_manager.py` | Delete: `TestCountTokensAsync` and `TestConfigSnapshotAndRestore` (sole subjects are the removed members) | REQ-003 | REQ-003 | `tests/agent/test_history_manager.py:923-958` (the section header and `TestCountTokensAsync`), `:1703-1770` (`TestConfigSnapshotAndRestore`) (checked in Step 3a) | itself | Verified |
| `tests/agent/services/test_config_reload_transaction.py` | Delete: `test_history_restore_puts_back_the_limits_and_rebuilds_the_policy`, `test_history_restore_leaves_the_compression_counters_alone`, the helper `_make_history_manager`, and the `HistoryManager` and `HistorySelectionPolicy` imports only they use | REQ-003; the cases exercise the deleted `restore_config`; the transaction mechanism stays pinned by the rollback cases that use synthetic services | REQ-003 | `tests/agent/services/test_config_reload_transaction.py:17-18` `:155-165` `:490-533`; surviving rollback pins `:209-230` (checked in Step 3a) | itself | Verified |
| `scripts/agent/history_selection_policy.py` | Delete: `ordered_reduction_candidates`, the `ReductionCandidate` class (its only producer), and the module-docstring sentence that promises a caller | REQ-001; REQ-002; no caller at all confirmed in Step 3a | REQ-001; REQ-002 | `scripts/agent/history_selection_policy.py:8-9` `:32-42` `:147-177` (checked in Step 3a) | `tests/agent/test_history_selection_policy.py` | Verified |
| `tests/agent/test_history_selection_policy.py` | Delete: the `TestOrderedReductionCandidates` section, including the `ReductionCandidate` field-shape pin, and the `dataclasses` and `ReductionCandidate` imports when nothing else uses them | REQ-003 | REQ-003 | `tests/agent/test_history_selection_policy.py:14` `:395-487` (checked in Step 3a) | itself | Verified |
| `scripts/agent/cli_view.py` | Delete: the uncalled `CLIView.write_progress` forwarder | REQ-001; REQ-002; forwarder has no caller | REQ-001; REQ-002 | `scripts/agent/cli_view.py:109-112` (checked in Step 3a) | `tests/test_cli_view.py` | Verified |
| `tests/test_cli_view.py` | Delete: `test_write_progress`, `test_clear_progress`, and `test_delegates_write_progress_to_outputport` | REQ-003; the three cases exist only for the progress pair and its forwarder | REQ-003 | `tests/test_cli_view.py:141-148` `:202-206` (checked in Step 3a) | itself | Verified |
| `scripts/agent/output_port.py` | Delete: the protocol `write_progress`/`clear_progress` pair and the `CliOutputPort` implementations; keep `PROGRESS_CLEAR_WIDTH` when replrev001 has landed and reword its comment to name `CLIView.stop_spinner` as its reader | REQ-001; REQ-002; reachable only through the uncalled forwarder | REQ-001; REQ-002 | `scripts/agent/output_port.py:67` `:71` `:192` `:196` (checked in Step 3a) | `tests/test_output_port.py` | Verified |
| `tests/test_output_port.py` | Modify: remove `write_progress` and `clear_progress` from the protocol-shape parametrize list; delete the four cases that exercise the pair (`test_write_progress_method`, `test_clear_progress_method`, `test_clioutputport_write_progress_overwrites_line`, `test_clioutputport_clear_progress`) | REQ-003; the shape test pins the protocol contract and is updated, not deleted | REQ-003 | `tests/test_output_port.py:41-42` `:116-122` `:265-278` (checked in Step 3a) | itself | Verified |
| `scripts/agent/message_schema.py` | Modify: intentional-contract note naming the owner decision and both enforcement points; no deletion under the recorded decision | REQ-001; REQ-004; the helpers wrap `TRUSTED_SOURCES` and are on neither enforcement path | REQ-001; REQ-004 | `scripts/agent/message_schema.py:1-8` (module docstring), `:87` `:92` (the pair); the schema gate `:46`; persistence filter at `scripts/agent/session_message_repo.py:223-234` (checked in Step 3a) | `tests/agent/test_ephemeral_filtering_security.py` | Verified |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify: add a class `TestPersistenceFilterEnforcement` with one case through the production filter path (real in-memory DB through the `SessionMessageRepository`, rows with `_ephemeral`, `_memory_injected`, and neither key written through `replace_messages`, only the plain row stored); the existing `validate_message` cases already cover the append-time gate | REQ-004; recorded decision keeps the pair, so the suite must prove the persistence enforcement the note names | REQ-004 | `tests/agent/test_ephemeral_filtering_security.py:224-312` (`TestEphemeralOnlyFromTrustedSources`), `tests/agent/test_history_compression_consistency.py:45-56` (the `repo` fixture shape) (checked in Step 3a) | itself | Verified |
| `scripts/agent/conversation_state_manager.py` | Delete: the dead public `tool_override` and the `Iterator` and `contextmanager` imports only it uses; the adapter's private copy stays as the live implementation | REQ-001; REQ-002; Unresolved Question confirmed uncovered in Step 3a | REQ-001; REQ-002 | `scripts/agent/conversation_state_manager.py:18-19` `:340-349`; live private copy `scripts/agent/workflow_engine_adapter.py:222` `:443` (checked in Step 3a) | N/A: zero test references; behavior covered by the adapter suite | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate with `uv run python tools/generate_reference_table.py --manifests`; the `ReductionCandidate` entry (`:361-366`) is removed | REQ-005; the manifest lists public classes, and the deleted class is one | REQ-005 | `registry/manifests/agent_api.yaml:361-366` (checked in Step 3a) | N/A: generated file, verified by `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: regenerate with `uv run python tools/generate_reference_table.py --type agent` | REQ-005 | REQ-005 | `docs/23_agent/agent_13_reference-api-generated.md:87` (checked in Step 3a) | `check_docs_consistency.py --domain agent` | Verified |
| `docs/23_agent/agent_12_reference-api.md` | Modify: remove `count_tokens_async` from the HistoryManager Primary API row and `write_progress()` from the CLIView row | REQ-005; the rows list deleted members as primary API | REQ-005 | `docs/23_agent/agent_12_reference-api.md:143` `:169` (checked in Step 3a) | `check_docs_consistency.py --domain agent` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/session_message_repo.py` | The production enforcement point the security decision names; its filter rule (`:223-234`) is source-independent and must not be rewired through the helpers | REQ-004 |
| `scripts/agent/session.py` | The title-pending trio the plan leaves unchanged; confirm the live call chain before the correction is committed | REQ-001 |
| `scripts/agent/commands/session_title.py` | Production caller of `set_title_pending(True)` (`:98` `:130`), reachable through the `on_first_turn` wiring | REQ-001 |
| `scripts/agent/workflow_engine_adapter.py` | The live private `tool_override` (`:222` `:443`) that must stay working after the duplicate deletion | REQ-001; REQ-002 |
| `scripts/agent/services/config_reload.py` | The recorded no-history-step decision (`:328-331`) that makes the snapshot pair uncallable in production | REQ-002 |
| `registry/manifests/agent_api.yaml` | Manifest rows `:532-538` stay (pair kept); confirm no deleted member appears in the manifest before regeneration | REQ-005 |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The fan-in evidence these members distort; the decision style precedent reference | REQ-001 |
| `scripts/agent/context.py` | Behavior reference: `:88` reads `TRUSTED_SOURCES` directly (the live use of the vocabulary the pair wraps) | REQ-004 |
| The replrev001 output-port procedure (batch 20261222-101045, document 01) | The procedure that edits `clear_progress`; this Plan deletes that method (sequencing in Assumptions) | REQ-001 |
| The replrev001 CLI-view procedure (batch 20261222-101045, document 02) | The procedure that reads `PROGRESS_CLEAR_WIDTH` in `CLIView.stop_spinner`, which stays | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): Every member is absent from source or carries a named record: the docstring note for the ephemeral pair, the live-correction note in this Plan for the title trio, and the decision recorded in each change-step commit message.
- AC-2 (REQ-002): `rg` over `scripts/` at implementation time confirms zero production callers for every deleted member before removal, and `rg "ReductionCandidate|get_token_count|ServiceSnapshot" scripts/agent/history.py scripts/agent/history_selection_policy.py` reports nothing left over; `uv run ruff check` reports no unused import in the touched modules.
- AC-3 (REQ-003): No test whose subject is a live path is deleted; the protocol-shape list reflects the surviving protocol; `tests/test_cli_view.py` has no reference to the deleted forwarder.
- AC-4 (REQ-004): The security suite asserts persistence-filter enforcement through the production filter path in addition to the append-time gate it already covers; the `message_schema.py` docstring names both points.
- AC-5 (REQ-005): `agent_12` rows match the surviving members; `uv run python tools/generate_reference_table.py --check` reports no drift for the manifest and `agent_13`, and `ReductionCandidate` is gone from both.
- AC-6 (REQ-006): Targeted tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Tests
- REQ-003/REQ-004: targeted pytest on `tests/agent/test_history_manager.py`, `tests/agent/test_history_selection_policy.py`, `tests/agent/services/test_config_reload_transaction.py`, `tests/test_output_port.py`, `tests/test_cli_view.py`, `tests/agent/test_ephemeral_filtering_security.py`. No full-suite run.
- REQ-002: `tests/agent/commands/test_agent_cmd_session.py` and `tests/agent/commands/test_command_blocking_offload.py` mock `is_title_pending` and stay green without modification (title trio unchanged); `tests/agent/test_agent_session.py` real-object title pins stay green; the workflow adapter suite (`tests/agent/test_workflow_engine_adapter.py`) stays green, proving the adapter's private `tool_override` is the live path.
- REQ-004: the new persistence-filter assertion runs against an in-memory database through the real `SessionMessageRepository` in `tests/agent/test_ephemeral_filtering_security.py`.
- REQ-005: `uv run python tools/generate_reference_table.py --check`.
- REQ-006: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7 (the change is deletions plus one docstring, so no new executable lines need coverage).

## Documentation Impact
Required (the Issue's Documentation Impact): `docs/23_agent/agent_12_reference-api.md` rows `:143` `:169` lose the deleted members, named via `docs/00_index.md`'s "Document References by Task" mapping (API-reference row). `docs/23_agent/agent_13_reference-api-generated.md` and `registry/manifests/agent_api.yaml` are regenerated through `tools/generate_reference_table.py`: `ReductionCandidate` is a public class listed in both, so unlike the first draft's reading, the regeneration changes them. No new documentation content beyond the module-docstring intentional-contract note.

## Assumptions
- The title-pending trio is a live production surface and needs no change; the Issue's claim is disproved at `9f687a55e` (correction in Background). If the owner intended a different definition of "production caller" (excluding command modules), the trio decision reopens.
- `CommitPhase.HISTORY` (`scripts/agent/services/config_reload_transaction.py`, the enum member) stays as-is: no production step registers a history phase today, but the enum is a recorded contract of the reload transaction; not in the member list, recorded as an adjacent finding.
- The protocol-shape parametrize update is a modification, not a test deletion, per REQ-003.
- `scripts/` deletions shrink all affected modules well below the 32768 B gate; `test_history_manager.py` shrinks and is not a `scripts/` module.
- Sequencing with replrev001 (spinner clear, procedure batch 20261222-101045): it edits `CliOutputPort.clear_progress`, strengthens `test_clioutputport_clear_progress`, and reads the new `PROGRESS_CLEAR_WIDTH` in `CLIView.stop_spinner`. Recommended order is replrev001 first; this Plan then deletes `clear_progress`, `write_progress`, their tests, and the forwarder, and keeps `PROGRESS_CLEAR_WIDTH` in `output_port.py` (its reader `CLIView.stop_spinner` stays), rewording its comment. If this Plan is implemented first, replrev001's `clear_progress` edit and test strengthening are moot and are skipped when its procedure is executed.
- Sequencing with replrev004 and replrev005 on `conversation_state_manager.py`: they edit `handle_history_compression` and the persistence-boundary parameter, this Plan deletes `tool_override` (a different, adjacent method); the edits do not overlap in lines, and each procedure re-reads its cited lines at implementation time. The `Iterator`/`contextmanager` imports are removed only if nothing else in the module uses them at that time.
- `HistoryManager.apply_config` and `shared.token_counter.get_token_count` become test-only surfaces after this change; they are recorded as adjacent findings and not deleted here (not in the member list).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Per-member decision style (delete vs intentional contract) is the owner's call; this Plan proceeds on the recorded recommendations | No per-member recorded decision beyond the `LatencySnapshot` precedent style | Owner decision. Recommended: delete the six zero-caller members, record the ephemeral pair as an intentional contract with the enforcement-point note, keep the title trio as live (claim corrected); owner may flip any single member to record or delete | False |
| UNK-02 | Whether `ConversationStateManager.tool_override` should be deleted or the adapter should delegate to it (the Issue's Unresolved Question, `Needs confirmation` before adding to the member list) | None remaining — coverage confirmed uncovered by scan in Step 2 (zero `scripts/` and zero `tests/` references) | Confirmation obtained; member added with the recommended deletion. Alternative: consolidate by making the adapter's private copy delegate to the public one (behavior-preserving); owner may choose this instead | False |
| UNK-03 | Whether the ephemeral-key pair is recorded as an intentional contract or deleted, given enforcement runs in `validate_message` and the repository filter, neither of which calls the pair | No recorded decision naming the pair's owner | Owner decision. Recommended: record (this Plan's decision), because deleting it erases the source-id vocabulary the docs and manifest already expose and the Issue's own constraint prefers documenting the enforcement route; deletion remains the override, then the manifest rows and `agent_13` regenerate in the same change | False |
| UNK-04 | Whether `ReductionCandidate` is deleted with `ordered_reduction_candidates` or kept as a recorded type contract | No recorded decision; not named by the Issue | Owner decision. Recommended: delete, because its only producer is the deleted member and keeping a public class nothing constructs repeats the problem this Plan removes; keeping it means the shape pin, the manifest entry, and `agent_13` row stay and rows 4, 5, 13, 14 shrink | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/history.py` | Delete | Low: zero-caller members and three imports removed; no live path affected | 2 | High (91% single author) | not applicable (rsynced) |
| `tests/agent/test_history_manager.py` | Delete | Low: sole-subject cases or rows removed, or one new case | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_transaction.py` | Delete | Low: sole-subject cases or rows removed, or one new case | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/history_selection_policy.py` | Delete | Low: zero-caller member and its return type removed, plus the docstring sentence | 1 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_history_selection_policy.py` | Delete | Low: sole-subject cases or rows removed, or one new case | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/cli_view.py` | Delete | Low: uncalled forwarder deleted | 4 | High (97% single author) | not applicable (rsynced) |
| `tests/test_cli_view.py` | Delete | Low: sole-subject cases or rows removed, or one new case | 3 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/output_port.py` | Delete | Medium: protocol contract members deleted; the interface shape pins change in the same pass, and replrev001 edits the same method | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/test_output_port.py` | Modify | Low: sole-subject cases or rows removed, or one new case | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/message_schema.py` | Modify | Low: docstring note added only; no behavior change | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify | Low: sole-subject cases or rows removed, or one new case | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Delete | Low: dead duplicate deleted; replrev004 and replrev005 edit other methods of the same file | 6 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated file, one class entry removed | 63 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low: generated page, one row removed | 36 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Low: sole-subject cases or rows removed, or one new case | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B, 15 targets: 8 delete or delete-heavy, 7 modify or regenerate): deletions remove no live edge. Import edges that disappear: `agent.history` → `shared.config_undo` (used only by the deleted pair), the `get_token_count` use of `shared.token_counter` in `agent.history` (`get_exact_token_count` stays), and `contextlib` in the state manager; `agent.cli_view` keeps its `agent.output_port` edge for the surviving protocol methods and for `PROGRESS_CLEAR_WIDTH` when replrev001 has landed. No new edge is added, so `lint-imports` cannot regress.
- Consumer scan (Step 3a, `rg` over `scripts/`, `tests/`, `docs/`, `registry/`): `count_tokens_async`, `snapshot_config`/`restore_config`, `ordered_reduction_candidates`, `ReductionCandidate`, `write_progress`/`clear_progress`, and `tool_override` have no `scripts/` caller outside their own definitions, the `CLIView` forwarder, and the adapter's separate private copy; docs reference only `agent_12:143` `:169`, `agent_13:87` (the class), and the manifest `:362` (the class); tests reference them only in the sole-subject sections named in the target rows plus `test_cli_view.py:202-206` and the transaction cases. ADR citation candidates are unrelated test-name collisions, `not affected: citation lines only`.
- Predictable fallout: all target modules shrink; no baseline row changes (`check_docstrings_baseline.txt` has no row for the deleted members). Pinned counts covered in Tests.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`): see Affected areas.
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable. No `config/` change, so `deploy.sh` impact is the normal `scripts/` rsync.

## Implementation steps
1. **Phase 1: Pre-verification**
   - [ ] Re-verify with `rg` that every member slated for deletion has zero `scripts/` callers at implementation time (REQ-002; all `scripts/` target files).
2. **Phase 2: Per-member change-steps** (one member or pair per step, decision recorded in each commit message per the Issue's instruction)
   - [ ] Delete `count_tokens_async`, the `get_token_count` import, and its sole-subject test class (REQ-001; REQ-002; REQ-003; `scripts/agent/history.py`, `tests/agent/test_history_manager.py`).
   - [ ] Delete `snapshot_config`/`restore_config` and the `ServiceSnapshot` import, delete the sole-subject test class, and delete the two transaction cases with their helper and imports (REQ-001; REQ-002; REQ-003; `scripts/agent/history.py`, `tests/agent/test_history_manager.py`, `tests/agent/services/test_config_reload_transaction.py`).
   - [ ] Delete `ordered_reduction_candidates`, `ReductionCandidate`, and the docstring sentence, and delete the sole-subject test section (REQ-001; REQ-002; REQ-003; `scripts/agent/history_selection_policy.py`, `tests/agent/test_history_selection_policy.py`).
   - [ ] Delete the `CLIView` forwarder first, then the `CliOutputPort` progress protocol members and implementations; update the shape parametrize list; delete the sole-subject cases (REQ-001; REQ-002; REQ-003; `scripts/agent/cli_view.py`, `tests/test_cli_view.py`, `scripts/agent/output_port.py`, `tests/test_output_port.py`).
   - [ ] Add the intentional-contract note for `is_trusted_source`/`get_allowed_ephemeral_keys` naming both enforcement points, and add the persistence-filter assertion (REQ-001; REQ-004; `scripts/agent/message_schema.py`, `tests/agent/test_ephemeral_filtering_security.py`).
   - [ ] Delete the dead `ConversationStateManager.tool_override` duplicate and its two imports; the adapter's private copy stays (REQ-001; REQ-002; `scripts/agent/conversation_state_manager.py`).
3. **Phase 3: Documentation and inventory**
   - [ ] Update the manifest and the generated page by regenerating them (REQ-005; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
   - [ ] Update the `agent_12` primary-API rows (REQ-005; `docs/23_agent/agent_12_reference-api.md`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files, including the mypy form named by AC-6 (REQ-006; all target files).

### Release units
**Unit**: unowned-surfaces-removal | **Phases**: 2, 3 | **Reason**: the drift gate for the generated inventory fails when `ReductionCandidate` is deleted without regenerating the manifest and `agent_13`, and `agent_12` must not list members that no longer exist.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Deleted members | Unit | `uv run pytest tests/agent/test_history_manager.py tests/agent/test_history_selection_policy.py tests/agent/services/test_config_reload_transaction.py tests/test_output_port.py tests/test_cli_view.py` | Remaining pins pass; deleted-member cases gone; shape list matches the surviving protocol |
| Ephemeral enforcement | Integration (in-memory DB) | `uv run pytest tests/agent/test_ephemeral_filtering_security.py` | Helper pins and append-time cases pass; the new case proves the persistence filter path |
| Title trio and adapter live paths | Unit | `uv run pytest tests/agent/test_agent_session.py tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py tests/agent/test_workflow_engine_adapter.py` | Unchanged; green without modification |
| Docs and inventory | Static checks | `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_consistency.py --domain agent` | `agent_12` rows match surviving members; manifest and `agent_13` report no drift |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean (no unused import); `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the protocol-shape parametrize list is a frozen contract pin, so the progress-pair deletion changes the protocol contract itself, not just a test → **Mitigation**: recorded as UNK-01; the shape test is updated in the same change, and the CLIView suite plus `agent_12` row confirm no live caller depended on it, and the forwarder test missed by the first draft (`test_cli_view.py:202-206`) is now listed.
- **Risk**: removing the two `test_config_reload_transaction.py` history cases loses the transaction's coverage of a snapshot/restore-shaped step → **Mitigation**: the transaction's rollback behavior stays pinned by the runtime-tools and prompt cases; only the fixture that used an uncallable member goes, and re-anchoring is the fallback if any assertion is unique to the snapshot shape.
- **Risk**: deleting `ConversationStateManager.tool_override` could break a future command path that intended to use it → **Mitigation**: the live path uses its own private copy; consolidation remains the owner's alternative recorded in UNK-02.
- **Risk**: the title-pending correction contradicts the Issue's claim, so an implementer following the Issue alone could delete a live surface → **Mitigation**: Background records the production call chain; AC-1 requires the correction record before any change to `session.py`.
- **Risk**: replrev001 and this Plan both touch the progress pair, so implementing them in the wrong order wastes or conflicts with an edit → **Mitigation**: the recommended order and the skip rule are recorded in Assumptions and in the output-port row; `PROGRESS_CLEAR_WIDTH` is kept either way because the spinner still reads it.
- **Risk**: deleting `ReductionCandidate` changes the public class inventory → **Mitigation**: recorded as UNK-04 with the recommendation; the regeneration rows make the manifest and `agent_13` follow in the same change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pre-verification of zero production callers | Completed | — | 20261222-162900 | rg over scripts/ shows zero callers; code landed in ff583880a |
| 2 | Per-member change-steps | Completed | — | 20261222-162757 |  |
| 3 | Docs and inventory regeneration | Completed | — | 20261222-162757 |  |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-110744_01_scripts_agent_history.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-110744_04_scripts_agent_history_selection_policy.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-110744_06_scripts_agent_cli_view.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-110744_08_scripts_agent_output_port.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-110744_10_scripts_agent_message_schema.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-110744_12_scripts_agent_conversation_state_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-110744_13_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-110744_14_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-110744_15_docs_23_agent_agent_12_reference-api.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010544_replrev007_unowned-public-surfaces.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-103831
- **Evidence revision**: 0c3ef37841fe6c9db300cf99a96f1fe53e866f25
- **Related target files**: `scripts/agent/history.py`, `tests/agent/test_history_manager.py`, `tests/agent/services/test_config_reload_transaction.py`, `scripts/agent/history_selection_policy.py`, `tests/agent/test_history_selection_policy.py`, `scripts/agent/cli_view.py`, `tests/test_cli_view.py`, `scripts/agent/output_port.py`, `tests/test_output_port.py`, `scripts/agent/message_schema.py`, `tests/agent/test_ephemeral_filtering_security.py`, `scripts/agent/conversation_state_manager.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/23_agent/agent_12_reference-api.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes + Acceptance Criteria; all six zero-caller claims and the title-trio claim verified in Step 3a (`cmd_session.py:119`, `session_title.py:98`) | all `scripts/` target rows | Phase 2 | AC-1 | Validation plan rows 1, 3 | Confirmed by repository evidence |
| REQ-002 | Constraints; `rg` over `scripts/` results recorded in Background; cascade of dead declarations and imports verified at `history_selection_policy.py:32`, `history.py:15` `:25`, `conversation_state_manager.py:18-19` | all `scripts/` target rows | Phase 1, Phase 2 | AC-2 | Validation plan rows 1, 5 | Confirmed by repository evidence |
| REQ-003 | Constraints; sole-subject test subjects verified at `test_history_manager.py:923-958` `:1703-1770`, `test_history_selection_policy.py:395-487`, `test_output_port.py:116-122` `:265-278`, `test_cli_view.py:141-148` `:202-206`; shape list `:41-42` is updated, not deleted | test target rows | Phase 2 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Required Changes; enforcement trace verified in Step 3a: append-time gate `scripts/agent/message_schema.py:46`, persistence filter `scripts/agent/session_message_repo.py:223-234`, helpers uncalled in `scripts/` | `scripts/agent/message_schema.py`, `tests/agent/test_ephemeral_filtering_security.py` | Phase 2 | AC-4 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Documentation Impact; `agent_12:143` `:169`, `agent_13:87`, `agent_api.yaml:361-366` verified | `docs/23_agent/agent_12_reference-api.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md` | Phase 3 | AC-5 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-006 | Testing Expectations | all target files | Phase 4 | AC-6 | Validation plan row 5 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-110744 -->
