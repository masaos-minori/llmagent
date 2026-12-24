## Goal
Make the session-title fallback record count its refusal in `scripts/agent/commands/session_title.py`, for `REQ-003`. Plan: `plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md`.

## Scope
**Release unit**: best-effort-switch
- In scope: the `AuditUnavailableError` handler of `SessionTitleGen._emit_fallback_audit` and its import.

## Assumptions
- The fallback record stays on the default (mandatory) append so the refusal still reaches this handler, which already exists to keep the background task alive; counting happens in the handler.
- `count_and_report` is public in `agent.tool_audit` and a leaf helper, so importing it adds no import-layer violation (`agent.commands.session_title` already imports `append_event_async` and `build_event` from that module).

## Design decisions
- Replace the bare `logger.warning` in the handler with `count_and_report(str(exc), "session_title_fallback", "session_title")` and keep `self._out.write_warning(...)`; the counted helper emits the one log warning, so the user-visible warning is the only other report.

## Alternatives considered
- Passing `mandatory=False` to the append: rejected, the handler would become unreachable and the user-visible `write_warning` would be lost.

## Implementation
### Target file
`scripts/agent/commands/session_title.py`

### Procedure
1. Extend the existing `from agent.tool_audit import append_event_async, build_event` line to also import `count_and_report`.
2. In the `except AuditUnavailableError as exc:` branch, call `count_and_report(...)` in place of the `logger.warning("session_title_fallback audit refused: %s", exc)` line.
3. Update the method docstring sentence about the refusal ("logged and surfaced as a warning") to say it is counted, reported once and surfaced as a warning.

### Method
- Verify the import shape first: `rg -n "^from|^import" scripts/agent/commands/session_title.py`; the `agent.tool_audit` import line exists, so this is an extension of that line, not a new import.
- After the edit, check whether `logger` is still used elsewhere in the module (`rg -n "logger" scripts/agent/commands/session_title.py`); keep the module-level logger declaration regardless (`rules/coding.md` Logging convention).

### Details
- Message argument: the exception text only; never the title or user input.

## Compatibility considerations
- No signature change; the session still continues after a refusal and the user warning text is unchanged.

## Security considerations
- The counted warning names the writer and tool only; no title text or argument value is logged.

## Rollback considerations
- Revert the commit; no persisted state changes.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle_audit_best_effort.py tests/agent/services/test_session_title.py tests/agent/commands/test_agent_cmd_session.py -q` passes.
- `uv run ruff check scripts/agent/commands/session_title.py` and `uv run mypy scripts/agent/commands/session_title.py` are clean.

## Completion criteria
- A refused fallback append increases `audit_failure_count()` by one, produces one counted warning plus the user warning, and raises nothing.

## Out of Scope
- The title generation flow, other session commands, and the audit event shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import `count_and_report` and count the refusal in the handler (`REQ-003`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 2 | Update the method docstring (`REQ-003`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 3 | Run the validation sequence for `scripts/agent/commands/session_title.py` (`rules/toolchain.md`) | In Progress | 20261224-184621 | — | Blocked: full suite fails in tests/agent/test_tool_runner.py (3 cases pin the old round_exec refusal); the file is outside this procedure scope |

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
- **Source issue**: issues/20261224-170116_auditrec001_lifecycle-audit-best-effort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175020
- **Related target files**: `scripts/agent/commands/session_title.py`
