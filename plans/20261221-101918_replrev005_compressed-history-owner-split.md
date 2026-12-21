## Goal
- Give the compressed-history commit (compress result → session rows → undo floor) one owner shared by the turn path and the `/compact` command, so a failed command-path row rewrite has the same compensation and degradation behavior the turn path already has.

## Priority
Medium

## Scope
- **In-Scope**: the recorded ownership decision; one shared commit helper in `scripts/agent/turn_persistence.py`; the command-scoped boundary factory it needs; the two callers; the AC-001 rule wording; failure-injection tests for the command path.
- **Out-of-Scope**: the ambient `TurnState.persistence_boundary` contract (replrev004 — this Plan's helper takes the boundary as a parameter, it does not read the ambient field); compression algorithm behavior (selection policy, fallback truncation); the `/undo` command implementation; the repository's own ephemeral/memory-injected filter rule (`session_message_repo.py:223-234`, entry-point's own rule, stays out of the helper).
- **Dependencies**: `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` (landed) — the locked `swap_history` this Plan must keep as the only in-memory swap; `scripts/agent/turn_persistence.py` AC-001 — the rule whose wording is updated here. No open Plan or Issue dependency.

## Background
`scripts/agent/commands/cmd_context.py` `_cmd_compact` calls `hist_mgr.force_compress`, then `ctx.session.replace_messages(ctx.conv.history)` (`:232`) and sets `ctx.conv.undo_floor = len(ctx.conv.history)` (`:235`), with the in-file comment "mirrors the manager path in row 08" (`:234`) — confirmed at current source. The turn path performs the same three operations inside the boundary: `scripts/agent/conversation_state_manager.py` `handle_history_compression` (`:308`) compresses, swaps through the lock-guarded `swap_history`, then calls `boundary.replace_messages(ctx.conv.history)` (`:334`) and sets the undo floor (`:341`). The boundary records a `CompensationStatus`, restores the pre-rewrite session image (`turn_persistence.py:250-268`), and marks the session degraded when compensation fails (REQ-004); the command path has no compensation route at all — its only exception handling is `except HistoryCompressionError` around the compress call (`cmd_context.py:236-238`), and `session.replace_messages` is a direct repository call (`session.py:189`). AC-001's scope as written in `turn_persistence.py:16-17` names only turn-path components, so the command path is outside the rule by wording, not exempted by a recorded decision.

One behavior difference the Issue does not name, recorded in Step 2: the command path persists when `compressed_count > 0 or summary_added or is_fallback` (`cmd_context.py:227-231`), while the turn path persists only when `compressed_count > 0` (`conversation_state_manager.py:331`). The shared helper takes the persisted-history decision from the caller's condition; the trigger conditions are not unified by this Plan (compression algorithm behavior is out of scope).

## Problem
The same commit operation has two owners with different failure semantics: a failed command-path rewrite leaves in-memory history and session rows diverged with no recovery, while the identical turn-path failure is compensated and recorded. The undo-floor rule and the compress-then-rewrite sequence are maintained by hand in two places, and the command path satisfies AC-001 only because it calls a differently named wrapper.

## Reason for Change
Two owners for one commit operation is a correctness gap on failure and a duplication hazard on success; the file's own "mirrors the manager path" comment shows the duplication is already hand-maintained.

## Implementation Intent
Recorded decision (proceeding on recommendation; owner may override — see Unknowns UNK-01): route both paths through one commit helper that takes a `TurnPersistence` boundary, so the command path gains the boundary's compensation, image restore, and degradation behavior. Because no turn boundary exists on the command path, `AgentSession` provides a command-scoped factory that constructs the boundary from the current history as the snapshot and the current `MAX(message_id)` marker as the turn-start marker, i.e. the commit scope is the compression itself rather than a turn. The helper owns only the commit: write the snapshot through the boundary, then set the memory undo floor; the memory swap stays with the manager through `swap_history` (constraint). `/compact` failure behavior becomes the same as the turn path: a failed commit raises `ConversationPersistenceError` with the compensation status, the command reports it through the existing error output path, and a failed compensation degrades the session as `turn_persistence.py` already does. Existing turn-path compensation is not weakened to reach parity.

## Requirements
- `REQ-001`: One commit helper (persist the snapshot through a boundary, then set the undo floor) is shared by the turn path and the command path; no path duplicates the sequence.
- `REQ-002`: `/compact` failure behavior is defined and tested: a failed command-path commit is compensated through the boundary, or degraded with the degradation reported; the outcome asserted in a test is the recorded decision.
- `REQ-003`: AC-001 wording names the command path's relationship to the rule (it now flows through the boundary via the shared helper and the command-scoped factory).
- `REQ-004`: `swap_history` stays the only in-memory swap under the conversation lock; the helper does not swap history.
- `REQ-005`: Compensation record fields (`CompensationStatus`, `session_diagnostics` write) are unchanged.
- `REQ-006`: `/undo` semantics after compression are unchanged for both paths: the memory undo floor is set to `len(history)` after the commit, and `sessions.undo_floor_message_id` still records the persisted boundary.
- `REQ-007`: Targeted tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Implementation Target Files
**Freeze status**: Draft

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify: add the shared commit helper (persist through the boundary, then set the undo floor) and the AC-001 wording naming the command path | REQ-001; REQ-003; the boundary is the only place that owns compensation, so the helper must live here | REQ-001; REQ-003 | `scripts/agent/turn_persistence.py:16-17` (AC-001 rule), `:222-249` (`replace_messages`), `:250-268` (image capture), `:270-328` (compensation), `:329-344` (`rollback_partial_turn`) (checked in Step 2) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/session.py` | Modify: add the command-scoped boundary factory that constructs `TurnPersistence` from the current history snapshot and the current marker | REQ-002; the command path has no turn boundary, and `turn_boundary()` (`:215-233`) is turn-scoped and takes a `ConversationState` snapshot at turn start | REQ-002 | `scripts/agent/session.py:177-189` (direct repository reach, the uncompensated path today), `:215-233` (turn factory) (checked in Step 2) | `tests/agent/test_agent_session.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify: `handle_history_compression` calls the shared helper instead of `boundary.replace_messages` plus the undo-floor assignment; the `swap_history` step stays | REQ-001; REQ-004; current commit at `:334` `:341` | REQ-001; REQ-004; REQ-006 | `scripts/agent/conversation_state_manager.py:308-341` (checked in Step 2) | `tests/agent/test_history_compression_consistency.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify: `_cmd_compact` builds the command-scoped boundary and calls the shared helper instead of `ctx.session.replace_messages` plus the undo-floor assignment; the hand-maintained "mirrors the manager path" comment is replaced by the helper call | REQ-001; REQ-002; direct commit at `:232` `:235` with no compensation | REQ-001; REQ-002; REQ-006 | `scripts/agent/commands/cmd_context.py:206-238` (checked in Step 2) | `tests/agent/test_history_compression_consistency.py` | Verified |
| `tests/agent/test_history_compression_consistency.py` | Modify: add the compact-path failure-injection case (commit failure compensates rows, `undo_floor_message_id`, and memory; failed compensation degrades the session); keep both undo-floor pins green through the helper | REQ-002; REQ-006; the existing compact pin `test_compact_path_sets_undo_floor_to_snapshot_length` `:316-331` covers only the success path | REQ-002; REQ-006 | `tests/agent/test_history_compression_consistency.py:301-331` (manager and compact pins), `:336-405` (turn-path failure pin, the shape the new case mirrors) (checked in Step 2) | itself | Verified |
| `tests/agent/test_agent_session.py` | Modify: add the command-scoped factory case (boundary constructed from the current snapshot and marker; degraded session refuses before construction, matching `turn_boundary()` `:229`) | REQ-002; no test currently covers a boundary constructed outside a turn | REQ-002 | `tests/agent/test_agent_session.py:669-673` (existing `replace_messages` pins) (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/session_message_repo.py` | Behavior reference: `replace_messages` (`:210-242`) owns the `undo_floor_message_id` update and the ephemeral/memory-injected filter rule that must stay outside the shared helper | REQ-001; REQ-006 |
| `scripts/agent/services/undo_service.py` | Behavior reference: `undo_floor` read path (`:90-99`) that REQ-006 must not change | REQ-006 |
| `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md` | Existing doc entry point for compression persistence (`:96`); check whether it states failure behavior before deciding the Documentation Impact row | Documentation Impact |
| `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` | The locked `swap_history` path the helper must not bypass | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg` for `replace_messages(` shows the command path calling the shared commit helper (or the recorded decision explaining the exemption); the compress-then-rewrite-then-undo-floor sequence exists in exactly one implementation.
- AC-2 (REQ-002): A failed compact-path commit leaves memory and session rows in the state the recorded decision defines, with a test asserting it.
- AC-3 (REQ-003): AC-001 wording names the command path.
- AC-4 (REQ-004): No new history swap outside `swap_history`.
- AC-5 (REQ-007): Targeted tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Tests
- REQ-002: targeted pytest on `tests/agent/test_history_compression_consistency.py` (existing manager-path and compact-path pins plus the new compact-path failure-injection case) and `tests/agent/test_turn_persistence.py` (compensation, degradation, `CompensationStatus` pins). No full-suite run.
- REQ-002: `tests/agent/test_agent_session.py` targeted run for the command-scoped factory case.
- REQ-006: both undo-floor pins (memory floor and `sessions.undo_floor_message_id`) are asserted for both paths before and after the change; pins checked in Step 3: `test_manager_path_sets_undo_floor_to_snapshot_length` `:301`, `test_compact_path_sets_undo_floor_to_snapshot_length` `:316`, `test_command_registry_consistency.py:222` (`/compact` owner is `_ContextMixin`, unaffected by moving the commit to a helper).
- REQ-007: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.

## Documentation Impact
N/A: no documentation change is required under the recorded decision. The compression page (`docs/23_agent/agent_04_02_state-and-persistence-history-compression.md:96`) states that the compressed snapshot is written back through `AgentSession.replace_messages()` for both automatic compression and `/compact`; under the shared helper the write still reaches the same repository path, and the page does not describe failure behavior, so nothing becomes inaccurate. If the owner instead records the command path as intentionally non-compensating, the failure sentence must be added to that page's compression section before implementation (AC-3 route).

## Assumptions
- A command-scoped boundary can reuse `TurnPersistence` unchanged by passing the current history as the snapshot and the current `MAX(message_id)` as the marker, because compensation only needs the marker, the pre-rewrite image, and the snapshot (verified against `turn_persistence.py:102-128` `:250-268` `:270-328`); no compensation logic is duplicated in the command per the Issue's AI Implementation Instruction.
- The command path's persist trigger condition (`compressed_count > 0 or summary_added or is_fallback`) stays as is; only the commit call moves.
- `test_conversation_service.py:139` (`/clear` never calls `replace_messages`) stays green: the helper is reached only through compression, not through clear.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether AC-001 is intended to cover the command path (`不明`, boundary owner's reading); and whether the owner wants the command path compensating or explicitly degraded | No recorded decision | Owner decision. Recommended: shared helper through a command-scoped boundary (this Plan's Implementation Intent), because the failure gap is real and the alternative requires a new documented exception; recorded decision updates AC-001 wording (REQ-003) | False |
| UNK-02 | Whether the command path's broader persist trigger (`summary_added` / `is_fallback`) is intentional drift against the turn path's `compressed_count > 0` | No recorded decision | Owner decision. Recommended: leave the trigger as is (compression algorithm behavior is out of scope), route only the commit through the helper | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify | High: one helper becomes the commit owner for both the turn path and the command path, and compensation semantics depend on it | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session.py` | Modify | Medium: new factory method, existing callers keep the same contract | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium: commit call replaced by the helper, swap step unchanged | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Medium: command commit call and failure reporting change; command registry owner pin unaffected | 8 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_history_compression_consistency.py` | Modify | Low: new failure case plus existing pins re-run | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low: one new factory case | 8 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B, six modification targets): the commit operation moves to one helper owned by the persistence boundary; the turn path and the command path both call it with a boundary instance they already hold or construct through the session factory. Dependency direction: `agent.commands.cmd_context` → `agent.turn_persistence` is one new runtime edge (the helper call; `ConversationPersistenceError` is already a runtime import of this module by `agent.repl_input_loop`, and `cmd_context.py` reaches the persistence layer through `agent.session` which imports `agent.turn_persistence` at `session.py` top level); `agent.commands.cmd_context` → `agent.session` already exists. No cycle: `agent.turn_persistence` imports `agent.session` at runtime, `agent.session` does not import the command module, and `cmd_context.py` is a leaf consumer of both; `conversation_state_manager`'s `TurnPersistence` reference stays typing-only. All the affected modules are in the `agent` layer (`rules/env.md` Architecture), so `lint-imports` cannot see an intra-layer cycle.
- Consumer scan (`replace_messages` via `tools/scan_change_consumers.py`): 17 `scripts/` candidates — 4 become target rows (`cmd_context.py:232`, `conversation_state_manager.py:334`, `session.py:177-189`, `turn_persistence.py:222`), the rest are the repository's own definition and docstrings (`session_message_repo.py`, not affected); 63 test candidates — 2 files become rows (`test_history_compression_consistency.py`, `test_agent_session.py`), `test_agent_repl_tool_exec.py:456` and `test_conversation_service.py:139` are mock/shape pins that stay green (recorded in Assumptions); 13 ADR citation candidates — `not affected: citation lines only, no field contract`; `direct:docs` 6 candidates are doc entries checked in Documentation Impact, none requiring change under the recorded decision.
- Predictable fallout: module sizes below the 32768 B gate (largest target `test_history_compression_consistency.py` 24980 B; `scripts/` targets `turn_persistence.py` 15037 B headroom 17731 B, `cmd_context.py` 9669 B, `session.py` 13704 B); the helper and the factory add roughly 1.5 kB combined. Pinned counts covered in Tests.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`): `cmd_context.py` 8, `test_agent_session.py` 8, `session.py` 7, `conversation_state_manager.py` 6, `test_history_compression_consistency.py` 6, `turn_persistence.py` 2.
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable (`undo_floor_message_id` update path unchanged).

## Implementation steps
1. **Phase 1: Shared commit helper**
   - [ ] Add the commit helper (persist through the boundary, then set the undo floor) and update the AC-001 wording (REQ-001; REQ-003; `scripts/agent/turn_persistence.py`).
   - [ ] Add the command-scoped boundary factory (REQ-002; `scripts/agent/session.py`).
2. **Phase 2: Caller migration**
   - [ ] `handle_history_compression` calls the helper; `swap_history` stays (REQ-001; REQ-004; `scripts/agent/conversation_state_manager.py`).
   - [ ] `_cmd_compact` builds the command-scoped boundary and calls the helper; failure reports the compensation outcome or degradation (REQ-001; REQ-002; `scripts/agent/commands/cmd_context.py`).
3. **Phase 3: Tests**
   - [ ] Add the compact-path failure-injection case; keep both undo-floor pins green through the helper (REQ-002; REQ-006; `tests/agent/test_history_compression_consistency.py`).
   - [ ] Add the command-scoped factory case (REQ-002; `tests/agent/test_agent_session.py`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on the two suites named in Tests and the fast validation gates for the changed files, including the mypy form named by AC-5 (REQ-007; all target files).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/turn_persistence.py` + `scripts/agent/session.py` | Unit | `uv run pytest tests/agent/test_turn_persistence.py tests/agent/test_agent_session.py` | Helper and factory pass; compensation, degradation, and `CompensationStatus` pins stay green |
| Command and turn commit paths | Integration (real DB fixture) | `uv run pytest tests/agent/test_history_compression_consistency.py` | Both undo-floor pins green through the helper; the new compact-path failure case passes |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the command-scoped boundary factory gives the command path compensation semantics designed for a turn (marker, image, snapshot), so a commit failure could degrade a session the previous code left usable → **Mitigation**: this is the intended parity the Issue asks for; degradation on failed compensation is already the boundary's REQ-004 behavior, and the new failure-injection test asserts both the compensated and the degraded outcome.
- **Risk**: the trigger-condition difference between the two paths (UNK-02) means the helper is called under different conditions, so a success-path pin could shift → **Mitigation**: the trigger stays in each caller; only the commit call moves, and the existing pins at `:301` `:316` are re-run before and after.
- **Risk**: `cmd_context.py` gains a runtime dependency on the persistence layer → **Mitigation**: within the `agent` layer, permitted by `rules/env.md`; the design row records the single new edge and the no-cycle argument.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add shared commit helper and command-scoped factory | Pending | — | — | |
| 2 | Migrate both callers to the helper | Pending | — | — | |
| 3 | Add compact-path failure case and factory case | Pending | — | — | |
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
- **Source issue**: `issues/20261221-010542_replrev005_compressed-history-owner-split.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-101918
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/turn_persistence.py`, `scripts/agent/session.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_agent_session.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; command commit verified at `scripts/agent/commands/cmd_context.py:232` `:235`, turn commit at `scripts/agent/conversation_state_manager.py:334` `:341` | `scripts/agent/turn_persistence.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/commands/cmd_context.py` | Phase 1, Phase 2 | AC-1 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-002 | Required Changes + Acceptance Criteria; no command-path compensation route confirmed at `cmd_context.py:236-238`, factory gap at `scripts/agent/session.py:215-233` | `scripts/agent/session.py`, `scripts/agent/commands/cmd_context.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_agent_session.py` | Phase 1, Phase 2, Phase 3 | AC-2 | Validation plan rows 1, 2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; AC-001 wording verified at `scripts/agent/turn_persistence.py:16-17` | `scripts/agent/turn_persistence.py` | Phase 1 | AC-3 | Manual wording check | Explicit in issue |
| REQ-004 | Constraints; `swap_history` call verified at `scripts/agent/conversation_state_manager.py:326` | `scripts/agent/conversation_state_manager.py` | Phase 2 | AC-4 | Validation plan row 2 | Explicit in issue |
| REQ-005 | Constraints | `scripts/agent/turn_persistence.py` | Phase 1 | AC-5 | Validation plan row 1 | Explicit in issue |
| REQ-006 | Constraints; undo-floor pins verified at `tests/agent/test_history_compression_consistency.py:301` `:316` | `scripts/agent/commands/cmd_context.py`, `scripts/agent/conversation_state_manager.py` | Phase 2 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-007 | Testing Expectations | all target files | Phase 4 | AC-5 | Validation plan row 3 | Explicit in issue |
