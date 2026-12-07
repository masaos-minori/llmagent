## Goal
Add the case that a preview denial for `shell_run` denies approval through the existing blocking path, with `scripts/agent/tool_approval.py` unchanged (REQ-004, REQ-014).

## Scope
**Release unit**: preview parity

Modification of one existing test module: one added case in the `check_approval()` dry-run section. The production approval module is a verified consumer and is not modified.

## Assumptions
- The blocking path is `scripts/agent/tool_approval.py:168-170`, which raises `ApprovalPreviewBlockingError` on an error result, and `:270-282`, which denies for a HIGH risk tool; `shell_run`'s tier is the declared `agent_safety_tier` of the entry (`scripts/mcp_servers/shell/shell_tools.py:59`), mapped to `RiskLevel.HIGH` by `_TIER_TO_RISK` (`scripts/agent/tool_policy.py:77-82`). `scripts/agent/tool_policy.py:35` lists `shell_run` as an exec tool, which is a different decision (Step 3a correction, 2026-12-07).
- The approval flow displays the preview as masked, truncated text (`scripts/agent/tool_approval.py:171-172`, `_DRY_RUN_TEXT_LIMIT = 300` at `:102`) and does not parse it, so the case asserts the denial decision, not the text content (plan Corrections, UNK-02).
- The existing pin `test_dry_run_exception_does_not_abort_approval` (`tests/agent/test_tool_approval_preflight.py:600`) states that a raised exception does not abort the approval flow; the new case must assert the error-result path, so it does not use an exception as its trigger, which keeps that pin true.
- `tests/agent/test_tool_approval_preflight.py` is an unclassified module tracked at `tools/test_taxonomy_baseline.txt:147`, whose entry cites `issues/done/20261119-145310_cliplc012_characterization-test-split.md`, and it carries no `pytestmark` today, so the new case must not add a module marker or a test-level taxonomy marker; adding one would trigger `tools/check_test_taxonomy.py` finding 4 (baseline-entry-classified). The case names the requirement ID in its docstring, which is the file's existing style.
- Baseline: `tests/agent/test_tool_arg_validator.py` and `tests/agent/test_tool_approval_preflight.py` together = 115 passed (plan Tests). This file is the highest-churn test target in the Plan (11 commits in 30 days, plan Historical analysis). New cases add to the count.

## Design decisions
- The trigger is an error result returned by the handler for a refused request, which is the shape the plan builder's denial reaches through the dispatch branch, so the test proves the parity claim at the approval boundary rather than at the service boundary.
- The case asserts the denial outcome, not the risk-tier computation, so it does not re-derive the tier mapping; the mapping is read from the entry as declared.
- The preview text is not asserted here, since the display assertions belong to plan row 9 and the payload shape to plan row 10.

## Alternatives considered
- Assert the denial by raising `ApprovalPreviewBlockingError` inside the handler: rejected, because that would duplicate the existing exception pin at `:600` and would not show that a policy refusal, not an exception, denies approval.

## Implementation
### Target file
`tests/agent/test_tool_approval_preflight.py`
### Procedure
1. Add the case that `check_approval()` for `shell_run` denies when the preview call returns the denial shape the plan builder produces: the same outcome and the same registry code, with `is_error` true (REQ-004, AC-7).
2. Assert the denial through the existing blocking path, so no change to `scripts/agent/tool_approval.py` is required and none is made (AC-7).
3. Add the positive control inside the same group: an allowed preview does not deny, so the denial is attributable to the refusal (AC-7).
4. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
One added case group in the existing dry-run section; no fixture change, no taxonomy marker, no change to the approval module.

### Details
- The case does not assert that the operator sees every plan field, because the prompt truncates at 300 characters; the compact-record rule is recorded as UNK-02 and no change to the limit is in scope.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row's path is named only in its own Related Tests cell, so it carries its own document and no companion.

## Compatibility considerations
- The existing dry-run cases at `tests/agent/test_tool_approval_preflight.py:518-700`, including `test_dry_run_exception_does_not_abort_approval` at `:600`, must keep passing unchanged (AC-10).
- The file depends on plan rows 1, 4, and 5 landing in plan order, because the denial shape it asserts is produced by the plan builder through the service branch.
- `tools/test_taxonomy_baseline.txt` needs no change: the module stays unclassified, which is the condition the checker reports no findings for.

## Security considerations
- This is the control that a preview cannot grant approval for a request the policy refuses at the ADMIN tier (plan Reason for Change, AC-7).

## Rollback considerations
N/A: remove the added case group; the module reverts to its baseline state in one commit.

## Validation plan
- `uv run ruff check tests/agent/test_tool_approval_preflight.py`.
- `uv run pytest tests/agent/test_tool_approval_preflight.py -q` against the 115-passed combined baseline with the arg-validator file (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py --root . --baseline tools/test_taxonomy_baseline.txt` for the baseline entry check.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- A preview denial for `shell_run` denies approval through the existing blocking path with `scripts/agent/tool_approval.py` unchanged, and an allowed preview does not deny (AC-7).

## Out of Scope
- The display and payload assertions, which plan rows 9 and 10 write.
- The prompt limit question, which is UNK-02 and outside this Plan.
- The tier mapping itself, which `scripts/agent/tool_policy.py` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1, 4, and 5; no taxonomy marker added, module stays baseline-tracked. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row; the existing exception pin at :600 stays passing. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Highest-churn test target in the Plan (11 commits in 30 days). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan row 14. |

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
- **Requirement ID**: REQ-004, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/agent/test_tool_approval_preflight.py`
