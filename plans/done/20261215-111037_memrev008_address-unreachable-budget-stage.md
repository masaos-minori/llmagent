## Goal
- Make the first stage of the budget reduction order reachable by injecting the Episodic Memory block each turn: build it with `build_memory_block` in `ConversationStateManager.handle_memory_injection`, append it as a `_memory_injected` system message so the existing classifier assigns `EPISODIC_MEMORY`, restore the documented per-turn degraded state, and prove reachability with a test that does not hand-write the header.

## Priority
Medium

## Scope
- **In-Scope**: add the episodic injection step and its degraded-state handling to `ConversationStateManager`; add the two `ConversationState` flags; restore the one-shot view warning in the input loop; replace the hand-written header literal in the classifier test with the builder output and add a production-shaped reachability test; correct the per-turn claim in `agent_11_01`.
- **Out-of-Scope**: `REDUCTION_ORDER`, `BudgetCategory`, `PROTECTED_CATEGORIES`, and the classifier branch (all unchanged), the `source="memory_injection"` label naming, `/context` showing a memory category, the `/stats` counters, trimming snippets (stays in `injection.py`), and the construction of the layer (wiring Plan).
- **Dependencies**: Ordering: this Plan reads `ctx.services_required.memory`, which the wiring Plan adds, so it lands after that Plan. The counters Plan (`memrev005`) and the config-plumbing Plan (`memrev002`) are independent of it and edit other files. No other Plan edits `conversation_state_manager.py`.
  - **Depends on**: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md | phase 1 | the injector reads the optional `AppServices.memory` attribute that Plan adds

## Background
`BudgetCategory.EPISODIC_MEMORY` and the first reduction stage `low_ranked_episodic_memory` exist, and `LLMTurnRunner._message_category` assigns the category to a `_memory_injected` system message whose content starts with `MEMORY_BLOCK_HEADER`. No production code builds such a message: `build_memory_block` has test callers only, and `ConversationStateManager.handle_memory_injection` runs the Repository Context half only. The owner decided on 2026-12-15 to wire the layer, so the block is now to be injected.

## Problem
Overflow trims Repository Context before anything while the documented policy says Episodic Memory goes first. Verification against the tree and the cutover history confirmed the Issue and resolved its open questions. (1) The turn-path point is `handle_memory_injection` (`conversation_state_manager.py:152-159`): its only production caller is the workflow engine adapter (`workflow_engine_adapter.py:338`, before `append_user_message`), and the Orchestrator reaches the same adapter, so one step covers both. (2) The removed implementation of this step is recoverable (`git show 34e285b12^`): it called `on_user_prompt`, built the block with `build_memory_block`, appended `{role: system, content, _memory_injected: True}` with `source="memory_injection"`, and tracked a per-turn degraded state in two `ConversationState` fields and a one-shot view warning in the input loop; `agent_11_01:97-103` still documents that behavior (warn on entering and on clearing, quiet while it persists), so restoring it makes the document true. (3) The issue's `agent_07_08` edits are not needed: `/context` stays "not yet implemented" (its model has no memory category) and the reduction-order sentence becomes true once the block exists. (4) `agent_11_01:68` claims a session-start injection path that no longer exists in code or history after the cutover (only the per-turn path returns), so that clause is corrected. (5) The classifier test at `tests/agent/test_llm_turn_runner.py:1536` writes the header literal itself, which is why the gap was invisible; it must take the block from the builder.

## Reason for Change
The reduction order is the mechanism that prevents context overflow failures; its first stage must be able to act, and the per-turn behavior the documents promise must exist.

## Implementation Intent
Restore the proven per-turn step in a smaller form inside the existing hook, run it before the Repository Context step so both blocks are appended in the order the legacy path used, keep trimming in `injection.py` (the block is counted by the existing budget stage, not re-trimmed), and keep the classifier untouched so the header rule becomes live.

