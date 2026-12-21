## Goal
- Resolve each reviewed turn-runtime public member to one recorded decision — delete the members kept alive only by tests, record the helpers that stay as intentional contracts with a named owner, and correct the one member the Issue's claim about production call sites disproves at current source.

## Priority
Low

## Scope
- **In-Scope**: the per-member decision record; the confirmed-zero-caller deletions; the protocol-shape pin update for the deleted pair; the enforcement assertion through the production filter path; the docstring intentional-contract note; the API-reference rows for deleted members; the title-pending claim correction.
- **Out-of-Scope**: test-side consolidation (duplicate test class names, tracked separately as an unadjudicated review observation); `CommitPhase.HISTORY` itself (adjacent finding recorded below, not in the member list); `/undo` semantics; the repository filter rule itself (`session_message_repo.py:223-234`, the entry point's own rule, unchanged).
- **Dependencies**: `implementations/20261220-213855_*` (precedent, landed) — the delete-or-record decision style this Plan follows (the recorded removal branch of the dead `LatencySnapshot` surface). `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — the fan-in evidence these members distort. No open Plan or Issue dependency.

## Background
Verified at current source (Step 2, `rg` over `scripts/`):
- `HistoryManager.count_tokens_async` (`scripts/agent/history.py:242`): no `scripts/` caller; kept alive by `tests/agent/test_history_manager.py:923-952` whose sole subject is the member. The live token path uses the sync `count_tokens`.
- `HistorySelectionPolicy.ordered_reduction_candidates` (`scripts/agent/history_selection_policy.py:147`): no caller at all; the module docstring sentence (`:8-9`) promises a caller that applies the order; kept alive by `tests/agent/test_history_selection_policy.py:395-477` (sole subject).
- `HistoryManager.snapshot_config`/`restore_config` (`scripts/agent/history.py:153` `:172`): zero `scripts/` callers. The production reload never registers a HistoryManager step — the recorded decision at `scripts/agent/services/config_reload.py:328-331` states every history value is startup-only, so no step (and no undo token) can use the pair. The `shared.config_undo.ServiceSnapshot` import at `history.py:15` exists only for `snapshot_config`'s return type. Pins: `test_history_manager.py:1704-1766` (sole subject) and two cases in `tests/agent/services/test_config_reload_transaction.py:489-533` whose subject is the transaction mechanism, not the members.
- `CliOutputPort.write_progress`/`clear_progress` (`scripts/agent/output_port.py:67` `:71` protocol, `:192` `:196` implementation): no production caller; the only `scripts/` reference is the `CLIView.write_progress` forwarder (`cli_view.py:109-112`), itself uncalled. Pins: the protocol-shape parametrize list (`tests/test_output_port.py:41-42`), behavior cases (`test_output_port.py:116-122` `:265-278`), `tests/test_cli_view.py:141-147`. `docs/23_agent/agent_12_reference-api.md:169` lists `write_progress()` as a primary API.
- `is_trusted_source`/`get_allowed_ephemeral_keys` (`scripts/agent/message_schema.py:87` `:92`): no `scripts/` caller. The enforcement trace (the Issue's required step, done in Step 2): production ephemeral filtering runs as the inline rule in `scripts/agent/session_message_repo.py:223-234` and does not consult the helpers, so today the security suite (`tests/agent/test_ephemeral_filtering_security.py:279-297`) proves the helper, not the enforcement. Manifest rows `registry/manifests/agent_api.yaml:532-538`, generated inventory `docs/23_agent/agent_13_reference-api-generated.md:122-123`.
- Title-pending trio (`scripts/agent/session.py:154` `:247` `:255`): the Issue's claim is false at current source. `set_title_pending(True)` is called in production from `scripts/agent/commands/session_title.py:98` (reachable through the `on_first_turn` wiring at `scripts/agent/startup_component_init.py:124`), `is_title_pending` has a production call site at `scripts/agent/commands/cmd_session.py:121`, and `_title_pending_ids` gains entries in production. Decision: keep, live surface; correction recorded here.
- `ConversationStateManager.tool_override` (`scripts/agent/conversation_state_manager.py:341`, the Issue's Unresolved Question): confirmed genuinely uncovered — zero call sites in `scripts/` and zero in `tests/`; the live path uses the adapter's own private copy (`scripts/agent/workflow_engine_adapter.py:443`, called at `:222`), a separate implementation with the same body. Decision recorded below; the confirmation resolves the Issue's `Needs confirmation` gate.
- `docs/23_agent/agent_12_reference-api.md:143` lists `count_tokens_async` as a primary API.

## Problem
Six members are contracts maintainers must honor while no production failure path can exercise them; the security pair additionally shows enforcement living in the repository filter while the tested helpers gate on a source-id vocabulary nothing uses. One member the Issue lists is in fact live, so acting on its claim would delete a working surface.

## Reason for Change
The repository already settled this decision style for the dead `LatencySnapshot` surface; the reviewed modules carry the same shape, and ADR-019 fan-in readings plus the generated inventory overstate live coupling built on the uncalled members.

## Implementation Intent
Recorded decisions (proceeding on recommendations; owner may override — see Unknowns):
- Delete (zero production callers confirmed at `9f687a55e`): `count_tokens_async`, `ordered_reduction_candidates` (plus the docstring sentence that promises its caller), the `snapshot_config`/`restore_config` pair (plus the now-unused `ServiceSnapshot` import), the `CliOutputPort` progress write/clear pair plus the uncalled `CLIView` forwarder, and the dead `ConversationStateManager.tool_override` duplicate (the adapter's private copy stays as the live implementation).
- Record as intentional contract: the `is_trusted_source`/`get_allowed_ephemeral_keys` pair stays, with the owner note recorded in the module docstring naming the enforcement point (`session_message_repo.py:223-234`), and the security suite gains an assertion through the production filter path so the suite proves enforcement, not only the helper. Deletion is the owner-override route; the Issue's constraint ("wire or document that route instead of deleting") cannot be met by wiring the helpers into the filter because the filter's rule is source-independent and wiring would change live behavior.
- No change: the title-pending trio (live production surface; the Issue's claim corrected above).
- Each member is one change-step per the Issue's instruction, with the decision recorded in the commit message. Deletions are re-verified with `rg` at implementation time.

## Requirements
- `REQ-001`: Every listed member carries one recorded decision: absent from source (delete) or named intentional-contract/live record; the title-pending trio is recorded as live with the corrected claim.
- `REQ-002`: Deletions are limited to members with confirmed zero production callers at implementation time (re-verify with `rg`; `agent_12` is not evidence of liveness).
- `REQ-003`: Test removal only where the case's sole subject is the removed member; the protocol-shape parametrize list is updated, not deleted, and the two `test_config_reload_transaction.py` cases are re-anchored or removed only if their subject collapses to the member.
- `REQ-004`: The ephemeral pair is not touched before the enforcement trace; the trace result (recorded in Background) drives the decision, and the security suite proves the production enforcement point under the recorded decision.
- `REQ-005`: The API inventory shows no stale entries: `agent_12` primary-API rows updated for deleted members; `agent_13` regeneration reports no drift (under the recorded decision no deleted member appears in the manifest).
- `REQ-006`: Targeted tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Implementation Target Files
**Freeze status**: Draft

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/history.py` | Delete: `count_tokens_async` and the `snapshot_config`/`restore_config` pair, plus the `ServiceSnapshot` import the pair alone uses | REQ-001; REQ-002; zero `scripts/` callers confirmed in Step 2 | REQ-001; REQ-002 | `scripts/agent/history.py:15` `:153` `:172` `:242` (checked in Step 2) | `tests/agent/test_history_manager.py` | Verified |
| `scripts/agent/history_selection_policy.py` | Delete: `ordered_reduction_candidates`; update the docstring sentence that promises a caller | REQ-001; REQ-002; no caller at all confirmed in Step 2 | REQ-001; REQ-002 | `scripts/agent/history_selection_policy.py:8-9` `:147` (checked in Step 2) | `tests/agent/test_history_selection_policy.py` | Verified |
| `scripts/agent/output_port.py` | Delete: the protocol `write_progress`/`clear_progress` pair and the `CliOutputPort` implementations | REQ-001; REQ-002; reachable only through the uncalled forwarder | REQ-001; REQ-002 | `scripts/agent/output_port.py:67` `:71` `:192` `:196` (checked in Step 2) | `tests/test_output_port.py` | Verified |
| `scripts/agent/cli_view.py` | Delete: the uncalled `CLIView.write_progress` forwarder | REQ-001; REQ-002; forwarder has no caller | REQ-001; REQ-002 | `scripts/agent/cli_view.py:109-112` (checked in Step 2) | `tests/test_cli_view.py` | Verified |
| `scripts/agent/message_schema.py` | Modify: intentional-contract note naming the owner decision and the production enforcement point; no deletion under the recorded decision | REQ-001; REQ-004; helpers are not the enforcement point | REQ-001; REQ-004 | `scripts/agent/message_schema.py:87` `:92`; enforcement point `scripts/agent/session_message_repo.py:223-234` (checked in Step 2) | `tests/agent/test_ephemeral_filtering_security.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Delete: the dead public `tool_override` duplicate; the adapter's private copy stays as the live implementation | REQ-001; REQ-002; Unresolved Question confirmed uncovered in Step 2 | REQ-001; REQ-002 | `scripts/agent/conversation_state_manager.py:341`; live private copy `scripts/agent/workflow_engine_adapter.py:222` `:443` (checked in Step 2) | none (zero test references) | Verified |
| `tests/agent/test_history_manager.py` | Delete: the `TestCountTokensAsync` section and the sole-subject snapshot/restore reversibility class | REQ-003; sole subject is the removed members | REQ-003 | `tests/agent/test_history_manager.py:923-952` `:1704-1766` (checked in Step 2) | itself | Verified |
| `tests/agent/test_history_selection_policy.py` | Delete: the sole-subject `ordered_reduction_candidates` section | REQ-003 | REQ-003 | `tests/agent/test_history_selection_policy.py:395-477` (checked in Step 2) | itself | Verified |
| `tests/agent/services/test_config_reload_transaction.py` | Modify: re-anchor or remove the two history cases; their subject is the transaction mechanism, so the rollback coverage moves to a service that has a real production step | REQ-003; members have no production caller, so the pair cannot stay exercised as a fixture after deletion | REQ-003 | `tests/agent/services/test_config_reload_transaction.py:489-533` (checked in Step 2) | itself | Verified |
| `tests/test_output_port.py` | Modify: update the protocol-shape parametrize list; delete the sole-subject behavior cases | REQ-003; the shape test pins the protocol contract, not only the deleted members | REQ-003 | `tests/test_output_port.py:41-42` `:116-122` `:265-278` (checked in Step 2) | itself | Verified |
| `tests/test_cli_view.py` | Delete: the sole-subject forwarder cases | REQ-003 | REQ-003 | `tests/test_cli_view.py:141-147` (checked in Step 2) | itself | Verified |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify: add the enforcement assertion through the production filter path (real DB fixture, message with `allowed` and `disallowed` keys through `replace_messages`) so the suite proves enforcement, not only the helper | REQ-004; recorded decision keeps the pair | REQ-004 | `tests/agent/test_ephemeral_filtering_security.py:279-297` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_12_reference-api.md` | Modify: remove the deleted members from the two Primary API rows | REQ-005; the rows currently list deleted members as primary API | REQ-005 | `docs/23_agent/agent_12_reference-api.md:143` `:169` (checked in Step 2) | `check_docs_consistency.py --domain agent` | Verified |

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

## Acceptance Criteria
- AC-1 (REQ-001): Every member is absent from source or carries a named record: the docstring note for the ephemeral pair, the live-correction note in this Plan for the title trio, and the decision recorded in each change-step commit message.
- AC-2 (REQ-002): `rg` over `scripts/` at implementation time confirms zero production callers for every deleted member before removal.
- AC-3 (REQ-003): No test whose subject is a live path is deleted; the protocol-shape list reflects the surviving protocol.
- AC-4 (REQ-004): The security suite asserts enforcement through the production filter path, not only the helper.
- AC-5 (REQ-005): `agent_12` rows match the surviving members; `uv run python tools/generate_reference_table.py` reports no drift for `agent_13`.
- AC-6 (REQ-006): Targeted tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Tests
- REQ-003/REQ-004: targeted pytest on `tests/agent/test_history_manager.py`, `tests/agent/test_history_selection_policy.py`, `tests/agent/services/test_config_reload_transaction.py`, `tests/test_output_port.py`, `tests/test_cli_view.py`, `tests/agent/test_ephemeral_filtering_security.py`. No full-suite run.
- REQ-002: `tests/agent/commands/test_agent_cmd_session.py` and `tests/agent/commands/test_command_blocking_offload.py` mock `is_title_pending` and stay green without modification (title trio unchanged); `tests/agent/test_agent_session.py` real-object title pins stay green.
- REQ-004: the new enforcement assertion runs against the real DB fixture in `tests/agent/test_ephemeral_filtering_security.py`.
- REQ-006: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.

## Documentation Impact
Required (the Issue's Documentation Impact): `docs/23_agent/agent_12_reference-api.md` rows `:143` `:169` lose the deleted members, named via `docs/00_index.md`'s "Document References by Task" mapping (API-reference row). `docs/23_agent/agent_13_reference-api-generated.md` is regenerated through `tools/generate_reference_table.py` from `registry/manifests/agent_api.yaml`: under the recorded decision the manifest rows for the ephemeral pair stay and no deleted member appears in the manifest, so the regeneration reports no drift. No new documentation content beyond the module-docstring intentional-contract note.

## Assumptions
- The title-pending trio is a live production surface and needs no change; the Issue's claim is disproved at `9f687a55e` (correction in Background). If the owner intended a different definition of "production caller" (excluding command modules), the trio decision reopens.
- `CommitPhase.HISTORY` (`scripts/agent/services/config_reload_transaction.py:53`) stays as-is: no production step registers a history phase today, but the enum is a recorded contract of the reload transaction; not in the member list, recorded as an adjacent finding.
- The protocol-shape parametrize update is a modification, not a test deletion, per REQ-003.
- `scripts/` deletions shrink all affected modules well below the 32768 B gate; `test_history_manager.py` shrinks and is not a `scripts/` module.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Per-member decision style (delete vs intentional contract) is the owner's call; this Plan proceeds on the recorded recommendations | No per-member recorded decision beyond the `LatencySnapshot` precedent style | Owner decision. Recommended: delete the six zero-caller members, record the ephemeral pair as an intentional contract with the enforcement-point note, keep the title trio as live (claim corrected); owner may flip any single member to record or delete | False |
| UNK-02 | Whether `ConversationStateManager.tool_override` should be deleted or the adapter should delegate to it (the Issue's Unresolved Question, `Needs confirmation` before adding to the member list) | None remaining — coverage confirmed uncovered by scan in Step 2 (zero `scripts/` and zero `tests/` references) | Confirmation obtained; member added with the recommended deletion. Alternative: consolidate by making the adapter's private copy delegate to the public one (behavior-preserving); owner may choose this instead | False |
| UNK-03 | Whether the ephemeral-key pair is recorded as an intentional contract or deleted, given enforcement runs in the repository filter | No recorded decision naming the pair's owner | Owner decision. Recommended: record (this Plan's decision), because deleting it erases the source-id vocabulary the docs and manifest already expose and the Issue's own constraint prefers documenting the enforcement route; deletion remains the override, then the manifest rows and `agent_13` regenerate in the same change | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/history.py` | Delete | Low: zero-caller members removed; no live path affected | 2 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/history_selection_policy.py` | Delete | Low: zero-caller member deleted plus the docstring sentence | 1 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/output_port.py` | Delete | Medium: protocol contract members deleted; the interface shape pins change in the same pass | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/cli_view.py` | Delete | Low: uncalled forwarder deleted | 4 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/message_schema.py` | Modify | Low: docstring note added only; no behavior change | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Delete | Low: dead duplicate deleted; the adapter private copy owns the live path | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_history_manager.py` | Delete | Low: sole-subject cases removed | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_history_selection_policy.py` | Delete | Low: sole-subject section removed | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_transaction.py` | Modify | Medium: cases whose subject is the transaction mechanism are re-anchored to a service with a real production step | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/test_output_port.py` | Modify | Medium: protocol shape pin list updated | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/test_cli_view.py` | Delete | Low: sole-subject cases removed | 3 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_ephemeral_filtering_security.py` | Modify | Medium: new enforcement assertion against the live filter path | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Low: two Primary API rows | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B, 13 targets): deletions remove no live edge. One import edge disappears (`agent.history` → `shared.config_undo`, used only by the deleted pair); `agent.cli_view` keeps its `agent.output_port` edge for the surviving protocol methods. The message_schema pair stays typing-and-docstring only; no consumer change. No import-cycle risk: the removed edge points downward already (agent → shared), and no new edge is added.
- Consumer scan (Step 3, `tools/scan_change_consumers.py`): `snapshot_config` — 4 direct `scripts/` candidates (definitions and the import, all target rows), test candidates under target rows, 6 ADR citation candidates are unrelated test-name collisions (the ADR lines cite `test_orchestrator.py` test names containing no reference to the member), `not affected: citation lines only`; `write_progress` — 4 direct candidates (protocol, implementation, forwarder, all target rows), 1 direct docs candidate (the `agent_12` row, target row), 1 ADR citation candidate is a collision on an unrelated `McpServerStartup` citation line; `is_trusted_source` — manifest and generated-inventory rows stay under the recorded decision, `test_ephemeral_filtering_security.py` becomes a target row. Title trio: command-module call sites (`cmd_session.py:121`, `session_title.py:98` `:130`) recorded in Background; no target row.
- Predictable fallout: all target modules shrink; no baseline row changes (`check_docstrings_baseline.txt` has no row for the deleted members, the pair's module rows stay because the module stays). Pinned counts covered in Tests.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`).
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable. No `config/` change, so `deploy.sh` impact is the normal `scripts/` rsync.

## Implementation steps
1. **Phase 1: Pre-verification**
   - [ ] Re-verify with `rg` that every member slated for deletion has zero `scripts/` callers at implementation time (REQ-002; all `scripts/` target files).
2. **Phase 2: Per-member change-steps** (one member or pair per step, decision recorded in each commit message per the Issue's instruction)
   - [ ] `count_tokens_async`: delete member and its sole-subject test class (REQ-001; REQ-003; `scripts/agent/history.py`, `tests/agent/test_history_manager.py`).
   - [ ] `ordered_reduction_candidates`: delete member, fix the docstring sentence, delete its sole-subject test section (REQ-001; REQ-003; `scripts/agent/history_selection_policy.py`, `tests/agent/test_history_selection_policy.py`).
   - [ ] `snapshot_config`/`restore_config`: delete the pair and the `ServiceSnapshot` import, delete the sole-subject test class, re-anchor or remove the two transaction cases (REQ-001; REQ-003; `scripts/agent/history.py`, `tests/agent/test_history_manager.py`, `tests/agent/services/test_config_reload_transaction.py`).
   - [ ] `CliOutputPort` progress pair: delete protocol members, implementations, and the `CLIView` forwarder; update the shape parametrize list; delete sole-subject behavior cases (REQ-001; REQ-003; `scripts/agent/output_port.py`, `scripts/agent/cli_view.py`, `tests/test_output_port.py`, `tests/test_cli_view.py`).
   - [ ] `is_trusted_source`/`get_allowed_ephemeral_keys`: record the intentional-contract note naming the enforcement point; add the enforcement assertion through the production filter path (REQ-001; REQ-004; `scripts/agent/message_schema.py`, `tests/agent/test_ephemeral_filtering_security.py`).
   - [ ] `ConversationStateManager.tool_override`: delete the dead duplicate; the adapter's private copy stays (REQ-001; REQ-002; `scripts/agent/conversation_state_manager.py`).
3. **Phase 3: Documentation and inventory**
   - [ ] Update the `agent_12` primary-API rows; regenerate the inventory and confirm no drift (REQ-005; `docs/23_agent/agent_12_reference-api.md`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files, including the mypy form named by AC-6 (REQ-006; all target files).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Deleted members | Unit | `uv run pytest tests/agent/test_history_manager.py tests/agent/test_history_selection_policy.py tests/agent/services/test_config_reload_transaction.py tests/test_output_port.py tests/test_cli_view.py` | Remaining pins pass; deleted-member cases gone; shape list matches the surviving protocol |
| Ephemeral enforcement | Integration (real DB fixture) | `uv run pytest tests/agent/test_ephemeral_filtering_security.py` | Helper pins pass; the new enforcement assertion proves the production filter path |
| Title trio and adapter live paths | Unit | `uv run pytest tests/agent/test_agent_session.py tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py tests/agent/test_workflow_engine_adapter.py` | Unchanged; green without modification |
| Docs and inventory | Static checks | `uv run python tools/generate_reference_table.py` and `uv run python tools/check_docs_consistency.py --domain agent` | `agent_12` rows match surviving members; `agent_13` reports no drift |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the protocol-shape parametrize list is a frozen contract pin, so the progress-pair deletion changes the protocol contract itself, not just a test → **Mitigation**: recorded as UNK-01; the shape test is updated in the same change, and the CLIView suite plus `agent_12` row confirm no live caller depended on it.
- **Risk**: removing the two `test_config_reload_transaction.py` history cases loses the transaction's coverage of a snapshot/restore-shaped step → **Mitigation**: the transaction's rollback behavior stays pinned by the runtime-tools and prompt cases; only the fixture that used an uncallable member goes, and re-anchoring is the fallback if any assertion is unique to the snapshot shape.
- **Risk**: deleting `ConversationStateManager.tool_override` could break a future command path that intended to use it → **Mitigation**: the live path uses its own private copy; consolidation remains the owner's alternative recorded in UNK-02.
- **Risk**: the title-pending correction contradicts the Issue's claim, so an implementer following the Issue alone could delete a live surface → **Mitigation**: Background records the production call chain; AC-1 requires the correction record before any change to `session.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pre-verification of zero production callers | Pending | — | — | |
| 2 | Per-member change-steps | Pending | — | — | |
| 3 | Docs and inventory regeneration | Pending | — | — | |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | |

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
- **Source issue**: `issues/20261221-010544_replrev007_unowned-public-surfaces.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-103831
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/history.py`, `scripts/agent/history_selection_policy.py`, `scripts/agent/output_port.py`, `scripts/agent/cli_view.py`, `scripts/agent/message_schema.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/test_history_manager.py`, `tests/agent/test_history_selection_policy.py`, `tests/agent/services/test_config_reload_transaction.py`, `tests/test_output_port.py`, `tests/test_cli_view.py`, `tests/agent/test_ephemeral_filtering_security.py`, `docs/23_agent/agent_12_reference-api.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes + Acceptance Criteria; all six zero-caller claims and the title-trio claim verified in Step 2 (`cmd_session.py:121`, `session_title.py:98`) | all `scripts/` target rows | Phase 2 | AC-1 | Validation plan rows 1, 3 | Confirmed by repository evidence |
| REQ-002 | Constraints; `rg` over `scripts/` results recorded in Background, consumer scan in Design | all `scripts/` target rows | Phase 1, Phase 2 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Constraints; sole-subject test subjects verified at `test_history_manager.py:923-952` `:1704-1766`, `test_history_selection_policy.py:395-477`, `test_output_port.py:116-122` `:265-278`, `test_cli_view.py:141-147`; shape list `:41-42` and transaction cases `:489-533` are not sole-subject | test target rows | Phase 2 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Required Changes; enforcement trace verified in Step 2: filter runs at `scripts/agent/session_message_repo.py:223-234`, helpers uncalled in `scripts/` | `scripts/agent/message_schema.py`, `tests/agent/test_ephemeral_filtering_security.py` | Phase 2 | AC-4 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Documentation Impact; `agent_12:143` `:169` verified; manifest `agent_api.yaml:532-538` stays under the recorded decision | `docs/23_agent/agent_12_reference-api.md` | Phase 3 | AC-5 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-006 | Testing Expectations | all target files | Phase 4 | AC-6 | Validation plan row 5 | Explicit in issue |
