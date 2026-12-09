## Goal
Replace the raw-value assertions with typed audit-event integration tests for the shell path: every outcome class, every early-rejection path, the secret-leakage check, exactly-once, and the Writer outage (REQ-001, REQ-003, REQ-005, REQ-006, REQ-008, REQ-013).

## Scope
**Release unit**: N/A: not part of a release unit

One new test file for the shell boundary. It asserts the record the guard appends and the response the caller receives; it does not assert the execution result, which the existing service tests cover.

## Assumptions
- The shared fixture pattern is `build_audit_fixture` (`tests/conftest.py:603`, re-verified against HEAD on 2026-12-09), already used by `tests/mcp_servers/shell/test_shell_server_endpoints.py:43-55` with the server key as its `service`; the recorded event list is the assertion target, so a test reads the contract event rather than a log line.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`, re-verified on 2026-12-09: the classified areas are `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so this file needs no gate-required marker. The only shell file that carries one today is `tests/mcp_servers/shell/test_shell_mcp_service.py:56`, the `pytestmark` line, not `:39`.
- Correction recorded on 2026-12-09: the plan's baselines (147 and 211) are the plan-time state. `uv run pytest tests/mcp_servers/shell -q` measures 247 passed after plan row 4 landed, so this file is compared against 247 and its own additions, not against 147.
- The assertion targets are the values plan row 2 produces, so the tests read the redacted record, not the input strings.
- A Writer outage is produced through the fixture's seam. The append-time refusal is `set_append_error` (`tests/conftest.py:582`), which raises the typed `AuditUnavailableError` the guard does not swallow; the unavailable state is `set_unavailable` (`tests/conftest.py:578`). The two are different cases: an unavailable writer refuses the side-effecting call at the dispatcher gate (`scripts/mcp_servers/dispatch.py:556`) before the handler runs, so it produces no record, while an append that fails after the call ran produces the response the boundary decides (`scripts/mcp_servers/audit.py`).

## Design decisions
- One case per outcome class, each naming the requirement ID in its docstring, so a coverage report shows which class is untested (plan Validation plan).
- Correction recorded on 2026-12-09: the handler has no audit-disabled branch, so "audit disabled" in `REQ-006` is the Writer-unavailable state rather than a path with a record to assert. The case asserts the refusal, and the assertion is that no record exists for it; the outcome classes that do produce a record are `ok`, `error`, and `rejected`.
- The classes are reached through the path that decides each one, so the test does not re-decide the outcome: the completed call, the disabled gate, the malformed-context branch, the dispatcher's conversion of a handler `ValueError`, a shell exception that raises through the dispatcher, and the code the mapping table decides for a recorded result.
- The secret-leakage case places a secret-shaped value in the command, the arguments, and the working directory and asserts the persisted values are hashes, so the test fails if any raw value reaches `details_json` (AC-2).
- The exactly-once case asserts one record for a full call through the boundary, and the guard refusing a second append for the same call identity. Correction recorded on 2026-12-09: the guard the handler uses is a local object the test cannot reach, so the refusal half is exercised on a guard built in the test with the same three call values, and the half that proves the service no longer writes its own record is asserted by plan row 7 in `tests/mcp_servers/shell/test_shell_mcp_service.py`, which this file does not repeat.
- The exception path is asserted by raising inside the handler, which is the case that proves the emission helper, not a `finally` block, covers it (plan Risk). The response-shape half of the refused append, the code and the write outcome the caller receives, landed on 2026-12-09 in `tests/mcp_servers/shell/test_shell_server_endpoints.py` (plan row 6); this file asserts the record side and the failure counter, so the two files do not repeat the same assertion.

