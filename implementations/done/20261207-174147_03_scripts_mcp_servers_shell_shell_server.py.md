## Goal
Emit the single shell event with the named target kind and the redacted identity on every path, and report a refused append as a typed result instead of a counted warning (REQ-001, REQ-002, REQ-006, REQ-008, REQ-010, REQ-011).

## Scope
**Release unit**: single shell emission

The call-boundary handler only: guard construction, one emission helper, and the refusal mapped to the response. The redacted values come from plan row 2; the second writer is removed by plan row 4, which is the other half of this release unit.

## Assumptions
- The handler is `call_tool()` at `scripts/mcp_servers/shell/shell_server.py:254-302` (re-verified against HEAD on 2026-12-09): the guard is built at call entry (`:263-270`), one `finally` emits (`:295-302`), `target` is the raw command truncated to 80 characters (`:275-276`), `details` is empty, and a refusal is reported only through `count_and_report()` (`:300-302`).
- `target_type` is a constructor argument of `AuditEmission` (`scripts/mcp_servers/audit.py:244`, stored at `:261`), not an `emit()` argument, so the named kind is set when the guard is built and every path shares it.
- The code field the response carries is `error_type` on `CallToolResponse`, added by the archived plan `plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` row 9 (`scripts/mcp_servers/models.py:92`, re-verified against HEAD on 2026-12-09). This row writes the value; it does not add the field.
- `is_error` keeps the meaning the archived plan gives it (handler exception or dispatcher failure). A refusal at the call boundary is a handler-level failure, so AC-8 states `is_error` true for the audit-failure response without contradicting the rule that a completed shell failure keeps the flag false (plan Assumptions).
- The write outcome the audit-failure response carries is `CODE_OUTCOME[AUDIT_UNAVAILABLE]`, decided by the mapping table, not named in the handler: plan rows 15 and 16 landed as procedure 15 on 2026-12-09 (`scripts/mcp_servers/shell/shell_outcome_mapping.py:72-75`), which resolved the plan Blocker Log row 3. The constant `AUDIT_UNAVAILABLE` is read from `scripts/mcp_servers/shell/shell_error_codes.py:42`, added by plan rows 13 and 14 (procedure 13).
- `operation_id` stays empty for a shell event, and correlation uses `session_id`, `request_id`, `idempotency_key_hash`, and `args_hash` (plan Assumptions), all fields the request already carries.
- Shell writes only the completion record; the intent record for a shell call is the Agent-side one (`scripts/agent/tool_result_audit.py`), which is the rule the intent-before-dispatch plan records and not an exception to it (plan Assumptions, AC-10).
- `scripts/mcp_servers/shell/shell_server.py` is coverage-omitted (`pyproject.toml:166`), so the decision logic stays in plan row 2 and the handler is verified by endpoint integration tests.

## Design decisions
- One emission helper is called on every return path, including the path that raises inside the handler, so coverage does not depend on a `finally` block whose return value cannot be changed after the response is chosen (plan Risk). The helper is the only place the append is attempted, so the guard still refuses a second emission.
- The refusal is decided before the response is returned: the helper reports whether the append landed, and a refusal produces the audit-failure response with `error_type` `audit_unavailable`, `is_error` true, and the outcome the table row for that code decides. When the append is refused there is no record, so the response is the only place the failure is visible.
- A path that raises has no response to change: the helper appends its record and the handler re-raises, so the existing status-code handlers keep reporting the code the exception carries. That response is already an error, so AC-8's condition that a refusal is never reported as an ordinary success holds for those paths without renaming the code.
- The shared counter keeps its role for health reporting; the propagation is added on top of it rather than replacing it, because the plan states the refusal is reported through the result contract instead of *only* counted.
- `target_type` is decided at guard construction, so a path that returns early cannot emit with an empty kind.

