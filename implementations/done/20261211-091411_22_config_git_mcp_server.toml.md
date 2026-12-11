## Goal
Make the `allowed_repo_paths` and `allowed_remote_urls` comments state the rule the code enforces (REQ-001, load-time root rule; REQ-003, remote identity).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Comment wording only: the shipped values (`["~/llmagent"]`, `[]`) are unchanged, so no deploy-time value drift is introduced.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency with the push-verification plan on the same file.
- The Plan's Implementation step 7 cites this row as a confirmation gate; the edit applies only when the comment does not match the enforced rule. This is recorded as a Plan Gap in the progress report because no step names a modification of this file.

## Design decisions
- The config file records the rule at the point an operator reads it, so the inventory document and the file agree on the stage that reports a failure.

## Alternatives considered
N/A: comment-only change.

## Implementation
### Target file
`config/git_mcp_server.toml`
### Procedure
State in the `allowed_repo_paths` comment that entries must be absolute and canonical, that a `~` entry is canonicalized at load, that duplicates and nonexistent paths are refused, and that an empty list is deny-all.
### Method
Reword the `allowed_remote_urls` comment to say the list holds remote identities compared by the canonical identity function, not raw strings.
### Details
Current comment (`:3-6`) says "absolute, or starting with ~/" and (`:9`) says "normalized remote URLs", which the code did not perform before this Plan.

## Compatibility considerations
`deploy.sh` copies `config/*.toml` by an individual `cp` line; the existing git line covers this file, so no new line is needed.

## Security considerations
No behaviour change; the comment cannot relax a rule.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `config/git_mcp_server.toml` | Gate | `uv run python tools/run_validation_gates.py` and the config-inventory tests | Comments match the enforced rule; `tests/mcp_servers/git/test_git_models.py` passes |

## Completion criteria
Both comments state the rule the code enforces, and the inventory document records the same rule.

## Out of Scope
No new config file, no `[dedup]` or `[control]` values, and no deploy.sh change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-173500 | 20261211-173500 | Comment-only change, conditional on the confirmation gate. Confirmation gate applied: the shipped comments did not match the enforced rule, so both comments were reworded. Shipped values unchanged. Comment blocks kept within the 5-line config comment gate. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-173500 | 20261211-173500 | run_validation_gates.py passes (config comment length gate clean); test_git_models.py 32 passed, test_config_isolation_import.py 41 passed; the inventory document already records the same rule. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | No Implementation step names a modification of this file; step 7 is a confirmation gate (Plan Gap) | yes | 20261211-173500 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (load-time root validation), `REQ-003` (canonical remote identity)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `config/git_mcp_server.toml`
