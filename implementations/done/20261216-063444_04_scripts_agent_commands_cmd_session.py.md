## Goal

- Repoint the lazy import of SESSION_TITLE_STORAGE_MAX_CHARS (`scripts/agent/commands/cmd_session.py:380`) to agent.session_store_repo; the rename success-line usage at `:387` stays (REQ-003).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001 (551 lines): the lazy import inside the rename flow is `:380` ("from agent.session import SESSION_TITLE_STORAGE_MAX_CHARS  # lazy import"), the truncating f-string usage is `:387` - both match the Plan's evidence.
- The `:380` import is a lazy import already documented as such by the sessrev009 review; only its source module changes here. sessrev011 rewrites title-generation call sites in this file (its Plan), not the rename flow - sequencing, and 011 lands first.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Same-change repoint rule (Issue Constraint bullet 1): the constant's definition moves to the new owner in commit 1, so the lazy import must name the new module in the same commit.

## Alternatives considered

- Hoist the import to module level while repointing (rejected - unrelated shape change; keep the lazy import as landed by sessrev009 review).

## Implementation

### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure

1. In commit 1 (Plan phase 3): change the lazy import to `from agent.session_store_repo import SESSION_TITLE_STORAGE_MAX_CHARS`; leave `:387` and the rest of the rename flow byte-identical.

### Method

- One lazy import line repointed.

### Details

- The value pin (== 32) lives in tests/agent/test_agent_session.py:541 and the display-cap import in commands/session_title.py:14 - neither changes (REQ-003).

## Compatibility considerations

- The lazy agent.commands.cmd_session -> agent.session_store_repo edge keeps the commands -> core direction (.importlinter).

## Security considerations

- No new surface.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: 84 collected (execution-time baseline), all pass (AC-3).
- AC-3 grep for the moved names reports no agent.session import site.

## Completion criteria

- The rename success line truncates with the constant as defined by the new owner (REQ-003; AC-3).

## Out of Scope

- the rename flow beyond the import line, title-generation call sites (sessrev011), and the display cap.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the lazy constant import in commit 1 | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 3 |
| 2 | Run the command suite at baseline | Completed | — | 2026-12-17 | AC-3 |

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
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `scripts/agent/commands/cmd_session.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: the lazy import `from agent.session import SESSION_TITLE_STORAGE_MAX_CHARS  # lazy import` sits at `:380` and the truncation usage at `:387` as the doc states; only the import line changes.
- Executed in commit 37fb65469: lazy import repointed to `agent.session_store_repo`; the usage line untouched.
- Gates in the commit: `tests/agent/commands/test_agent_cmd_session.py` 85 passed (baseline 84 + its 2 repointed patch sites green). Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
