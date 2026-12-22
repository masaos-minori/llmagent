## Goal
- Give the compressed-history commit (compress result → session rows → undo floor) one owner shared by the turn path and the `/compact` command, so a failed command-path row rewrite has the same compensation and degradation behavior the turn path already has.

## Priority
Medium

## Scope
- **In-Scope**: the recorded ownership decision; one shared commit helper in `scripts/agent/turn_persistence.py`; the two callers (the command reuses `AgentSession.turn_boundary`, no new factory); the AC-001 rule wording; failure-injection tests for the command path; the generated API reference and the compression page that name the write path.
- **Out-of-Scope**: the ambient `TurnState.persistence_boundary` contract (replrev004 — this Plan's helper takes the boundary as a parameter, it does not read the ambient field); compression algorithm behavior (selection policy, fallback truncation); the `/undo` command implementation; the repository's own ephemeral/memory-injected filter rule (`session_message_repo.py:223-234`, entry-point's own rule, stays out of the helper).
- **Dependencies**: `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` (landed) — the locked `swap_history` this Plan must keep as the only in-memory swap; `scripts/agent/turn_persistence.py` AC-001 — the rule whose wording is updated here. No open Plan or Issue blocks it; sequencing against replrev004 (explicit turn boundary, procedures written, not yet implemented) is recorded in Assumptions.

## Background
`scripts/agent/commands/cmd_context.py` `_cmd_compact` calls `hist_mgr.force_compress`, then `ctx.session.replace_messages(ctx.conv.history)` (`:231`) and sets `ctx.conv.undo_floor = len(ctx.conv.history)` (`:234`), with the in-file comment "mirrors the manager path in row 08" (`:232-233`) — confirmed at current source. The turn path performs the same three operations inside the boundary: `scripts/agent/conversation_state_manager.py` `handle_history_compression` (`:308`) compresses, swaps through the lock-guarded `swap_history`, then calls `boundary.replace_messages(ctx.conv.history)` (`:334`) and sets the undo floor (`:341`). The boundary records a `CompensationStatus`, restores the pre-rewrite session image (`turn_persistence.py:250-268`, `:270-296`), and marks the session degraded when compensation fails (REQ-004); the command path has no compensation route at all — its only exception handling is `except HistoryCompressionError` around the compress call (`cmd_context.py:235`), and `session.replace_messages` is a direct repository call (`session.py:186-198`). AC-001's scope as written in `turn_persistence.py:16-17` names only turn-path components, so the command path is outside the rule by wording, not exempted by a recorded decision.

One behavior difference the Issue does not name, recorded in Step 2: the command path persists when `compressed_count > 0 or summary_added or is_fallback` (`cmd_context.py:226-230`), while the turn path persists only when `compressed_count > 0` (`conversation_state_manager.py:327`). The shared helper takes the persisted-history decision from the caller's condition; the trigger conditions are not unified by this Plan (compression algorithm behavior is out of scope).

Two further facts verified in Step 3a, neither named by the Issue. First, the command path replaces the in-memory history by direct assignment, `ctx.conv.history, result = await ...force_compress(ctx.conv.history)` (`cmd_context.py:223-225`), while the manager path goes through the lock-guarded `ConversationState.swap_history` (`conversation_state_manager.py:325`, `context.py:221`); REQ-004 as first written ("`swap_history` stays the only swap") is therefore false for the command today. Second, boundary compensation restores memory from the snapshot the boundary was built with (`ConversationState.restore_messages`, `context.py:210`), so a boundary built after the compress would snapshot the compressed history and restore nothing useful: the boundary must be built before the compress.

## Problem
The same commit operation has two owners with different failure semantics: a failed command-path rewrite leaves in-memory history and session rows diverged with no recovery, while the identical turn-path failure is compensated and recorded. The undo-floor rule and the compress-then-rewrite sequence are maintained by hand in two places, and the command path satisfies AC-001 only because it calls a differently named wrapper.

## Reason for Change
Two owners for one commit operation is a correctness gap on failure and a duplication hazard on success; the file's own "mirrors the manager path" comment shows the duplication is already hand-maintained.

## Implementation Intent
Recorded decision (proceeding on recommendation; owner may override — see Unknowns UNK-01): route both paths through one commit helper so the command path gains the boundary's compensation, image restore, and degradation behavior. The helper is a module-level function in `scripts/agent/turn_persistence.py`, `commit_compressed_history(boundary, conv, history)`: it awaits `boundary.replace_messages(history)` and then sets `conv.undo_floor = len(history)`; a function (not a boundary method) keeps every existing test stub that provides `boundary.replace_messages` working (Step 3a, UNK-05). The command path builds its boundary with the existing `AgentSession.turn_boundary(conv)` before it compresses, because that call already captures the current `MAX(message_id)` marker and a defensive snapshot of the current history (Step 3a, UNK-03: a second factory would duplicate it line for line). The memory swap stays with the callers through `swap_history`, and `_cmd_compact` switches to it too (UNK-04). `/compact` failure behavior becomes the same as the turn path: a failed commit raises `ConversationPersistenceError` with the compensation status after rows and memory are restored, the command reports it through `write_error`, a failed compensation degrades the session as `turn_persistence.py` already does, and a session that is already degraded is refused up front. Existing turn-path compensation is not weakened to reach parity.

## Requirements
- `REQ-001`: One commit helper, `commit_compressed_history(boundary, conv, history)` (persist the snapshot through the boundary, then set the undo floor), is shared by the turn path and the command path; no path duplicates the sequence.
- `REQ-002`: `/compact` failure behavior is defined and tested: the boundary is built before the compress; a failed commit restores rows, `sessions.undo_floor_message_id`, and memory, and the command reports it; a failed compensation degrades the session; an already degraded session is refused before compressing.
- `REQ-003`: AC-001 wording names the command path's relationship to the rule (it now flows through the boundary via the shared helper and `turn_boundary`).
- `REQ-004`: `swap_history` is the only in-memory history swap on both paths under the conversation lock; the helper does not swap history, and `_cmd_compact` stops assigning `ctx.conv.history` directly.
- `REQ-005`: Compensation record fields (`CompensationStatus`, `session_diagnostics` write) are unchanged.
- `REQ-006`: `/undo` semantics after compression are unchanged for both paths: the memory undo floor is set to `len(history)` after the commit, and `sessions.undo_floor_message_id` still records the persisted boundary.
- `REQ-007`: Targeted tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.
- `REQ-008`: The generated API reference lists the new helper (`registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`), and the compression page states the shared write path and the `/compact` failure behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify: add the module-level `commit_compressed_history(boundary, conv, history)` (await `boundary.replace_messages(history)`, then set `conv.undo_floor = len(history)`) and word AC-001 so it names the `/compact` command path | REQ-001; REQ-003; the boundary module owns compensation, so the shared commit sequence lives beside it | REQ-001; REQ-003 | `scripts/agent/turn_persistence.py:222` `replace_messages`, `:250` `_rewrite_with_pre_image_capture`, `:270` `_compensate`, `:297` `_fail_from_error`, `:329` `rollback_partial_turn`, and the AC-001 text at `:12-17` (checked in Step 3a) | `tests/agent/test_turn_persistence.py` | Verified |
| `tests/agent/test_turn_persistence.py` | Modify: add helper tests (a success sets the undo floor to `len(history)` after the write; a failing write raises and leaves the memory undo floor at its pre-write value) | REQ-001; REQ-002; the helper has no test of its own | REQ-001; REQ-002 | `tests/agent/test_turn_persistence.py:97` (real `AgentSession` and boundary helper) (checked in Step 3a) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate with `uv run python tools/generate_reference_table.py --manifests`; the new public function `commit_compressed_history` is added | REQ-008; the manifest lists the public top-level functions and classes of `scripts/agent/turn_persistence.py` | REQ-008 | `registry/manifests/agent_api.yaml:2342-2356` (the module's current entries) (checked in Step 3a) | N/A: generated file, verified by `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: regenerate with `uv run python tools/generate_reference_table.py --type agent` | REQ-008; the generated table lists the module's public symbols and the `generate_reference_table_check` gate fails on drift | REQ-008 | `docs/23_agent/agent_13_reference-api-generated.md:262-264` (checked in Step 3a) | N/A: documentation only | Verified |
| `scripts/agent/session.py` | Modify: reword the `turn_boundary` docstring so the boundary is described as one write scope (a turn or the `/compact` command); no new factory | REQ-002; `turn_boundary` already captures the current marker and a snapshot of the current history, which is what `/compact` needs; a second factory would duplicate it (Step 3a) | REQ-002 | `scripts/agent/session.py:234-250` (`turn_boundary` body: degraded refusal, `turn_start_marker`, `snapshot_messages`) (checked in Step 3a) | N/A: docstring only | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify: `handle_history_compression` calls `commit_compressed_history` instead of `boundary.replace_messages` plus the undo-floor assignment; the `swap_history` step stays | REQ-001; REQ-004; current commit at `:334` `:341` | REQ-001; REQ-004; REQ-006 | `scripts/agent/conversation_state_manager.py:308-341` (checked in Step 3a) | `tests/agent/test_history_compression_consistency.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify: `_cmd_compact` refuses a degraded session, builds the boundary with `turn_boundary` before the compress, swaps the result in through `swap_history`, commits through `commit_compressed_history`, and reports `ConversationPersistenceError` through `write_error` | REQ-001; REQ-002; REQ-004; direct assignment at `:223-225`, direct commit at `:231` `:234` with no compensation | REQ-001; REQ-002; REQ-004; REQ-006 | `scripts/agent/commands/cmd_context.py:205-237` (checked in Step 3a) | `tests/agent/test_history_compression_consistency.py` | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify: add the compact-path cases (failure restores rows, `undo_floor_message_id`, and memory; failed compensation degrades the session; a degraded session is refused; rows appended during `force_compress` survive the swap); keep both undo-floor pins green through the helper | REQ-002; REQ-004; REQ-006; the existing compact pin `test_compact_path_sets_undo_floor_to_snapshot_length` `:316-331` covers only the success path | REQ-002; REQ-004; REQ-006 | `tests/agent/test_history_compression_consistency.py:301-331` (manager and compact pins), `:336-405` (turn-path failure pin using `session.turn_boundary`, the shape the new cases mirror), `:563` (`test_append_during_compression_survives_swap`, manager path) (checked in Step 3a) | itself | Verified |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Modify: reword the `:96` sentence (both paths write the compressed snapshot through the persistence boundary, not through `AgentSession.replace_messages()`) and add the `/compact` failure behavior to the compression persistence model | REQ-008; `:96` names `AgentSession.replace_messages()` as the write path of both compression entry points, which stops being true; the page does not state the failure behavior | REQ-008 | `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md:94-107` (checked in Step 3a) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/session_message_repo.py` | Behavior reference: `replace_messages` (`:210-242`) owns the `undo_floor_message_id` update and the ephemeral/memory-injected filter rule that must stay outside the shared helper | REQ-001; REQ-006 |
| `scripts/agent/services/undo_service.py` | Behavior reference: `undo_floor` read path (`:90-99`) that REQ-006 must not change | REQ-006 |
| `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` | The locked `swap_history` path the helper must not bypass | REQ-004 |
| `scripts/agent/context.py` | Behavior reference: `ConversationState.snapshot_messages`, `restore_messages`, and `swap_history` (`:201` `:210` `:221`), the memory side of compensation and the lock-guarded swap | REQ-002; REQ-004 |
| `scripts/agent/history.py` | Behavior reference: `HistoryManager.force_compress` (`:187`) and `HistoryCompressionError`, which `_cmd_compact` already handles | REQ-002 |
| `tools/generate_reference_table.py` | The generator that owns the manifest and the generated page; hand edits are not allowed | REQ-008 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "replace_messages\(" scripts/agent/commands` reports nothing, `commit_compressed_history` is called from `conversation_state_manager.py` and `cmd_context.py`, and the compress-then-rewrite-then-undo-floor sequence exists in exactly one implementation.
- AC-2 (REQ-002): A failed compact-path commit leaves rows, `undo_floor_message_id`, and memory at their pre-compact values, a failed compensation degrades the session, and a degraded session is refused before compressing, each asserted by a test.
- AC-3 (REQ-003): AC-001 wording names the command path.
- AC-4 (REQ-004): `cmd_context.py` has no `ctx.conv.history =` assignment and no new history swap exists outside `swap_history`; a test shows rows appended during `force_compress` survive.
- AC-5 (REQ-007): Targeted tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.
- AC-6 (REQ-008): `uv run python tools/generate_reference_table.py --check` reports no drift, and the compression page states the shared write path and the `/compact` failure behavior.

## Tests
- REQ-002: targeted pytest on `tests/agent/test_history_compression_consistency.py` (existing manager-path and compact-path pins plus the new compact-path failure, degraded, and swap cases) and `tests/agent/test_turn_persistence.py` (helper tests; compensation, degradation, `CompensationStatus` pins). No full-suite run.
- REQ-006: both undo-floor pins (memory floor and `sessions.undo_floor_message_id`) are asserted for both paths before and after the change; pins checked in Step 3a: `test_manager_path_sets_undo_floor_to_snapshot_length` `:301`, `test_compact_path_sets_undo_floor_to_snapshot_length` `:316`, `test_command_registry_consistency.py:222` (`/compact` owner is `_ContextMixin`, unaffected by the helper).
- REQ-001: the stand-in boundaries in `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` and the other turn suites provide `boundary.replace_messages`; the helper awaits exactly that, so those stubs and their `replace_messages.assert_awaited_once()` assertions stay valid (no row needed).
- REQ-007: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.

## Documentation Impact
`docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` (REQ-008): `:96` says both automatic compression and `/compact` write the snapshot through `AgentSession.replace_messages()`; after this Plan (and replrev004, which already moves the turn path to the boundary's public seam) neither path calls that wrapper, and the page does not state the failure behavior, so the sentence and the compression persistence model are updated (state the contract, not per-method plumbing, per `skills/DESIGN.md` Docs content policy). `docs/23_agent/agent_13_reference-api-generated.md` and `registry/manifests/agent_api.yaml` are regenerated for the new public function. Step 3a corrected the earlier `N/A`, which had assumed the page described only the repository path. `agent_09_01_data-layer-session-db.md:39` and `agent_04_01_state-and-persistence-state-model.md:50` describe the repository's `replace_messages()` and stay accurate. If the owner records the command path as intentionally non-compensating (UNK-01), the failure sentence is written for that decision instead.

## Assumptions
- The command path can reuse `TurnPersistence` and `turn_boundary(conv)` unchanged, because compensation only needs the marker, the pre-rewrite image, and the snapshot taken when the boundary is built (verified against `turn_persistence.py:102-128` `:250-268` `:270-328` and `session.py:234-250`); no compensation logic is duplicated in the command per the Issue's AI Implementation Instruction. The boundary must be built before `force_compress`, so its snapshot is the pre-compress history.
- The command path's persist trigger condition (`compressed_count > 0 or summary_added or is_fallback`) stays as is; only the commit call moves.
- `test_conversation_service.py:139` (`/clear` never calls `replace_messages`) stays green: the helper is reached only through compression, not through clear.
- Step 3a finding: the shared helper is a function over `boundary.replace_messages`, so no test stub needs a new method; a boundary method would break every `MagicMock` boundary (`tests/agent/test_orchestrator.py:110-120`, `tests/integration/test_orchestrator_integration.py:36-39`, and five more suites) at `await boundary.<method>()`.
- Step 3a finding: after this Plan and replrev004 no production code calls `AgentSession.replace_messages(messages)` (its last caller was `cmd_context.py:231`); the wrapper stays, since `_TurnBoundaryStub` in `tests/agent/test_history_compression_consistency.py:252` and `tests/agent/test_agent_session.py` use it. Removing it is a separate cleanup and is reported rather than done here.
- Cancellation between the in-memory swap and the commit leaves memory compressed and rows uncompressed; this window exists today on both paths (the commit is one transaction on a worker thread) and is not widened by this Plan.
- Sequencing with replrev004 (explicit turn boundary): replrev004 lands first. It changes `handle_history_compression` to take `*, boundary`, adds `AgentSession.replace_session_messages`, routes `TurnPersistence` through public methods, and edits the same test module; this Plan's rows are written against the post-replrev004 shapes (the helper takes the boundary as a parameter, so no ambient field is read) and re-read the cited lines when implemented.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether AC-001 is intended to cover the command path (`不明`, boundary owner's reading); and whether the owner wants the command path compensating or explicitly degraded | No recorded decision | Owner decision. Recommended: shared helper through a command-scoped boundary (this Plan's Implementation Intent), because the failure gap is real and the alternative requires a new documented exception; recorded decision updates AC-001 wording (REQ-003) | False |
| UNK-02 | Whether the command path's broader persist trigger (`summary_added` / `is_fallback`) is intentional drift against the turn path's `compressed_count > 0` | No recorded decision | Owner decision. Recommended: leave the trigger as is (compression algorithm behavior is out of scope), route only the commit through the helper | False |
| UNK-03 | Whether `/compact` uses the existing `AgentSession.turn_boundary(conv)` or a new command-scoped factory | No recorded decision | Owner decision. Recommended: reuse `turn_boundary` (it already captures the current marker and a snapshot and refuses a degraded session; a second factory would repeat it), reword its docstring; changes only row 5 | False |
| UNK-04 | Whether `_cmd_compact` should stop assigning `ctx.conv.history` directly and use the lock-guarded `swap_history` | No recorded decision | Owner decision. Recommended: use `swap_history` (REQ-004 and the histlock001 contract require it, the manager path already does, and the lines are rewritten here anyway); otherwise REQ-004 must be narrowed to the manager path | False |
| UNK-05 | Whether the shared helper is a module-level function or a `TurnPersistence` method | No recorded decision | Owner decision. Recommended: module-level function `commit_compressed_history(boundary, conv, history)`; a method would make every stand-in boundary in the turn suites need a new awaitable | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify | High: one helper becomes the commit owner for both the turn path and the command path, and compensation semantics depend on its boundary | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_persistence.py` | Modify | Low: new test cases in an existing suite | 5 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated file, regenerated by the repository tool | 63 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low: generated page, regenerated by the repository tool | 36 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session.py` | Modify | Low: docstring only | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium: commit call replaced by the helper, swap step unchanged | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Medium: command compress, swap, commit, and failure reporting change; command registry owner pin unaffected | 10 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low: new test cases in an existing suite | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Modify | Low: one sentence reworded and one added | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B): the commit operation moves to one helper beside the persistence boundary, `commit_compressed_history(boundary, conv, history)`; the turn path calls it with the boundary it is given, and the command path calls it with a boundary built by `AgentSession.turn_boundary(conv)` before the compress. Dependency direction: `agent.commands.cmd_context` → `agent.turn_persistence` is one new runtime edge (the helper and `ConversationPersistenceError`); `agent.turn_persistence` imports `agent.session` for typing and `agent.session` imports `agent.turn_persistence` at its top level, and `cmd_context.py` is a leaf consumer of both, so no cycle appears. All affected modules are in the `agent` layer (`rules/env.md` Architecture), so `lint-imports` cannot see an intra-layer cycle.
- Command-path sequence (Step 3a): refuse when `ctx.session.is_degraded`; `boundary = await ctx.session.turn_boundary(ctx.conv)` (marker and snapshot before the compress); `base = ctx.conv.history`; `new_history, result = await hist_mgr.force_compress(base)`; `await ctx.conv.swap_history(new_history, base, len(base))`; when the persist condition holds, `await commit_compressed_history(boundary, ctx.conv, ctx.conv.history)`; `HistoryCompressionError` and `ConversationPersistenceError` are reported through `write_error`.
- Consumer scan (`replace_messages` via `tools/scan_change_consumers.py`, re-run in Step 3a): the production callers are `cmd_context.py:231` and `conversation_state_manager.py:334`, both target rows, plus the boundary's own `turn_persistence.py:222`; `session.py:186-198` stays as the unused-after-this-Plan wrapper (Assumptions); the repository's own definition and docstrings are not affected. Tests: `test_history_compression_consistency.py` becomes a row; the stand-in boundaries in `test_orchestrator.py`, `test_orchestrator_integration.py`, `test_agent_repl_tool_exec.py:456`, `test_tool_loop_guard_wiring.py:51`, `test_tool_runner.py:194`, `test_rag_turn_integration.py:207`, `test_llm_turn_runner.py:88` provide `boundary.replace_messages` and stay valid because the helper awaits exactly that; `test_conversation_service.py:139` (`/clear` never calls `replace_messages`) stays green. ADR citation candidates: `not affected: citation lines only, no field contract`. Docs: `agent_04_02...:96` and the generated reference are rows (Documentation Impact).
- Predictable fallout: module sizes below the 32768 B gate (largest target `test_history_compression_consistency.py` 24980 B; `scripts/` targets `turn_persistence.py` 15037 B headroom 17731 B, `cmd_context.py` 9669 B, `session.py` 13704 B); the helper and the factory add roughly 1.5 kB combined. Pinned counts covered in Tests.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`): `cmd_context.py` 8, `session.py` 7, `conversation_state_manager.py` 6, `test_history_compression_consistency.py` 6, `turn_persistence.py` 2.
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable (`undo_floor_message_id` update path unchanged).

## Implementation steps
1. **Phase 1: Shared commit helper and generated reference**
   - [ ] Add `commit_compressed_history` and update the AC-001 wording (REQ-001; REQ-003; `scripts/agent/turn_persistence.py`).
   - [ ] Add the helper tests (REQ-001; REQ-002; `tests/agent/test_turn_persistence.py`).
   - [ ] Update the manifest and the generated page by regenerating them: `uv run python tools/generate_reference_table.py --manifests`, then `--type agent` (REQ-008; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
2. **Phase 2: Caller migration**
   - [ ] Update the `turn_boundary` docstring to describe one write scope (REQ-002; `scripts/agent/session.py`).
   - [ ] Change `handle_history_compression` to call the helper; `swap_history` stays (REQ-001; REQ-004; `scripts/agent/conversation_state_manager.py`).
   - [ ] Change `_cmd_compact` to refuse a degraded session, build the boundary before the compress, swap through `swap_history`, commit through the helper, and report `ConversationPersistenceError` (REQ-001; REQ-002; REQ-004; `scripts/agent/commands/cmd_context.py`).
3. **Phase 3: Tests**
   - [ ] Add the compact-path failure, degraded, and swap cases; keep both undo-floor pins green through the helper (REQ-002; REQ-004; REQ-006; `tests/agent/test_history_compression_consistency.py`).
4. **Phase 4: Documentation**
   - [ ] Update the compression page: the shared write path and the `/compact` failure behavior (REQ-008; `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`).
5. **Phase 5: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on the two suites named in Tests, `uv run python tools/generate_reference_table.py --check`, and the fast validation gates for the changed files, including the mypy form named by AC-5 (REQ-007; REQ-008; all target files).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Unit | `uv run pytest tests/agent/test_turn_persistence.py` | Helper tests pass; compensation, degradation, and `CompensationStatus` pins stay green |
| Command and turn commit paths | Integration (real DB fixture) | `uv run pytest tests/agent/test_history_compression_consistency.py` | Both undo-floor pins green through the helper; the new compact-path failure, degraded, and swap cases pass |
| Generated reference | Drift check | `uv run python tools/generate_reference_table.py --check` | No drift; the new function is listed |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the command path now gets compensation semantics designed for a turn (marker, image, snapshot), so a commit failure could degrade a session the previous code left usable → **Mitigation**: this is the intended parity the Issue asks for; degradation on failed compensation is already the boundary's REQ-004 behavior, and the new failure-injection test asserts both the compensated and the degraded outcome.
- **Risk**: the trigger-condition difference between the two paths (UNK-02) means the helper is called under different conditions, so a success-path pin could shift → **Mitigation**: the trigger stays in each caller; only the commit call moves, and the existing pins at `:301` `:316` are re-run before and after.
- **Risk**: `cmd_context.py` gains a runtime dependency on the persistence layer → **Mitigation**: within the `agent` layer, permitted by `rules/env.md`; the design row records the single new edge and the no-cycle argument.
- **Risk**: building the boundary after the compress would snapshot the compressed history, so a failed commit would restore nothing in memory while rows were rolled back → **Mitigation**: the sequence in Design builds it first, and the new failure test asserts the memory history equals the pre-compact history.
- **Risk**: switching `_cmd_compact` to `swap_history` changes how rows appended during `force_compress` are kept → **Mitigation**: that is the lock-guarded behavior the manager path already has (`test_append_during_compression_survives_swap` `:563`); a mirrored compact-path case pins it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the shared commit helper, its tests, and regenerate the reference | Completed | — | 20261222-165426 |  |
| 2 | Migrate both callers to the helper | Completed | — | 20261222-165426 |  |
| 3 | Add the compact-path failure, degraded, and swap cases | Completed | — | 20261222-165426 |  |
| 4 | Update the compression page | Completed | — | 20261222-165426 |  |
| 5 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-104159_01_scripts_agent_turn_persistence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-104159_03_registry_manifests_agent_api.yaml.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-104159_04_docs_23_agent_agent_13_reference-api-generated.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-104159_05_scripts_agent_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-104159_06_scripts_agent_conversation_state_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-104159_07_scripts_agent_commands_cmd_context.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-104159_08_tests_agent_test_history_compression_consistency.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-104159_09_docs_23_agent_agent_04_02_state-and-persistence-history-compression.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010542_replrev005_compressed-history-owner-split.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-101918
- **Evidence revision**: 0c3ef37841fe6c9db300cf99a96f1fe53e866f25
- **Related target files**: `scripts/agent/turn_persistence.py`, `tests/agent/test_turn_persistence.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `scripts/agent/session.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_history_compression_consistency.py`, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; command commit verified at `scripts/agent/commands/cmd_context.py:231` `:234`, turn commit at `scripts/agent/conversation_state_manager.py:334` `:341` | `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_turn_persistence.py` | Phase 1, Phase 2 | AC-1 | Validation plan rows 1, 2 | Confirmed by repository evidence |
| REQ-002 | Required Changes + Acceptance Criteria; no command-path compensation route confirmed at `cmd_context.py:235`; boundary factory verified at `scripts/agent/session.py:234-250` | `scripts/agent/session.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_turn_persistence.py` | Phase 1, Phase 2, Phase 3 | AC-2 | Validation plan rows 1, 2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; AC-001 wording verified at `scripts/agent/turn_persistence.py:12-17` | `scripts/agent/turn_persistence.py` | Phase 1 | AC-3 | Manual wording check | Explicit in issue |
| REQ-004 | Constraints; manager swap verified at `scripts/agent/conversation_state_manager.py:325`, direct command assignment at `scripts/agent/commands/cmd_context.py:223-225` | `scripts/agent/conversation_state_manager.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_history_compression_consistency.py` | Phase 2, Phase 3 | AC-4 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Constraints | `scripts/agent/turn_persistence.py` | Phase 1 | AC-5 | Validation plan row 1 | Explicit in issue |
| REQ-006 | Constraints; undo-floor pins verified at `tests/agent/test_history_compression_consistency.py:301` `:316` | `scripts/agent/commands/cmd_context.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/test_history_compression_consistency.py` | Phase 2, Phase 3 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-007 | Testing Expectations | all target files | Phase 5 | AC-5 | Validation plan row 4 | Explicit in issue |
| REQ-008 | Step 3a: the manifest and generated page list the module's public symbols (`registry/manifests/agent_api.yaml:2342-2356`, `docs/23_agent/agent_13_reference-api-generated.md:262-264`), and the compression page names the write path (`docs/23_agent/agent_04_02_state-and-persistence-history-compression.md:96`) | `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Phase 1, Phase 4 | AC-6 | Validation plan row 3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-104159 -->
