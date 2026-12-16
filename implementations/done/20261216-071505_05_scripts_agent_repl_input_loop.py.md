## Goal

- Repoint the startup helper import at scripts/agent/repl_input_loop.py:17 from `agent.commands.mixin_base` to `agent.session_lifecycle` in the relocation commit; the startup call at :122 and everything else stay byte-identical (REQ-003).

## Scope

**Release unit**: relocation with its import sweep

## Assumptions

- Verified at HEAD 146f02001 (452 lines): `:17` is 'from agent.commands.mixin_base import refresh_session_correlation' (landed by replrev008 procedure `_03`, commit 64c51e0b8); the startup call `refresh_session_correlation(ctx)` sits at :122. The un-landed no-op contingency recorded in the Issue did not trigger (plan Assumptions, UNK-01 resolved).
- Row-level overlap already sequenced: sessrev003 (archived) edited the `:27` `SchemaMissingError` import line in this file (its pass 20261216-063444 landed); 006 edits the different helper-import row `:17` - no conflict (Plan Assumptions step 8b, the `:27` line number verified at HEAD, formerly cited as `:26`).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- Single-row edit keeps the file's import block ruff/isort-orderable without churn: `agent.session_lifecycle` sorts after `agent.session` and `agent.services`-style siblings; the final placement is validated by `uv run ruff check scripts/agent`, not hand-ordered.

## Alternatives considered

- Leave the helper import pointing at a shim (rejected - shim ban; AC-1 requires zero helper imports from mixin_base repo-wide).

## Implementation

### Target file
`scripts/agent/repl_input_loop.py`

### Procedure

1. In commit 1 (Plan phase 2): change only the `:17` import line to `from agent.session_lifecycle import refresh_session_correlation`.
2. Run `uv run pytest tests/agent/test_repl.py -q` with the siblings: 104 collected (startup path lock, re-captured), all green.

### Method

- One import line.

### Details

- The startup path is one of the flows the moved docstring's 'MUST be called' list names (call at :122 unchanged).

## Compatibility considerations

- No call-site or control-flow edit.

## Security considerations

- Import repoint only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- AC-1 repo-wide grep includes this file; `rg "from agent.session_lifecycle import"` hits it after the swap (AC-1).
- `git diff`: only the import line changed (AC-5).

## Completion criteria

- The startup loop imports the lifecycle helper from the state layer instead of the command mixin base (REQ-003; AC-1).

## Out of Scope

- the startup call flow, the SchemaMissingError handling row (sessrev003's, already landed), and the rest of the loop.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap the :17 import line to agent.session_lifecycle in ruff-correct position | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 2 |
| 2 | Run tests/agent/test_repl.py at 104 collected with the siblings landed | Completed | — | 2026-12-17 | AC-4 |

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
- **Related target files**: `scripts/agent/repl_input_loop.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD fda419eb4: the file was touched since 146f02001 by sessrev003 commit 37fb65469 (the `:27` SchemaMissingError import line content was repointed there), but line-neutral: still 452 lines with the helper import at :17, the `:27` row position, and the startup call at :122 all holding exactly.
- Executed in commit 7502e0c71: the only diff is the import row moving from :17 to `:26` - `agent.session_lifecycle` sorts after the `agent.repl_input_controller` block and before `agent.session_store_repo` - with the startup call at :122 and everything else byte-identical (the diff hunk pair was inspected: one deletion, one insertion).
- Gates in the commit: `tests/agent/test_repl.py` 104 collected before and after, all green (AC-4); the AC-1 repo-wide grep lists this file under `from agent.session_lifecycle import` (AC-1). Full gates Pass at base fda419eb4045fbca9f3d587f46f0a8f60519e0e5 (tests/agent 5783, zero delta from the pre-batch baseline; lint-imports 10 kept / 0 broken with .importlinter absent from the diff; ruff/mypy/pre-commit/reference-drift green).
