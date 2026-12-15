## Goal
Add the episodic injection step before the Repository Context step (``REQ-001`, `REQ-002`, `REQ-004`, `REQ-005``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Add the episodic injection step before the Repository Context step. Not in scope: the other documents of this Plan.

## Assumptions
- Owner decision of 2026-12-15 (wire the layer) and the answers recorded in the wiring Plan: the per-turn consumer is `ConversationStateManager.handle_memory_injection`, shared by the Orchestrator and the workflow engine adapter.
- The removed legacy step is recoverable with `git show 34e285b12^:scripts/agent/conversation_state_manager.py`; `agent_11_01:97-103` documents its degraded-state behavior.
- Procedures of this Plan are gated on the wiring Plan; the owner clears the marker in each Notes cell.

## Design decisions
- Restore the proven legacy shape in a smaller form; trimming stays in `injection.py`.

## Alternatives considered
The Plan records the rejected variants (forwarding into `ctx.stats` is a different Plan).

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
1. Write the companion tests first (injector appends and is classified; nothing without memory or snippets; degraded warning once and recovery once; Repository Context still runs). 2. Add `_inject_episodic_memory` (new): if `ctx.services_required.memory` is not `None`, await `on_user_prompt(query=line, session_id=ctx.session.session_id)`, build the block with `build_memory_block([s.text for s in snippets])`, append `{role: system, content, _memory_injected: True}` with `source="memory_injection"`. 3. Contain any exception: warn once on entering the degraded state, debug while it persists, set the flags; on success after degradation clear them and log one recovery warning. 4. Call it first in `handle_memory_injection`.

### Method
Write the tests first where a companion exists; run them after each step.

### Details
Lines `conversation_state_manager.py:152-205`; copy the legacy step from `git show 34e285b12^:scripts/agent/conversation_state_manager.py`. Import `build_memory_block` from `agent.memory.snippet_filter`.

## Compatibility considerations
N/A: the step appends nothing when memory is absent or empty, so existing histories are unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_context_budget.py tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_repl.py tests/agent/workflow/test_adapter_guards.py tests/agent/memory -q`
- `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`
- `rg -n "EPISODIC_MEMORY|low_ranked_episodic_memory" scripts`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- `REDUCTION_ORDER`, protected categories, the classifier, `/context`, the label `source="memory_injection"`, trimming in `injection.py`, the counters, the construction.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |
| 3 | Update documentation: covered by the `agent_11_01` document of this Plan | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-192208_memrev008_address-unreachable-budget-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-111037_memrev008_address-unreachable-budget-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-113245
- **Related target files**: `scripts/agent/conversation_state_manager.py`