## Requirements
- `REQ-001`: `handle_memory_injection` first runs an episodic step: with `ctx.services_required.memory` present it awaits `on_user_prompt(query=line, session_id=ctx.session.session_id)`, builds the block with `build_memory_block` from the snippet texts, and appends it as a system message with `_memory_injected: True` and `source="memory_injection"`; with no memory or no snippets it appends nothing; then the Repository Context step runs as today.
- `REQ-002`: A failure of the episodic step never blocks the turn: it is contained, the per-turn degraded state is entered with one warning, persistent failures stay at debug level, and a later success clears the state with one recovery warning, as `agent_11_01:97-103` documents.
- `REQ-003`: `ConversationState` gains `memory_disabled` and `memory_warning_shown` (default false) and the input loop shows the one-shot `Memory is disabled for this session.` warning before the next turn when the state is set and not yet shown.
- `REQ-004`: No snippet is trimmed or re-counted in the turn path: `injection.py` stays the only place snippets are cut, the classifier, `REDUCTION_ORDER`, and the protected categories are unchanged.
- `REQ-005`: A test drives the real injector and asserts `counts[BudgetCategory.EPISODIC_MEMORY]` is non-zero in a production-shaped turn with no hand-written `MEMORY_BLOCK_HEADER` string, and the existing classifier test takes its memory text from `build_memory_block`.
- `REQ-006`: `agent_11_01` no longer claims a session-start injection path; the per-turn claim and the reduction-order sentence stay true and the two reduction-order sentences in the two pages remain identical.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Add the two degraded-state flags to `ConversationState` | REQ-003; AC-3 | `scripts/agent/context.py:96-130` defines `ConversationState`; the cutover removed `memory_disabled` and `memory_warning_shown` (checked in Step 3) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify | Add the episodic injection step with failure containment and degraded-state transitions | REQ-001, REQ-002, REQ-004; AC-1, AC-2 | `scripts/agent/conversation_state_manager.py:152-205` holds the hook and the Repository Context appender (checked in Step 3) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify | Add injector tests: block appended and classified as `EPISODIC_MEMORY`, nothing appended without memory or snippets, degraded warning once and recovery once, Repository Context step still runs | REQ-001, REQ-002, REQ-005; AC-1, AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py:120-500` cover the Repository Context half only (checked in Step 2) | itself | Verified |
| `scripts/agent/repl_input_loop.py` | Modify | Show the one-shot memory-disabled warning before the next turn | REQ-003; AC-3 | `scripts/agent/repl_input_loop.py:425-445` is the turn loop where the legacy warning stood (checked in Step 3) | `tests/agent/test_repl.py` | Verified |
| `tests/agent/test_repl.py` | Modify | Add a test that the warning shows once when the flag is set and not shown | REQ-003; AC-3 | `tests/agent/test_repl.py` exercises `ReplInputLoop`; no test covers a memory warning (checked in Step 2) | itself | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify | Build the memory text in the attribution test with `build_memory_block` instead of the header literal | REQ-005; AC-4 | `tests/agent/test_llm_turn_runner.py:1531-1556` writes `f"{MEMORY_BLOCK_HEADER}\nbullet"` by hand (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Remove the session-start injection claim; keep the per-turn claim | REQ-006; AC-5 | `agent_11_01_memory-overview-and-modes.md:68` says both session-start and per-turn paths (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | `build_memory_block` and `MEMORY_BLOCK_HEADER` (`:94-128`), the single definition of a memory block | REQ-001 |
| `scripts/agent/memory/services.py` | `on_user_prompt` returns `MemorySnippet` items already trimmed by the injection stage | REQ-001 |
| `scripts/agent/memory/injection.py` | The only place snippets are trimmed (`:191-221`) | REQ-004 |
| `scripts/agent/llm_turn_runner.py` | Classifier `_message_category` and the grouping at `:215-232`; unchanged | REQ-004 |
| `scripts/agent/context_budget.py` | `REDUCTION_ORDER` and protected categories; unchanged | REQ-004 |
| `scripts/agent/workflow_engine_adapter.py` | Calls `handle_memory_injection` at `:338` before the user message is appended | REQ-001 |
| `scripts/agent/message_schema.py` | Allows the `memory_injection` source with the `_memory_injected` key (`:20`) | REQ-001 |

## Acceptance Criteria
- AC-1: after `handle_memory_injection` with a memory service returning snippets, the history gains one system message with `_memory_injected` whose content starts with the header produced by `build_memory_block`, and `LLMTurnRunner._message_category` assigns it `EPISODIC_MEMORY`; with `memory` absent or no snippets nothing is appended and the Repository Context step still runs (REQ-001, REQ-004).
- AC-2: a raising `on_user_prompt` appends nothing and does not raise; the first failure logs one warning and sets `memory_disabled`, repeated failures log at debug level, and the first success clears the state with one recovery warning (REQ-002).
- AC-3: the input loop writes the memory-disabled warning once when the flag is set and the warning is not shown (REQ-003).
- AC-4: `rg -n "EPISODIC_MEMORY|low_ranked_episodic_memory" scripts` shows only occurrences reachable from the new injector; no test writes the header literal to fabricate the block except the header-lookalike security tests; `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_context_budget.py tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/memory -q` passes (REQ-004, REQ-005).
- AC-5: `agent_11_01` has no session-start injection claim, the two reduction-order sentences stay identical, and `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and the doc gates pass (REQ-006).

