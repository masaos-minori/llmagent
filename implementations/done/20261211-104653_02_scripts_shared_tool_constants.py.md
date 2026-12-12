## Goal
Remove the five Git write tools from `RETRYABLE_TOOLS` so the declared `retry_policy` stays the single retry authority and the drift check reports no contradiction after the declaration changes (REQ-001; AC-1).

## Scope
**Release unit**: policy and reference data

## Assumptions
- The reference data reports drift and decides nothing, per the rule recorded at `scripts/shared/tool_constants.py:213-221`; removing the five names does not change any runtime decision, only what the drift test compares.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — no sibling plan edits this module.

## Design decisions
- The whole `# git server (git)` section of `RETRYABLE_TOOLS` is removed, comment line included, because after the change no Git tool is retryable reference data.
- No new set, constant, or comment replaces the removed names; the declared field in `scripts/mcp_servers/git/git_tools.py` (another row of this Plan) is the only source.

## Alternatives considered
- Keeping the five names in the reference data: rejected — the drift equality test would report a contradiction between the reference data and the `never` declarations, which is exactly what the reference data exists to detect.

## Implementation
### Target file
`scripts/shared/tool_constants.py`
### Procedure
Delete the `# git server (git)` comment and the five Git tool names `git_add`, `git_commit`, `git_checkout`, `git_pull`, `git_push` from `RETRYABLE_TOOLS` at `scripts/shared/tool_constants.py:202-207`. Do not touch any other membership in the set.
### Method
The set membership change is the whole edit; the module decides nothing from this set, and the equality, disjointness, and contradiction pins in `tests/shared/test_tool_constants.py` (another row of this Plan) read the declaration side through the parsed `TOOL_LIST` modules, so no import or lookup change is needed.
### Details
Current shape at HEAD `31b542d65`: `RETRYABLE_TOOLS` at `:192-211` with the Git block at `:202-207`. Module size at HEAD is 8,310 B against the 32768 B gate; radon reports grade A (1.00 average). The removed lines are the only change, so both stay unchanged in grade.

## Compatibility considerations
The drift equality fails as soon as one side moves, so this row cannot be validated alone; it lands in the same release unit as the declaration row and the added Git case. The pinned tool-count assertions in `tests/shared/test_tool_constants.py` (`GIT_TOOLS == GIT_READ_TOOLS | GIT_WRITE_TOOLS`) stay satisfied because no tool name is renamed.

## Security considerations
No change: the set reports drift only; removing names neither relaxes nor strengthens any gate, since fail-closed behavior for Git comes from the declaration.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/shared/tool_constants.py` | Unit | `uv run pytest tests/shared/test_tool_constants.py` | The drift check reports no contradiction after the membership change |
| `scripts/shared/tool_constants.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
No Git tool name remains in `RETRYABLE_TOOLS`, the drift pins pass with the added Git case, and no other membership changed.

## Out of Scope
The declared-policy change in `scripts/mcp_servers/git/git_tools.py` and the added Git assertion case in `tests/shared/test_tool_constants.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-072807 | 20261212-090348 | Files: scripts/shared/tool_constants.py. Deleted the whole `# git server (git)` block from `RETRYABLE_TOOLS`; no other set changed. |
| 2 | Add or update tests per Validation plan | Completed | 20261212-090348 | 20261212-090348 | Proven by row 07's `test_no_git_write_tool_is_retryable` (`GIT_WRITE_TOOLS.isdisjoint(RETRYABLE_TOOLS)`); targeted run 30 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | ruff + mypy clean; check_module_size OK; gates Pass. Full suite run 2: 21 failures, all baseline-known. Run 1's 3 new failures were load flaky (passed in isolation, not reproduced in run 2) and were not baselined. diff-cover: no measurable lines in the diff. |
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
- **Requirement ID**: `REQ-001`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `scripts/shared/tool_constants.py`
