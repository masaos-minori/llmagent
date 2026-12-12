## Goal
Add the Git approval case that patches every remote and socket entry point to raise during the preview for `git_pull`, and assert no preview execution and no dedup state is acquired (REQ-001, REQ-006; AC-1, AC-6).

## Scope
**Release unit**: declaration and contract tests

This row is the approval-boundary half of that unit: it pins that the declaration change keeps the tool out of preview mode, so the case cannot be validated apart from the row that changes the declaration.

## Assumptions
- The case reads `preview_capability` through the module's producer-registry helper, which builds the registry from the producer `TOOL_LIST` declarations, so the assertion exercises the declaration as changed by the metadata row of this Plan; the helper file itself is not a modification target.
- No existing pin in this module covers `git_pull`: the only occurrence is the plan-mode parametrize entry at `:1171`, which reads `is_write`, not the capability, so this row is additive.
- The dedup state can only be created by an execution; because the preview path never runs the tool, the no-execution assertion is the structural pin for AC-6, and the applied call after approval keeps the same logical-call identity through the module's existing execution-path pattern.

## Design decisions
- The case follows `test_dry_run_skipped_for_non_dry_run_tool` at `:602-620`, the pattern for a tool without the capability, rather than `test_dry_run_for_delete_directory` at `:640-671`, the pattern for a declaring tool: the assertion is that no execution runs, not what the execution returns.
- Remote and socket entry points are patched to raise so any pre-approval access fails the test loudly instead of silently succeeding; the passing condition is that the patched entry points are never reached.

## Alternatives considered
- Asserting only that the static `PreviewResult` shape is returned: rejected — AC-1 requires that no remote or socket entry point can run pre-approval, which the raising patch enforces and the shape check alone does not.

## Implementation
### Target file
`tests/agent/test_tool_approval_preflight.py`
### Procedure
In `TestCheckApprovalDryRun` (`:541`), add `test_git_pull_no_execution_and_no_dedup_state (new)`: patch the socket entry point and the subprocess entry point that the Git remote path would use to raise on call, call `check_approval` for `git_pull` through the producer-registry helper, approve, and assert the tool is not executed before approval, that the patched entry points were never reached, and that no preview-mode execution or dedup entry is recorded; add `test_git_pull_applied_call_keeps_identity (new)` following the module's existing execution-path pattern at `:1031`, asserting the applied call after approval runs once under the same logical-call identity as a tool that never entered preview mode.
### Method
Two cases using the module's existing `_make_ctx`, `_make_reg`, and `_approval_read` patch pattern plus `MagicMock` service doubles on `ctx.services_required`; no new fixture, no config change. The `tool_dedup_max_repeats` value already set in `_make_cfg` at `:86` stays untouched.
### Details
Current shape at HEAD `31b542d65`: `TestCheckApprovalDryRun` at `:541` has the capability-skipped case at `:602-620` and the declaring-tool case at `:640-671`; there is no Git case in the class, and the module has no existing dedup assertion, so the mock on the service boundary is new. Module is 62,525 B, inside the tests scope.

## Compatibility considerations
This row adds cases only; the existing pins in the class for declaring and non-declaring tools pass unchanged. The module is shared with every dry-run declaring tool, so the change must not reorder or rename existing cases; plan 007 does not target this module.

## Security considerations
None added: the test asserts the absence of pre-approval access; no real network or socket is opened by the case.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/agent/test_tool_approval_preflight.py` | Integration | `uv run pytest tests/agent/test_tool_approval_preflight.py` | No tool execution runs before approval for `git_pull`; the patched remote and socket entry points are never reached; no dedup state is acquired; the applied call keeps the same logical-call identity |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The two new cases pin AC-1 and AC-6 for `git_pull`, the existing class cases pass unchanged, and the module stays order-independent.

## Out of Scope
The tool metadata entry, the model, the formatter, the handler, and the documentation row, which are separate rows of this Plan; `scripts/agent/tool_approval.py`, which needs no change per the plan's Assumptions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | Two cases added to `tests/agent/test_tool_approval_preflight.py`: `test_git_pull_no_execution_and_no_dedup_state` in `TestCheckApprovalDryRun` (patches `socket.socket` and `subprocess.Popen` to raise, asserts capability `none` through `tests/agent/_producer_registry.py::make_producer_registry()`, no execution before approval, no dedup state, and that the first `check_dedup` after approval sees the call as new) and `test_git_pull_applied_call_keeps_identity` in `TestExecuteOneToolCall` (the approval and `tool_exec` events share the logical-call identity, no `dry_run` reaches the arguments). |
| 2 | Add or update tests per Validation plan | Completed | 20261212 | 20261212 | This document is the test row; the two cases are the row's deliverable. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | `uv run pytest tests/agent/test_tool_approval_preflight.py` passes (86). Combined git and agent test run 313 passed. Gates pass; diff-cover is 100% on the changed lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation row is another Plan row. |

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
- **Requirement ID**: `REQ-001`, `REQ-006`
- **Source issue**: `issues/done/20261207-121305_gitreview001_git-pull-preview-ff.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-083348_gitreview001_git-pull-preview-ff.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-124040
- **Related target files**: `tests/agent/test_tool_approval_preflight.py`