## Tests
- Characterization first: run `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_context_budget.py`, `tests/agent/test_llm_turn_runner.py`, and `tests/agent/test_llm_turn_executor.py` green before the edit (REQ-004).
- Injector: a stub memory service returning `MemorySnippet` items; assert the appended message, its classification by the real runner method, the empty and absent cases, and the ordering with the Repository Context block (REQ-001, REQ-005).
- Degraded state: raise on the first call, assert one warning and the flag; raise again and assert debug only; succeed and assert one recovery warning and cleared flags (REQ-002).
- Overflow order: with a real injected memory block and a Repository Context block in history, the budget stage reduces `low_ranked_episodic_memory` before `low_ranked_repository_context` (REQ-005).
- Operational check, not run here: per-turn latency when the embedding endpoint is down (the circuit breaker opens after repeated failures).

## Documentation Impact
Required: `agent_11_01` (REQ-006), located through `docs/00_index.md` task-scope mapping; the edit follows `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English. `agent_07_08` needs no edit: its `/context` row stays accurate (not implemented) and its reduction-order sentence becomes true when the block exists.

## Assumptions
- Owner decision of 2026-12-15 (wire the layer) and the answers recorded in the wiring Plan: the per-turn consumer is `handle_memory_injection`, covering the Orchestrator and the workflow engine adapter.
- The episodic step runs before the Repository Context step, as in the legacy path; the order does not affect budget reduction because categories, not positions, decide it.
- `on_user_prompt` is called without `budget_allowance` or `exact_count`, so the turn path cannot re-trim; the existing budget stage counts and, when needed, reduces the block.
- The `source="memory_injection"` label stays on both injected block kinds; renaming it is a separate naming decision.
- Overlap with other Frozen Plans on these files: the wiring Plan touches `context.py` (`AppServices`) while this Plan touches `ConversationState`, different classes in the same file; land the wiring Plan first.
- Overlaps found by the Step 8b report were judged compatible: `agent_11_01` is edited by the wiring Plan (Episodic Memory section) and the dedup threshold Plan (duplicate-link sentence) in other passages than this Plan's line 68; `context.py` is edited by the wiring Plan in `AppServices` and by this Plan in `ConversationState`; `tests/agent/test_repl.py` is edited by the wiring Plan in the persist-step tests and by this Plan in an input-loop test. Land the wiring Plan first and re-read each file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `/context` should show a memory category once the layer is wired | The `ContextBudget` model has no memory category and the page marks the row not implemented | Left to a separate Issue; no edit here | False |
| UNK-02 | Per-turn latency added by embedding calls when the endpoint is slow or down | Cannot be measured on this host (no embedding server reachable) | The embedding client's timeout and circuit breaker bound it; measure on the production host before enabling | False |
| UNK-03 | Whether old `session_diagnostics` rows carrying `low_ranked_episodic_memory` need handling | No removal is planned, so no row is orphaned | None needed under Option A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Medium | 9 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | High | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/repl_input_loop.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: seven targets on the per-turn path and a new state on the conversation context.

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `886ebaef7`; `conversation_state_manager.py` gains an import of `agent.memory.snippet_filter.build_memory_block` (intra-`agent`; `llm_turn_runner.py` already imports the same module). Dependency graph: `handle_memory_injection` has one production caller (the workflow adapter) and test patch targets; `ConversationState` fields are read by tests that construct it with keywords, so defaults break nothing.

Consumer scan (new fields on a shared dataclass, new messages in history): `_memory_injected` messages are already handled by persistence, history selection, and undo (`session_message_repo.py:192`, `history_selection_policy.py:124`, `undo_service.py:64,79`) because the Repository Context block uses the same flag; every candidate is a row or reference.

Predictable fallout check: module size - `conversation_state_manager.py` and `context.py` far under 32768 B; generated blocks: none (`ConversationState` fields are not manifest entries); skill size, tool inventory, pinned counts: not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, lock, or dependency change in code; latency note in Unknowns. Persisted schema check: none.

Validation quality baseline (HEAD `886ebaef7`, 2026-12-15): `radon cc -s` for the manager's hook functions is A-level; `vulture --min-confidence 80` exit 0 for the touched files. diff-cover: new lines are covered by the injector and input-loop tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Restore the per-turn step**
   - [ ] Characterize the existing manager and budget tests, add the two `ConversationState` flags, then add the episodic step with containment and degraded-state transitions and its tests (REQ-001, REQ-002, REQ-004, REQ-005; `scripts/agent/context.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`)
2. **Phase 2: Restore the one-shot warning**
   - [ ] Show the memory-disabled warning once in the input loop and test it (REQ-003; `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl.py`)
3. **Phase 3: Remove the hand-written header**
   - [ ] Build the memory text in the classifier attribution test from `build_memory_block` (REQ-005; `tests/agent/test_llm_turn_runner.py`)
4. **Phase 4: Correct the document**
   - [ ] Remove the session-start injection clause from `agent_11_01` and run the doc gates (REQ-006; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/conversation_state_manager.py`, `scripts/agent/context.py` | Unit | `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/workflow/test_adapter_guards.py tests/agent/test_orchestrator.py` | Pass; hook patch targets unchanged |
