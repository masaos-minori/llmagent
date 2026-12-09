## Goal
Remove the shell service's own audit record so the call boundary owns the single emission, and remove the attribute only that path used (REQ-007, REQ-012).

## Scope
**Release unit**: single shell emission

Deletion only: one private method, its call site, one attribute assignment, and the imports that become unused. The handler that emits is plan row 3.

## Assumptions
- The second writer is `_write_audit_log()` at `scripts/mcp_servers/shell/shell_service.py:442-495` (re-verified against HEAD on 2026-12-09), called from `run_command()` at `:581-583`; it is the record that stores raw values (`cmd`, `argv`, `cwd`, `uid`, `exit`, `elapsed`, `truncated` at `:480-488`).
- The call site's value is not discarded: `reported` is passed to `_build_run_response()` at `:588`, so the deletion has to forward `map_process_result(record)` in its place rather than only remove a line, and the response contract the tests pin stays the same.
- `self._audit_log_path` is assigned at `scripts/mcp_servers/shell/shell_service.py:301` from `policy.audit_log_path` and is read only by the deleted path and by the tests this row removes (plan Background, REQ-012).
- The policy field `audit_log_path` itself stays in the configuration layer until the final cutover (plan Out-of-Scope, UNK-01), so `scripts/shared/protocols/shell.py` and `tests/shared/protocols/test_shell_policy.py` are not touched here.
- `os` stays imported: it is still used at `:294`, `:337`, `:362`, and `:426` (the use at `:484` is inside the deleted path), so no unused-import finding appears after the deletion (plan Validation plan). `logging` stays for the module logger at `:74`, `time` for `:573` and `:577`, `_json_dumps` for `:616`, `Path` for `:296`, and `dataclass` for the module's data types. `dataclasses.replace` becomes unused because its only use was the audit-failure return inside the deleted method. `pwd` is not imported in this module at all, so there is nothing to keep.
- The imports that become unused are `append_event`, `build_event`, `count_and_report`, and `path_identifier` from `scripts/mcp_servers/audit.py` (`scripts/mcp_servers/shell/shell_service.py:38-43`, the whole block: each name is read only inside the deleted method, including `path_identifier` at `:475`), `AuditUnavailableError` from `scripts/audit_store/client.py` (`:29`), `audit_client` from `scripts/mcp_servers/dispatch.py` (`:47`, the other two names in that block stay), and `AUDIT_PERSIST_FAILED` from `scripts/mcp_servers/shell/shell_error_codes.py` (`:50`). The constant itself is not deleted: the mapping table row and the closed-subset assertion still read it.
- `_cwd_allowed_dirs` at `:296` stays, because the authorization path still reads it at `:431`.

## Design decisions
- Deletion, not redirection: the service does not call the redaction module or build a record, because the plan states the call boundary owns the single emission and exactly-once is enforced by the guard, not by coordination between two writers.
- The execution facts the boundary cannot observe (`uid`, `exit`, `elapsed`, `truncated`) leave the record with the deleted writer; they are expressed by the typed terminal outcome and the stable code from the archived plan, so no replacement detail keys are added here (plan Assumptions, AC-6).
- The configuration key is left alone: an unread key is recorded as an inconsistency until the cutover, and this row does not read, validate, or remove it.

