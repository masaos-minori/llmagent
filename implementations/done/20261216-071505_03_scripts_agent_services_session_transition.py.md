## Goal

- Repoint the combined helper import at scripts/agent/services/session_transition.py:29 from `agent.commands.mixin_base` to `agent.session_lifecycle` in the relocation commit, removing the services-to-commands edge; the three call sites (:83 refresh, :187 and :195 reset) and every other line stay byte-identical (REQ-003, REQ-007).

## Scope

**Release unit**: relocation with its import sweep

## Assumptions

- Verified at HEAD 146f02001: `:29` is 'from agent.commands.mixin_base import refresh_session_correlation, reset_session_stats'; calls at :83 (refresh), :187 and :195 (reset). The file is unchanged since evidence revision e18fd3440 (git log verified).
- Import placement follows ruff/isort ordering after the swap ('agent.session_lifecycle' sorts after every 'agent.services.*' line and before 'agent.session'-order siblings only if present - decided by `uv run ruff check scripts/agent` at execution, no manual reordering).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- Patch-target neutrality (Plan Consumer scan): tests/agent/services/test_session_transition.py:257, :261, :361 patch `agent.services.session_transition.reset_session_stats` / `...refresh_session_correlation` - the imported names in this module's namespace are unchanged by the repoint, so the spy assertions keep working byte-identically (REQ-004 neutrality, AC-5).

## Alternatives considered

- Lazy import inside the methods (rejected - a top-down edge to the state layer needs no deferral; the lazy pattern was for the cycle this Plan removes).

## Implementation

### Target file
`scripts/agent/services/session_transition.py`

### Procedure

1. In commit 1 (Plan phase 2): change only the `:29` import line to `from agent.session_lifecycle import refresh_session_correlation, reset_session_stats` in the ruff/isort-correct position.
2. Run `uv run pytest tests/agent/services/test_session_transition.py -q` with the siblings: 19 collected (re-captured at execution), all green.

### Method

- One import line.

### Details

- Baseline `tests/agent/services/test_session_transition.py` 19 (Plan ## Tests; re-captured at execution).
- The later sessrev012 Plan shares this import block and declares 006 as its predecessor (006 lands first - Plan Assumptions step 8b).

## Compatibility considerations

- The module keeps importing both names at module level; no call-site edit (REQ-007).

## Security considerations

- Import repoint only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -rn "from agent.commands.mixin_base import" scripts/agent/services/`: no match after all siblings land (AC-1).
- `git diff`: only the import line changed; the suite collects 19 before and after (REQ-007, AC-4, AC-5).

## Completion criteria

- The session transition service no longer reaches up into the command layer (REQ-003; AC-1).

## Out of Scope

- the call sites, the service logic, and the test patch targets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap the :29 import line to agent.session_lifecycle in ruff-correct position | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 2 |
| 2 | Run the suite at 19 collected with the siblings landed | Completed | — | 2026-12-17 | REQ-007; AC-4, AC-5 |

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
- **Requirement ID**: REQ-003, REQ-007
- **Source issue**: issues/done/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191808_sessrev006_move-session-stat-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-071505
- **Related target files**: `scripts/agent/services/session_transition.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD fda419eb4: no drift - the file is unchanged since e18fd3440 (git log empty since 146f02001 too), `:29` held the combined helper import, calls at :83/:187/:195 intact.
- Executed in commit 7502e0c71: the only diff line is the import swap; ruff/isort placed `from agent.session_lifecycle import refresh_session_correlation, reset_session_stats` at `:31`, between `agent.services.session_restore` and `agent.session_persister` (alphabetical placement, not hand-ordered, per the procedure); the call sites and every other line are byte-identical.
- Gates in the commit: `tests/agent/services/test_session_transition.py` 19 collected before and after, all green (AC-4); the patch targets at :260/:264/:364 (drift vs the recorded :257/:261/:361 from earlier test additions to the same file - the neutrality argument holds unchanged) are absent from the diff (AC-5). Full gates Pass at base fda419eb4045fbca9f3d587f46f0a8f60519e0e5 (tests/agent 5783, zero delta from the pre-batch baseline; lint-imports 10 kept / 0 broken with .importlinter absent from the diff; ruff/mypy/pre-commit/reference-drift green).
