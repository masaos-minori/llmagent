## Goal

- Repoint this file's 10 patch sites (HEAD `:152`, `:282`, `:291`, `:304`, `:455`, `:591`, `:651`, `:682`, `:782`, `:815`) and the two moved-name imports in the `from agent.session import (...)` block (`:24` constant, `:26` SchemaMissingError) to the new module; no assertion body changes (REQ-003, REQ-004).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001 (944 lines): the import block is `:22-28` with the constant at `:24` and SchemaMissingError at `:26`; the value pin `assert SESSION_TITLE_STORAGE_MAX_CHARS == 32` is `:541`; grep confirms all ten patch-site lines match the census at HEAD.
- At execution time this file already carries the sessrev013 fixture swap, the sessrev009 import-block edit (SessionTarget moved out), and the sessrev001 deletion of TestSaveDiagnosticIsolation (baseline 67); every site is re-located by its patch-target string, not by these HEAD line numbers.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Behavior-lock file (Issue Testing Expectations bullet 1): start()/set_title()/list_sessions()/delete_session() and schema-missing cases stay as written; only patch-target strings and the two import lines move (AC-2, AC-4).
- The 10 sites intercept the facade's four lifecycle connections; after the facade drops its SQLiteHelper import an un-repointed site fails loudly at patch time - that is the same-commit rule's safety net.

## Alternatives considered

- Split the patch target to the facade's new delegation seam (rejected - sites must point at the module that opens the connection, which after this Plan is agent.session_store_repo; REQ-004).

## Implementation

### Target file
`tests/agent/test_agent_session.py`

### Procedure

1. In commit 1 (Plan phase 4): string-replace every agent.session.SQLiteHelper patch target with the session_store_repo equivalent, and repoint the `:24`/`:26` import lines to agent.session_store_repo; run `uv run pytest tests/agent/test_agent_session.py -q` immediately after editing this file.

### Method

- String-target repoints; zero assertion edits.

### Details

- Baseline 67 at execution time (68 at HEAD e18fd3440, -1 from sessrev001); the constant pin at `:541` passes unchanged because the value (32) is defined by the new owner.

## Compatibility considerations

- The `patch("agent.session.SQLiteHelper")` convention retired here for this file only; sibling files' SQLiteHelper patches (e.g. agent.session_message_repo.SQLiteHelper) stay.

## Security considerations

- Test changes only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `uv run pytest tests/agent/test_agent_session.py -q`: 67 collected (execution-time baseline), all pass (AC-2, AC-4).
- `git diff`: only patch-target strings and the two import lines (AC-4).

## Completion criteria

- The facade's behavior-lock suite drives the delegation without referencing the deleted import (REQ-003, REQ-004; AC-2, AC-4).

## Out of Scope

- every assertion body, the fixtures, and the sessrev013/009/001 edits already landed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the 10 patch sites and the two imports in commit 1 | Completed | — | 2026-12-17 | REQ-003, REQ-004; commit 1; Plan step 4; Gated: plans/done/20261215-180605_sessrev013_build-session-test-schemas.md phases 3-5 - the fixture consolidation of this file lands first (Plan `Depends on` bullet 1), so re-locate the patch site by its patch-target string, not by the HEAD line number; Gated: plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md phase 2 (import block) and plans/done/20261215-183513_sessrev001_remove-save-diagnostic-facade.md phase 3 (TestSaveDiagnosticIsolation deletion) |
| 2 | Run the module at baseline 67 with byte-identical assertions | Completed | — | 2026-12-17 | AC-2, AC-4 |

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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `tests/agent/test_agent_session.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: 10 patch sites confirmed (`:67`, `:197`, `:206`, `:219`, `:370`, `:506`, `:566`, `:597`, `:697`, `:730`); the import block `:21-26` repartitions as planned - `SESSION_TITLE_DISPLAY_MAX_CHARS` and `AgentSession` stay on `agent.session`, `SESSION_TITLE_STORAGE_MAX_CHARS` and `SchemaMissingError` move to `agent.session_store_repo`. Drift: the storage-cap constant pin measured at `:456` (the Plan quoted `:541` at 146f02001) - content anchors used, assertion unchanged. Collected baseline 67 as predicted.
- Executed in commit 37fb65469: all 10 patch strings replaced with `agent.session_store_repo.SQLiteHelper`; the import block split; nothing else in the 67 tests touched.
- Gates in the commit: 68 collected after the constant pins moved with the import, all passed. Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
