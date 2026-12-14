# Type the `list_sessions()` boundary with the `SessionRow` DTO it already has

## Priority
Medium

## Summary
`AgentSession.list_sessions()` returns `list[dict]`, and `scripts/agent/commands/cmd_session.py` converts each dict into the existing `SessionRow` dataclass by hand, including type coercions and a hand-written `TypeError` for a malformed `created_at`. Make the persistence boundary return `SessionRow` values, so the row shape has one owner and the command handler formats instead of validates.

## Background
`SessionRow` (`scripts/agent/services/models.py`) documents itself as "One row from `session.list_sessions()`": `session_id`, `title`, `created_at`, `is_current`, `message_count`. The producer does not return it: the SQL row is unpacked into an ad-hoc dict in `scripts/agent/session.py`, and the consumer rebuilds the dataclass field by field. `scripts/agent/session.py` already imports `agent.services.models`, so the DTO is reachable from the producer today.
The only production caller of `list_sessions()` is `/session list` in `scripts/agent/commands/cmd_session.py`; `tests/agent/test_agent_session.py` reads the dict keys directly.
(Explicit in code, Confidence: High.)

## Problem
The untyped dict crosses the persistence-to-UI boundary, so the row contract is enforced at the wrong end:
- `cmd_session.py` coerces values the producer already typed (`int(r.get("message_count", 0))`, `bool(r.get("is_current", False))`), which silently accepts a wrong type instead of reporting it.
- `cmd_session.py` raises `TypeError` when `created_at` is not a `str`, so a database-shape problem surfaces as an exception from a command handler rather than as a persistence-layer error the caller can report.
- Every `.get(key, default)` in the consumer hides a missing key; a renamed column or a changed `SELECT` becomes a silently empty field in the table the user reads.

## Reason for Change
`sessrev003` moves the `sessions`-table statements out of the facade. The DTO should be produced by the same owner that holds the `SELECT`, so the row shape and its SQL change in one place. Doing this before or together with that move avoids rewriting the conversion a second time.

## Implementation Intent
The persistence boundary returns `SessionRow` values built where the rows are read, with the `is_current` comparison against the live session id staying in the layer that knows the live session. `/session list` keeps the display formatting (truncation, table rows, "no data" message) and stops validating field types. `SessionRow` stays the single vocabulary for "one listed session".

## Target Files or Areas
- `scripts/agent/session.py`
- `scripts/agent/commands/cmd_session.py`
- `scripts/agent/services/models.py`
- `tests/agent/test_agent_session.py`, `tests/agent/commands/test_agent_cmd_session.py`

## Required Changes
- Change `AgentSession.list_sessions()` to return `list[SessionRow]` (or the equivalent produced by the new statement owner if `sessrev003` lands first).
- Delete the manual conversion loop, the coercions, and the `created_at` `TypeError` guard from `cmd_session.py`.
- Keep the `SESSION_TITLE_DISPLAY_MAX_CHARS` display truncation in the command path.
- Update the tests that index the returned dicts to use `SessionRow` attributes.

## Constraints
- `SessionRow.created_at` is `str`, while the DB column can be `NULL`; the producer must decide the empty-string representation once instead of the consumer doing it per row.
- `SessionRow` is frozen; keep it frozen and do not add display-only fields to it.
- Test fixtures that patch `agent.session.SQLiteHelper` fake `fetchall` row objects — the row-factory access pattern (`r["column"]`) must stay compatible with those fakes.

## Acceptance Criteria
- `AgentSession.list_sessions()` has a typed return annotation containing `SessionRow`.
- `cmd_session.py` contains no `.get(` defaulting or `int(...)`/`bool(...)` coercion for listed sessions.
- `/session list` output is unchanged for the same database contents.
- No `TypeError` guard remains in the command path for row shape.

## Testing Expectations
- Existing `/session list` behavior tests in `tests/agent/commands/test_agent_cmd_session.py` (including the roundtrip test that reads the printed id back) must pass unchanged.
- Update `tests/agent/test_agent_session.py`'s `list_sessions()` assertions to attribute access.
- `uv run mypy scripts/agent` reports no new `Any` leak on this path; `uv run ruff check scripts/agent`.

## Documentation Impact
Update required: `docs/23_agent/agent_12_reference-api.md` and the generated subpackage index list `list_sessions()`'s signature; state the boundary rule (persistence returns the DTO, commands format it) in `docs/23_agent/agent_09_01_data-layer-session-db.md` as one sentence. Do not add a field table.

## Out of Scope
- Where the `sessions`-table `SELECT` lives (owned by `sessrev003`).
- `/session list` output layout, column order, and limit parsing.
- Other `list[dict]`-returning persistence methods outside the session path.

## Dependencies
- `issues/20261214-111827_sessrev003_extract-sessions-table-sql.md` (blocks this issue): if the statement owner moves first, produce `SessionRow` there instead of in `scripts/agent/session.py`.

## Unresolved Questions
- Needs confirmation: whether `created_at` may legitimately be `NULL` in deployed databases (which decides the empty-string versus `str | None` representation). Check the schema in `deploy/init_db.sh` and existing rows before choosing.

## AI Implementation Instruction
Keep the change to the producer, the one consumer, and their tests. Do not widen the DTO or add validation helpers. Preserve `/session list` output byte-for-byte, and preserve the "No sessions found" path. If a test fake for `SQLiteHelper.fetchall` cannot produce `SessionRow`-compatible rows without being rewritten, report it rather than loosening the annotation back to `list[dict]`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111828
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/services/models.py`, `tests/agent/test_agent_session.py`, `tests/agent/commands/test_agent_cmd_session.py`
