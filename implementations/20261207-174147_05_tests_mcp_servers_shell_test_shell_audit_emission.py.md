## Goal
Replace the raw-value assertions with typed audit-event integration tests for the shell path: every outcome class, every early-rejection path, the secret-leakage check, exactly-once, and the Writer outage (REQ-001, REQ-003, REQ-005, REQ-006, REQ-008, REQ-013).

## Scope
**Release unit**: N/A: not part of a release unit

One new test file for the shell boundary. It asserts the record the guard appends and the response the caller receives; it does not assert the execution result, which the existing service tests cover.

## Assumptions
- The shared fixture pattern is `build_audit_fixture` (`tests/conftest.py:588`), already used by `tests/mcp_servers/shell/test_shell_server_endpoints.py:35-47` with the server key as its `service`; the recorded event list is the assertion target, so a test reads the contract event rather than a log line.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so this file needs no gate-required marker; `tests/mcp_servers/shell/test_shell_mcp_service.py:39` is the only shell file that carries one today.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed, and shell plus `tests/audit_store/test_events.py` plus `tests/mcp_servers/test_audit_redaction.py` = 211 passed. New cases add to these counts.
- The assertion targets are the values plan row 2 produces, so the tests read the redacted record, not the input strings.
- A Writer outage is produced through the fixture's unavailable client, which raises the typed `AuditUnavailableError` the guard does not swallow (`scripts/mcp_servers/audit.py`, `scripts/audit_store/client.py`).

## Design decisions
- One case per outcome class, each naming the requirement ID in its docstring, so a coverage report shows which class is untested (plan Validation plan).
- The secret-leakage case places a secret-shaped value in the command, the arguments, and the working directory and asserts the persisted values are hashes, so the test fails if any raw value reaches `details_json` (AC-2).
- The exactly-once case asserts one record for a full call and that a second append attempt is refused by the guard, which is the assertion that proves the service no longer writes its own record (AC-4, AC-6).
- The exception path is asserted by raising inside the handler, which is the case that proves the emission helper, not a `finally` block, covers it (plan Risk).

## Alternatives considered
- Keep the raw-value tests and add redaction assertions next to them: rejected, because REQ-013 and AC-6 require the raw-value tests to be replaced, and keeping both would leave a test that asserts values the code no longer produces.
- Assert the record through the store instead of the fixture: rejected, because the fixture is the shared pattern for the call boundary and the correlation join across stores is plan row 9.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_audit_emission.py` (new)
### Procedure
1. Build the test module around the shared audit fixture bound to the shell server key, following `tests/mcp_servers/shell/test_shell_server_endpoints.py:35-47`.
2. Add one case per outcome class: audit disabled, malformed context, validation, authorization, timeout, and unexpected error, each asserting one record with the outcome and the code the boundary decided (REQ-006, AC-5).
3. Add the redaction case: the persisted detail keys are `cmd`, `argv`, and `cwd`, each holding a hash or a root-relative identifier, and `target_type` is the shell kind with the identity or hash as `target_id` (REQ-003, REQ-004, REQ-005, AC-1, AC-3).
4. Add the secret-leakage case over the command, the arguments, and the working directory (AC-2).
5. Add the exactly-once case for one authenticated call and a refused second append (REQ-001, REQ-007, AC-4).
6. Add the Writer-outage case: the response carries `audit_unavailable` with `is_error` true and the record's outcome is not a plain success (REQ-008, AC-8).
7. Add the size and allow-list case: the keys stay inside `DETAILS_ALLOW_LIST` for the event type and the event stays below `MAX_EVENT_BYTES` (AC-12).
8. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
New integration test module over the call boundary with the shared fixture; no new fixture, no marker, no store schema.

### Details
- The file asserts the contract record, not the display text, so it stays independent of the formatter.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 2; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- `tests/mcp_servers/test_audit_redaction.py` must keep passing unchanged; this file tests the shell caller, not the shared helper.
- The file depends on plan rows 1, 2, and 3 landing in plan order: the registry member, the redaction module, and the handler.
- The count for `tests/mcp_servers/shell` may drop only by the tests plan row 4 removes.

## Security considerations
- The secret-leakage case is the control that keeps a credential out of a persisted record (AC-2); it is the test that would fail if a raw value reached `details_json`.

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_audit_emission.py`, `uv run mypy tests/mcp_servers/shell/test_shell_audit_emission.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_audit_emission.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run pytest --cov` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`, which reads the redaction module because the handler is coverage-omitted.
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Each outcome class and each early-rejection path produces one asserted record, the persisted values are hashes, exactly one record exists per call, and the Writer outage reaches the caller as `audit_unavailable` (REQ-001, REQ-003, REQ-005, REQ-006, REQ-008, REQ-013, AC-1, AC-2, AC-4, AC-5, AC-8, AC-13).

## Out of Scope
- The cross-store join with the Agent record and the dedup row (plan row 9).
- The endpoint response-shape assertions that stay in `tests/mcp_servers/shell/test_shell_server_endpoints.py` (plan row 6).
- The raw-value tests that plan row 4 removes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | New test file; depends on plan rows 1, 2, and 3. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Diff coverage reads the redaction module, not the handler. |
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
- **Requirement ID**: REQ-001, REQ-003, REQ-005, REQ-006, REQ-008, REQ-013
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `tests/mcp_servers/shell/test_shell_audit_emission.py`
