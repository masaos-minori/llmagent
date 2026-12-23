# Share one compress-and-commit flow between /compact and automatic compression

## Priority
Low

## Summary
/compact implements the swap-and-commit sequence inside the command handler, duplicating the automatic compression path.

## Background
Other state-changing commands (/clear, /undo) delegate to services.
Verification (2026-12-23, adversarial re-check): Refuted; closed without implementation.
- plans/done/20261221-101918_replrev005_compressed-history-owner-split.md already gave the persistence-sensitive sequence one owner: both paths call commit_compressed_history() (scripts/agent/turn_persistence.py), build a TurnPersistence boundary and swap through swap_history(). Its AC-1 requires the sequence to exist in exactly one implementation. It also recorded that the trigger conditions are not unified.
- What remains at the two call sites is compress (or force_compress), swap_history and a conditional helper call, with different preconditions and error reporting. A service function would wrap three calls.
- The two commit conditions cannot differ in practice (read, not reproduced): summary_added implies compressed_count > 0, and under force_compress (char_limit=1) a fallback always has at least one droppable unit whenever a compression window exists. The extra terms in /compact are redundant, not a divergence.

## Problem
- Explicit in code: _ContextMixin._cmd_compact() calls force_compress(), swap_history() and commit_compressed_history().
- Explicit in code: ConversationStateManager runs the same sequence with compress().
- Explicit in code: the commit condition differs: /compact also commits when summary_added or is_fallback, the automatic path only when compressed_count > 0.

## Reason for Change
Two copies of a persistence-sensitive sequence with different conditions can drift.

## Implementation Intent
Move the sequence into one service function that both callers use; the command keeps only the precondition messages.

## Target Files or Areas
- scripts/agent/commands/cmd_context.py
- scripts/agent/conversation_state_manager.py
- scripts/agent/services/
- tests/agent/

## Required Changes
- Add the shared function and call it from both paths.
- Use one commit condition.

## Constraints
The turn boundary must still be created before compression, and compensation behavior must not change.

## Acceptance Criteria
- One implementation of swap-and-commit exists.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
N/A: behavior unchanged.

## Out of Scope
Compression policy in HistoryManager.

## Dependencies
Coordinate with issues/20261223-003103_sessref004_single-ephemeral-predicate.md, issues/20261223-003105_sessref006_extract-reference-injection.md and issues/20261223-003104_sessref005_state-manager-unused-params.md (same manager).

## Unresolved Questions
N/A: answered in Background; the conditions cannot differ in practice.

## AI Implementation Instruction
Stop and report if unifying the condition changes persisted results.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003825
- **Related target files**: scripts/agent/commands/cmd_context.py, scripts/agent/conversation_state_manager.py, scripts/agent/services/, tests/agent/