| budget path | Unit | `uv run pytest tests/agent/test_context_budget.py tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_diagnostic_store_security.py` | Pass; stage vocabulary unchanged |
| `scripts/agent/repl_input_loop.py` | Unit | `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py` | Pass |
| `scripts/` | Static and contract | `uv run ruff check .`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_docstrings.py` | Clean; 10 kept, 0 broken |
| `docs/23_agent/` | Doc gates | `uv run python tools/run_validation_gates.py` | All applicable doc checkers pass |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent tests/agent/memory`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: a slow or failing embedding endpoint adds latency to every turn → **Mitigation**: the embedding client's timeout and circuit breaker bound it; contained failures never block the turn; measured on the production host before enabling (UNK-02).
- **Risk**: an injected memory block with hostile text reaches the model → **Mitigation**: `build_memory_block` framing and `neutralize_snippet_text` are used unchanged and their security tests stay in the suite.
- **Risk**: the new step changes the order of system messages the workflow tests assert → **Mitigation**: the step appends nothing when memory is absent or empty, so existing tests keep their history; new tests pin the order.
- **Risk**: the wiring Plan is not implemented first → **Mitigation**: structured dependency; without `AppServices.memory` the step is a no-op.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: restore the per-turn step (rows 1-3) | Completed | — | 20261215-152511 |  |
| 2 | Phase 2: restore the one-shot warning (rows 4-5) | Completed | — | 20261215-152511 |  |
| 3 | Phase 3: remove the hand-written header (row 6) | Completed | — | 20261215-152511 |  |
| 4 | Phase 4: correct the document (row 7) | Completed | — | 20261215-152511 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-113245_01_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-113245_02_scripts_agent_conversation_state_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-113245_03_tests_agent_test_conversation_state_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-113245_04_scripts_agent_repl_input_loop.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-113245_06_tests_agent_test_llm_turn_runner.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-113245_07_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192208_memrev008_address-unreachable-budget-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-111037
- **Evidence revision**: 886ebaef748e455dd5af6d27328b4803999ddf23
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`, `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl.py`, `tests/agent/test_llm_turn_runner.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Legacy fields and input-loop warning at `34e285b12^`; `agent_11_01:97-103` | `scripts/agent/context.py` | 1 | AC-3 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-001 | Issue Implementation Intent (Option A); legacy step at `34e285b12^` | `scripts/agent/conversation_state_manager.py` | 1 | AC-1, AC-2 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints; `agent_11_01` degraded-state section | `scripts/agent/conversation_state_manager.py` | 1 | AC-1, AC-2 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/conversation_state_manager.py` | 1 | AC-1, AC-2 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent (Option A); legacy step at `34e285b12^` | `tests/agent/test_conversation_state_manager.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints; `agent_11_01` degraded-state section | `tests/agent/test_conversation_state_manager.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria and Testing Expectations | `tests/agent/test_conversation_state_manager.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-003 | Legacy fields and input-loop warning at `34e285b12^`; `agent_11_01:97-103` | `scripts/agent/repl_input_loop.py` | 2 | AC-3 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-003 | Legacy fields and input-loop warning at `34e285b12^`; `agent_11_01:97-103` | `tests/agent/test_repl.py` | 2 | AC-3 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria and Testing Expectations | `tests/agent/test_llm_turn_runner.py` | 3 | AC-4 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; Step 2 finding (4) | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-113245 -->
