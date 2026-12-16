## Goal

- Replace `tests/agent/test_tool_round_completion.py`'s `_ROUND_SCHEMA_SQL` literal and `_FakeSQLiteHelper` with the shared core imports (REQ-003, REQ-004).

## Scope

**Release unit**: fake-shape consolidation per group

## Assumptions

- Verified at HEAD 146f02001: `_ROUND_SCHEMA_SQL = """` spans `:259-275`; the fake spans `:278-320` (core methods including `begin_immediate`, no auto-init, no `reset`); the executescript site is `:338`; the suite collects 12 tests.
- The shared core adds auto-init and `reset()` inertly (fixtures run executescript first; `IF NOT EXISTS` statements; Plan Assumptions).

## Design decisions

- `_SCHEMA_SQL = session_ddl()` replaces `_ROUND_SCHEMA_SQL` and `:338` is re-pointed, mirroring the `tests/agent/test_llm_turn_runner.py` document's rename decision.

## Alternatives considered

- Keeping the `_ROUND_SCHEMA_SQL` name: rejected for the same reason as the sibling document - the binding is the full session schema.

## Implementation

### Target file
`tests/agent/test_tool_round_completion.py`

### Procedure

1. In the core-group commit (Plan Phase 3): delete `_ROUND_SCHEMA_SQL` (`:259-275`) and `class _FakeSQLiteHelper` (`:278-320`); add `_SCHEMA_SQL = session_ddl()` and the shared core alias import; point `:338` at `_SCHEMA_SQL`.
2. Run `uv run pytest tests/agent/test_tool_round_completion.py -q` at its baseline (Plan step 3).

### Method

- One commit; literal and fake deleted, shared imports bound, 12 behavior-locked tests unchanged.

### Details

- This copy is one of the three uncounted literals the Issue's Background missed (Plan Scope); its deletion is what the AC-2 `datetime('now')` grep verifies.

## Compatibility considerations

- Suite count stays 12 (AC-5).

## Security considerations

- Test-only change.

## Rollback considerations

- Reverts with the core-group commit (Plan Release unit 2).

## Validation plan

- `uv run pytest tests/agent/test_tool_round_completion.py -q` at step-1 baseline (AC-5).
- `rg -n "_ROUND_SCHEMA_SQL" tests/agent/test_tool_round_completion.py` and `rg -n "class _FakeSQLiteHelper" tests/agent/test_tool_round_completion.py` report no match (AC-2, AC-3).

## Completion criteria

- The file imports the shared core fake and binds `session_ddl()`, with no local DDL text or fake (REQ-003, REQ-004; AC-2, AC-3, AC-5).

## Out of Scope

- the shared class bodies (their document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the round literal and fake with shared core imports and rename the schema binding | Completed | — | 2026-12-16 | REQ-003, REQ-004 |
| 2 | Run the suite at its baseline count | Completed | — | 2026-12-16 | AC-5 |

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
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/test_tool_round_completion.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: `_ROUND_SCHEMA_SQL` `:259-275`, fake `:278-320` (its `begin_immediate` at `:291` lacks the ROLLBACK swallow - finding 2 of the shared-module document), executescript `:338` all matched; suite baseline 12.
- Landed in commit debafe837 (Phase 3): `_ROUND_SCHEMA_SQL` renamed to the `_SCHEMA_SQL = session_ddl()` binding, `:338` repointed, fake deleted for the core alias, and the newly unused `import contextlib` deleted. The shared `begin_immediate` swallow variant surfaces only if ROLLBACK itself raises; baseline run showed no observable change.
- Gates: 12 passed; greps 0 matches; all-Pass full gate run.
