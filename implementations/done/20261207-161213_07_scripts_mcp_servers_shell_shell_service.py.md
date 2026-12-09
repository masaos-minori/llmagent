## Goal
Make the service consume the runner's typed process result through the mapping, so the audit record reports the derived outcome and code instead of `ok`, the handler returns the text-plus-outcome pair, and the duplicated kill path is gone (REQ-004, REQ-006, REQ-008, REQ-011, REQ-013).

## Scope
**Release unit**: Outcome vocabulary and mapping
One service module. It reads the mapping; it does not decide an outcome or a code on its own.

## Assumptions
- `_write_audit_log` is `scripts/mcp_servers/shell/shell_service.py:433-480`.
- The writer always reports `outcome="ok"` today at `scripts/mcp_servers/shell/shell_service.py:466`; the rule is stated in its docstring at line 447, and it passes no error code.
- `build_event` already accepts `outcome` and `error_code` (`scripts/mcp_servers/audit.py:171-186`), so this row supplies values rather than adding parameters.
- `fmt_run_command` returns plain text (`scripts/mcp_servers/shell/shell_service.py:582-599`).
- The dispatcher reads plain text as "no classified outcome" (`scripts/mcp_servers/dispatch.py:287-289`), so this row uses the pair form that already exists. Step 3b (2026-12-08): row 10 landed first and defines the typed handler result (`HandlerExecutionResult`, `scripts/mcp_servers/dispatch.py:69-82`, `HandlerResult` union at `:84`), so this row returns that typed result; the pair form is still accepted by the dispatcher, and the pins that return plain text are unaffected.
- Step 3b (2026-12-08, plan amendment row 5): the mapped values the handler reads travel on `ShellRunResponse` as `code`, `write_outcome`, and `side_effect_applied` with the empty and `False` defaults, and `truncated` is read from the process record, which the runner now records. `ShellRunResponse` is internal to the service and never serialized in an HTTP response body, so the added fields are pin-safe.
- `_kill_timed_out_process` is a wrapper that delegates to the runner's public unconditional kill method (`scripts/mcp_servers/shell/shell_service.py:482-484`); the wrapper is removed as the runner's policy-aware path becomes the only kill path (REQ-013), which is row 6.
- `_resolve_exit_code` returns `-1` when no exit code exists (`scripts/mcp_servers/shell/shell_service.py:506-509`, the value at line 508); that value is display evidence, not the termination kind, so the record's kind is what the audit record reports.
- The audit append failure stays best-effort and is never propagated (`scripts/mcp_servers/shell/shell_service.py:454-457`).
- audit_persist_failed is the code for that state, and it does not change the response the caller receives.
- `tests/mcp_servers/shell/test_shell_mcp_service.py` is the test row shared by rows 5 and 7 and carries its own design decisions, so it is covered by its own document (Plan row 21) rather than as a companion here.

## Design decisions
- The service reads the mapping's result and forwards it; the outcome decision is not repeated here (REQ-006).
- The handler returns the text-plus-outcome pair, and the display text keeps the shape the tests pin (`tests/mcp_servers/shell/test_shell_mcp_service.py:868-884` asserts the plain-text format), so the pair is added without changing the text, and the code travels through the carrier, not through the text (REQ-004).
- The audit record's outcome comes from the shared derivation rule (REQ-011), so a completed failure no longer records ok, and the docstring rule that states the fixed value is rewritten to the derived rule.
- `side_effect_applied` follows the mapping's spawn evidence (REQ-008), so a dry-run preview and a pre-spawn denial cannot report an applied write.
- The details_json keys the test asserts (cmd, argv, cwd, uid, exit, elapsed, truncated) are unchanged.
- The pin that asserts those keys is `tests/mcp_servers/shell/test_shell_mcp_service.py:412-421`.
- The outcome and code are contract fields, not detail keys, so DETAILS_ALLOW_LIST does not change.

## Alternatives considered
- Keep `outcome="ok"` for the completion record and report the failure only in `error_code`: rejected, because REQ-011 defines one derivation rule used by both writers, and a completed shell failure recorded as `ok` is the wrong state the Plan's Reason for Change names.
- Derive the outcome inside the service from `timed_out` and `exit_code`: rejected, because that would create a second decision point beside row 4's mapping.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`
### Procedure
1. Consume the runner's typed process record through `run_subprocess` (`scripts/mcp_servers/shell/shell_service.py:486-499`) and pass it to the mapping (row 4) (REQ-006).
2. Replace the wrapper `_kill_timed_out_process` (`scripts/mcp_servers/shell/shell_service.py:482-484`) with the runner's policy-aware kill path (REQ-013).
3. In `_write_audit_log` (`scripts/mcp_servers/shell/shell_service.py:433-480`), report the derived audit outcome and the stable code instead of the fixed `outcome="ok"`, and update the docstring rule at line 447 to the derived rule.
4. Return the typed handler result from `fmt_run_command` (`scripts/mcp_servers/shell/shell_service.py:594-625`) without changing the formatted text the tests pin: text plus the outcome, the code, and the execution evidence the mapping decided (Step 3b 2026-12-08; the pair form `scripts/mcp_servers/dispatch.py:285-293` stays accepted, and the pins at `tests/mcp_servers/shell/test_shell_mcp_service.py:868-884` return plain text). The dry-run preview returns the typed result with no outcome and no evidence, because nothing spawned (REQ-008).
5. Report audit_persist_failed as the code when the append is refused (`scripts/mcp_servers/shell/shell_service.py:477-480`), keeping the failure best-effort and unpropagated.

