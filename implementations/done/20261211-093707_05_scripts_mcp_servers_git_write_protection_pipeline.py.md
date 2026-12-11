## Goal
Stop mapping every Stage 7 rejection to one outcome: carry the outcome the structured postcondition result decided (REQ-001, attribution from evidence).

## Scope
**Release unit**: fail-open removal and attribution

## Assumptions
- The result shape is defined by the earlier row of this Plan (`scripts/mcp_servers/git/repository_state.py`, another row); this document only carries it.
- `NO_AUTO_RETRY_OUTCOMES` is read unchanged, so retryability follows membership rather than a new value; `tests/shared/test_tool_constants.py` passes unchanged.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the dedup plan reads the retryability this attribution produces but owns its own retry-policy rows.

## Design decisions
- The pipeline holds no attribution rule: it passes the result's outcome to `PipelineResult.reject`, so the decision stays at one point as AC-4 requires.
- `outcome` and the condition name are passed separately, since the audit record reports the code and the write outcome as different fields.

## Alternatives considered
- Mapping the outcome in the pipeline from the rejection message: rejected, that would create a second decision point and make message text a contract again.

## Implementation
### Target file
`scripts/mcp_servers/git/write_protection_pipeline.py`
### Procedure
In the Stage 7 block, replace the fixed `outcome=CONFIRMED_NOT_APPLIED` argument at `scripts/mcp_servers/git/write_protection_pipeline.py:258` with the outcome field of the structured result, and pass the condition name through `_record_or_reject`.
### Method
`_record_or_reject` keeps its shape for the other stages; the Stage 7 call site is the only place the outcome comes from the stage result rather than from a constant, so the dry-run and no-write paths are unchanged.
### Details
Current shape at HEAD `31b542d65`: `:258` is the only Stage 7 mapping, so a wrong-author commit, a conflicted pull, and a moved-HEAD checkout all reach the audit record as `confirmed_not_applied`, which the shared vocabulary defines as safe to replay.

## Compatibility considerations
Tests that assert the unconditional mapping change in the sibling test rows of this Plan; the pipeline's public shape (`PipelineResult`) is unchanged, only the value it carries.

## Security considerations
N/A: no guard is relaxed; the change makes a landed write non-retryable, which is the intended safety effect.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` | Wrong-author commit, conflicted pull, and moved-HEAD cases report the unknown outcome; an evidence-proven unchanged state still reports `confirmed_not_applied` |
| `tests/shared/test_tool_constants.py` | Regression | `uv run pytest tests/shared/test_tool_constants.py` | Passes unchanged: no pinned retry value changes |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
No Stage 7 rejection carries an outcome that this file chose, and each attribution rule reaches the record with the outcome the evidence supports.

## Out of Scope
The attribution rules themselves in `scripts/mcp_servers/git/repository_state.py` (another row of this Plan) and the dedup retry policy, which this Plan does not change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-163906 | 20261211-163906 | PipelineResult.condition added; Stage 7 maps the verdict's outcome and condition instead of the unconditional CONFIRMED_NOT_APPLIED. |
| 2 | Add or update tests per Validation plan | Completed | 20261211-163906 | 20261211-163906 | Companion test row landed in the same batch. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163906 | 20261211-163906 | Targeted pytest, ruff, mypy, full suite, coverage xml, diff-cover --fail-under=90 (100% on the git target files), check_module_size. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-163906 | 20261211-163906 | docs/22_mcp/mcp_04_05_git.md is the documentation row of this plan. |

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
- **Requirement ID**: `REQ-001` (evidence-based Stage 7 attribution)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`
