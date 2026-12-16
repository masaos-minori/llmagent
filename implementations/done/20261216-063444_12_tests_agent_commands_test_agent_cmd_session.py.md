## Goal

- Repoint the two TestSetTitleContract patch sites (tests/agent/commands/test_agent_cmd_session.py:1717 and :1725 (class TestSetTitleContract, region `:1712-1729`)) from the facade patch target to the new owner's patch target in the same commit as the facade change; assertions stay byte-identical (REQ-004).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001 (1729 lines): TestSetTitleContract spans `:1712-1729` with the two with-patch sites at `:1717` and `:1725`; the helper.assert_not_called() / db.execute.assert_called_once() shape transfers identically to the new target (Plan Risks mitigation 1); the class sits at EOF, so any sessrev011 additions shift it - locate by string.
- The patch site intercepts a facade lifecycle connection at HEAD; once the facade drops its SQLiteHelper import, an un-repointed site fails loudly with AttributeError at patch time - which is why the Issue's same-change rule (Constraint bullet 1) makes this repoint both required and safe.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- String-target swap only (REQ-004: no assertion bodies change); the fake or mock behind the site keeps its shape and drives the same lifecycle path through the new owner.

## Alternatives considered

- Repoint in a later commit: rejected - the Plan's Release unit 1 pins one commit (AttributeError at patch time otherwise).

## Implementation

### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure

1. In commit 1 (Plan phase 4): repoint the patch target string(s) to the session_store_repo module named by REQ-004; change nothing else; run this file's suite immediately after editing it.

### Method

- Patch-target string swap; zero assertion edits.

### Details

- Baseline 84 at execution time (counts recorded by the Plan `## Tests`).

## Compatibility considerations

- Any sibling patch of agent.session_message_repo.SQLiteHelper in the same fixture stays untouched - only the agent.session target moves.

## Security considerations

- Test changes only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: 84 collected (execution-time baseline), all pass (AC-4).
- `git diff`: patch-target strings only (AC-4).

## Completion criteria

- This suite drives the session lifecycle through the new owner's SQLiteHelper name (REQ-004; AC-4).

## Out of Scope

- every other test and fixture in the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the patch target in commit 1 | Completed | — | 2026-12-17 | REQ-004; commit 1; Plan step 4; Gated: plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md phase 2 (import line split) and plans/done/20261215-182641_sessrev011_own-title-target-once.md phase 5 (added integration tests shift anchors) - re-locate both sites by their patch-target strings |
| 2 | Run the module at baseline 84 with byte-identical assertions | Completed | — | 2026-12-17 | AC-4 |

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
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: two patch sites confirmed. Collected baseline 84.
- Executed in commit 37fb65469: both patch strings repointed to `agent.session_store_repo.SQLiteHelper`; nothing else touched.
- Gates in the commit: 85 collected (the suite also carries the sessrev002-era count), all passed. Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
