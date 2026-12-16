## Goal

- Replace `tests/agent/test_llm_turn_runner.py`'s `_ROUND_SCHEMA_SQL` literal and minimal `_FakeSQLiteHelper` with the shared core imports, restoring the `messages.session_id` FK cascade the copy dropped and recording the `begin_immediate` addition (REQ-003, REQ-004; REQ-010 residual note).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_ROUND_SCHEMA_SQL = """` spans `:855-871` (its `messages` table drops `REFERENCES sessions(session_id) ON DELETE CASCADE`); the fake spans `:874-905` (no `begin_immediate`, no auto-init, has `close`); the executescript site is `:915`; the suite collects 63 tests.
- The FK cascade returns in DDL but stays inert in this suite: SQLite enforces FKs only with `PRAGMA foreign_keys=ON`, which this module does not set; the Plan's `UNK-04` entry records the copy loss as fixed at the DDL level by the switch.
- The shared core adds `begin_immediate` (a REQ-002 permitted, recorded addition), auto-init, and `reset()`; all inert for this suite's call paths (Plan Assumptions).

## Design decisions

- Rename the bound name rather than keeping the drifted one: `_SCHEMA_SQL = session_ddl()` replaces `_ROUND_SCHEMA_SQL` at `:915` because the shared DDL is no longer a round-only schema (REQ-003's binding rule); the `## Tests` name-change is a variable rename only, no test body edits.

## Alternatives considered

- Binding `_ROUND_SCHEMA_SQL = session_ddl()` to keep the old name: rejected - the name would claim a round-scoped schema the binding no longer provides (Plan Goal's one-owner rule).

## Implementation

### Target file
`tests/agent/test_llm_turn_runner.py`

### Procedure

1. In the core-group commit (Plan Phase 3): delete `_ROUND_SCHEMA_SQL` (`:855-871`) and `class _FakeSQLiteHelper` (`:874-905`); add `_SCHEMA_SQL = session_ddl()` and the shared core alias import; point the `:915` executescript at `_SCHEMA_SQL`.
2. Run `uv run pytest tests/agent/test_llm_turn_runner.py -q` at its baseline (Plan step 3); record the `begin_immediate` addition in the commit message (REQ-002).

### Method

- One commit; literal and fake deleted, shared imports bound, 63 behavior-locked tests unchanged.

### Details

- The literal carried 2 drifted `created_at` defaults; deleting it drops two of the twenty drifted columns the Plan Background counts (AC-2 grep).
- The fake's `open`/`execute` bodies match the shared core minus `begin_immediate`; the diff for this file is deletion plus imports plus one executescript name change (AC-3's class-statement/import exception).

## Compatibility considerations

- Suite count stays 63 (AC-5); no private-name importers of this module exist (Plan Consumer scan).

## Security considerations

- Test-only change; FK cascade present in DDL but inert without the pragma (Assumptions).

## Rollback considerations

- Reverts with the core-group commit (Plan Release unit 2), restoring the round-only copy verbatim.

## Validation plan

- `uv run pytest tests/agent/test_llm_turn_runner.py -q` at step-1 baseline (AC-5).
- `rg -n "_ROUND_SCHEMA_SQL" tests/agent/test_llm_turn_runner.py` reports no match and `rg -n "class _FakeSQLiteHelper" tests/agent/test_llm_turn_runner.py` reports no match (AC-2, AC-3).

## Completion criteria

- The file imports the shared core fake and binds `session_ddl()`, with no local DDL text or fake and the FK-carrying production messages table in its schema (REQ-003, REQ-004; AC-2, AC-3, AC-5).

## Out of Scope

- enabling `PRAGMA foreign_keys` in this suite (a semantics decision, `UNK-04`) and the shared class bodies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the round literal and fake with shared core imports and rename the schema binding | Completed | — | 2026-12-16 | REQ-003, REQ-004 |
| 2 | Run the suite at its baseline and record the recorded addition in the commit message | Completed | — | 2026-12-16 | REQ-002, AC-5 |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-010
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/test_llm_turn_runner.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: `_ROUND_SCHEMA_SQL` `:855-871` (FK-cascade loss confirmed against the production template), fake `:874-905` (no `begin_immediate`/auto-init, has `close`), executescript `:915` all matched; suite baseline 63.
- Landed in commit debafe837 (Phase 3): `_ROUND_SCHEMA_SQL` renamed to `_SCHEMA_SQL = session_ddl()` and `:915` repointed; fake deleted for the core alias. The FK cascade returns in the DDL but stays inert (module sets no `PRAGMA foreign_keys`), closing the UNK-04 copy-loss at the DDL level; `begin_immediate`, auto-init, and `reset()` arrive as recorded REQ-002 inert additions (named in the commit message).
- Gates: 63 passed; greps 0 matches; all-Pass full gate run.
