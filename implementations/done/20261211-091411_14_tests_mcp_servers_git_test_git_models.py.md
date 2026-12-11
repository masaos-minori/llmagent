## Goal
Add the config-load cases and the `extra="forbid"` case for the Git request models (REQ-001, load-time root validation; REQ-004, model policy).

## Scope
**Release unit**: code-vocabulary pair

## Assumptions
- The existing `expanduser` cases at `:25,38` (patched `HOME`) stay; the new cases assert the canonical form and the failures.
- Reflecting the implementation row (row 03): the `:38` case as written asserts a relative entry is stored unchanged, which the load-time rule now refuses, so that case becomes a refusal case; the `:25` case must point the `~` entry at a root that exists under the patched `HOME` so the existence rule does not fire before the canonicalization assertion. Recorded in row 03's Blocker Log as an allowed red until this row lands.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; the pull-preview plan adds its own model cases in its own row.
- Both `~` outcomes are covered: canonicalization passes, a relative or duplicate entry fails, per the Plan's UNK-04 recommendation.

## Design decisions
- Each case asserts one rule at the documented stage, so the test names the stage that reports the failure.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_models.py`
### Procedure
Add positive and negative cases: canonical entry accepted, relative entry refused, non-canonical entry refused, duplicate entry refused, nonexistent root refused, empty list still deny-all, and an undeclared argument refused under the `extra` policy.
### Method
Assert the failure through the typed config-load error the models raise, not through a message string, so the test does not pin text that REQ-005 removes.
### Details
Current coverage exercises `expanduser` only, so no case proves canonicalization, duplicates, or existence.

## Compatibility considerations
The `HOME`-patched fixture must stay isolated per test to keep the module order-independent.

## Security considerations
The negative cases are fail-closed assertions; no production behaviour is changed here.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | Relative, non-canonical, duplicate, and nonexistent roots fail at load; an undeclared argument is refused |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every load-time rule has a positive and a negative case, and the `extra` policy has one case.

## Out of Scope
The implementation in `scripts/mcp_servers/git/git_models.py` (another row of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Completed | 20261211-160824 | 20261211-160824 | Cases added and two existing cases corrected. TestAllowedRepoPathsLoadTimeRules: canonical entry accepted, relative entry refused (canonical_root), non-canonical spelling refused, duplicate detected through the normalization (field path allowed_repo_paths[1]), nonexistent root refused (existing_root), empty entry refused, empty list still deny-all. TestRequestModelExtraPolicy: an undeclared argument is refused under extra=forbid and a declared argument is accepted. Assertions read ConfigFieldTypeError.field_path and .rule, never message text. The two pinned cases were updated as the Assumptions recorded: the :25 case now creates the root under the patched HOME (and the second entry under tmp_path, so the existence rule does not depend on the host), and the :38 relative-entry case became a refusal case; test_valid_dict_populates_all_fields and the shipped-config case also need existing roots now, so they use created tmp_path roots. 32 passed. Finding: for an empty entry the refused rule is canonical_root, not non_empty, because normalize_path resolves an empty string to the current directory before the emptiness check, so the RULE_NON_EMPTY branch in GitConfig.from_dict is unreachable for an empty string; asserted as the code behaves and recorded in the Blocker Log, no code change here (implementation is another row). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-160824 | 20261211-173500 | Fast gates for this file pass (ruff check/format, check_test_taxonomy.py, check_docstrings.py). Full sequence and diff-cover run once at the end of the code-vocabulary pair release unit (procedure 19). code-vocabulary pair end run: full suite 124 failed / 19157 passed / 1 skipped; every failure is a sibling-plan row (dispatch 55, repository_state 38, git_security 15, write_postconditions 4, approval_independence 2) or the pre-existing memory-surface inventory failures (4); this module green. diff-cover 90% (exit 0). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `RULE_NON_EMPTY` cannot fire for an empty `allowed_repo_paths` entry: `GitConfig.from_dict` normalizes the entry before the emptiness check, and `normalize_path("")` resolves to the current directory, so an empty entry is refused as `canonical_root`. The test asserts the behaviour the code has and the implementation row's rule branch is left unchanged (test-only row). | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (load-time root validation), `REQ-004` (`extra` policy)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `tests/mcp_servers/git/test_git_models.py`
