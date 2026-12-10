## Goal
Make `scripts/mcp_servers/shell/shell_service.py` state the current contract in its docstrings, and stop passing the constructor argument that plan row 3 removes (REQ-001, REQ-002, REQ-006, REQ-007, REQ-012).

## Scope
**Release unit**: docstring baseline

Wording plus one argument removal at the construction site. No behavior, no contract field, and no policy is changed. Phase 2 writes the docstrings; the argument is removed in the same commit as row 3.

## Assumptions
- Plans shellmcp001 to shellmcp005 land before this row is executed (plan Assumptions, Phase 1 stop condition); if they have not landed, execution stops with a report instead of editing.
- Identifier inventory re-run at execution HEAD (`9639ff0d6`, the landed shellmcp005 commit): the plan-row citation the plan recorded is no longer in this file, and the markers present are the requirement and acceptance citations the five landed rows added across the stage docstrings and comments (15 lines). AC-2 applies to the files as they are, so the full strip is this row's scope. `UNK-01` in the preview docstring and the `ADR-014` statement stay, because neither is one of AC-2's four kinds.
- `tools/check_docstrings.py` requires the header form `scripts/<relpath>` plus an em-dash separator plus a description of at least 4 characters (`tools/check_docstrings.py`). The module's baseline entry `mcp_servers/shell/shell_service.py` (`empty description`) at `tools/check_docstrings_baseline.txt` becomes conforming after the rewrite, so the entry must move through the tool's update path in the same phase (row 12, REQ-008).
- Files that exist today in `scripts/mcp_servers/shell/` are `__init__.py`, `shell_audit_details.py`, `shell_error_codes.py`, `shell_execution_plan.py`, `shell_models.py`, `shell_outcome_mapping.py`, `shell_sandbox_contract.py`, `shell_server.py`, `shell_service.py`, `shell_service_static_helpers.py`, `shell_tools.py`, `subprocess_runner.py`. The layout statement named shell_mcp_models, shell_mcp_service, shell_mcp_server, and service_static_helpers.py, none of which is a repository path today, so it was stale at the recorded revision (REQ-002); the rewrite names only modules that exist today. The retired names are written here as prose, without backticks, so the stale checker does not read them as references.
- The duplicate kill wrapper the plan cites as this row's out-of-scope item was already removed by the landed shellmcp002 row, so nothing on that path remains to change.
- `self._max_timeout_sec` had a reader at the recorded revision, but that reader was the construction argument this row removes, so after the removal the assignment is the only reference to the attribute. It is kept, because AC-3 scopes the removal to the `SubprocessRunner` constructor parameter; `uv run vulture scripts/ --min-confidence 80` reports no finding for it (an unused instance attribute is below the confidence threshold). Reported to the owner as an observation, not changed here.
- Baseline measured at the recorded revision: `uv run python tools/check_docstrings.py` reports no new violations with 260 grandfathered entries, `uv run lint-imports` 10 kept 0 broken, `uv run pytest tests/mcp_servers/shell -q` 147 passed.

## Design decisions
- The docstring keeps the behavior facts and loses the provenance: the ADR-014 responsibility statement stays as a statement of ownership, since an ADR reference is not a plan row, requirement, or acceptance id (AC-2 lists those four kinds only).
- The layout statement names only modules that exist today and states the actual import direction, so it is verifiable by reading the file listing rather than by reading a plan.

