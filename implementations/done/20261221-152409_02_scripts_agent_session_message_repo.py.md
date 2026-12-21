## Goal

Add `fetch_messages_after(session_id, marker)` — the read-side sibling of the existing `> marker` boundary queries — for the finalization suffix gate (REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 2 of `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`. One file is modified: this module, one additive method.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `fetch_messages` query shape at `scripts/agent/session_message_repo.py:492-545`, row parsing at `:529`, boundary precedent `turn_start_marker` `:263` and `delete_messages_from` `:279` confirmed.
- Overlap judgment (from the Plan Assumptions, restated in document 01): sessrev005 edits only `capture_session_image` in this file — disjoint from this method; either order is safe, line-number citations shift by at most each plan's own additions.
- `message_id` monotonicity: `scripts/db/schema_sql.py:92` AUTOINCREMENT; `replace_messages` (`:210-220`) re-inserts with higher ids (Plan Assumption, re-verified).

## Design decisions

- Reuse `fetch_messages`' row parsing rather than duplicating it; return `(messages, new high-water marker)` with marker 0 on empty suffix; raise `sqlite3.Error` like sibling queries (no new error handling).

## Alternatives considered

- None: the issue's instruction requires this read-side sibling; the existing `> marker` precedent confirms the shape before editing.

## Implementation
### Target file
`scripts/agent/session_message_repo.py`

### Procedure

Add `fetch_messages_after(session_id, marker) -> tuple[list[LLMMessage], int]`: `SELECT message_id, role, content, tool_calls, tool_call_id FROM messages WHERE session_id = ? AND message_id > ? ORDER BY message_id`, reusing `fetch_messages`' row parsing (`:529` onward); returns `(messages, max message_id in rows, 0 when no rows)` (REQ-002, REQ-003).

### Method

One additive method; existing queries untouched (low blast radius per the Plan).

### Details

- The delegation lives in `scripts/agent/session.py` (row 1, pattern at `:229`); this document does not modify it.

## Compatibility considerations

- New method only; no existing call sites.

## Security considerations

- N/A: no trust boundary change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Real-DB cases | `uv run pytest tests/agent/test_session_message_repo.py` | Strict `> marker`, id order, empty suffix, post-compression above pre-compression marker (AC-5) |
| Gates | `uv run python tools/run_validation_gates.py` | No finding |

## Completion criteria

- `fetch_messages_after` returns rows strictly above the marker in id order against a real DB (REQ-002, AC-5).

## Out of Scope

- The session delegation (row 1); the persister gate (row 3); sessrev005's `capture_session_image` guard.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `fetch_messages_after` per Procedure (REQ-002, REQ-003) | Completed | 20261221-174500 | 20261221-180335 | Changed: `scripts/agent/session_message_repo.py`; row parsing reuse implemented as a shared `_parse_row` helper per the Design decision; executed with document 06 (4 new cases, red-first verified) |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-174500 | 20261221-180335 | Gates Pass; `tests/agent/test_session_message_repo.py` 84 passed |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-152409
- **Related target files**: `scripts/agent/session_message_repo.py`