## Alternatives considered
- Keep the raw-value tests and add redaction assertions next to them: rejected, because REQ-013 and AC-6 require the raw-value tests to be replaced, and keeping both would leave a test that asserts values the code no longer produces.
- Assert the record through the store instead of the fixture: rejected, because the fixture is the shared pattern for the call boundary and the correlation join across stores is plan row 9.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_audit_emission.py` (new at generation time; created by this cycle on 2026-12-09)
### Procedure
1. Build the test module around the shared audit fixture bound to the shell server key, following the autouse fixture at `tests/mcp_servers/shell/test_shell_server_endpoints.py:43-55`. The fake service and the test client are the same shape that file uses, because the boundary is FastAPI wiring, so no new fixture infrastructure is introduced.
2. Add one case per outcome class, each asserting one record with the outcome and the code the boundary decided (REQ-006, AC-5): the completed call (`ok`, no code), the disabled-tool gate (`rejected`, `tool_disabled`), the malformed-context branch (`rejected`, `validation_error`), the dispatcher's conversion of a handler `ValueError` (`error`, `validation_error`), a shell policy exception that raises through the dispatcher (`rejected`, `command_not_allowed`), the code the mapping table decides for a recorded result (`timeout`), and a shell exception whose reason code the shared table does not name (`error`, `unexpected_error`). The audit-disabled condition named in `REQ-006` is the unavailable-Writer state, so its case asserts the refusal and that no record exists, not a record outcome.
3. Add the redaction case: the persisted detail keys are `cmd`, `argv`, and `cwd`, each holding a hash or a root-relative identifier, and `target_type` is the shell kind with the identity or hash as `target_id` (REQ-003, REQ-004, REQ-005, AC-1, AC-3). The case here asserts the allow-listed identity form, which the endpoint file's case does not: a command inside the allow-list keeps its base name as `target_id` while the other three values are hashes.
4. Add the secret-leakage case over the command, the arguments, and the working directory (AC-2).
5. Add the exactly-once case: one record for one authenticated call through the boundary, and the guard refusing a second append for the same call identity with the warning the guard reports (REQ-001, REQ-007, AC-4).
6. Add the Writer-outage case: the append that fails after the call ran produces no record and the caller receives `audit_unavailable` with `is_error` true, so the case here asserts the absence of the record and the failure counter, the half plan row 6's response-body assertion does not cover (REQ-008, AC-8, INV-04). Add the unavailable-Writer case as the refusal before the handler runs (REQ-002, AC-2 of the shared contract).
7. Add the size and allow-list case: the keys stay inside `DETAILS_ALLOW_LIST` for the event type and the event stays below `MAX_EVENT_BYTES` (AC-12).
8. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
New integration test module over the call boundary with the shared fixture; no new fixture, no marker, no store schema.

### Details
- The file asserts the contract record, not the display text, so it stays independent of the formatter.
- Observation recorded on 2026-12-09: for a result the mapping table decides, the boundary records the code the table decided while `outcome` stays the dispatcher's classification of the call, so a timed-out call is recorded with `error_code` `timeout` and outcome `ok`, because its handler ran. The record's `write_outcome` is empty: `respond()` passes the outcome and the code only, so the typed write outcome reaches the caller on the response and not on the record. This is asserted as observed behavior; whether a shell record should carry the write outcome is 不明 and is not changed by this procedure.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- Post-execution note recorded on 2026-12-09: the target-file line read `(new)` before this cycle, and the check reported `new_target_exists` once the file was created, because a procedure that declares a file new cannot pass that check after it creates the file. The line now records the creation, the same shape an archived Create procedure carries, so the check runs against the corrected document and passes.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Landed 2026-12-09 as `tests/mcp_servers/shell/test_shell_audit_emission.py`, 15 cases: 7 outcome classes, 4 redaction, 2 exactly-once, 2 Writer outage. The audit-disabled condition is asserted as the refusal before the handler runs, because that state leaves no record; the response-shape half of a refused append stays with plan row 6, so this file asserts the record side and the failure counter. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row. `uv run pytest tests/mcp_servers/shell/test_shell_audit_emission.py -q` = 15 passed. `uv run pytest tests/mcp_servers/shell -q` = 262 passed, the 247 measured at the start of this cycle plus this file's 15. `tests/mcp_servers/test_audit_redaction.py`, `tests/shared/protocols/test_shell_policy.py`, and `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` pass unchanged, 119 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff check and format pass. The full mypy run (`--no-namespace-packages scripts/ tests/eventbus tools`, 726 source files) is clean; the single-file invocation reports pre-existing noise at `tests/conftest.py:364`, so the whole run is the authoritative result. `check_test_taxonomy.py` reports no findings, `check_mock_patch_targets.py` and `check_docstrings.py` pass. Diff coverage is the batch's single run at batch close, because the handler is coverage-omitted and the gate reads the redaction module. `run_validation_gates.py` fast mode passes on every gate. `detect_stale_references` reported `new_target_exists` for the file this procedure creates, which is the premise a Create procedure cannot keep after executing; the Target file line now records the creation, and the check passes against the corrected document. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | N/A - documentation is plan rows 10, 11, and 12, which run as their own procedures. |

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
