## Goal
- Route `UndoService.undo_last_turn`'s ambiguous-match reload through the validated history-replacement seam and apply the `stat_turns` decrement on both successful undo outcomes, restoring the module's parity and stat symmetry.

## Priority
Low

## Scope
- **In-Scope**: replacing the ambiguous branch's `ctx.conv.history = remaining` raw assignment with `await ctx.conv.replace_history(remaining)`; moving the `stat_turns` decrement so both success outcomes decrement exactly once; making `undo_last_turn` async and updating its only production caller chain (`_cmd_undo`, `/undo` `CommandDef.is_async`); converting the affected undo test call sites; a new ambiguous-match test asserting stat parity and validated history; regenerating the generated API reference row for the new signature.
- **Out-of-Scope**: the match algorithm itself (`_match_deleted_tail` tolerance rules); undo-floor message id mechanics; the clean path's own slicing (tracked as UNK-01); the broader unowned-surface cleanup (replrev007).
- **Dependencies**: N/A: none (the histlock001 history-replacement lock discipline is landed; no ordering dependency between Plans or Issues remains open)
- **Depends on**: N/A: none

## Background
In `scripts/agent/services/undo_service.py`, the clean path cuts memory by the matched tail index (`:134`) and runs `ctx.stats.stat_turns = max(0, ctx.stats.stat_turns - 1)` (`:135`). The ambiguous branch (deleted rows do not form a matchable tail) reloads via `ctx.session.fetch_messages(...)` (`:115-117`), assigns `ctx.conv.history = remaining` (`:126`), logs the decision, and returns at `:133` before the `stat_turns` line — verified at HEAD. It never passes through `ConversationState.replace_history` (`scripts/agent/context.py:186`, the async validated + lock-held seam created under the landed histlock001 lock discipline) or `ConversationStateManager.restore_messages`, and the fetched rows are not passed through `services/session_restore._validated_history` (`scripts/agent/services/session_restore.py:170`) as other session-reload paths do. The only production caller is `scripts/agent/commands/cmd_context.py:157-161` (`_cmd_undo`, sync); the command registry fail-fast validates `handler is_coro == CommandDef.is_async` (`scripts/agent/commands/registry.py:77-84`) and the `/undo` def declares `is_async=False` (`scripts/agent/commands/command_defs_list.py:68-74`). The existing ambiguous test is `test_ambiguous_match_reloads_and_logs` (`tests/agent/test_undo_db_memory_parity.py:163`).

## Problem
On an ambiguous undo the undo is invisible to turn statistics (`/stats` keeps counting the undone turn), and the replaced history skips the validation every other memory-reload path applies — the session runs with a history whose leading system-row invariant depends on the Orchestrator's next-turn re-sync rather than on the write seam itself.

## Reason for Change
The module's own parity contract is that memory and DB converge after undo; half the outcomes converge through the validated seam and half through a raw assignment, and the stat consequence differs between them. Small blast radius, visible in `/undo` + `/stats` behavior.

## Implementation Intent
Replace the direct assignment with the existing validated replacement call `ctx.conv.replace_history(remaining)` (the session-restore-validated route is the equivalent alternative), and move the `stat_turns` decrement so it applies on every successful undo outcome, including the reload branch.

