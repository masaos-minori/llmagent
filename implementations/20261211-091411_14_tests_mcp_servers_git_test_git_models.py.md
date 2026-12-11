## Goal
Add the config-load cases and the `extra="forbid"` case for the Git request models (REQ-001, load-time root validation; REQ-004, model policy).

## Scope
**Release unit**: code-vocabulary pair

## Assumptions
- The existing `expanduser` cases at `:25,38` (patched `HOME`) stay; the new cases assert the canonical form and the failures.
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
| 1 | Add the test cases described in Implementation | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (load-time root validation), `REQ-004` (`extra` policy)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `tests/mcp_servers/git/test_git_models.py`
