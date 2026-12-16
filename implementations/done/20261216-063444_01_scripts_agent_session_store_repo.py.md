## Goal

- Create the new single owner of the sessions-table statements: class SessionStoreRepository (constructor SessionStoreRepository(db_config: DbConfig)) holding the four statements moved verbatim from scripts/agent/session.py - create_session() from start() (`:280-311`), set_title() from set_title() (`:351-356`), list_sessions(limit) from list_sessions() (`:367-373`), delete_session(session_id) from delete_session() (`:406-417`) - plus the two moved names SchemaMissingError and SESSION_TITLE_STORAGE_MAX_CHARS = 32, and one private _open() helper for SQLiteHelper("session", db_config=...) store-name selection (REQ-001).

## Scope

**Release unit**: statement move

## Assumptions

- Verified at HEAD 146f02001 (session.py, 418 lines): start() opens `:280`, pre-flights sqlite_master at `:285-292`, INSERTs at `:293`, catches sqlite3.OperationalError at `:296` with the SQLITE_ERROR extended-code fallback (`err_code == 1 or err_name == "SQLITE_ERROR" or "no such table: sessions" in str(e)` at `:300-307`); the set_title UPDATE with title[:SESSION_TITLE_STORAGE_MAX_CHARS] is `:351-356`; the LEFT JOIN messages aggregate is `:367-373`; the delete_session SELECT-then-DELETE is `:406-417`.
- The four source regions are NOT touched by the predecessor Plans (sessrev001 edits `:184-188` and `:223-232`, sessrev009 edits the import block `:10-26` and SessionTarget), but their line numbers shift after those Plans land; locate the statements by content anchors (the SQL text and the fallback block) when copying.
- UNK-01 (names): the Plan's suggested names (module session_store_repo.py, class SessionStoreRepository, methods create_session/set_title/list_sessions/delete_session, private _open()) are adopted as landed unless implementation deviates; the completion report records the outcome.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Move, do not redesign (Plan Implementation Intent): SQL text, error handling, truncation, and the return contracts stay byte-identical; the `except SchemaMissingError: raise` guard and the sess002 fallback (plans/done/20261025-123145_sess002_unreachable-sqlite-error-fallback.md) move verbatim and get re-tested at the new location.
- The module imports nothing from agent.session (cycle rule, Plan Architecture analysis): it imports db.helper and db.config only - a permitted agent -> db direction under .importlinter.
- The stateless-owner decision (Design decision 4): methods take session_id explicitly or return a freshly created id, so no session-id rebinding contract (sess001) is needed here.

## Alternatives considered

- Extend SessionMessageRepository instead (rejected - 508 lines against the DESIGN File Split Rule trigger at skills/DESIGN.md:37, and the /undo statements are interleaved inside single-transaction message writes; Plan Design decision 1).
- Move the statements into scripts/db/ (rejected - Issue Constraint bullet 4: the maintenance layer is not the destination).

## Implementation

### Target file
`scripts/agent/session_store_repo.py` (new)

### Procedure

1. In commit 1 (Plan phase 2): create the module with the two moved names, the four methods copied verbatim from the four HEAD regions, and one private _open() helper; full module, class, and method docstrings stating the ownership boundary.
2. Do NOT import SchemaMissingError or SESSION_TITLE_STORAGE_MAX_CHARS from agent.session - the definitions land here and the facade repoints to this module (REQ-003, sessrev009 no-re-export precedent).

### Method

- New module (roughly the four moved bodies plus a docstring header); `check_module_size.py` headroom is reported at the gate.

### Details

- list_sessions(limit) returns raw rows (session_id, created_at, title, message_count) without is_current - the facade injects it (REQ-002, Question 2 decision); the raw row shape is the sessrev004 SessionRow hand-off (REQ-008).
- create_session() returns cur.lastrowid; the facade keeps the logger.info("Session started: id=%s", ...) line and the _message_repo rebuild (REQ-002).

## Compatibility considerations

- One new import edge agent.session -> agent.session_store_repo mirrors the existing agent.session -> agent.session_message_repo edge; agent -> db edges move from the facade to this module (Plan Architecture analysis; lint-imports expects contracts kept, none broken).

## Security considerations

- No new surface; sessions-table writes gain one auditable owner with a single store-name selection point (_open()).

## Rollback considerations

- Commit 1 reverts as one unit; reverting this file alone leaves the facade delegating to a missing module.

## Validation plan

- `uv run ruff check scripts/agent/session_store_repo.py` and `uv run mypy scripts/agent/session_store_repo.py`: green (AC-1).
- Diff review: the four SQL statements are byte-identical to the HEAD text (AC-1).

## Completion criteria

- One module owns every sessions-table lifecycle statement, defines SchemaMissingError and SESSION_TITLE_STORAGE_MAX_CHARS, and selects the store name in exactly one place (REQ-001; AC-1).

## Out of Scope

- the facade identity rules (generation, target staleness, title-pending, is_current), the SessionMessageRepository /undo statements, retention SQL in scripts/db/, and the SESSION_TITLE_DISPLAY_MAX_CHARS constant.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the four moved statements and the two moved names in commit 1 | Completed | — | 2026-12-17 | REQ-001; commit 1; Plan step 2; Gated: plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md phase 2 and plans/done/20261215-183513_sessrev001_remove-save-diagnostic-facade.md phase 2 - copy from session.py's post-predecessor state using content anchors (line numbers shift) |
| 2 | Run ruff and mypy on the new module and diff-review the verbatim SQL | Completed | — | 2026-12-17 | AC-1 |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `scripts/agent/session_store_repo.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: the doc anchors were measured at 146f02001; the statements were located by content anchors as the Assumptions require - `AgentSession.start()` `:238-274`, `set_title()` `:295-319`, `list_sessions()` `:321-343`, `delete_session()` `:360-377` in the 378-line session.py, bodies byte-consistent with the doc's quoted statements (pre-flight, remediation wording, sess002 code/name/message trio, LEFT JOIN aggregate, SELECT-then-DELETE). Census re-measured: `rg "agent\.session\.SQLiteHelper" tests/` = 26 matches = 25 patch lines + 1 test_orchestrator docstring mention, matching this doc's Assumptions reading of the Plan's "26 patch sites".
- UNK-01 outcome: the Plan's names landed - module `scripts/agent/session_store_repo.py`, class `SessionStoreRepository(*, db_config)`, methods `create_session() -> int`, `set_title(session_id, title)`, `list_sessions(limit)`, `delete_session(session_id) -> bool`, one private `_open(*, write_mode, row_factory)` as the module's single `SQLiteHelper("session", ...)` selection point. UNK-03 outcome: both logs (`"Session started: id=%s"`, `"Session %s deleted"`) stayed on the facade; no test pins them on the owner.
- Executed in commit 37fb65469: `SchemaMissingError(RuntimeError)` and `SESSION_TITLE_STORAGE_MAX_CHARS = 32` moved; `create_session()` carries the store's `-> int` contract with the `lastrowid is None` RuntimeError guard (precedent `scripts/db/store_impl.py:160-162`); `list_sessions()` returns raw rows (`session_id`/`created_at`/`title`/`message_count`, no `is_current`); nothing imported from `agent.session` (cycle rule, lint-imports kept).
- Gates in the commit: ruff/format/mypy green on the new module; AC-1 grep over `session.py` (sessions SQL, `SQLiteHelper`, `import sqlite3`, moved names) returns zero after commit 1. Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
