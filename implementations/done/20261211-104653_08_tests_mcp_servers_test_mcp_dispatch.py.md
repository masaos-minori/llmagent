## Goal
Add the dispatch-gate Git cases for the six proven conditions so the decision surface is pinned for Git tool names, not only for a non-Git stand-in (REQ-002, REQ-003, REQ-005; AC-2, AC-3, AC-5).

## Scope
**Release unit**: Git behavior proofs

## Assumptions
- The existing cases use a non-Git tool name (`TestDurableDedup` at `tests/mcp_servers/test_mcp_dispatch.py:665` sets the class tool name at `:676`) and inject the retry-policy map explicitly, so the added cases follow the same fixture shape with Git tool names.
- The six conditions the Plan lists are: interrupted-attempt reacquisition refusal, the degraded storeless refusal, attempt-cap exhaustion, snapshot-matched replay refusal on mismatch, truncated-result refusal, and expired-lease refusal; each already has a non-Git model case in this module.
- This row is a standalone document because its module is named by two code rows of the Plan (`scripts/mcp_servers/dedup_gate.py` and `scripts/mcp_servers/dispatch.py`), so it is not a companion of either.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the audit intent-before-dispatch work touches the decision modules, not this test module's pins.

## Design decisions
- The Git cases assert the shape the existing rules produce, not a new rule: refusal codes and routing are the same for every non-retryable tool, so the case proves Git membership, not a Git-specific behavior (AC-6).
- The injected policy map in the Git cases carries the value the declaration row sets, keeping the proof independent of dispatcher globals as the existing pattern does.

## Alternatives considered
- Parameterizing the existing non-Git cases over tool names: rejected — the pins in this module assert specific outcomes per condition, and rewriting them would change existing proven assertions rather than add the Git case the issue asks for.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch.py`
### Procedure
Add Git-tool-name cases to `TestDurableDedup` at `tests/mcp_servers/test_mcp_dispatch.py:665` for the six conditions, following the existing model cases in this module: expired pending lease (`test_expired_pending_non_retryable_refused` at `:911`), interrupted row refusal (`test_interrupted_row_non_retryable_refused` at `:967`), attempt-cap exhaustion (`test_attempt_cap_outcome_unknown_matrix` at `:1133`), snapshot-mismatch replay refusal (`test_completed_snapshot_mismatch_refused_replay` at `:800-823`), truncated completed result (`test_truncated_completed_result_refuses_replay` at `:1040`), and the degraded store fail-closed case (`test_store_error_retryable_proceeds_non_retryable_fails_closed` at `:1230`). Name the cases for `git_commit`, `git_checkout`, `git_pull`, and `git_push` (new).
### Method
Each case reuses the durable-store fixture and the injected policy map already used in this class, with the Git tool name substituted for the class tool name, so the assertions compare the refusal shape for a declared `never` Git tool against the same expected codes the non-Git model asserts.
### Details
Current shape at HEAD `31b542d65`: 15 scan candidates name this module; the model cases are at `:800-823`, `:911`, `:967`, `:1040`, `:1133`, `:1230`. No existing case asserts a Git tool name.

## Compatibility considerations
The cases cannot pass before the declaration row lands, which is why this row is inside the declared release unit. Existing non-Git cases keep their meaning; AC-6 requires no other server's behavior to change.

## Security considerations
N/A: test only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/test_mcp_dispatch.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` | The Git-name cases pass for all six conditions; existing cases unchanged |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every one of the six conditions is pinned for at least one Git tool name in this module, and no existing case changed meaning.

## Out of Scope
The interrupted-row permission and attempt-cap pins in `tests/shared/test_mcp_dedup.py` (the companion of the gate row) and the Git call-boundary cases in `tests/mcp_servers/git/test_mcp_git.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-081342 | 20261212-090348 | Files: `tests/mcp_servers/test_mcp_dispatch.py`. Added `TestDurableDedupGitToolNames` with the six decision conditions over four Git tool names (24 cases), following the model cases at `:800-823`, `:911`, `:967`, `:1040`, `:1133`, `:1230`; the attempt-cap case builds its own store in its own directory because `max_attempts` is fixed at construction and the installation marker is per directory. |
| 2 | Add or update tests per Validation plan | Completed | 20261212-090348 | 20261212-090348 | 24 Git-name cases pass; the existing cases in the module keep their meaning (module total 218 passed at the time of the run, 24 passed for the new class). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | ruff format + check clean; check_module_size OK; gates Pass. Full suite run 2: 21 failures, all baseline-known. Run 1's 3 new failures were load flaky and not baselined. diff-cover: no measurable lines in the diff. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows (rows 05, 06). |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`
