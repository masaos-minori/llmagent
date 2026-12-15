# The budget reduction order's first stage targets a category no production path can ever produce

## Priority
Medium

## Summary
`BudgetCategory.EPISODIC_MEMORY` is the first stage of the deterministic reduction order (`low_ranked_episodic_memory`), and two documents state that low-ranked Episodic Memory is reduced first. The category can only be assigned to a message that carries `_memory_injected` and starts with `MEMORY_BLOCK_HEADER`, and no production code ever builds such a message: the block builder has test callers only, and the one production injector that sets `_memory_injected` frames a Repository Context block, which the classifier routes to a different category. Stage 1 therefore reduces a category whose count is always absent, and the tests that appear to prove it works pass hand-built payloads.

## Background
Evidence label for every bullet: `Explicit in code` or `Explicit in docs`, verified by repository scan on 2026-12-14.

The stage and its category:
- `scripts/agent/context_budget.py:47-48` `BudgetCategory.EPISODIC_MEMORY = "episodic_memory"` with the docstring "Episodic Memory block."
- `scripts/agent/context_budget.py:88-92` `REDUCTION_ORDER` begins with `ReductionStage(stage="low_ranked_episodic_memory", category=BudgetCategory.EPISODIC_MEMORY)`, followed by `low_ranked_repository_context`, `old_conversation_history`, and the tool-result stage. The comment at `:83-87` states the enforcement point and the verbose diagnostics view read this same order.
- `EPISODIC_MEMORY` is in neither `PROTECTED_CATEGORIES` (`:57-63`) nor `PARTIALLY_PROTECTED_CATEGORIES` (`:69-71`), so it is the category the design intends to sacrifice first.

The only place the category is assigned (`scripts/agent/llm_turn_runner.py:236-247` `_message_category`):
- `:239` requires the `_memory_injected` flag; `:240` routes `BLOCK_START`-prefixed content to `REPOSITORY_CONTEXT`; `:241-242` routes `MEMORY_BLOCK_HEADER`-prefixed content to `EPISODIC_MEMORY`; `:243-246` sends an injected block with neither marker to `CONVERSATION_HISTORY`.
- The `MEMORY_BLOCK_HEADER` constant is imported at `llm_turn_runner.py:31` from `agent.memory.snippet_filter` - the memory package's only production import (`memrev001`).

Why the prefix never appears in production:
- `MEMORY_BLOCK_HEADER = "--- USER MEMORY ---"` is defined at `scripts/agent/memory/snippet_filter.py:94`, and the only function that writes it into text is `build_memory_block` (`:117-128`).
- `rg -n "MEMORY_BLOCK_HEADER|build_memory_block" scripts tests` returns: the two definitions (`snippet_filter.py:94`, `:117`), the one internal use (`:128`), the turn-runner import and comparison (`llm_turn_runner.py:31`, `:241`), and test callers only (`tests/agent/memory/test_snippet_filter.py:9,11,228-229`; `tests/agent/memory/test_memory_injection_security.py:377-418,554-558`; `tests/agent/test_llm_turn_runner.py:28,1536,1702,1744`). No production module calls `build_memory_block`.
- The injection service stops at returning snippets: `MemoryInjectionService.on_user_prompt` (`scripts/agent/memory/injection.py:191-221`) returns `list[MemorySnippet]` after `trim_to_budget` (`:211`) and never appends a message or composes a block.
- The only production injector is Repository Context: `scripts/agent/conversation_state_manager.py:195-205` appends `{"role": "system", "content": block, "_memory_injected": True}` with `source="memory_injection"`, where `block` is built from `frame(section)` over `result.selected` Repository Context sections. Repository Context blocks start with `BLOCK_START`, so `llm_turn_runner.py:240` classifies them as `REPOSITORY_CONTEXT`, not `EPISODIC_MEMORY`.
- Consequently `groups[BudgetCategory.EPISODIC_MEMORY]` (`llm_turn_runner.py:225-230`) is never populated in a production turn, and stage 1 of `REDUCTION_ORDER` has nothing to reduce.

