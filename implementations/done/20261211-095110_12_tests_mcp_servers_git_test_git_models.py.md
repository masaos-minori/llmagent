## Goal
Give the two termination windows test coverage at the model boundary, so the documented defaults and the negative-value rejection are proven values rather than assumed ones (REQ-006, AC-6).

## Scope
**Release unit**: bounded termination

## Assumptions
- Lightweight fill: a test-only row, and a standalone document because this module is named by two code rows (`scripts/mcp_servers/git/git_models.py` and `config/git_mcp_server.toml`), so no single code row can own it as a companion.
- Phase 10 is listed by both of this Plan's units; this row is named by neither unit's reason, so it records `bounded termination` because the values it pins are the windows that unit's bounded sequence reads.
- No condition-code or outcome-name assertion belongs in this module: those names are registered by the completed policy-config-contract plan and are read elsewhere.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the completed policy-config-contract plan added the load-time validation cases for this module, and the tests-docs-sync plan re-checks coverage after this Plan.

## Design decisions
- Each case asserts one rule: the default value, and the rejection of a negative, so a failure names the rule instead of a message string.
- The shipped-config case is extended rather than duplicated: `TestGitConfigLoad` `:137` already reads the checked-in file, so the window defaults are asserted there and nowhere else.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_models.py`
### Procedure
Add to `TestGitConfigFromDict` (`:48`) a case asserting both windows resolve to 3 when absent, and a case asserting a negative value raises; extend `TestGitConfigDefaults` (`:128`) with the two field defaults, and `TestGitConfigLoad` (`:137`) with the shipped-file case for both keys at 3. Landed in the same three classes: the absent-key case and the rejection cases in `TestGitConfigFromDict` (`:80`, cases at `:159-184`), the two field defaults appended to `test_default_construction` (`:258-259`), and the shipped-file case at `:277` in `TestGitConfigLoad` (`:268`). (Completed)

Deviation from the Method: the rejection cases assert through `ConfigFieldTypeError.field_path` and `rule` (`RULE_POSITIVE_WINDOW`), not through `pytest.raises(ValueError, match=...)` message text, because the plan-batch rule for this row is that this module asserts the rule rather than the message; the module's existing message-text cases in the same class were left as they are. The `bool` rejection and the explicit-`None` default are not covered here, as the procedure lists only the default and the negative case.
### Method
Follow the module's existing shape for a rejected value (`pytest.raises(ValueError, match=...)`) and the existing shape for a default (`assert cfg.<field> == 3`); the negative case must go through `from_dict`, because that is the path config load uses, not the dataclass constructor.
### Details
Current coverage: `TestAllowedRepoPathsHomeExpansion` (`:21`) exercises home expansion at `:25,38`, `TestGitConfigFromDict` (`:48`) asserts `auth_token`, `max_log_entries`, and type rejections at `:60-61,63,69,79,83,89`, `TestGitConfigDefaults` (`:128`) asserts four fields, and `TestGitConfigLoad` (`:137`) asserts `protected_branches` and `allowed_remote_urls`; no termination-window case exists. Corrected at implementation time: the citations are from revision `31b542d65`; at current HEAD the classes are `:32`, `:79`, `:232`, `:241` and the premise that no termination-window case exists holds.

## Compatibility considerations
The module is read by the model row of this Plan and by the config-inventory validation, so the added cases land in the same pass as the fields they pin.

## Security considerations
N/A: test-only row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | Both windows default to 3, a negative raises at `from_dict`, and the shipped file loads both keys at 3 |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The module has one case for each window default and one for the negative rejection, and the shipped-config case reads both keys.

## Out of Scope
The field declarations and the negative-value rule in `scripts/mcp_servers/git/git_models.py` and the shipped values in `config/git_mcp_server.toml` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Completed | 20261212-012716 | 20261212-012716 | Landed :159-184 in TestGitConfigFromDict (:80), defaults at :258-259, shipped case :277; rule-based asserts per batch rule (Method deviation). Citation corrections recorded. 37 passed. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-012716 | 20261212-012716 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Window values are `Needs confirmation` (UNK-01); the asserted default is the recommended 3 seconds each | yes | 20261212 — Executed the recommended 3.0 each per the plan-level instruction to proceed with the recommended option |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (the windows and their defaults), AC-6
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `tests/mcp_servers/git/test_git_models.py`
