## Goal

- Repoint the single helper import at scripts/agent/services/conversation_service.py:14 from `agent.commands.mixin_base` to `agent.session_lifecycle` in the relocation commit; the call site `reset_session_stats(ctx)` at :48 (clear_conversation) and everything else stay byte-identical (REQ-003).

## Scope

**Release unit**: relocation with its import sweep

## Assumptions

- Verified at HEAD 146f02001: `:14` is 'from agent.commands.mixin_base import reset_session_stats'; call at :48. The file is unchanged since e18fd3440 (git log verified).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- Same neutrality argument as the sibling service: tests/agent/services/test_conversation_service.py:214 patches `agent.services.session_transition.reset_session_stats` (verified at HEAD - the patch target lives in the sibling module, not this one) and stays byte-identical under the swap (REQ-004, AC-5).

## Alternatives considered

- None beyond the sibling procedure's rejections - this is a mechanical repoint.

## Implementation

### Target file
`scripts/agent/services/conversation_service.py`

### Procedure

1. In commit 1 (Plan phase 2): change only the `:14` import line to `from agent.session_lifecycle import reset_session_stats` in the ruff/isort-correct position.
2. Run `uv run pytest tests/agent/services/test_conversation_service.py -q` with the siblings: combined collection with tests/agent/test_session_correlation_refresh.py is 23 at HEAD (Plan ## Tests; re-captured), all green.

### Method

- One import line.

### Details

- Baseline pairing: the Plan records `test_session_correlation_refresh.py` + `test_conversation_service.py` at 23 combined; each file is re-collected separately at execution and the pair identity is what must hold before/after.

## Compatibility considerations

- The module keeps the same imported name; no call-site edit.

## Security considerations

- Import repoint only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- Edge-removal grep covers this file (AC-1).
- `git diff`: only the import line changed (AC-5).

## Completion criteria

- The conversation service no longer reaches up into the command layer (REQ-003; AC-1).

## Out of Scope

- the clear_conversation logic and its tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap the :14 import line to agent.session_lifecycle in ruff-correct position | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 2 |
| 2 | Run the suite with the siblings landed | Completed | — | 2026-12-17 | AC-4, AC-5 |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/done/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191808_sessrev006_move-session-stat-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-071505
- **Related target files**: `scripts/agent/services/conversation_service.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD fda419eb4: no drift - `:14` held `from agent.commands.mixin_base import reset_session_stats`, the call at :48 intact, git log since 146f02001 empty.
- Executed in commit 7502e0c71: the only diff line is the import swap to `from agent.session_lifecycle import reset_session_stats`, placed at `:17` after the `agent.services.*` block (isort order: services < session_lifecycle); the `clear_conversation` logic and call site are byte-identical.
- Gates in the commit: `tests/agent/services/test_conversation_service.py` 17 collected (the Plan's 23-combined pairing re-captured at 26 = 9 + 17 - drift +3 from test commits 4253c0097/37fb65469/2ba878bce since 146f02001; before/after identity verified at the new number), all green; the patch target at :214 is absent from the diff (AC-5). Full gates Pass at base fda419eb4045fbca9f3d587f46f0a8f60519e0e5 (tests/agent 5783, zero delta from the pre-batch baseline; lint-imports 10 kept / 0 broken with .importlinter absent from the diff; ruff/mypy/pre-commit/reference-drift green).
