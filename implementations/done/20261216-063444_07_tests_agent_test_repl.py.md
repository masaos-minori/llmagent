## Goal

- Repoint the in-test import of SchemaMissingError (`tests/agent/test_repl.py:1244`, inside test_schema_missing_is_reported_exactly_once at `:1242-1260`) to agent.session_store_repo (REQ-003).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001 (2269 lines): `from agent.session import SchemaMissingError` is `:1244` (the Plan's evidence `:1253` drifted by commit 564b1f228); the test's side_effect patch and pytest.raises consume the same imported class - repointing the single import line keeps the identity comparison working.
- No predecessor Plan edits this file, so `:1244` is the execution-time anchor.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- One-line import repoint; the async test's report-exactly-once assertions stay byte-identical (AC-4).

## Alternatives considered

- Move the import to module top level: rejected - stays inside the test as landed.

## Implementation

### Target file
`tests/agent/test_repl.py`

### Procedure

1. In commit 1 (Plan phase 4): change the in-test import to name agent.session_store_repo; run `uv run pytest tests/agent/test_repl.py -q` after editing.

### Method

- One import line repointed.

### Details

- Baseline 104 at execution time (unchanged by predecessor Plans).

## Compatibility considerations

- The test patches agent.repl internals; those targets are untouched.

## Security considerations

- Test changes only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `uv run pytest tests/agent/test_repl.py -q`: 104 collected (execution-time baseline), all pass (AC-3, AC-4).

## Completion criteria

- The REPL report-once regression drives the moved class from its new module (REQ-003; AC-3).

## Out of Scope

- every other test in the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the SchemaMissingError import in commit 1 | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 4 |
| 2 | Run the module at baseline 104 | Completed | — | 2026-12-17 | AC-3, AC-4 |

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
- **Related target files**: `tests/agent/test_repl.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: census confirmed the file has zero `agent.session.SQLiteHelper` patch sites; its single moved name is the lazy `from agent.session import SchemaMissingError` at `:1244`. Collected baseline 104.
- Executed in commit 37fb65469: the lazy import repointed to `agent.session_store_repo`; nothing else touched.
- Gates in the commit: 104 collected, all passed. Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