## Requirements
- `REQ-001`: The ambiguous branch replaces memory through `await ctx.conv.replace_history(remaining)`; no raw `ctx.conv.history = ...` assignment remains in that branch.
- `REQ-002`: The `stat_turns` decrement (`max(0, stat_turns - 1)`) applies exactly once on every successful undo outcome (both the clean cut and the ambiguous reload, both of which have non-empty `deleted_rows`); blocked outcomes and the `UndoReloadError` path do not decrement.
- `REQ-003`: `undo_last_turn` becomes `async def` (the seam is async); its only production caller `_ContextMixin._cmd_undo` becomes async and awaits it, and the `/undo` `CommandDef.is_async` is set to `True` so the registry fail-fast invariant (`scripts/agent/commands/registry.py:78-84`) holds. No other production caller exists (verified by consumer scan).
- `REQ-004`: The DB-delete-first ordering of the parity contract is unchanged; `UndoReloadError` behavior when the reload itself fails is unchanged (log + raise, no history assignment, no decrement); the compression-boundary gate (`_undo_blocked`) is unchanged and blocked undos must not decrement.
- `REQ-005`: Existing undo tests (clean, blocked, ambiguous reload, reload-failure, cmd-context behavior locks) convert to the async API with identical asserted behavior; a new ambiguous-match test asserts `stat_turns` decreased by exactly one and that the replaced history went through the validated seam.
- `REQ-006`: The generated API reference row for `undo_last_turn` is regenerated from live code with `tools/generate_reference_table.py --type agent_subpackages` (no manual doc text edits); the behavior sentences about `undo_last_turn` in the state-model doc remain true as written.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/undo_service.py` | Modify | `undo_last_turn` becomes `async def`; ambiguous branch: `await ctx.conv.replace_history(remaining)` replaces `ctx.conv.history = remaining`; the `stat_turns` decrement moves to the shared success tail so both outcomes decrement once; clean-path slicing, DB-first ordering, and `UndoReloadError` semantics unchanged. | REQ-001, REQ-002, REQ-003, REQ-004 | `scripts/agent/services/undo_service.py:110-133` (raw assignment `:126`, early return `:133` before decrement `:135`); `scripts/agent/context.py:186-199` (the async seam). | `tests/agent/test_undo_db_memory_parity.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify | `_cmd_undo` becomes `async def` and awaits `undo_last_turn`; output-writing logic unchanged. | REQ-003 | `scripts/agent/commands/cmd_context.py:153-175` (sync handler calling `undo_last_turn(self._ctx)` at `:161`). | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify | `/undo` `CommandDef`: `is_async=False` becomes `is_async=True` to match the coroutine handler (registry fail-fast). | REQ-003 | `scripts/agent/commands/command_defs_list.py:68-74`; `scripts/agent/commands/registry.py:77-84` (fail-fast `is_coro == is_async`). | `tests/agent/commands/test_agent_cmd_context.py` (registry construction) | Verified |
| `tests/agent/test_undo_db_memory_parity.py` | Modify | Convert the eight sync `undo_service.undo_last_turn(ctx)` call sites to the async API; give the ambiguous-branch fixture a real `ConversationState` (the `SimpleNamespace` conv at `:72-79` has no `replace_history`); add the new ambiguous stat-parity + validated-seam case. | REQ-005, REQ-001, REQ-002 | `tests/agent/test_undo_db_memory_parity.py:72-79` (`_ctx` fixture), `:114,143,157,193,246,267,272,299` (8 call sites, count corrected in this cycle), `:163` (`test_ambiguous_match_reloads_and_logs`). | new ambiguous case in this file | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Convert `_cmd_undo()` call sites and the `agent.services.undo_service.undo_last_turn` patches to the async API (`await` / `asyncio.run`, `AsyncMock`); asserted behavior unchanged. | REQ-005 | `tests/agent/commands/test_agent_cmd_context.py:113,134,156,179,192,199,208,226,244,261,279,301` (`cmd._cmd_undo()` sync calls; `:279,301` added in this cycle); `:241,258,276` (patches). | existing tests in this file | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Tool-regenerated only: `uv run python tools/generate_reference_table.py --type agent_subpackages` re-renders the guarded block containing the `undo_last_turn` signature row. No manual text edits. | REQ-006 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:244` (signature row `def undo_last_turn(ctx) -> UndoResult`); generator `tools/generate_reference_table.py` (`--check` reports drift). | `tools/generate_reference_table.py --check` in the validation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | `ConversationState.replace_history` (line 186): async, lock-held, per-row untrusted-restore validation — the seam the reload must now use. | REQ-001 |
| `scripts/agent/services/session_restore.py` | `_validated_history` (line 170) and `_clamp_boundary` (line 178): the existing validated route and the precedent for clamping when validation drops rows. | REQ-001, REQ-004 |
| `scripts/agent/commands/registry.py` | Fail-fast handler/is_async validation (lines 77-84) and coroutine dispatch in `_invoke_handler` (lines 114, 122; corrected in this cycle — line 78 is the fail-fast check, not the dispatch) — proves the async handler route is supported. | REQ-003 |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Lines 107, 141 describe `undo_last_turn()` behavior; they stay as written and must remain true after the change. | REQ-006 |
| `tests/agent/test_regression_undo_artifact.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/test_agent_session.py` | Reference only: their `undo_last_turn` mentions target the DB-side `AgentSession.undo_last_turn` (`scripts/agent/session.py:304`), a different symbol that this Plan does not change; run as regression when fast. | REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): An ambiguous-undo test asserts `stat_turns` decreased by exactly one and that the replaced history went through `ConversationState.replace_history` (seam call observed and final history matches the validated reload).
- `AC-2` (REQ-004): Blocked outcomes and the `UndoReloadError` path leave `stat_turns` unchanged (existing tests plus the new case's assertions).
- `AC-3` (REQ-005): All existing undo tests (clean, blocked, ambiguous reload, reload-failure, cmd-context locks) pass after conversion with identical assertions.
- `AC-4` (REQ-003): Registry construction with the `/undo` def passes its fail-fast `is_async` validation (constructor-time check exercised by the cmd-context tests).
- `AC-5` (REQ-006): `uv run python tools/generate_reference_table.py --check` reports no drift for the regenerated row.
- `AC-6` (all): `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Tests
- New case in `tests/agent/test_undo_db_memory_parity.py`: ambiguous match (orphan DB rows), real `ConversationState` conv, run the async `undo_last_turn`; assert `stat_turns` decreased by exactly one, the seam was used (history content equals the DB-fetched, validated rows), and memory/DB parity holds (REQ-001, REQ-002).
- Conversion (behavior-preserving): the eight call sites in `tests/agent/test_undo_db_memory_parity.py` (count corrected in this cycle) and the twelve call sites plus patches in `tests/agent/commands/test_agent_cmd_context.py` move to the async API (REQ-005).
- Regression: existing clean/blocked/reload-failure undo tests and the cmd-context behavior locks pass unchanged in assertions; the DB-side `AgentSession.undo_last_turn` tests (`test_history_compression_consistency.py`, `test_agent_session.py`) are untouched (REQ-005).
- Targeted pytest on the two named test modules; no full-suite run, per the issue's Testing Expectations.

