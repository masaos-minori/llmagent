## Goal

- Repoint the file's single facade patch site (tests/agent/test_session_message_repo.py:535) from the facade patch target to the new owner's patch target in the same commit as the facade change; assertions stay byte-identical (REQ-004).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001: the patch site is `:535` (side_effect=_make inside a with-block); baseline 80 at execution time (after sessrev002's accounting test lands).
- The patch site intercepts a facade lifecycle connection at HEAD; once the facade drops its SQLiteHelper import, an un-repointed site fails loudly with AttributeError at patch time - which is why the Issue's same-change rule (Constraint bullet 1) makes this repoint both required and safe.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- String-target swap only (REQ-004: no assertion bodies change); the fake or mock behind the site keeps its shape and drives the same lifecycle path through the new owner.

## Alternatives considered

- Repoint in a later commit: rejected - the Plan's Release unit 1 pins one commit (AttributeError at patch time otherwise).

## Implementation

### Target file
`tests/agent/test_session_message_repo.py`

### Procedure

1. In commit 1 (Plan phase 4): repoint the patch target string(s) to the session_store_repo module named by REQ-004; change nothing else; run this file's suite immediately after editing it.

### Method

- Patch-target string swap; zero assertion edits.

### Details

- Baseline 80 (79 at HEAD, +1 from sessrev002) at execution time (counts recorded by the Plan `## Tests`).

## Compatibility considerations

- Any sibling patch of agent.session_message_repo.SQLiteHelper in the same fixture stays untouched - only the agent.session target moves.

## Security considerations

- Test changes only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `uv run pytest tests/agent/test_session_message_repo.py -q`: 80 (79 at HEAD, +1 from sessrev002) collected (execution-time baseline), all pass (AC-4).
- `git diff`: patch-target strings only (AC-4).

## Completion criteria

- This suite drives the session lifecycle through the new owner's SQLiteHelper name (REQ-004; AC-4).

## Out of Scope

- every other test and fixture in the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the patch target in commit 1 | Completed | — | 2026-12-17 | REQ-004; commit 1; Plan step 4; Gated: plans/done/20261215-180605_sessrev013_build-session-test-schemas.md phases 3-5 - the fixture consolidation of this file lands first (Plan `Depends on` bullet 1), so re-locate the patch site by its patch-target string, not by the HEAD line number; Gated: plans/done/20261215-184155_sessrev002_single-owner-message-writes.md phase 2 - the appended accounting class shifts later anchors (the `:535` site sits before it, still re-locate by string) |
| 2 | Run the module at baseline 80 (79 at HEAD, +1 from sessrev002) with byte-identical assertions | Completed | — | 2026-12-17 | AC-4 |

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
- **Related target files**: `tests/agent/test_session_message_repo.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: one patch site confirmed (the suite's AgentSession-integration fake; the repo-direct tests use the shared fixture fakes directly and needed no change). Collected baseline 80.
- Executed in commit 37fb65469: the single patch string repointed to `agent.session_store_repo.SQLiteHelper`; nothing else touched (the sessrev002 additions stayed byte-identical).
- Gates in the commit: 80 collected, all passed (AC-6 - the module `scripts/agent/session_message_repo.py` is byte-identical across all three commits, confirmed by the empty AC-6 diff). Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
