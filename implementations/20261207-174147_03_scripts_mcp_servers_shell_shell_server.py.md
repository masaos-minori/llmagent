## Goal
Emit the single shell event with the named target kind and the redacted identity on every path, and report a refused append as a typed result instead of a counted warning (REQ-001, REQ-002, REQ-006, REQ-008, REQ-010, REQ-011).

## Scope
**Release unit**: single shell emission

The call-boundary handler only: guard construction, one emission helper, and the refusal mapped to the response. The redacted values come from plan row 2; the second writer is removed by plan row 4, which is the other half of this release unit.

## Assumptions
- The handler is `call_tool()` at `scripts/mcp_servers/shell/shell_server.py:198-244`: the guard is built at call entry (`:208-214`), one `finally` emits (`:236-243`), `target` is the raw command truncated to 80 characters (`:217`), `details` is empty, and a refusal is reported only through `count_and_report()` (`:241-243`).
- `target_type` is a constructor argument of `AuditEmission` (`scripts/mcp_servers/audit.py:244`, stored at `:261`), not an `emit()` argument, so the named kind is set when the guard is built and every path shares it.
- The code field the response carries is `error_type` on `CallToolResponse`, added by the archived plan `plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` row 9 (`scripts/mcp_servers/models.py:85`). This row writes the value; it does not add the field.
- `is_error` keeps the meaning the archived plan gives it (handler exception or dispatcher failure). A refusal at the call boundary is a handler-level failure, so AC-8 states `is_error` true for the audit-failure response without contradicting the rule that a completed shell failure keeps the flag false (plan Assumptions).
- `operation_id` stays empty for a shell event, and correlation uses `session_id`, `request_id`, `idempotency_key_hash`, and `args_hash` (plan Assumptions), all fields the request already carries.
- Shell writes only the completion record; the intent record for a shell call is the Agent-side one (`scripts/agent/tool_result_audit.py`), which is the rule the intent-before-dispatch plan records and not an exception to it (plan Assumptions, AC-10).
- `scripts/mcp_servers/shell/shell_server.py` is coverage-omitted (`pyproject.toml:166`), so the decision logic stays in plan row 2 and the handler is verified by endpoint integration tests.

## Design decisions
- One emission helper is called on every return path, including the path that raises inside the handler, so coverage does not depend on a `finally` block whose return value cannot be changed after the response is chosen (plan Risk).
- The refusal is decided before the response is returned: the helper reports whether the append landed, and a refusal produces the audit-failure response while the execution outcome the handler already decided stays recorded in the event.
- The shared counter keeps its role for health reporting; the propagation is added on top of it rather than replacing it, because the plan states the refusal is reported through the result contract instead of *only* counted.
- `target_type` is decided at guard construction, so a path that returns early cannot emit with an empty kind.

## Alternatives considered
- Keep the `finally` block and rewrite the response after it: rejected, because a `finally` cannot change the value the handler already returned, so the audit-failure response would be unreachable for the paths that return inside `try`.
- Raise `AuditUnavailableError` from the handler: rejected, because the shell error handlers map domain exceptions to HTTP status codes (`scripts/mcp_servers/shell/shell_server.py:130-141`), and the plan requires the code on the result contract with `is_error` true, not a transport error.
- Set `target_type` per call at emit time: rejected, because the guard's constructor is the only place the field is read, and a per-path value would reintroduce the per-path divergence this requirement removes.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
1. Build `AuditEmission` at authenticated call entry with `target_type` set to the shell kind, before the disabled-tool and malformed-context branches, so every path uses the same kind (REQ-002, REQ-004, AC-3).
2. Replace the raw truncated command with the redacted values from plan row 2: `command_identity()` for `target` and the detail map built from `hash_command()`, `hash_arguments()`, and `cwd_identifier()` (REQ-003, REQ-004, AC-1, AC-2, AC-3).
3. Route every return path through one emission helper that takes the outcome, the code, and the detail values, so the disabled-tool, malformed-context, validation, authorization, timeout, and unexpected-error paths each emit once (REQ-001, REQ-006, AC-5).
4. Read the helper's result: when the append is refused, return the audit-failure response with `error_type` set to `audit_unavailable` and `is_error` true, and keep the outcome the handler already decided for the record; keep `count_and_report()` for the health counter (REQ-008, AC-8).
5. Write no shell-side intent event: the completion event is the only shell record (REQ-010, AC-10).
6. Keep the correlation fields the request carries — `session_id`, `request_id`, and the hashed logical call id — and leave `operation_id` empty (REQ-011, AC-11).

### Method
Handler-level restructuring: constructor argument plus one helper called on each return path; no new module and no new vocabulary.

### Details
- The detail keys stay the allow-listed names `cmd`, `argv`, `cwd`; values with no policy classification are recorded through `outcome` and `error_code`, not through a detail key (REQ-005).
- The handler's exception paths keep their existing status-code behavior; the audit-failure response is the one case where the boundary decides the reported code.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` (Plan row 6)
  - Procedure: move the existing assertions from raw values to the redacted values and the single-record shape (`tests/mcp_servers/shell/test_shell_server_endpoints.py:130-197` asserts one record and the `session_id`/`request_id` order through the shared fixture at `:35-47`), and add the audit-failure response case: a refused append produces `error_type` `audit_unavailable` with `is_error` true (REQ-003, REQ-004, REQ-008, AC-2, AC-3, AC-8).
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`.

## Compatibility considerations
- The response field this row writes is added by the archived plan's row 9; if that row has not landed, the assertion target does not exist, so the two rows must be released in plan order.
- `tests/mcp_servers/test_audit_redaction.py` covers the shared guard and must keep passing unchanged.
- Plan row 4 is the other half of this release unit: the exactly-once test fails while the service still appends its own record, so the two rows are validated together.
- The documentation statement of the shell kind and the failure outcome is plan rows 10 and 11.

## Security considerations
- The record carries hashed identifiers only, so a secret placed in the command, the arguments, or the working directory is not stored (AC-1, AC-2).
- Propagating the refusal is what keeps a missing record visible to the caller instead of hiding it as a plain success (AC-8).

## Rollback considerations
N/A: revert the handler to the single `finally` emission and the counted refusal; the release unit with plan row 4 must roll back together.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_server.py`, `uv run mypy scripts/mcp_servers/shell/shell_server.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` and `uv run pytest tests/mcp_servers/shell/test_shell_audit_emission.py -q`.
- `uv run lint-imports` (10 kept contracts); the handler gains an import of the shell policy module, which is the same layer.
- The file is coverage-omitted, so the diff coverage gate reads the redaction module instead (plan Validation plan).
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- One record per authenticated call with the named kind and the redacted identity on every path, and a refused append reported as `audit_unavailable` with `is_error` true (REQ-001, REQ-002, REQ-004, REQ-006, REQ-008, REQ-010, REQ-011, AC-3, AC-4, AC-5, AC-8, AC-10, AC-11).

## Out of Scope
- The redaction functions themselves (plan row 2).
- The removal of the service's second writer (plan row 4).
- The response DTO and the code field, which the archived plan adds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Release unit with plan row 4; depends on the archived plan's code field. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion plan row 6. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Coverage-omitted file; the gate reads the redaction module. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 10 and 11. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-006, REQ-008, REQ-010, REQ-011
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_server_endpoints.py`
