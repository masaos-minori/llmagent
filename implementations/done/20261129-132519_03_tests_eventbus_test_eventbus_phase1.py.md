## Goal
- Replace the `events.jsonl` content assertion in `tests/eventbus/test_eventbus_phase1.py` with the SQLite-only assertion, so the phase-1 test matches the publish route after the JSONL append is removed (REQ-003: tests assert no `events.jsonl` is created).

## Scope
**Release unit**: jsonl-removal
- Test-only change landing in the same commit as procedure 01 (Plan Release unit `jsonl-removal`, Phases 1-2).

## Assumptions
- N/A: the change is confined to one test function; the shared fixture comes from `tests/eventbus/eventbus_helpers.py` (Plan Reference Files row 4) and stays unchanged.

## Design decisions
- Assert both halves of the new contract in the same test: the row exists in `eventbus.sqlite` and `events.jsonl` does not exist.

## Alternatives considered
- Delete the JSONL assertions only: rejected — AC-3 requires the rewritten tests to positively assert the SQLite-only outcome, not just drop the old check.

## Compatibility considerations
- The test name `test_publish_inserts_event` stays; no ADR or manifest cites it (verified by grep 2026-11-29), so no evidence reference drifts.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`tests/eventbus/test_eventbus_phase1.py`
### Procedure
1. In `test_publish_inserts_event`, replace the two JSONL lines at `:65-66` (`jsonl = (tmp_path / "storage" / "events.jsonl").read_text()` and `assert ev["event_id"] in jsonl`) with:
   - a SQLite assertion: open `tmp_path / "eventbus.sqlite"` and assert exactly one row exists for `ev["event_id"]` (same query shape as `tests/eventbus/test_eventbus_publish.py:211-216`);
   - `assert not (tmp_path / "storage" / "events.jsonl").exists()`.
2. Keep the `tmp_path: Path` fixture parameter already on the function signature (`:58`; corrected 2026-11-29 from `:59` — the `def test_publish_inserts_event(...)` line is `:58`).
### Method
- Single in-function edit; import `sqlite3` at module level if the file does not already import it.
### Details
- No other test in this file references `events.jsonl` (file-wide grep 2026-11-29 shows only `:65`).

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Phase-1 test | `uv run pytest tests/eventbus/test_eventbus_phase1.py -q` | All pass |
| Lint | `uv run ruff check tests/eventbus/test_eventbus_phase1.py` | Clean |

## Completion criteria
- `test_publish_inserts_event` passes asserting the SQLite row and file absence; the file contains no other `events.jsonl` read (AC-3).

## Out of Scope
- The publish route deletion itself (procedure 01) and the other test files (procedures 01 companion, 04, 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `test_publish_inserts_event` assertions per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 | Lands with the jsonl-removal commit |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 |  |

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
- **Requirement ID**: `REQ-003` (tests assert the no-JSONL outcome)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `tests/eventbus/test_eventbus_phase1.py`