## Alternatives considered
- Keep the writer as a helper that produces detail values for the boundary: rejected, because the plan states the shell service no longer appends a record (REQ-007), and a helper that builds the record shape would duplicate the redaction module's responsibility.
- Remove `audit_log_path` from the policy object as well: rejected, because the final cutover owns that deletion, and `tests/shared/protocols/test_shell_policy.py` and `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` pin the field (REQ-012).

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`
### Procedure
1. Delete `_write_audit_log()` (`scripts/mcp_servers/shell/shell_service.py:442-495`) and its call site in `run_command()` (`:581-583`), forwarding `map_process_result(record)` to `_build_run_response()` in its place, so the execution path's return values are unchanged (REQ-007, AC-6).
2. Delete the `self._audit_log_path` assignment at `:301` so the shell execution path reads no audit path (REQ-012, AC-7); keep the policy field and the configuration key.
3. Remove the import names that become unused, listed in Assumptions, and keep `os`, `logging`, `time`, `_json_dumps`, and `Path`, which other paths still use (plan Validation plan). In the companion test file the `AuditUnavailableError` import at `tests/mcp_servers/shell/test_shell_mcp_service.py:26` becomes unused with the deleted classes and is removed with them.
4. Confirm no remaining caller of the deleted method with `uv run vulture scripts/mcp_servers/shell --min-confidence 80`, and that no shell code path appends a record outside the call-boundary emission (AC-6).

### Method
Single-file deletion: one private method, one call site (rewired to the mapping result), one attribute, eight import names in the module and one in the companion test file. No behavior change on the execution path.

### Details
- The execution path keeps its return contract: the process, the bounded output, the timeout flag, and the truncation flag are unchanged, so the typed mapping from the archived plan still reads the same evidence.
- After the deletion the module decides no audit code of its own. `audit_persist_failed` keeps its vocabulary membership and its `CODE_OUTCOME` row but has no producer in this module: the code a refused append produces is the call boundary's `audit_unavailable` (plan row 3). Plan row 12 states which condition each of the two codes answers, and that statement must not read as if the shell service still emits the code (plan Blocker Log row 1, resolved 2026-12-09).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- Post-execution note recorded on 2026-12-09: `tools/detect_stale_references.py` reports `TestWriteAuditLog`, `TestRunCommandAuditLog`, and `_audit_log_path` as missing when it runs after the deletion. These are the constructs this procedure removes, not stale claims; the check against the corrected document passed before implementation. The tool has no marker for a construct the document deletes, so this document cannot pass the check after execution, the same shape an archived deletion procedure shows.

### Companion test files
- `tests/mcp_servers/shell/test_shell_mcp_service.py` (Plan row 7)
  - Verified against HEAD on 2026-12-09: delete `TestWriteAuditLog` (`tests/mcp_servers/shell/test_shell_mcp_service.py:436-536`, five tests) and `TestRunCommandAuditLog` (`:541-574`, one test, including its section comment at `:540`), the classes that assert raw detail values and the deleted writer, including the case that patches the module's `audit_client` seam at `:483-488` and `:508-513`; keep the execution-path tests that assert the result contract, and let the typed audit assertions live in plan row 5 (REQ-007, REQ-013, AC-6, AC-13).
  - The audit-failure assertion inside the deleted classes (`:500-520`, the code and the write outcome through `run_command`) has no surviving target in this file: the boundary is the place the failure is visible, so that assertion belongs to plan row 5 and to the endpoint case plan row 6 added on 2026-12-09.
  - Correction recorded on 2026-12-09: this file has no assertion that reads `_audit_log_path`, so the deleted attribute assignment removes no assertion target; the classes are deleted for the raw detail values and the writer call, not for an attribute assertion.
  - Correction recorded on 2026-12-09 during implementation: three tests outside the two deleted classes assert the record the deleted writer produced, so they fail once the writer is gone, and each is corrected here.
    - `TestRunCommandRegression` keeps its response-semantics assertions; the single raw-value audit assertion is replaced by the assertion that the service appends no record, which is AC-6's test target for plan row 7, and the test is renamed `test_legitimate_run_command_succeeds_and_the_service_appends_no_record` so its name matches what it asserts. The class docstring no longer claims the service writes a record.
    - `TestSingleNormalizedPlan` case `test_preview_audit_and_execution_read_the_same_plan`: the audit-stage block asserts raw detail values (`cmd`, `argv`, `cwd`), which this row removes, so the block and the fixture parameter are removed and the case is renamed `test_preview_and_execution_read_the_same_plan`. The equality `cmd == argv` cannot survive redaction because the two values are hashes of different strings, so no equivalent assertion remains; the redacted record is asserted by plan row 5.
    - `TestSingleNormalizedPlan` case `test_audit_identity_is_the_plan_identity_not_the_server_process` called the deleted writer and asserted the raw `uid` detail value, which the redaction module (plan row 2) does not produce, so the writer call and the detail assertions are removed; the plan-identity assertion, that the identity comes from the fake passwd entry and not from the server process, stays, and the case is renamed `test_plan_identity_is_the_execution_identity_not_the_server_process`.
  - The test helper `_make_record()` had no caller after the deletion and is removed with the classes that called it. The import names that become unused with the deleted classes and the helper are `carry_value` and `shell_outcome_mapping as mapping`, plus `ShellProcessResult` and `ShellTerminationKind` from `mcp_servers.shell.shell_models`; `AuditUnavailableError` is removed as recorded above, and the surviving names stay. The module docstring's bullet that named the audit identity now points to the file plan row 5 creates.
  - Docstring correction: `run_command()` step 6 claimed this path writes the audit record; it now states that the record is the call boundary's single emission (REQ-007, AC-6). `_build_execution_plan()` named an audit stage inside this module, which no longer exists, so the sentence names the record the boundary emits from the plan instead (REQ-001, REQ-005, REQ-007).
  - Validation: `uv run pytest tests/mcp_servers/shell -q`; the count measured on 2026-12-09 before this cycle is 253 passed, so the expected count after the deletion is 247 (253 minus the six removed tests). `tests/mcp_servers/shell/test_shell_mcp_service.py` itself measures 60 passed before and 54 after.

## Compatibility considerations
- `tests/shared/protocols/test_shell_policy.py` pins the retained `audit_log_path` field and must keep passing (REQ-012).
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` builds `ShellPolicy` and `ShellConfig` with `audit_log_path`; it must keep passing (REQ-012).
- `tests/mcp_servers/test_audit_redaction.py` must keep passing unchanged.
- The release unit with plan row 3: the exactly-once test fails while the service still appends, so the two rows are validated together.

