## Goal
Cover each attribution rule with concrete repository evidence, so a landed write is never proven by a double that defaults to success (REQ-001, REQ-002; AC-6).

## Scope
**Release unit**: fail-open removal and attribution

## Assumptions
- Lightweight fill: a test-only row.
- The lifecycle assertions at `:101,349,366,378,389,425,441` prove the snapshot lifecycle and stay valid; only the mapping assertion changes.
- The condition names postcondition_unverifiable and postcondition_mismatch are registered in `scripts/shared/error_codes.py`. Verification (20261211): they are **not registered yet** — the policy-config-contract plan (`plans/20261211-072357_gitreview006_git-policy-config-contract.md`) has generated its procedures but its batch has not landed. Row `implementations/20261211-091411_01_scripts_shared_error_codes.py.md` of that plan registers exactly these codes; this batch lands that registration additively as a prerequisite step (recorded in the repository-state row's Notes), and the new assertions read them as values, not as message text.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this module is this row; the sibling plans do not edit it.

## Design decisions
- Each case asserts one rule at the stage that decides it, so a failure names the rule rather than a message string.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_write_postconditions.py`
### Procedure
Replace the mapping assertion in `_assert_rejected_at_stage_7` (`:109`) with the outcome the case's evidence supports, and add three concrete-repository cases: a created commit with a wrong author, a partial pull conflict in a dedicated fixture, and a closed handle before postcondition evaluation.
### Method
Use the existing repository fixture so the facts are read from a real repository; the wrong-author and conflict cases assert the unknown outcome, and an unchanged-HEAD case keeps `confirmed_not_applied` because the evidence proves no change. The closed-handle case asserts the unverifiable condition.
### Details
Current coverage asserts one constant outcome for every Stage 7 rejection, so no case distinguishes a proven-unchanged state from a contradiction or an evidence gap.

## Compatibility considerations
The helper is shared by the per-tool case classes, so the change must keep the stage assertion and add the outcome as a parameter.

## Security considerations
N/A: test-only row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` | Wrong-author commit and conflicted pull report the unknown outcome; an evidence-proven unchanged state still reports `confirmed_not_applied`; a closed handle reports the unverifiable condition |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every attribution rule has one case backed by repository facts, and no case in this module asserts a constant outcome for all Stage 7 rejections.

## Out of Scope
The attribution implementation in `scripts/mcp_servers/git/repository_state.py` and the Stage 7 mapping in `scripts/mcp_servers/git/write_protection_pipeline.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Completed | 20261211-163816 | 20261211-163816 | Concrete-repository attribution cases: wrong-author commit, unchanged HEAD and branch, unmerged entries, remote-ref mismatch, closed handle before evaluation. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163906 | 20261211-163906 | Targeted pytest, ruff, mypy, full suite, coverage xml, diff-cover --fail-under=90 (100% on the git target files), check_module_size. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |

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
- **Requirement ID**: `REQ-001` (evidence-based attribution), `REQ-002` (unverifiable versus mismatch)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `tests/mcp_servers/git/test_git_write_postconditions.py`