## Alternatives considered
- Keep the `finally` block and rewrite the response after it: rejected, because a `finally` cannot change the value the handler already returned, so the audit-failure response would be unreachable for the paths that return inside `try`.
- Raise `AuditUnavailableError` from the handler: rejected, because the shell error handlers map domain exceptions to HTTP status codes (`scripts/mcp_servers/shell/shell_server.py:186-197`, re-verified against HEAD on 2026-12-09), and the plan requires the code on the result contract with `is_error` true, not a transport error.
- Set `target_type` per call at emit time: rejected, because the guard's constructor is the only place the field is read, and a per-path value would reintroduce the per-path divergence this requirement removes.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
1. Build `AuditEmission` at authenticated call entry with `target_type` set to the shell kind, before the disabled-tool and malformed-context branches, so every path uses the same kind (REQ-002, REQ-004, AC-3).
2. Replace the raw truncated command with the redacted values from plan row 2: `command_identity()` for `target` and the detail map built from `hash_command()`, `hash_arguments()`, and `cwd_identifier()` (REQ-003, REQ-004, AC-1, AC-2, AC-3).
3. Route every return path through one emission helper that takes the outcome, the code, and the detail values, so the disabled-tool, malformed-context, validation, authorization, timeout, and unexpected-error paths each emit once, and the path that raises appends its record and then re-raises so the status-code handlers keep their behavior (REQ-001, REQ-006, AC-5).
4. Read the helper's result: when the append is refused, return the audit-failure response with `error_type` read from `AUDIT_UNAVAILABLE` and `is_error` true, and the write outcome read from `CODE_OUTCOME[AUDIT_UNAVAILABLE]` rather than named here; keep `count_and_report()` for the health counter (REQ-008, AC-8).
5. Write no shell-side intent event: the completion event is the only shell record (REQ-010, AC-10).
6. Keep the correlation fields the request carries — `session_id`, `request_id`, and the hashed logical call id — and leave `operation_id` empty (REQ-011, AC-11).

### Method
Handler-level restructuring: constructor argument plus one helper called on each return path; no new module and no new vocabulary.

### Details
- The detail keys stay the allow-listed names `cmd`, `argv`, `cwd`; values with no policy classification are recorded through `outcome` and `error_code`, not through a detail key (REQ-005).
- What the handler passes to each key is recorded here, because the redaction module takes the value and reads no configuration: `cmd` is the command token the request vector names (`argv[0]`), `argv` is the argument list, and `cwd` is the working directory the request carries. Each key's value is the hashed or root-relative form the module returns, so the retired writer's raw `cmd` and `argv` vector text does not persist (REQ-003, AC-1, AC-2). An empty vector has no command token and the module's empty-value rule applies; an empty `cwd` carries the hash `path_identifier()` produces, never an empty string.
- The handler's exception paths keep their existing status-code behavior; the audit-failure response is the one case where the boundary decides the reported code.
- For a path that raises, the outcome written to the record is the value `derive_audit_outcome()` gives for the exception's code (`scripts/shared/error_codes.py:164`), so a call the authorization path refuses is recorded as `rejected`, not as `ok` (REQ-011, AC-5).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` (Plan row 6)
  - Verified against HEAD on 2026-12-09: the shared fixture is `build_audit_fixture(service="shell")` at `:42-54`, and the call-tool assertions are at `:124-211` (the disabled gate, the response body of one dispatched call, and the single-record `session_id`/`request_id` order). The file has no assertion that reads a raw detail value, so nothing is moved; the redacted-value assertions are additions. The raw-value assertions are in `tests/mcp_servers/shell/test_shell_mcp_service.py:311-331`, which plan row 7 removes with the writer.
  - Cases this row adds: the record carries `target_type` `command` and the redacted `target_id` and the three detail values; a secret-shaped value placed in the command, the arguments, and the working directory shows the persisted values are hashes, not the input text; a refused append produces the audit-failure response with `is_error` true, `error_type` `audit_unavailable`, and the outcome the table row decides; and the path that raises inside the handler still appends one record (plan Risk, AC-2, AC-3, AC-5, AC-8).
  - Injection seam for the refused append: `tests/conftest.py:582` (`set_append_error`) on the stand-in writer, so the refusal is the typed `AuditUnavailableError` rather than a mocked return value.
  - Landed on 2026-12-09 as `class TestCallToolAuditRecord` at `:227-351`, four cases: the record's kind and redacted values (`:231`), a root-relative `cwd` (`:269`), the audit-failure response (`:293`), and the path that raises (`:323`). The file is 15 passed.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q`.

