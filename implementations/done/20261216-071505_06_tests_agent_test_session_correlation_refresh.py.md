## Goal

- Repoint the direct helper import at tests/agent/test_session_correlation_refresh.py:13 from `agent.commands.mixin_base` to `agent.session_lifecycle` - the only diff line in the file; every pinned guard and flow test stays byte-identical (REQ-004).

## Scope

**Release unit**: relocation with its import sweep

## Assumptions

- Verified at HEAD 146f02001 (144 lines): `:13` is 'from agent.commands.mixin_base import refresh_session_correlation'; the pinned flow/guard material (helper calls, both `is None` no-ops, single `str` call - Plan ## Tests cites :32-45) sits below the import and is not touched.
- This is the only test in the census that imports the module path directly (Plan Validation quality baseline); the three consuming-module patch targets are unaffected (sibling procedures 03-04).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- Behavior locks stay byte-identical (AC-5): the relocation's correctness is proven because these tests run unchanged against the new module path.

## Alternatives considered

- Also rewrite the tests against the new module's namespace patch points (rejected - the tests call the functions directly; no patch target exists here and REQ-004 pins the single-line change).

## Implementation

### Target file
`tests/agent/test_session_correlation_refresh.py`

### Procedure

1. In commit 1 (Plan phase 2): change only the `:13` import line to `from agent.session_lifecycle import refresh_session_correlation`.
2. Run `uv run pytest tests/agent/test_session_correlation_refresh.py -q` with the siblings: collection unchanged before/after (paired 23 with tests/agent/services/test_conversation_service.py at HEAD, re-captured), all green.

### Method

- One import line.

### Details

- Re-capture this file's own collected count at execution (before/after identity is the gate, paired with its sibling suite as the Plan records).

## Compatibility considerations

- No test-body edit; the guard semantics are path-independent.

## Security considerations

- Test import repoint only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `git diff -- tests/agent/test_session_correlation_refresh.py`: exactly one changed line, the import at :13 (AC-5).

## Completion criteria

- The direct test of the moved guards imports from the state layer with every pinned assertion intact (REQ-004; AC-5).

## Out of Scope

- all test bodies and fixtures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap the :13 import line to agent.session_lifecycle | Completed | — | 2026-12-17 | REQ-004; commit 1; Plan step 2 |
| 2 | Run the suite and confirm identical collection with the siblings landed | Completed | — | 2026-12-17 | AC-4, AC-5 |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/done/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191808_sessrev006_move-session-stat-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-071505
- **Related target files**: `tests/agent/test_session_correlation_refresh.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD fda419eb4: no drift - the file is 144 lines, `:13` held the direct import, and the pinned guard/flow material below it was intact (git log since 146f02001 empty).
- Executed in commit 7502e0c71: `git diff` shows exactly one changed line - the import moved from `:13` to `:17` (ruff/isort places `agent.session_lifecycle` after the `agent.services.*` block) - and every `TestHelperGuards` and flow test body is byte-identical (AC-5), so the moved guards are proven by the unchanged tests running against the new module path.
- Gates in the commit: 9 tests collected before and after (paired with `test_conversation_service.py` at the re-captured combined 23->26 drift, see sibling procedure 04), all green (AC-4). Full gates Pass at base fda419eb4045fbca9f3d587f46f0a8f60519e0e5 (tests/agent 5783, zero delta from the pre-batch baseline; lint-imports 10 kept / 0 broken with .importlinter absent from the diff; ruff/mypy/pre-commit/reference-drift green).
