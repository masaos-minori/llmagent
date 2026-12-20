# Pass the turn persistence boundary explicitly instead of through ambient turn state

## Priority
Medium

## Summary
`TurnState.persistence_boundary` carries the turn's persistence collaborator through `AgentContext.turn`, and six turn-path modules read it, each deciding independently what a missing boundary means. Give the components that write through the boundary an explicit seam, and settle the idle-vs-running ambiguity the code itself records as UNK-01.

## Background
`scripts/agent/context.py` `TurnState` declares `persistence_boundary: TurnPersistence | None = None`. `scripts/agent/orchestrator.py` `_execute_turn` assigns it at turn start. Readers: `scripts/agent/llm_turn_runner.py` (`assert boundary is not None, "persistence boundary not set for this turn"`), `scripts/agent/conversation_state_manager.py` (two sites), `scripts/agent/workflow_engine_adapter.py` (`raise TurnBoundaryMissingError`), and `scripts/agent/tool_round_completion.py` (silent skip when None). `scripts/agent/services/session_transition.py` documents the state as an open question (UNK-01): the field is assigned at turn start and never cleared, so it cannot distinguish an idle session from a running turn. `scripts/agent/turn_persistence.py` reaches into `AgentSession` internals (`_message_repo`, `capture_session_image`, `restore_session_image`, `replace_messages`, `delete_messages_from`) while `AgentSession` also keeps public wrappers for the same repository calls.

## Problem
A turn-scoped collaborator travels as mutable ambient state: no signature records which components require it, the same missing-boundary failure surfaces as an `assert`, a domain exception, or a silent skip depending on the reader, and the never-cleared field leaves the idle-vs-turn-running distinction undecidable by design. The turn path also cannot be constructed for a unit test without building the whole context.

## Reason for Change
The repository already records this exact ambiguity as UNK-01 in shipped code, and the four different failure surfaces for one missing dependency are the kind of drift that makes turn-path refactors unsafe. Assert-as-contract on production paths was already adjudicated for the adapter in `issues/done/20261107-203226_wfaudit013_adapter-production-asserts.md`.

## Implementation Intent
Decide the contract first: the boundary is explicit in the constructor or call parameters of the components that write through it (persistence writes, history swap, round completion), while the `TurnState` field remains only for reporting/shutdown reads — or is cleared at turn end so UNK-01 reads become decidable. Record the decision, then move the consumers in one pass. Also give `TurnPersistence` one public repository seam on `AgentSession` instead of private-attribute reach.

## Target Files or Areas
- `scripts/agent/context.py` (`TurnState`)
- `scripts/agent/orchestrator.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_round_completion.py`
- `scripts/agent/turn_persistence.py` and the `AgentSession` repository seam
- `scripts/agent/services/session_transition.py` (UNK-01 record)

## Required Changes
- Recorded decision: explicit-parameter contract, and whether the ambient field is cleared at turn end.
- Boundary-dependent writes receive the boundary explicitly; missing-boundary failure has one type and one site.
- `TurnPersistence` writes through one public `AgentSession` seam; private-attribute reaches are removed or explicitly recorded as accepted contracts.

## Constraints
- Compensation semantics in `TurnPersistence` (record, image restore, session degrade) unchanged.
- `WorkflowStageFailure` / `TurnBoundaryMissingError` taxonomy preserved; consolidation of failure types is allowed only if audit-visible kinds are recorded.
- `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` — history swap stays lock-guarded through `swap_history`.

## Acceptance Criteria
- No consumer reads `persistence_boundary` to decide whether to persist; persistence call sites take the boundary as a parameter.
- Missing boundary produces exactly one exception type at one site (or cannot happen by construction).
- UNK-01 is resolved in source: the field is either cleared or documented as reporting-only, and `session_transition.py` no longer carries the open question.
- Targeted turn-path tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` clean.

## Testing Expectations
Targeted pytest on the turn-path suites (`tests/agent/test_llm_turn_*`, `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_turn_persistence.py`, workflow-adapter tests). Add a missing-boundary case asserting the single exception type. No full-suite run in this issue.

## Documentation Impact
If turn-flow documentation describes how components obtain the persistence boundary, update it to the explicit contract. Follow `skills/DESIGN.md` Docs content policy: state the contract, not per-method plumbing.

## Out of Scope
The command-path compression ownership split (issues/20261221-010542_replrev005_compressed-history-owner-split.md); the compensation semantics themselves; the session repository schema.

## Dependencies
- `issues/done/20261107-203226_wfaudit013_adapter-production-asserts.md` (landed) — the posture on production-path asserts the `assert boundary is not None` site must now follow.
- `plans/done/20261101-143236_histlock001_history-compression-bypasses-conversation-lock.md` (landed) — the locked history-swap path this refactor must not bypass.

## Unresolved Questions
- Whether the private `AgentSession` reaches (`TurnPersistence` on `_message_repo`, `HistoryManager` on `HistorySelectionPolicy._protect_tail_start`) are accepted module-private contracts or drift (`不明`, owner decision).
- Whether the owner wants the ambient field kept for reporting or removed entirely.

## AI Implementation Instruction
Land the decision record first, then move consumers one module per change-step with targeted tests after each. Do not change compensation logic. If a consumer cannot take an explicit boundary without an import cycle, stop and report rather than leaving a hybrid read.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-010541
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/orchestrator.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_round_completion.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/services/session_transition.py`