How the tests make the stage look exercised:
- `tests/agent/test_llm_turn_runner.py:1536` builds `memory = f"{MEMORY_BLOCK_HEADER}\nbullet"` by hand and `:1552` asserts `counts[BudgetCategory.EPISODIC_MEMORY] == len(memory)`; `:1702` and `:1744` construct forged and injected memory blocks by hand. Nothing in `tests/agent/` obtains a memory block from a production injection path.
- `tests/agent/test_context_budget.py:44,54,152` supplies `{BudgetCategory.EPISODIC_MEMORY: 120/240}` and asserts `low_ranked_episodic_memory` reduction amounts; `:116` asserts the stage-name sequence.
- `tests/agent/test_llm_turn_executor.py:119-140` hand-builds `counts={SYSTEM: 200, EPISODIC_MEMORY: 100}` and asserts `exc.stages == (("low_ranked_episodic_memory", 100),)` and the rendered line `window=1024 limit=640 episodic_memory=100 system=200 low_ranked_episodic_memory=100`.
- `tests/agent/test_diagnostic_store_security.py:411` persists `StageReduction(stage="low_ranked_episodic_memory", tokens_reduced=40)`, so the stage name is also part of the diagnostics row vocabulary.

Docs statements that assume reachability:
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md:63` "Reduction order: low-ranked Episodic Memory first, then low-ranked Repository Context sections, then older conversation history." (the `## Context Budget` section starts at `:61`)
- `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md:43` repeats the same order and defers to `agent_11_01` as "the full definition".
- `agent_11_01:68` states injected memory snippets enter the system role "on both the session-start and per-turn paths they are neutralized to single-line text and presented under a fixed framing statement" - a live injection path the runtime does not have (`memrev001`).
- `agent_07_08:38` lists `/context` as showing "the token usage of Repository Context and Episodic Memory beside the system prompt, conversation, tool schemas, and response reserve (not yet implemented, SHARED-003)". `/context` itself is registered (`scripts/agent/commands/command_defs_list.py:54-58`), and its breakdown model has no memory category at all: `ContextBudget` carries `system`, `history`, `tool_messages` and their token estimates (`scripts/agent/services/models.py:430-452`, `scripts/agent/services/context_view.py:121-140`), so the per-category memory usage the page describes is not produced either.

## Problem
- The budget design's first sacrifice is unreachable: an overflow trims Repository Context before anything else while the documented policy says Episodic Memory goes first, so the implemented order and the documented order disagree in practice even though the constants match.
- The suite proves the stage machinery works on hand-built counts but never proves the category is ever present, so a wiring change that produced a real memory block would not be caught either way.
- The diagnostics vocabulary (`StageReduction` rows, the verbose overflow line) can display `low_ranked_episodic_memory=0`-never cases, and an operator reading a rejected payload cannot tell that the first stage had nothing to give.
- The injector's `source="memory_injection"` label (`conversation_state_manager.py:205`) names the retired mechanism while it carries Repository Context data, which is how a reader ends up believing the memory injection path is live.

## Reason for Change
- Design truth: `REDUCTION_ORDER` and two docs pages encode a policy the runtime cannot execute; the reviewer considers that a defect regardless of whether the layer is ultimately wired.
- Operational clarity: budget decisions are the mechanism that prevents context overflow failures, and their stage list should describe what actually gets reduced.
- Consistency with `memrev001`: the reachability of this stage is decided by the same wiring question, so the decision should be recorded once.

## Implementation Intent
`memrev001` was decided on 2026-12-15 as Option A (wire the layer), so Option A below is chosen and Option B is rejected.

Option A - make the stage reachable (CHOSEN 2026-12-15):
- Build the injected message with `build_memory_block` (`snippet_filter.py:117-128`) at the injection point, append it with `_memory_injected` and `source="memory_injection"` as a system message, and keep the classifier (`llm_turn_runner.py:239-242`) unchanged so the existing header rule becomes the live attribution rule it was written for.
- Confirm the ordering intent: Episodic Memory is sacrificed before Repository Context ranked sections, which is what `REDUCTION_ORDER` already encodes.

