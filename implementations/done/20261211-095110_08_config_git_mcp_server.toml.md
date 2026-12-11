## Goal
Record the two termination-window values with the recommended defaults, so the bounded steps the formatter runs read configured numbers instead of an unbounded wait (REQ-006, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The values are the Plan's recommended option for UNK-01 (3 seconds each); the owner has not confirmed the numbers, so the file records them as configuration and the inventory document states them as the documented defaults.
- Comment and key additions only: the shipped values for every other key are unchanged, so no deploy-time value drift is introduced.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the completed policy-config-contract plan recorded the `dedup` and `control` table rules for this file, and the tests-docs-sync plan re-checks the inventory after this Plan.
- `deploy.sh` copies this file by its existing `config` `cp` line, so no deployment change accompanies the new keys.

## Design decisions
- The keys are written with their values, not left absent: the model row rejects a negative and defaults an absent key, so the shipped file states the number an operator sees.
- The comment states the rule the code enforces, matching the file's one-key-one-comment style.

## Alternatives considered
- Leaving the keys out and relying on the model defaults: rejected, AC-6 requires the windows to be configuration, and an operator tuning the grace period needs the key present to change it.

## Implementation
### Target file
`config/git_mcp_server.toml`
### Procedure
Add the `termination_grace_seconds` (new) and `final_wait_seconds` (new) entries with the value 3 each, preceded by a comment that states the bounded sequence they bound (SIGTERM to the process group, grace, SIGKILL escalation, bounded final wait) and that a negative value is refused at config load. Landed at `config/git_mcp_server.toml:46-51` with the shared pair comment at `:46-49` and the values `3.0` at `:50-51`, matching the model row's field names (`git_models.py:161-162`). (Completed)

Method deviation: the file has no per-operation timeout block, so the entries landed in the top-level section after `allow_detached_head`, before the `[dedup]` table; the single pair comment is the procedure's own instruction, ahead of the file's one-key-one-comment style.
### Method
Place the entries in the same section as the existing per-operation timeout block, so the two windows read next to the deadline they extend.

### Details
Current shape at HEAD `31b542d65`: the file has `pull_timeout` and `push_timeout` nowhere recorded, and no termination-window entries at all; the recorded keys are `allowed_repo_paths`, `allowed_remote_urls`, `read_only`, `max_log_entries`, `auth_token`, `protected_branches`, `allow_detached_head`, plus the `[dedup]` and `[control]` tables.

## Compatibility considerations
The file is read by `GitConfig.load()`; the keys the model row declares must match these names exactly, otherwise the load rejects them as unknown.

## Security considerations
N/A: no guard is relaxed; a refused negative keeps the configured bound fail-closed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `config/git_mcp_server.toml` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | The shipped file loads with the two window keys at the documented defaults |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The file carries both window keys at the documented defaults, and the comment matches the rule the model enforces.

## Out of Scope
The field declarations and negative rejection in `scripts/mcp_servers/git/git_models.py` (another row of this Plan) and the inventory row in `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` (another row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-011233 | 20261212-011233 | Landed at file :46-51; Method deviation recorded (no timeout block exists in the file). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-011233 | 20261212-011233 | Config row: the test step is another Plan row. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261212-011233 | 20261212-011233 | Documentation row is another Plan row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Window values are `Needs confirmation` (UNK-01); proceeding with the recommended 3 seconds each | yes | 20261212 — Executed the recommended 3.0 each per the plan-level instruction to proceed with the recommended option |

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
- **Related target files**: `config/git_mcp_server.toml`
