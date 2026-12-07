## Goal
Replace the dry-run characterization pins with parity and denial assertions, add the key-name-only display case, and keep the `set_resource_limits` and `make_preexec` sections passing against the split helpers (REQ-005, REQ-009, REQ-013, REQ-014).

## Scope
**Release unit**: preview parity

Modification of one existing test module: the dry-run section is replaced, the helper sections are left untouched, and two display assertions are added.

## Assumptions
- The replaced pins are the `TestDryRun` cases at `tests/mcp_servers/shell/test_shell_mcp_service.py:766-800`, which assert `"Would execute"`, `"ls -la"`, and `"(default)"` — the placeholder CWD and the text assembled from request fields that this Plan removes (plan Repository Evidence, AC-8).
- The helper pins at `tests/mcp_servers/shell/test_shell_mcp_service.py:552-590` read live definitions and must pass unchanged (AC-10): `TestSetResourceLimits` patches `mcp_servers.shell.shell_service_static_helpers.resource.setrlimit` and asserts the applied values, and `TestMakePreexec` asserts the applier is called with `(128, 10)`. Both stay green only because plan row 2 keeps the applier's signature and makes it call the new computation internally.
- The module keeps `pytestmark = pytest.mark.contract` (`tests/mcp_servers/shell/test_shell_mcp_service.py:39`) and its existing requirement citation; `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`), so the marker is checked only for citation, which the module already carries.
- Baseline: `uv run pytest tests/mcp_servers/shell -q` = 147 passed (plan Tests). The count changes only by the replaced cases, which are recorded here per AC-10.
- The display assertions read the preview payload the service returns, so they assert the record's rendering, not the plan record object itself, which plan row 6 compares.
- No case in this file depends on the host `firejail` binary; the `shutil.which` shim in `tests/conftest.py:356-364` keeps collection green, and the sandbox gate rule belongs to the shellmcp005 Plan, so no assertion here asserts gate state.

## Design decisions
- The replaced cases assert parity for the same request through the service, so the guard is the record the service reports rather than a text pattern; the `"Would execute"` and `"(default)"` assertions are removed rather than rewritten against new wording, because AC-8 states the placeholder no longer exists.
- The key-name case places a secret-shaped value in `env` and asserts the reported names include the key and the reported text contains no value, which is the assertion AC-6 names; the value is chosen so the masker would have caught it, so a failure shows the display, not the masker, as the leak point.
- The no-subprocess assertion is kept in the replaced section so the file keeps its service-level view, while the four-boundary assertion lives in plan row 7.

## Alternatives considered
- Keep the text-pattern pins and add parity assertions next to them: rejected, because AC-10 requires the replaced pins to be documented and REQ-013 states they are replaced; keeping both would assert behavior the code no longer produces.
- Move the helper pins to a new file: rejected, because those pins are the guard for the applier's unchanged signature and moving them would break the baseline the plan records.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`
### Procedure
1. Replace the `TestDryRun` assertions at `tests/mcp_servers/shell/test_shell_mcp_service.py:766-800` with parity assertions for the same request, asserting the preview record equals the applied record field by field (REQ-002, AC-1).
2. Add the denial case: a request the policy refuses produces no preview text and reports the same outcome and code as the applied path (REQ-004, AC-2).
3. Remove the `"(default)"` assertion and assert the resolved effective CWD instead, so the placeholder has no source left (AC-8).
4. Add the key-name-only display case: `env` carries a secret-shaped value and the reported text contains the key name and no value (REQ-009, AC-6).
5. Keep the existing no-subprocess assertion in the replaced section, so the file still asserts the service-level boundary (REQ-005, AC-3).
6. Leave `TestSetResourceLimits` (`tests/mcp_servers/shell/test_shell_mcp_service.py:556-573`) and `TestMakePreexec` (`:583-593`) unchanged, and confirm they pass against the split helpers (AC-10).
7. Name the requirement ID in each new case so the replaced pins are traceable from the file.

### Method
Assertions replaced in one section, two additions, no fixture change, no marker change, no helper patch change.

### Details
- The replaced pins are the documented replacement required by AC-10; the plan records them here as the pins this Plan removes.
- The display case asserts names only, which is consistent with key names not being secrets (UNK-03); it does not assert that a secret-shaped key name is omitted.
- No assertion in this file states that a limit is enforceable (UNK-01).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row's path is named by plan rows 2 and 5 in their own Related Tests cells, so each of those rows carries its own document and this row carries no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_command_env.py`, and `tests/mcp_servers/shell/test_shell_security_validation.py` must keep passing unchanged (AC-10).
- The file depends on plan rows 1, 2, and 5 landing in plan order, because the parity it asserts requires the plan builder, the split computation, and the service branch.
- The same file is targeted by the frozen shellmcp001, shellmcp002, and shellmcp003 Plans; those rows add assertions for their own contracts, and the dry-run pins replaced here are asserted by no other Plan (plan Assumptions), so apply this row after those rows.

## Security considerations
- The key-name display case is the control that keeps a credential out of the approval prompt text (REQ-009, AC-6).

## Rollback considerations
N/A: revert the commit; the replaced assertions must roll back together with the service branch in plan row 5, which is the preview-parity unit.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_shell_mcp_service.py`, `uv run mypy tests/mcp_servers/shell/test_shell_mcp_service.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py tests/mcp_servers/shell/test_shell_command_env.py -q`, then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline (plan Validation plan).
- `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (`rules/toolchain.md` section 7).
- `uv run python tools/check_test_taxonomy.py`; `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The dry-run pins that asserted the placeholder CWD and the assembled text are gone, and the file asserts parity, denial, and key-name-only display (AC-1, AC-2, AC-6, AC-8).
- The helper pins pass unchanged against the split helpers (AC-10).

## Out of Scope
- The four-boundary no-side-effect assertions, which plan row 7 writes.
- The wire-boundary payload assertions, which plan row 10 writes.
- The plan-builder module itself, which plan row 1 creates.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1, 2, and 5; apply after the frozen shellmcp001, shellmcp002, shellmcp003 rows. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row; replaced pins recorded here per AC-10. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Baseline 147 passed for `tests/mcp_servers/shell`. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 13 and 14. |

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
- **Requirement ID**: REQ-005, REQ-009, REQ-013, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`