### Method
Call-site change plus one docstring rule statement; no new data structure, no new module.

### Details
- The blast radius of the handler return-shape change is the shell dispatch table and the pair normalization at `scripts/mcp_servers/dispatch.py:285-293`; both are in this Plan (row 10) and the same release unit.
- The audit-client fixture pin is `tests/mcp_servers/shell/test_shell_mcp_service.py:52-57`.
- The existing record test asserts `details_json` keys only today (`tests/mcp_servers/shell/test_shell_mcp_service.py:340-356`), so the new outcome and code assertions are added to it.
- The service does not import the Agent layer: the derivation helper is read through the shell mapping module, keeping `mcp_servers must not import from agent` (10 kept contracts).

### Companion test files
N/A: the plan's test row 21 for `tests/mcp_servers/shell/test_shell_mcp_service.py` carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_mcp_service.py:868-884` pins the plain-text handler result; the pair form must keep that text identical.
- The endpoint tests assert `is_error` for a tool error (`tests/mcp_servers/shell/test_shell_server_endpoints.py:130-136`); those assertions stay valid, and the code assertion is added by row 22.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- The audit record is the safety evidence for a tool whose commands cannot be replayed, so a wrong outcome (`ok` for a partial write) is the failure this row closes (Reason for Change, AC-3).

## Rollback considerations
N/A: revert the commit; the service reads rows 4, 5, and 6, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service.py`, `uv run mypy scripts/mcp_servers/shell/shell_service.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The service consumes the typed result through the mapping, the audit record reports the derived outcome and code, the handler returns the text-plus-outcome pair with unchanged display text, and the duplicate kill wrapper is gone (REQ-004, REQ-006, REQ-008, REQ-011, REQ-013, AC-1, AC-3, AC-5, AC-6, AC-11).

## Out of Scope
- The mapping itself (row 4) and the runner that produces the record (row 6).
- The response model and the transport parser (rows 9, 14).
- The audit intent and completion event shapes, which belong to shellmcp003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-180000 | 20261208-183000 | Step 3b recorded before implementation: the plan amendment rows 5 and 7 (owner decisions 2026-12-08) put the mapped values the handler reads on ShellRunResponse as code, write_outcome, and side_effect_applied with the empty and False defaults, and truncated is read from the process record the runner records, so the eight run_command pins stay. The handler returns the typed result row 10 defines (HandlerExecutionResult at dispatch.py:69-82, HandlerResult union at :84) rather than the pair, because row 10 landed first. Implemented: run_subprocess consumed as a record at shell_service.py:497-520 with max_output_bytes passed, _resolve_exit_code reads the record at 522-525, _build_run_response at 527-550, _write_audit_log at 442-496 reports the derived audit outcome and code and reports AUDIT_PERSIST_FAILED through map_process_result on a refused append, the duplicate kill wrapper is gone, fmt_run_command returns the typed result at 594-625 with the pinned display text unchanged, get_dispatch_table is annotated HandlerResult at 643-650, and the unused asyncio import was removed. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Plan row 21 has its own procedure document, which is the file that asserts this row's behaviors. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-180000 | 20261208-233000 | Re-run 2026-12-08 after procedure 21 landed: tests/mcp_servers/shell passes 242 tests with 6 integration cases deselected, so the 17 pins that blocked this step are replaced and no pin asserts the pre-execution shape. The validations recorded before the implementation still pass on re-run: ruff format --check and ruff check on scripts/ and tests/, mypy clean on 721 source files, check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table_check, run_validation_gates, and import-linter 10 kept 0 broken. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is rows 29 and 30 of the Plan, which have their own procedure documents. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | `tests/mcp_servers/shell/test_shell_mcp_service.py` fails at 17 pins that assert the pre-execution shape this row changes (the `_write_audit_log` call shape and the bare `MagicMock` process mocks the incremental reader cannot await). Plan row 21 (procedure 21) owns those pins, so the step is re-run after procedure 21 lands. | Yes | 2026-12-08 |
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-004, REQ-006, REQ-008, REQ-011, REQ-013
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`
