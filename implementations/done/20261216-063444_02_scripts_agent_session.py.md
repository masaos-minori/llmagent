## Goal

- Turn the four lifecycle methods into thin delegations to the new owner and strip the statement half of the facade: start(), set_title(), list_sessions(), delete_session() keep their signatures, identity rules, logs, and the _message_repo rebuild while the inline SQL, the sqlite3 (`:10`) and SQLiteHelper (`:15`) imports, and the SchemaMissingError (`:31-33`) and SESSION_TITLE_STORAGE_MAX_CHARS (`:35`) definitions leave the module; the class docstring (`:52-56`) states the ownership boundary (REQ-002).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001 (418 lines): start() `:278-313` (opens `:280`, sets self.session_id at `:309`, rebuilds _message_repo at `:312-313`), set_title() `:335-359` (target-staleness and set_title_pending side effects ahead of the connection), list_sessions() `:361-383` (injects is_current after the query), delete_session() `:400-417` (logger.info at `:417`); the class docstring's "Owns session_id state and all DB operations related to sessions/messages" sentence is `:54`.
- After the predecessor Plans land the line numbers shift (sessrev009 edits the import block, sessrev001 deletes `:184-188` and `:223-232`); locate every edit by content anchor.
- UNK-03: no test pins the facade logger.info lines at the statement site (read the two facade-adjacent tests during the phase to confirm); logs stay on the facade (REQ-002).
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Identity state stays on the facade (Issue Constraint bullet 2): set_title() keeps the is_current_target check, the set_title_pending side effects, and the no-session return False before calling the owner; list_sessions() keeps injecting is_current and its list[dict] shape; delete_session() keeps False-when-not-found and its logger.info; start() keeps the id assignment, logger.info, and the _message_repo rebuild (Design decision 4).
- AgentSession constructs one SessionStoreRepository at __init__ (stateless for session identity - no rebinding logic, unlike _message_repo).
- Docstring prose that mentions sqlite3.Error (`:343`, `:365`) stays accurate: the owner re-raises the same error types (AC-2).

## Alternatives considered

- Truncate on the facade and pass full titles down (rejected - the storage-cap rule would stay split from the UPDATE that enforces it; Plan Design decision 3).
- Push identity checks into the owner (rejected - identity rules are not repository behavior, Issue Constraint bullet 2).

## Implementation

### Target file
`scripts/agent/session.py`

### Procedure

1. In commit 1 (Plan phase 3): wire self._store_repo; replace the four method bodies with delegations keeping the facade-side behavior listed above; delete the inline SQL, the sqlite3 and SQLiteHelper imports, and the two moved definitions; reword the class docstring to name session_store_repo as the statement owner.
2. Repoint the production import site in scripts/agent/repl_input_loop.py:27 (its catch at `:106` stays) and scripts/agent/commands/cmd_session.py:380 (its usage at `:387` stays) in the same commit (REQ-003; sibling procedures 03 and 04).
3. Run `uv run pytest tests/agent/test_agent_session.py tests/agent/test_repl.py -q` after each moved method; expect the 26 un-repointed patch sites to fail until phase 4 lands - keep phases 2-4 in one commit.

### Method

- Delegation only: unchanged public signatures, return types, and raised error types (AC-2 grep: def start / def set_title / def list_sessions / def delete_session all present).

### Details

- After this Plan the facade contains no INSERT INTO sessions, UPDATE sessions, DELETE FROM sessions, or FROM sessions statement and no SQLiteHelper or sqlite3 reference (AC-1 greps); SESSION_TITLE_DISPLAY_MAX_CHARS (`:36`) stays.

## Compatibility considerations

- Consumers of list_sessions() (cmd_session.py /session list, restore services) see an unchanged list[dict] shape; SessionRow typing is sessrev004's job.

## Security considerations

- No new surface; the docstring no longer overstates the facade's DB ownership.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg "INSERT INTO sessions|UPDATE sessions|DELETE FROM sessions|FROM sessions" scripts/agent/session.py`: no match (AC-1).
- `rg -n "SQLiteHelper|import sqlite3|SchemaMissingError|SESSION_TITLE_STORAGE_MAX_CHARS" scripts/agent/session.py`: no match (AC-1).
- `uv run pytest tests/agent/test_agent_session.py -q`: execution-time baseline (67 after sessrev001) with byte-identical assertions apart from patch/import targets (AC-2).

## Completion criteria

- AgentSession holds session-identity state and delegates every sessions-table statement to the new owner; its docstring states the boundary (REQ-002; AC-1, AC-2).

## Out of Scope

- SessionMessageRepository and turn_persistence.py (byte-identical, AC-6), the /undo statements, list_sessions() typing, and SESSION_TITLE_DISPLAY_MAX_CHARS.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delegate the four methods, delete the statement half, reword the docstring in commit 1 | Completed | — | 2026-12-17 | REQ-002, REQ-003; commit 1; Plan step 3; Gated: plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md phase 2 and plans/done/20261215-183513_sessrev001_remove-save-diagnostic-facade.md phase 2 - both edit this module's import block and store half first; locate all edits by content anchors |
| 2 | Run the facade suites after each moved method (expect red patch targets until step 4 lands) | Completed | — | 2026-12-17 | AC-2; commit 1 sequencing |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `scripts/agent/session.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: delegation split confirmed against the live method bodies - identity rules stay on the facade (target staleness + `set_title_pending`, no-session short-circuit, `is_current` injection, `start()`'s `self.session_id = cur.lastrowid` assignment, both logs, the `_message_repo` rebuild); `SESSION_TITLE_DISPLAY_MAX_CHARS` (`:32`) stays defined here. UNK-03 re-confirmed: `rg "Session %s deleted|Session started" tests/` pins nothing, so the logs stay on the facade unchanged.
- Executed in commit 37fb65469: `import sqlite3` and `from db.helper import SQLiteHelper` deleted; `SchemaMissingError` and `SESSION_TITLE_STORAGE_MAX_CHARS` definitions deleted (no re-export alias - sessrev009 precedent); `self._store_repo = SessionStoreRepository(db_config=db_config)` added in `__init__`; the four methods delegate to it; the truncation call `title[:32]` moved to the owner; the class docstring now states the ownership boundary (identity state only, delegation).
- Gates in the commit: AC-1 - `rg -n "INSERT INTO sessions|UPDATE sessions|DELETE FROM sessions|FROM sessions|SQLiteHelper|import sqlite3|SchemaMissingError|SESSION_TITLE_STORAGE_MAX_CHARS" scripts/agent/session.py` = zero hits; the 15 affected suites collected 688 and passed; lint-imports Contracts 10 kept, 0 broken. Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