## Documentation Impact
One generated-doc update: the generated API reference row for `undo_last_turn` must be re-rendered from live code via `tools/generate_reference_table.py --type agent_subpackages` (REQ-006; the affected generated reference doc is the agent subpackages reference entry named by `docs/00_index.md`'s task mapping). The state-model doc's behavior sentences (`agent_04_01` lines 107, 141) are signature-independent and confirmed to remain true; no manual documentation prose changes.

## Assumptions
- `ctx.conv` in production is always a real `ConversationState` (the seam call needs no duck-typing fallback); the test fixture must adopt a real `ConversationState` for the ambiguous branch.
- The DB-fetched rows pass the seam's untrusted-restore validation (DB rows are already sanitized at write time), so `replace_history` preserves their order and content; only a row that validation would strip could shrink the history (tracked in Risks).
- `undo_floor` semantics are untouched by this Plan (out-of-scope floor mechanics per the issue).
- Overlap judgment (Step 8b, post-freeze report): the cmdrev004 Plan also targets `scripts/agent/commands/cmd_context.py` — judged compatible: cmdrev004 deletes the `assert n is not None` in `_cmd_history` (line 191) while this Plan modifies only `_cmd_undo` (lines 153-175); no shared statement, no design contradiction. Implementing either order is safe; line-number citations in either Plan shift by at most the other's single-line edit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the clean path's own direct slicing (`ctx.conv.history = ctx.conv.history[:cut]`, `scripts/agent/services/undo_service.py:134`, corrected to the full path in this cycle) should also move to `replace_history` in the same change. Needs confirmation. Recommended proposal: leave it out of this Plan — the clean tail is already-validated in-memory rows trimmed by identity, re-validating them through the seam is redundant work, and the issue only requires the reload branch. | Owner decision on seam coverage for in-memory trims. | Confirm with the owner; if required, file as a follow-up Plan touching the same branch. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/undo_service.py` | Modify | Medium: public service function signature becomes async; single production caller updated in the same change | 1 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Low: one handler becomes async; dispatcher already supports coroutine handlers | 8 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low: one metadata flag | 9 | High (97% single author) | not applicable (rsynced) |
| `tests/agent/test_undo_db_memory_parity.py` | Modify | Low: test only | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low: test only | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: tool-regenerated block only; high churn is generator output, not hand-edited content | 39 | High (100% single author) | not applicable (docs rsynced, not deploy target) |

## Design
- Seam choice: `await ctx.conv.replace_history(remaining)` on the live conversation (lock-held + per-row untrusted-restore validation, `scripts/agent/context.py:186-199`) rather than the `session_restore._validated_history` scratch route, because the scratch route still ends in a raw live assignment in the caller; `replace_history` puts validation and the histlock001 lock discipline at the actual write site. This completes the pattern the landed histlock001 dependency established for compression.
- Async ripple containment: `undo_last_turn` is the only new coroutine; the consumer scan (`scan_change_consumers.py --seed undo_last_turn`) found exactly one production caller (`cmd_context.py:157,161`); the remaining candidates are the same-named DB-side method `AgentSession.undo_last_turn` (`scripts/agent/session.py:304`, not touched — name-collision candidates, verified by reading both call sites), ADR test citations (historical), and the generated docs row (`agent_14:244`, REQ-006). The registry fail-fast checks `is_async` at `scripts/agent/commands/registry.py:78-84` and dispatches coroutine handlers via `_invoke_handler` (`scripts/agent/commands/registry.py:114,122`; corrected in this cycle), so `_cmd_undo` becomes async and `CommandDef.is_async=True` in the same step.
- Decrement placement: one shared success tail after the branch split (both outcomes reach it with non-empty `deleted_rows`); blocked returns (`:105,108`) and the `UndoReloadError` raise (`:125`) stay before it, so they cannot decrement. The two identical `UndoResult(...)` constructions may collapse into the shared tail without changing the returned values.
- Floor interaction (per the AI instruction, recorded not bypassed): `undo_floor` is not modified by this Plan. If seam validation ever strips a fetched row (today only a row carrying an embedded ephemeral/untrusted key could be sanitized differently), the history can shrink and the floor index could point past its end — `session_restore._clamp_boundary` (line 178) is the existing precedent for that clamp. The instruction is followed as written: report rather than bypass the seam; the clamp decision belongs to the out-of-scope floor mechanics.
- Path B analysis record (4 target source rows exceed the Path A limit): architecture — `lint-imports` 10 contracts kept / 0 broken at HEAD; no new import edges (undo_service uses `ctx.conv` duck-typed via `AgentContext` TYPE_CHECKING; seam call adds no import). Dependency graphing — concrete change list is exactly the six target rows above. Historical — churn filled per `tools/fill_affected_areas.py`-style per-file 30-day counts (single-author, `High` bus factor). Operational dependency inspection — not applicable (no MCP/DB/dependency change); persisted schema check — not applicable.
- Predictable fallout check: `undo_service.py` grows by a few lines and stays well under the module-size threshold; the generated-doc drift gate (`generate_reference_table.py --check`, mapped in `rules/tool-gates.md`) covers the reference row so manual prose edits are not needed; no inventory/tool list change. `deploy.sh` impact: none (no new modules; existing files rsync as before).
- Size class: Path B (6 target rows; signature change across a service and its command-caller chain).

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Step 1: In `scripts/agent/services/undo_service.py`, make `undo_last_turn` `async def`, replace the ambiguous branch's raw assignment with `await ctx.conv.replace_history(remaining)`, and move the `stat_turns` decrement to the shared success tail so clean and ambiguous outcomes each decrement exactly once while blocked and `UndoReloadError` paths do not (REQ-001, REQ-002, REQ-003, REQ-004; `scripts/agent/services/undo_service.py`)
   - [ ] Step 2: Make `_ContextMixin._cmd_undo` async and await the service call in `scripts/agent/commands/cmd_context.py`, and set `/undo` `CommandDef.is_async=True` in `scripts/agent/commands/command_defs_list.py` (REQ-003; `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/command_defs_list.py`)
2. **Phase 2: Tests**
   - [ ] Step 3: Convert the sync call/patch sites in `tests/agent/test_undo_db_memory_parity.py` (give the ambiguous fixture a real `ConversationState`) and `tests/agent/commands/test_agent_cmd_context.py` (`AsyncMock`) to the async API with identical assertions (REQ-005; `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/commands/test_agent_cmd_context.py`)
   - [ ] Step 4: Add the new ambiguous stat-parity + validated-seam case (seam call observed, history equals the validated reload, `stat_turns` decreased by exactly one; blocked/reload-failure cases keep stat unchanged) (REQ-001, REQ-002, REQ-005; `tests/agent/test_undo_db_memory_parity.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Step 5: Regenerate the generated reference block (`uv run python tools/generate_reference_table.py --type agent_subpackages`), run targeted pytest on the two test modules, then `uv run python tools/run_validation_gates.py` (includes the generated-doc `--check` drift gate); confirm `agent_04_01` behavior sentences remain true and no deploy.sh change is needed (REQ-005, REQ-006, AC-6; `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/services/undo_service.py` | Unit (ambiguous + clean + blocked + reload-failure cases) | `uv run pytest tests/agent/test_undo_db_memory_parity.py` | New stat/seam assertions pass; existing parity assertions unchanged. |
| `scripts/agent/commands/cmd_context.py` + `command_defs_list.py` | Unit (behavior locks, registry fail-fast) | `uv run pytest tests/agent/commands/test_agent_cmd_context.py` | Command behavior identical; registry construction passes with `is_async=True`. |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated-doc gate | `uv run python tools/generate_reference_table.py --check` | No drift after regeneration. |
| All changed files | Static gates | `uv run python tools/run_validation_gates.py` | ruff, mypy, structure and generated-doc gates report no finding. |

## Risks
- **Risk**: The async signature change can leak into callers or mocks missed by the text scan (52 raw candidates). → **Mitigation**: verified filter — only `cmd_context.py` is a production caller; every same-name candidate is the unchanged DB-side `AgentSession.undo_last_turn`; the two converted test modules plus the registry fail-fast catch any missed await-site at import/run time.
- **Risk**: Seam validation stripping a fetched row could shrink the reloaded history and leave `undo_floor` pointing past its end. → **Mitigation**: floor mechanics are out of scope per the issue; per the AI instruction the seam is never bypassed — if the shrink case appears in tests, report it (precedent clamp: `session_restore._clamp_boundary`). DB rows are sanitized at write time, so a strip is not expected in practice.
- **Risk**: Mock conversion (`MagicMock` to `AsyncMock`) could silently weaken the cmd-context behavior locks. → **Mitigation**: Step 3 keeps every existing assertion (including `assert_called_once` locks and rendered-output captures) and runs them green before Step 4 adds cases.
- **Risk**: Command behavior change if `/undo` dispatch mishandles the coroutine handler. → **Mitigation**: the registry already awaits coroutine handlers for other commands (`/clear`, `/compact` are async today, `cmd_context.py:132,206`); the cmd-context locks cover the rendered outcomes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: async `undo_last_turn`, seam call, and shared decrement tail (REQ-001, REQ-002, REQ-003, REQ-004) | Completed | 2026-12-21 | 20261221-172733 | Procedure document 01 implemented and archived; targeted file 8 passed, red-first verified (seam not called / stat unchanged pre-change). |
| 2 | Phase 1: async `_cmd_undo` and `/undo` `is_async=True` (REQ-003) | Completed | 2026-12-21 | 20261221-172733 | Documents 02/03 implemented and archived; cmd-context file 67 passed with identical assertions, registry consistency/dispatch 22 passed. |
| 3 | Phase 2: async conversion of call/patch sites in the two companion test files (REQ-005) | Completed | 2026-12-21 | 20261221-172733 | Document 05 implemented and archived (12 call sites, 3 patches, identical assertions). Validation finding: full-suite run failed tests/agent/test_history_compression_consistency.py:528,547 — two unawaited direct service calls outside the frozen target table; the REQ-005 claim that this file is untouched was wrong (its gate tests call the service); fixed by adding await at those two sites only; amend_plan refused (plan archived), recorded without adding a target row. |
| 4 | Phase 2: new ambiguous stat-parity + validated-seam case (REQ-001, REQ-002, REQ-005) | Completed | 2026-12-21 | 20261221-172733 | New case TestUndoStatParityAndSeam::test_ambiguous_stat_parity_and_validated_seam (seam spy, exactly-one decrement, validated-row key stripped by the seam); red-first verified, green. |
| 5 | Phase 3: regenerate the reference row, run targeted pytest and validation gates (REQ-006, AC-5, AC-6) | Completed | 2026-12-21 | 20261221-172733 | Document 06: generator correction — manifest agent_api.yaml must be refreshed first (--manifests --type agent); change limited to the undo_last_turn entry; --check no drift. Gates Pass on all changed files. Batch-end full suite: 20278 passed / 1 skipped; flaky failure test_turn_persistence.py::TestOffloadedWrites::test_locked_write_does_not_stall_event_loop (timing-bound, 3/3 green isolated, not attributable to this change set); diff-cover 100% (0 missed of 6 changed lines). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-151143_01_scripts_agent_services_undo_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-151143_02_scripts_agent_commands_cmd_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-151143_03_scripts_agent_commands_command_defs_list.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-151143_05_tests_agent_commands_test_agent_cmd_context.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-151143_06_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-012933_sessrev003_undo-ambiguous-path-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-104349
- **Evidence revision**: a3f83d5809f3e769857d172fa4dab53b89fec9c9
- **Related target files**: `scripts/agent/services/undo_service.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/command_defs_list.py`, `tests/agent/test_undo_db_memory_parity.py`, `tests/agent/commands/test_agent_cmd_context.py`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Implementation Intent | `scripts/agent/services/undo_service.py` | 1 | AC-1 | new ambiguous seam assertion | Confirmed by repository evidence |
| REQ-002 | Required Changes 2; Problem | `scripts/agent/services/undo_service.py` | 1 | AC-1, AC-2 | new ambiguous stat assertion; blocked/reload-failure locks | Confirmed by repository evidence |
| REQ-003 | Constraints (implicit: seam is async); consumer scan | `scripts/agent/services/undo_service.py` | 1 | AC-4 | registry fail-fast construction | Confirmed by repository evidence |
| REQ-003 | Target Files or Areas (caller chain) | `scripts/agent/commands/cmd_context.py` | 2 | AC-4 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-003 | registry.py fail-fast invariant | `scripts/agent/commands/command_defs_list.py` | 2 | AC-4 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; Acceptance Criteria 2 | `tests/agent/test_undo_db_memory_parity.py` | 3, 4 | AC-1, AC-2, AC-3 | new case + converted locks | Confirmed by repository evidence |
| REQ-005 | Testing Expectations | `tests/agent/commands/test_agent_cmd_context.py` | 3 | AC-3, AC-4 | converted call/patch sites | Confirmed by repository evidence |
| REQ-004 | Constraints 1-3 | `scripts/agent/services/undo_service.py` | 1 | AC-2 | existing blocked/reload-failure tests | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 5 | AC-5 | `generate_reference_table.py --check` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-151143 -->