## Compatibility considerations
- The response field this row writes is added by the archived plan's row 9; if that row has not landed, the assertion target does not exist, so the two rows must be released in plan order. Rows 13, 14, 15, and 16 landed on 2026-12-09 (procedures 13 and 15), so the constant and the `CODE_OUTCOME` row this row reads already exist, and the handler reads them instead of naming a code or an outcome.
- `scripts/mcp_servers/audit.py:223-234` states the guard guidance as emitting from a single `finally` block. This row deviates from that guidance for the shell handler only, because AC-8 needs the response to change after the append decision is made; the shared module is not modified (plan Reference Files: 16 importing modules), so the deviation is recorded here rather than in the shared contract.
- `tests/mcp_servers/test_audit_redaction.py` covers the shared guard and must keep passing unchanged.
- Plan row 4 is the other half of this release unit: the exactly-once test fails while the service still appends its own record, so the two rows are validated together. In the memo order row 3 runs first, so the batch's single coverage run at batch close is the point where both halves are read.
- The documentation statement of the shell kind and the failure outcome is plan rows 10 and 11.

## Security considerations
- The record carries hashed identifiers only, so a secret placed in the command, the arguments, or the working directory is not stored (AC-1, AC-2).
- Propagating the refusal is what keeps a missing record visible to the caller instead of hiding it as a plain success (AC-8).

## Rollback considerations
N/A: revert the handler to the single `finally` emission and the counted refusal; the release unit with plan row 4 must roll back together.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_server.py`, and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (the CI invocation: a single-file run reports pre-existing noise elsewhere, so the whole run is the authoritative result).
- `uv run pytest tests/mcp_servers/shell/test_shell_server_endpoints.py -q` and `uv run pytest tests/mcp_servers/shell/test_shell_audit_emission.py -q`. The second file is created by plan row 5, so it is run at batch close. Measured on 2026-12-09: the endpoint file is 15 passed, 11 before this cycle.
- The plan Tests row's baseline claim ("`uv run pytest tests/mcp_servers/shell -q` = 147 passed") is stale against HEAD: the same command measures 253 passed on 2026-12-09, so the comparison this cycle uses is the pre-change count of the file this row changes.
- `uv run bandit -ll -r scripts/mcp_servers/shell/ -c pyproject.toml`: no new finding; the existing Low B404 finding on the `subprocess` import stays informational.
- `uv run radon cc scripts/mcp_servers/shell/shell_server.py -s`: `call_tool()` is B (9), below the grade C gate; the plan's Complexity row targets the redaction module, which stays grade A.
- `uv run lint-imports` (10 kept contracts); the handler gains imports of the shell redaction module and the mapping table, both inside `mcp_servers.shell`, and `derive_audit_outcome` from `scripts/shared/error_codes.py`, the lower layer `mcp_servers` is allowed to read.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Landed 2026-12-09. `target_type="command"` is set at guard construction; the detail map is built from `command_identity()`, `hash_command()`, `hash_arguments()`, and `cwd_identifier()`; the `finally` is replaced by one `emit()` helper and one `respond()` wrapper called on every return path, so the append decision is read before a response is chosen; `_audit_failure_response()` builds the refusal response from `AUDIT_UNAVAILABLE` and `CODE_OUTCOME[AUDIT_UNAVAILABLE]` instead of naming them; the raise path appends its record with the outcome `derive_audit_outcome()` gives for the exception's code and then re-raises; `count_and_report()` is kept inside `emit()`. No shell-side intent event and `operation_id` is left empty. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Companion plan row 6. `class TestCallToolAuditRecord` added at `tests/mcp_servers/shell/test_shell_server_endpoints.py:227-351`; nothing was moved, because the file had no raw-value assertion. 15 passed (11 before this cycle). The plan row 5 emission file is not created by this cycle and is run at batch close. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff format and check, mypy (`--no-namespace-packages scripts/ tests/eventbus tools`, 726 source files), bandit -ll, radon, lint-imports (10 kept), and `tools/run_validation_gates.py` fast mode all pass. The coverage gate is not run in this cycle: the file is coverage-omitted and the paired plan row 4 has not run, so the batch single run reads the redaction module at batch close. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | N/A - documentation of the shell kind and the failure outcome is plan rows 10 and 11, which run as their own procedures. |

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
