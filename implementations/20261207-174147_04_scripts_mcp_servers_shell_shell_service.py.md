## Goal
Remove the shell service's own audit record so the call boundary owns the single emission, and remove the attribute only that path used (REQ-007, REQ-012).

## Scope
**Release unit**: single shell emission

Deletion only: one private method, its call site, one attribute assignment, and the imports that become unused. The handler that emits is plan row 3.

## Assumptions
- The second writer is `_write_audit_log()` at `scripts/mcp_servers/shell/shell_service.py:389-433`, called from `run_command()` at `:526`; it is the record that stores raw values (`cmd`, `argv`, `cwd`, `uid`, `exit`, `elapsed`, `truncated` at `:420-428`).
- `self._audit_log_path` is assigned at `scripts/mcp_servers/shell/shell_service.py:283` from `policy.audit_log_path` and is read only by the deleted path and by the tests this row removes (plan Background, REQ-012).
- The policy field `audit_log_path` itself stays in the configuration layer until the final cutover (plan Out-of-Scope, UNK-01), so `scripts/shared/protocols/shell.py` and `tests/shared/protocols/test_shell_policy.py` are not touched here.
- `os` stays imported: it is still used at `:276`, `:293`, `:341`, and `:509`, so no unused-import finding appears after the deletion (plan Validation plan).
- The imports that become unused are `append_event`, `build_event`, `count_and_report`, and `path_identifier` from `scripts/mcp_servers/audit.py` (`scripts/mcp_servers/shell/shell_service.py:36-41`), `AuditUnavailableError` from `scripts/audit_store/client.py` (`:32`), and `audit_client` from `scripts/mcp_servers/dispatch.py` (`:42`); each is referenced only by the import line and the deleted method.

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
1. Delete `_write_audit_log()` (`scripts/mcp_servers/shell/shell_service.py:389-433`) and its call site in `run_command()` (`:526-533`), leaving the execution path's return values unchanged (REQ-007, AC-6).
2. Delete the `self._audit_log_path` assignment at `:283` so the shell execution path reads no audit path (REQ-012, AC-7); keep the policy field and the configuration key.
3. Remove the import lines that become unused, listed in Assumptions, and keep `os`, `logging`, `time`, and `pwd`, which other paths still use (plan Validation plan).
4. Confirm no remaining caller of the deleted method with `uv run vulture scripts/mcp_servers/shell --min-confidence 80`, and that no shell code path appends a record outside the call-boundary emission (AC-6).

### Method
Single-file deletion: one private method, one call site, one attribute, six import names. No behavior change on the execution path.

### Details
- The execution path keeps its return contract: the process, the bounded output, the timeout flag, and the truncation flag are unchanged, so the typed mapping from the archived plan still reads the same evidence.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
- `tests/mcp_servers/shell/test_shell_mcp_service.py` (Plan row 7)
  - Procedure: delete `TestWriteAuditLog` (`tests/mcp_servers/shell/test_shell_mcp_service.py:311-347`) and `TestRunCommandAuditLog` (`:353-380`), the classes that assert raw detail values and the deleted writer, including the case that sets `svc._audit_log_path` at `:335`; keep the execution-path tests that assert the result contract, and let the typed audit assertions live in plan row 5 (REQ-007, REQ-013, AC-6, AC-13).
  - Validation: `uv run pytest tests/mcp_servers/shell -q`; the baseline is 147 passed, so the count may drop only by the removed tests.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Release unit with plan row 3. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion plan row 7. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Baseline 147 passed for `tests/mcp_servers/shell`. |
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
- **Requirement ID**: REQ-007, REQ-012
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`