## Alternatives considered
- Keep the split-layout block and rename the entry to `shell_service_static_helpers.py`: rejected, because the module is not split today, so a two-entry layout would still describe a structure that does not exist (REQ-002).
- Leave the construction call unchanged and keep the parameter: rejected, because `tools/check_docstrings.py` and the plan row both require the docstring rewrite, and the parameter is proven unused (REQ-007); keeping it would leave a call passing a value nothing reads.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`
### Procedure
1. Rewrite the module docstring header as `scripts/mcp_servers/shell/shell_service.py` followed by the separator and a one-line statement of the module responsibility, the form `tools/check_docstrings.py` accepts.
2. Replace the dependency-direction statement with the current import fact: this module is imported by `shell_server.py`, and it imports the plan builder, the models, the outcome mapping, the static helpers, and the subprocess runner; name only modules that exist today.
3. Replace the split-layout block, which names modules that do not exist, with the module boundary as it is now, and keep the ADR-014 ownership statement.
4. Strip the requirement and acceptance citations from the stage docstrings and comments so each states the behavior it governs: the identity gate at init, the plan builder call, the argument-contract delegation, the runner call and its kill path, the limit applier, the mapping forwarding, the call boundary's single audit emission, the `run_command` step that appends no audit record, and the preview wording. No audit-append docstring with the field-name list remains in this file; the audit-record fields are asserted by the emission tests, so this row keeps no field-name statement.
5. Remove `timeout_sec=self._max_timeout_sec,` from the construction call, in the same commit as row 3 and row 11.
### Method
Docstring and comment rewrite plus one argument removal at a construction site; no new symbol, no signature change beyond the argument row 3 removes.
### Details
- Caller-analysis note for the argument removal (REQ-006): the two construction sites are this call and `tests/mcp_servers/shell/test_subprocess_runner.py:29`; the parameter is never stored on the object, and the value used for the timeout comes from the per-call parameter, so no caller is left reading a removed value.
- The rewrite must not restate a policy the code does not implement; the fail-closed rules it names are the ones `validate_shell_security()` enforces.
- Retired names appear in this document as prose (service_static_helpers.py, shell_mcp_models) and are not live repository paths, so `tools/detect_stale_references.py` must not read them as references.
### Companion test files
N/A: this row is a production row and the plan names no companion for it; the shell test modules that read this file (plan rows 6 and 11) each carry their own document.

## Compatibility considerations
- Importers are unchanged (`scripts/mcp_servers/shell/shell_server.py:58`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py:94`, `tests/mcp_servers/shell/test_shell_mcp_service.py:28`, `tests/agent/test_security_audit_config_isolation.py:31`); only the construction call changes, and the layer test reads the import statement, not the docstring.
- The argument removal must land with row 3; applied alone the call passes an argument the constructor no longer accepts.
- `tests/tools/test_check_docstrings.py` reads the baseline file, so the baseline change is row 12's, not this row's.

## Security considerations
- No security behavior changes. The docstring states the allowlist, the working-directory rule, and the audit-append rule that the code already enforces, so the rewrite must not strengthen or weaken a stated rule.

## Rollback considerations
- Revert the docstring and the single argument together with row 3; reverting this row alone leaves a construction call that passes a removed argument.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service.py`, `uv run mypy scripts/mcp_servers/shell/shell_service.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_docstrings.py` — no new violation and no stale entry once row 12 is applied.
- `uv run vulture scripts/ --min-confidence 80` — no new unused definition; `uv run lint-imports` — 10 contracts kept, 0 broken.
- Full `rules/toolchain.md` sequence, including `uv run diff-cover` against the shell scope.

## Completion criteria
- No plan row, requirement, or acceptance id remains in this file; the layout statement names only files that exist today; the construction call no longer passes the removed argument; the docstring conforms to the checker format and the baseline entry for this file is removed through the tool's update path (REQ-001, REQ-002, REQ-006, REQ-007, REQ-012, AC-2, AC-3).

## Out of Scope
- The duplicate kill wrapper, which plan shellmcp002 rows 6 and 7 own and which has already landed, so nothing remains here.
- The allowlist posture wording and the pass-through replacement, which plan shellmcp001 owns.
- The audit-record field decisions, which plan shellmcp003 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Rows 3 and 11 must be applied in the same commit; the argument removal is the only code change. Executed at execution HEAD: 27 marked lines rewritten, the layout statement names only modules that exist today, the header takes the accepted separator form, `self._max_timeout_sec` kept because AC-3 scopes the removal to the constructor parameter, the `UNK-01` date removed per REQ-001. Retired names written as prose without backticks. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | No test change; the wording is asserted by the gates, not by a test. No test change; the construction-site change is recorded with plan row 3 in the same change set. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | Baseline at the recorded revision: 147 passed, checker OK, lint-imports 10 kept. Per-file gates clean: ruff, ruff format, mypy, `check_test_taxonomy.py` no findings; 362 passed for `tests/mcp_servers/shell` against the recorded 147, `vulture scripts/ --min-confidence 80` reports no finding in the shell scope. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan; row 12 is the baseline, not documentation. No `docs/*.md` row; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` was read for verification only and its finding is reported to the owner. Resolved at execution: the documentation statement read for verification is consistent with the source at execution HEAD, so no finding remains; the statement belongs to another plan's row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Phase 1 stops execution when plans shellmcp001 to shellmcp005 have not landed, because the replacement tests would not pass (plan Assumptions; rows 4-11). | Yes | 20261210: all five plans have landed at execution HEAD (`9639ff0d6`), so the stop condition does not apply and the row executed. |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002, REQ-006, REQ-007, REQ-012
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`