Option B - declare the category unoccupied (REJECTED 2026-12-15; kept for the record):
- Remove the `low_ranked_episodic_memory` stage from `REDUCTION_ORDER` and the `EPISODIC_MEMORY` member from `BudgetCategory`, together with the classifier branch at `llm_turn_runner.py:241-242` and the `snippet_filter` import at `:31` (which is the memory package's only production import, so Option B of this issue also closes the import in `memrev001`).
- Rewrite `agent_11_01:63` and `agent_07_08:43` to the order that actually runs, and drop `agent_11_01:68`'s claim about live session-start and per-turn memory injection paths.
- Keep `MEMORY_BLOCK_HEADER`, `build_memory_block`, and `neutralize_snippet_text` in the memory package if the layer stays dormant (`memrev001` Option B keeps the code and its tests), and state in the module docstring that the framing is not currently attached to a production injector.

Decided with `memrev001`: the layer is wired, so Option A applies and Option B is no longer coherent.

## Target Files or Areas
- `scripts/agent/context_budget.py` (`:47-48`, `:83-92`)
- `scripts/agent/llm_turn_runner.py` (`:31`, `:236-247`)
- `scripts/agent/conversation_state_manager.py` (`:195-205`) - the injector to extend under Option A
- `scripts/agent/memory/snippet_filter.py` (`:94-128`) - the block builder the wiring would use
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md` (`:61-63`, `:68`), `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` (`:38`, `:43`)
- `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_context_budget.py`, `tests/agent/test_llm_turn_executor.py`, `tests/agent/test_diagnostic_store_security.py` (`:411`)

## Required Changes
- Land one option fully: no `REDUCTION_ORDER` stage whose category no classifier can assign, and no docs page describing a reduction order the runtime cannot reach.
- Under Option A: the injected message must be built by `build_memory_block`, not by ad-hoc concatenation, so the header rule at `llm_turn_runner.py:241` and the framing at `snippet_filter.py:117-128` stay the single definition of what a memory block is.
- Under Option B: keep the overflow behavior identical for the remaining stages (`REASON_IRREDUCIBLE_OVERFLOW`, the fail-closed refusal, and the `PARTIALLY_PROTECTED_CATEGORIES` treatment of Repository Context) so removing a stage cannot change when a payload is refused.
- Under Option B: re-derive every stage-name assertion the suite contains before deleting the stage (`rg -n "low_ranked_episodic_memory" tests scripts` currently matches `tests/agent/test_context_budget.py:116,152`, `tests/agent/test_llm_turn_executor.py:120,132,140`, `tests/agent/test_diagnostic_store_security.py:411`).

## Constraints
- Do not change `PROTECTED_CATEGORIES` (`context_budget.py:57-63`) or `PARTIALLY_PROTECTED_CATEGORIES` (`:69-71`), and do not reorder the remaining stages: Repository Context's mandatory part stays protected, and the fail-closed overflow contract is settled behavior.
- Do not delete the `_memory_injected` flag or the `source="memory_injection"` row value as part of Option B: Repository Context injection is live (`conversation_state_manager.py:195-205`) and the flag is read by persistence and history-selection code (`scripts/agent/message_schema.py:20`, `scripts/agent/session_message_repo.py:192`, `scripts/agent/history_selection_policy.py:124`, `scripts/agent/undo_service.py:64,79`). Renaming that label is a separate naming decision, not part of this finding.
- The security properties of the block framing are load-bearing regardless of wiring: `neutralize_snippet_text` and the header-lookalike tests (`tests/agent/memory/test_memory_injection_security.py:377-418,554-558`) must stay green, and Option B must not delete them with an "unused code" cleanup.
- Under Option A, the injected block must respect the same budget rules Repository Context already respects: the trimmed-then-counted sequence in `injection.py:191-221` must remain the only place snippets are cut, and the turn path must count the block rather than re-trim it.
- `docs/` stays English; the reduction-order sentences in the two pages must stay identical to each other so the cross-reference at `agent_07_08:43` remains true.

## Acceptance Criteria
- `rg -n "EPISODIC_MEMORY|low_ranked_episodic_memory" scripts` reflects the decision: either every remaining occurrence is reachable from a production injector, or none remains in `scripts/agent/context_budget.py` and `llm_turn_runner.py`.
- Option A: a test drives the real injector and asserts `counts[BudgetCategory.EPISODIC_MEMORY]` is non-zero in a production-shaped turn (no hand-written `MEMORY_BLOCK_HEADER` string in the test), and that overflow reduces the memory stage before Repository Context.
- Option B: `REDUCTION_ORDER` contains only stages whose categories the classifier can assign, and both docs pages describe that order.
- Either way: `uv run pytest tests/agent/test_context_budget.py tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/memory -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green.

## Testing Expectations
- Add a reachability test that does not hand-build the block: construct the injected message through `build_memory_block` fed by `MemoryInjectionService.on_user_prompt` output (or by the wired injector under Option A) and assert the classifier assigns `EPISODIC_MEMORY`. Today every such test writes the header literal itself (`test_llm_turn_runner.py:1536,1702,1744`), which is why the gap is invisible.
- Under Option B, keep the overflow tests but rebuild them on the remaining categories, and confirm the verbose overflow line (`test_llm_turn_executor.py:139-140`) no longer prints the deleted stage.
- Confirm the diagnostics persistence contract stays intact (`tests/agent/test_diagnostic_store_security.py:411` and its family): stage names are stored data, so a stage deletion must not orphan existing rows - confirm whether old `low_ranked_episodic_memory` rows are read back by any display path before removing the name.

## Documentation Impact
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md`: the Context Budget section (`:61-63`) and the Key Constraints injection claim (`:68`).
- `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`: the `/context` row (`:38`) and the Context Budget section (`:43`).
- No generated table lists `REDUCTION_ORDER` members (`docs/23_agent/agent_13_reference-api-generated.md:69-70` names `BudgetCategory` and `ReductionStage` only), so regeneration is not required unless a manifest signature changes.
- Applies under the `docs/00_index.md` task-scope mapping for the memory overview and the slash-command context pages.

## Out of Scope
- The `/stats` memory counters and the "diagnostics owner is `/stats`" claim (`memrev005`).
- Whether `ContextBudget` should gain Repository Context and Episodic Memory sub-counts for `/context` (SHARED-003 surface), which is a display-model decision separate from stage reachability.
- The `source="memory_injection"` label rename, which belongs to the Repository Context naming review.
- The trimming contract in `injection.py` and `repository_context/selector.py`, which are separate mechanisms (ADR-008 Decision Detail #24) and must not be merged.

## Dependencies
- Must follow `memrev001` (decided 2026-12-15, Option A): the stage becomes reachable once the injector builds the block; `llm_turn_runner.py:31` is the import both issues touch and it stays, as a now-legitimate dependency.
- `memrev005` documents the same missing diagnostics surface from the `/stats` side; land one and let the other reference it rather than restating the finding.
- Under Option A the injector edit lands in `conversation_state_manager.py`, which the session-path issues (`sessrev*`) also touch; sequence the commits so a memory block insertion is separable from an unrelated injection change.

## Unresolved Questions
- Which specification owns the reduction order: `不明`. `rg -ln "REQ-002" docs/` returns no file, yet `context_budget.py:83-92` cites REQ-002 and both docs pages describe the order. The reviewer could not locate the requirement's source document.
- Whether the order "Episodic Memory before Repository Context" is still the intended policy now that Repository Context carries mandatory canonical content: `不明`.
- Under Option B, whether existing `session_diagnostics` rows that recorded `low_ranked_episodic_memory` must remain printable: `不明`.
- Whether `/context` is expected to show the memory category once the layer is wired, which would make `agent_07_08:38`'s parenthetical the place to state it: `不明`.
- Which turn-path point builds and appends the memory block under the chosen Option A: `不明`; this is the same open question as `memrev001` (`on_user_prompt` consumer) and must be settled there first.

## AI Implementation Instruction
Do not start in `context_budget.py`. First prove the claim again: run `rg -n "MEMORY_BLOCK_HEADER|build_memory_block" scripts` and confirm the builder has no production caller, and `rg -n "_memory_injected" scripts` to see that the only producer is the Repository Context injector. Then implement Option A (the `memrev001` decision of 2026-12-15) only. Under Option A, write the reachability test before changing the injector, so the test that currently uses a hand-written header literal is replaced rather than duplicated. Under Option B, delete the stage, the category member, the classifier branch, and the import in one commit, then run `rg -n "episodic" scripts/agent/context_budget.py scripts/agent/llm_turn_runner.py` to confirm nothing partial remains, and update both docs pages in the same commit.

## Traceability
- Finding: first reduction stage targets a category no production path can assign.
- Evidence: `scripts/agent/context_budget.py:47-48,83-92`; `scripts/agent/llm_turn_runner.py:31,225-247`; `scripts/agent/memory/snippet_filter.py:94,117-128`; `scripts/agent/memory/injection.py:191-221`; `scripts/agent/conversation_state_manager.py:195-205`; `tests/agent/test_llm_turn_runner.py:1536,1552,1702,1744`; `tests/agent/test_context_budget.py:116,152`; `tests/agent/test_llm_turn_executor.py:119-140`; `tests/agent/test_diagnostic_store_security.py:411`.
- Docs claims involved: `docs/23_agent/agent_11_01_memory-overview-and-modes.md:63,68`; `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md:38,43`.
- Related done work: `amem003` (canonical budget categories), `wfbudget`-family overflow hardening, SHARED-003, ADR-008 Decision Detail #24.
- Related open issues: `memrev001`, `memrev005`.