## Security considerations
- Removing the raw-value writer removes the path that stored command text, argument values, and absolute working directories (AC-1, AC-6).

## Rollback considerations
N/A: restore the deleted method, call site, attribute, and imports; the release unit with plan row 3 must roll back together.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service.py`, `uv run mypy scripts/mcp_servers/shell/shell_service.py`.
- `uv run vulture scripts/mcp_servers/shell --min-confidence 80` (no unused-import finding).
- `uv run pytest tests/mcp_servers/shell -q`, `uv run pytest tests/shared/protocols/test_shell_policy.py -q`, `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q`.
- `uv run lint-imports` (10 kept contracts; the module loses imports only).
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No shell code path appends a record outside the call-boundary emission, no shell test asserts raw detail values, and `audit_log_path` is present in the configuration but not read by the execution path (REQ-007, REQ-012, AC-6, AC-7, AC-13).

## Out of Scope
- The single emission and the redacted values (plan rows 2 and 3).
- The deletion of the configuration key, which belongs to the final cutover.
- The typed outcome and code vocabulary, which the archived plan defines.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Landed 2026-12-09. `_write_audit_log()` and its call site are removed and the call site forwards `map_process_result(record)` to `_build_run_response()`; the `_audit_log_path` assignment is removed while the policy field and the configuration key stay; the unused import names and the `_make_record()` helper are removed; the two docstrings that described the removed writer are corrected. `grep` over `scripts/mcp_servers/shell/` shows no append call outside the call boundary in `shell_server.py`, which is AC-6. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Companion plan row 7. `TestWriteAuditLog` and `TestRunCommandAuditLog` deleted; three tests outside those classes asserted the record the deleted writer produced and are corrected as recorded in the Companion section. `tests/mcp_servers/shell/test_shell_mcp_service.py` measures 54 passed (60 before this cycle); `tests/mcp_servers/shell` measures 247, the expected 253 minus the six removed tests. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff format and check pass; mypy (`--no-namespace-packages scripts/ tests/eventbus tools`, 726 source files) clean; bandit `-ll` reports nothing on this module; radon reports only the pre-existing `_validate_arg_shape` D(22), present at HEAD; `lint-imports` 10 kept (the module loses imports only); `vulture scripts/mcp_servers/shell --min-confidence 80` reports nothing; `run_validation_gates.py` fast mode passes on every gate except `detect_stale_references`, whose three findings are the constructs this procedure deletes (see Details). `tests/shared/protocols/test_shell_policy.py` and `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` pass unchanged, 78 passed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | N/A - documentation of the shell audit section and the failure outcome is plan rows 10 and 11, which run as their own procedures. The stale `shell_audit.log` claims in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` are that row's work, not this cycle's. |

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
- **Requirement ID**: REQ-007, REQ-012
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`
