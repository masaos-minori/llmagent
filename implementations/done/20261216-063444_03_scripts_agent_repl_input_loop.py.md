## Goal

- Repoint the module-level import of SchemaMissingError (`scripts/agent/repl_input_loop.py:27`) to agent.session_store_repo so the catch at `:106` sees the same class the new owner raises (REQ-003).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001 (452 lines): `from agent.session import SchemaMissingError` is `:27` (the Plan's evidence revision `:26` drifted by replrev commits 64c51e0b8 and 564b1f228); the catch `except SchemaMissingError as e:` is `:106` inside the startup banner path - its reported/log-and-raise semantics are unchanged.
- No predecessor Plan edits this file (sessrev003 overlap table: scripts overlap is session.py only), so `:27` is the execution-time anchor.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Import-site repoint only (sessrev009 no-re-export precedent): the class identity of the single SchemaMissingError definition moves to the new owner, so the import must move in the same commit or the catch would reference a deleted name.

## Alternatives considered

- Keep the old import via a facade re-export (rejected - banned compat-shim pattern, Plan Assumptions deviation).

## Implementation

### Target file
`scripts/agent/repl_input_loop.py`

### Procedure

1. In commit 1 (Plan phase 3): change the import to `from agent.session_store_repo import SchemaMissingError`; no other edit in the file.

### Method

- One import line repointed.

### Details

- The file's own startup error-reporting behavior is covered unchanged by test_repl.py (104 at execution-time baseline).

## Compatibility considerations

- The agent.repl_input_loop -> agent.session_store_repo edge replaces the -> agent.session edge for this name (Plan Architecture analysis).

## Security considerations

- No new surface.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `uv run pytest tests/agent/test_repl.py -q`: 104 collected (execution-time baseline), all pass (AC-3).
- AC-3 grep: no `from agent.session import` line naming the two moved names remains in scripts/ or tests/.

## Completion criteria

- The REPL startup path catches the one SchemaMissingError class defined by the new owner (REQ-003; AC-3).

## Out of Scope

- the catch semantics at `:106`, the banner/reporting flow, and every other import.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the SchemaMissingError import in commit 1 | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 3 |
| 2 | Run tests/agent/test_repl.py at baseline | Completed | — | 2026-12-17 | AC-3 |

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
- **Related target files**: `scripts/agent/repl_input_loop.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: the import sits at `:27` and the `except SchemaMissingError:` catch at `:106` as the doc states; only the import line changes - `SchemaMissingError` stays `RuntimeError`-derived at its new module, so the catch semantics are unchanged.
- Executed in commit 37fb65469: `from agent.session_store_repo import SchemaMissingError`; the catch and its handling untouched.
- Gates in the commit: covered by the 15-suite pass (688) and mypy on scripts/; AC-3 - `rg "from agent\.session import.*(SchemaMissingError|SESSION_TITLE_STORAGE_MAX_CHARS)" scripts/ tests/` = zero hits repo-wide. Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
