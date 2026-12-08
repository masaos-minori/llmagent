# Prove memory injection safety at the final LLM payload boundary

## Priority
Medium

## Summary
Show with end-to-end tests that the existing context-budget rules are enforced immediately before the final LLM request and that memory snippets stay untrusted input.

## Background
- Source: consolidated review memo `memo-issue.md` (MEM-C04, covering GOV-M03).
- `scripts/agent/context_budget.py` has protected categories, Episodic-first reduction and fail-closed reasons. Whether the final turn runner uses them is `Needs confirmation`.
- Snippet trimming without an exact token count may return untrimmed content: `Needs confirmation`; no source verification was done for this issue in this session.
- Prior work: `issues/done/20261115-214901_startrev001_memory-prompt-injection-boundary.md` and `issues/done/20261127-085935_amem007_context-budget-diagnostics.md` touched this area; re-verify against current source.
- Adversarial verification (2026-12-08): the central question is answered. `scripts/agent/llm_turn_runner.py` states it is the single context-budget enforcement point; `_check_final_payload_budget` runs at lines 490 and 551 (before the first request and the final-answer path), measures with the exact tokenizer, and raises `ContextBudgetExceededError` for tokenizer failure, unresolved model limit and irreducible overflow. `tests/agent/test_llm_turn_runner.py::TestPayloadBudgetEnforcement` (14 tests, from line 1480) already covers oversized payloads, tokenizer unavailable, unresolved window, developer category, marker attribution and missing HTTP client; `tests/agent/test_context_budget.py` covers protected content and irreducible overflow.
- The claim that snippet trimming without an exact token count may return untrimmed content is not supported: `truncate_snippet` (`scripts/agent/memory/snippet_filter.py:65`) trims by character length unconditionally, and the budget model refuses rather than trims silently (`context_budget.py:279`).
- Remaining unproven: block-marker forgery (`llm_turn_runner.py:237-247` attributes a system message to a category by `BLOCK_START` / `MEMORY_BLOCK_HEADER` prefix and the `_memory_injected` flag), redaction limits (`filter_pii`), and the runtime reachability of the injection path (no production construction of the injection service, and nothing sets `_memory_injected`, see the MEM-C01 issue). `neutralize_snippet_text` already defuses the `--- USER MEMORY ---` header lookalike (`tests/agent/memory/test_memory_injection_security.py:321-335`).

## Problem
The pure budget model alone does not prove that the last payload gate uses it, nor that redaction limits and boundary-marker forgery are handled.

## Reason for Change
An oversized or unverified payload, or a forged boundary marker, is a correctness and security-relevant risk; it is currently unproven rather than known broken.

## Implementation Intent
Locate the real injection and dispatch entry points, trace the exact token count and model limit to the last payload step, and test failure cases. Reuse the existing budget model; fix only a demonstrated integration gap.

## Target Files or Areas
- `scripts/agent/context_budget.py`
- `scripts/agent/memory/injection.py`
- `scripts/agent/memory/snippet_filter.py`
- `scripts/agent/history.py`
- Candidates to verify: `scripts/agent/llm_turn_runner.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/repl.py`
- Tests: `tests/agent/test_context_budget.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/memory/`

## Required Changes
- Trace injection and final dispatch wiring from real code.
- Test: tokenizer unavailable, irreducible overflow, protected system/developer/user content, repository context, episodic reduction order.
- Test untrusted snippet framing, marker forgery and redaction limits.
- Fix only a demonstrated gap and update the design constraint.

## Constraints
- Do not claim regex redaction is complete.
- Do not assume nonexistent service files.

## Acceptance Criteria
- No unverified or oversized final payload is sent.
- Mandatory context stays protected and snippets are treated as untrusted.
- Failure cases are covered by end-to-end tests.
- Commands and exit codes of executed tests and checks are recorded.
- Blocked changes are reported.

## Testing Expectations
End-to-end tests at the turn-runner boundary plus unit tests for the budget and filter modules; run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Update the current design constraints for injection and budget behavior (boundaries, failure behavior, redaction limits) only if a gap is fixed. The relevant page is `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (read-only here; hand changes to its owner).

## Out of Scope
- DB schema and recovery (MEM-C01), embedding and retrieval (MEM-C02).
- Redesigning the budget model.

## Dependencies
- Depends on: none; can run in parallel with `issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md` and `issues/20261207-160240_memc002_memory-contract-embedding-dedup.md`.
- Results feed `issues/20261207-160243_memc005_memory-design-reconcile.md` where relevant.

## Unresolved Questions
- Resolved: the final payload step enforces the budget today (runner single point, 14 tests).
- Resolved: snippet trimming is character-based and unconditional; the exact-token-count concern does not apply to it.
- `不明`: whether the injection path is reachable at runtime (no production wiring found); recorded as a non-blocking Unknown, wiring is out of scope by user decision.
- Scope reduced to the residual gaps: marker forgery, redaction limits, and a documented statement of the confirmed behavior.

## AI Implementation Instruction
Prove before fixing. Keep changes minimal and reuse the existing pure budget model. Report test commands and results.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-160242
- **Related target files**: the files listed under Target Files or Areas above
