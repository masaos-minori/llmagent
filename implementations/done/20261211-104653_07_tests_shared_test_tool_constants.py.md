## Goal
Assert the Git retry declarations explicitly in the metadata validation test so the drift pin names the Git case the Plan decides about (REQ-001, REQ-006; AC-1, AC-6).

## Scope
**Release unit**: policy and reference data

## Assumptions
- The drift test already exists as `TestRetryClassDriftConsistency` at `tests/shared/test_tool_constants.py:106-153`; this row adds one case to the Git peer class rather than creating a new test module, per the Plan's Assumptions.
- The GitHub case `test_no_github_tool_is_retryable` at `tests/shared/test_tool_constants.py:93` is the model; the Git peer class `TestGitToolClassification` at `:73` has no retryability case today.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — no sibling plan edits this module.

## Design decisions
- The new case asserts disjointness between the Git write-tool reference set and `RETRYABLE_TOOLS`, following the GitHub shape, so the explicit Git assertion is independent of the parsed-declaration equality that already covers all ten tables.
- No new module-level constant or import is added: the sets used by the class are already imported in this module.

## Alternatives considered
- Relying on the existing cross-source equality test alone: rejected — the issue asks to confirm the metadata explicitly for Git, and an equality pin that passes for all tables does not name the Git case if the reference data is later changed to match a contradictory declaration.

## Implementation
### Target file
`tests/shared/test_tool_constants.py`
### Procedure
Add `test_no_git_write_tool_is_retryable (new)` to `TestGitToolClassification` at `tests/shared/test_tool_constants.py:73`, asserting `GIT_WRITE_TOOLS.isdisjoint(RETRYABLE_TOOLS)`, following the GitHub case at `tests/shared/test_tool_constants.py:93`.
### Method
The assertion compares the two reference sets parsed directly, the same shape as the model case, so it reports the Git membership independently of the drift equality already pinned in this module.
### Details
Current shape at HEAD `31b542d65`: `TestGitToolClassification` at `:73-78` with two membership pins, `TestGithubToolClassification` at `:81-94` with the model case at `:93-94`. Module is 175 lines; the added case is one method.

## Compatibility considerations
The case fails until the declaration row and the reference-data row land, which is why this row is inside the declared release unit with them; AC-6 requires no other server's assertion to change.

## Security considerations
N/A: test only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/shared/test_tool_constants.py` | Unit | `uv run pytest tests/shared/test_tool_constants.py` | The drift check reports no contradiction and the new Git case passes |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The Git write tools are asserted non-retryable explicitly in this module, and no other server's assertion changed.

## Out of Scope
The declaration row (`scripts/mcp_servers/git/git_tools.py`) and the reference-data row (`scripts/shared/tool_constants.py`) of this Plan; the schema-field pin in `tests/mcp_servers/test_tool_schema_contract.py` is a reference file, not a target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-072821 | 20261212-090348 | Files: tests/shared/test_tool_constants.py. Added `test_no_git_write_tool_is_retryable` to `TestGitToolClassification`, asserting `GIT_WRITE_TOOLS.isdisjoint(RETRYABLE_TOOLS)`. |
| 2 | Add or update tests per Validation plan | Completed | 20261212-090348 | 20261212-090348 | The case is the test change; targeted run 30 passed with the schema-field pin. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | ruff + mypy clean; check_module_size OK; gates Pass. Full suite run 2: 21 failures, all baseline-known. Run 1's 3 new failures were load flaky and not baselined. diff-cover: no measurable lines in the diff (test files are outside `--cov=scripts`). |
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
- **Requirement ID**: `REQ-001`, `REQ-006`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `tests/shared/test_tool_constants.py`
