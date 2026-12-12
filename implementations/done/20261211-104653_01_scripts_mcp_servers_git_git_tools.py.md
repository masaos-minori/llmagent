## Goal
Declare `never` as the retry policy of the five Git write tool entries so the dispatch gate treats them as non-retryable, keeping `reconciliation_policy` `local_state` unchanged (REQ-001, REQ-007; AC-1).

## Scope
**Release unit**: policy and reference data

## Assumptions
- The policy value `never` is the Plan's recommended option for UNK-01, pending owner confirmation; the procedure proceeds with the recommended value.
- `never` is already a valid `retry_policy` value in `scripts/shared/tool_metadata.py:37,43`, so no shared validation change is needed.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the completed policy-config-contract plan froze the tool-entry field set, and the pull-preview plan changes only `preview_capability` for `git_pull` after this Plan.

## Design decisions
- The declared `retry_policy` field is the single retry authority; the reference data and the gate read it through the dispatcher's resolved policy map, so changing only the five declarations is the whole behavioral change (Plan Design, D-4).
- `reconciliation_policy` stays `local_state`: reconciliation of a Git row still needs postcondition evidence from a fresh call; the declaration change alone does not decide reconciliation capability.

## Alternatives considered
- `reconcile_then_retry`: rejected per the Plan's UNK-01 recommendation — no dedup-layer reconciler can prove `confirmed_not_applied` for a Git tool, so the value would authorize a retry the gate cannot substantiate.

## Implementation
### Target file
`scripts/mcp_servers/git/git_tools.py`
### Procedure
Change the `retry_policy` value from `same_logical_call_only` to `never` in the five Git write tool entries at `scripts/mcp_servers/git/git_tools.py:191,221,259,297,335`. Keep every other field of each entry unchanged, including `reconciliation_policy` `local_state` and `policy_version`.
### Method
Only the declared value changes; the dispatcher resolves `retryable` from the declaration through its policy map, so no branch, import, or helper is added in this module or anywhere else.
### Details
Current shape at HEAD `31b542d65`: the five `retry_policy` entries at `:191,221,259,297,335` inside the `TOOL_LIST` entries. Module size at HEAD is 12,493 B against the 32768 B gate; the change is five value edits, so the size stays effectively unchanged.

## Compatibility considerations
The cross-source drift pin in `tests/shared/test_tool_constants.py` fails as soon as this row moves without the reference-data row and the added Git case, which is why Phases 1, 2, and 6 form the declared release unit.

## Security considerations
No relaxation: the change strengthens the fail-closed posture the component registry records for `git-mcp`; no credential, path, or command surface changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Unit | `uv run pytest tests/shared/test_tool_constants.py tests/mcp_servers/test_tool_schema_contract.py` | The five Git write tools declare `never`; the schema-field pin still passes |
| `scripts/mcp_servers/git/git_tools.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
All five Git write tool entries declare `never` with `reconciliation_policy` `local_state` unchanged, and the schema-field pin still passes.

## Out of Scope
The reference-data membership change and the added drift case (other rows of this Plan); outcome attribution, push reconciliation, and audit emission (sibling Git MCP plans).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-072406 | 20261212-090348 | Files: scripts/mcp_servers/git/git_tools.py. Five `retry_policy` values set to `never`; no other field, tool, or `reconciliation_policy` value changed. |
| 2 | Add or update tests per Validation plan | Completed | 20261212-090348 | 20261212-090348 | No test change in this row; proven by row 07's `test_no_git_write_tool_is_retryable` and the existing drift check. Targeted run: 30 passed (`tests/shared/test_tool_constants.py`, `tests/mcp_servers/test_tool_schema_contract.py`). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | ruff + mypy clean on the changed files; check_module_size OK; gates Pass. Full suite run 2: 21 failures, all baseline-known (19354 passed, 1 skipped). Run 1 reported 3 new failures that passed in isolation and did not reproduce in run 2, so they were classified as load flaky and not baselined. diff-cover: no measurable lines in the diff (the changed lines are inside a multi-line statement; test files are outside `--cov=scripts`). |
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
- **Requirement ID**: `REQ-001`, `REQ-007`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`
