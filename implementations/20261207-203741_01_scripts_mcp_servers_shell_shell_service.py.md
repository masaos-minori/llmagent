## Goal
Make `scripts/mcp_servers/shell/shell_service.py` state the current contract in its docstrings, and stop passing the constructor argument that plan row 3 removes (REQ-001, REQ-002, REQ-006, REQ-007, REQ-012).

## Scope
**Release unit**: docstring baseline

Wording plus one argument removal at the construction site. No behavior, no contract field, and no policy is changed. Phase 2 writes the docstrings; the argument is removed in the same commit as row 3.

## Assumptions
- Plans shellmcp001 to shellmcp005 land before this row is executed (plan Assumptions, Phase 1 stop condition); if they have not landed, execution stops with a report instead of editing.
- Identifier inventory re-run at the recorded revision (`f2606be795e4`) confirms one marker in this file: `(Plan row 33, REQ-001)` at line 399. No plan name, acceptance id, or migration narrative is present in the comments.
- `tools/check_docstrings.py` requires the header form `scripts/<relpath>` plus an em-dash separator plus a description of at least 4 characters (`tools/check_docstrings.py:67-114`). The module's baseline entry `mcp_servers/shell/shell_service.py` (`empty description`) at `tools/check_docstrings_baseline.txt:194` becomes conforming after the rewrite, so the entry must move through the tool's update path in the same phase (row 12, REQ-008).
- Files that exist today in `scripts/mcp_servers/shell/` are `__init__.py`, `shell_models.py`, `shell_server.py`, `shell_service.py`, `shell_service_static_helpers.py`, `shell_tools.py`, `subprocess_runner.py`. Line 6 names shell_mcp_models, shell_mcp_service, and shell_mcp_server, and lines 9-11 name service_static_helpers.py; none of those names exists today, so the layout statement is stale at the recorded revision (REQ-002).
- `self._max_timeout_sec` keeps a reader at line 504, so dropping the constructor argument leaves no unused attribute and adds no `uv run vulture scripts/ --min-confidence 80` finding.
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
2. Replace the dependency-direction statement at line 6 with the current import fact: this module imports `subprocess_runner.py` and `shell_service_static_helpers.py`, and is imported by `shell_server.py`; name only files that exist today.
3. Replace the split-layout block at lines 8-11, which names a module that does not exist, with one sentence that states the single-module layout and the module boundary.
4. Rewrite the audit-append docstring at line 399 so it states the emission through the audit client with the server key, without the plan-row and requirement citation. Keep the field names the tests assert (`op`, `cmd`, `argv`, `cwd`, `uid`, `exit`, `elapsed`, `truncated`).
5. Remove `timeout_sec=self._max_timeout_sec,` from the construction call at lines 309-312, in the same commit as row 3 and row 11.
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
- The duplicate kill wrapper at lines 435-437, which plan shellmcp002 rows 6 and 7 own.
- The allowlist posture wording and the pass-through replacement, which plan shellmcp001 owns.
- The audit-record field decisions, which plan shellmcp003 owns.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Rows 3 and 11 must be applied in the same commit; the argument removal is the only code change. |
| 2 | Add or update tests per Validation plan | Pending | — | — | No test change; the wording is asserted by the gates, not by a test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Baseline at the recorded revision: 147 passed, checker OK, lint-imports 10 kept. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/*.md` row in this plan; row 12 is the baseline, not documentation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Phase 1 stops execution when plans shellmcp001 to shellmcp005 have not landed, because the replacement tests would not pass (plan Assumptions; rows 4-11). | No | — |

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
