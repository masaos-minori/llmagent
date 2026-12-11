## Goal
Add the two bounded termination window fields with the documented defaults and reject negative values, so the termination sequence has configured bounds instead of an unbounded wait (REQ-006, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The window values are the Plan's recommended option for UNK-01 (3 seconds each); they are configuration, so the numbers are recorded in the config inventory document and can be tuned without a code change.
- Lightweight fill: a configuration-model row; `rules/persisted-schema-change.md` does not apply (no DDL, schema version, or migration).
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this Plan runs after the completed policy-config-contract plan, which already fixed the load-time validation style for this module.
- `tests/shared/test_tool_constants.py` pins no value in this module, so that gate is unaffected.

## Design decisions
- The two fields are plain floats with defaults, not `None`-nullable: a missing bound is what this Plan removes, so an absent value cannot mean "wait indefinitely".
- Negative rejection follows the existing local `_optional_real` pattern rather than `scripts/shared/config_utils.get_typed`, whose `expected_type` parameter stays untouched.

## Alternatives considered
- Keeping the fields `float | None` like `push_timeout`: rejected, `None` there disables enforcement by design, while a termination window that resolves to `None` would restore the unbounded wait AC-3 forbids.

## Implementation
### Target file
`scripts/mcp_servers/git/git_models.py`
### Procedure
Declare `termination_grace_seconds` (new) and `final_wait_seconds` (new) with the default of 3 seconds each, read them in `from_dict` through the existing local real-value reader extended to reject negatives, and pass them in the constructor call.
### Method
Reuse the shape of `_optional_real` at `scripts/mcp_servers/git/git_models.py:28-41` for type checking (int or float, `bool` rejected) and add the positive-value rule in the same helper path, so a negative window fails at load rather than at the timeout handler.
### Details
Current shape at HEAD `31b542d65`: `GitConfig` has `push_timeout` and `pull_timeout` (`:61-62`) and no termination window fields; `from_dict` reads them at `:85-86`. Module size at HEAD is 9,036 B, well under the 32768 B gate.

## Compatibility considerations
Three importers inside the Git package plus the config-inventory tests read this model; adding fields with defaults is additive, so no caller breaks before the formatter row lands.

## Security considerations
N/A: no guard is relaxed; a rejected negative keeps the configured bound fail-closed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | Window defaults apply; negative values fail at load |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Both windows exist as typed fields with the documented defaults, and a negative value is refused at load time.

## Out of Scope
The termination sequence itself in `scripts/mcp_servers/git/format_output.py` (another row of this Plan) and the config values in `config/git_mcp_server.toml` (another row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | Tests are another Plan row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation row is another Plan row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Window values are `Needs confirmation` (UNK-01); proceeding with the recommended 3 seconds each | no | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (the windows are configuration), AC-6
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `scripts/mcp_servers/git/git_models.py`
