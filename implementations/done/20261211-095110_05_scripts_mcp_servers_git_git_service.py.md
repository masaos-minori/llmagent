## Goal
Pass the requested remote and the expected SHA into the pipeline context and carry the recorded termination and reconciliation values through the dispatch result, so the push decision has the tuple it needs (REQ-001, REQ-004; AC-1, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Lightweight fill: the exception module decision is the completed write-outcome-evidence plan's; this row keeps the raise as it is and only carries the recorded values.
- The pipeline signature change is read by the pipeline row of this Plan (`scripts/mcp_servers/git/write_protection_pipeline.py`, another row), so both land in the same pass.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this Plan runs after the write-outcome-evidence plan, which owns the exception path and the outcome attribution.

## Design decisions
- The dispatch layer adds no decision: it forwards the request model's remote and the HEAD captured in the pre-operation snapshot, so the expected SHA stays the snapshot fact the earlier plan established.
- The recorded values reach the boundary through the pipeline result rather than through the message, because message text is not a contract.

## Alternatives considered
- Reading the remote inside the formatter from the request model alone: rejected, the postcondition check also needs the tuple, and a formatter-only change would leave Stage 7 deciding from a local tracking ref.

## Implementation
### Target file
`scripts/mcp_servers/git/git_service.py`
### Procedure
Extend the `pipeline.run` call at `scripts/mcp_servers/git/git_service.py:183` with the requested remote and the expected SHA read from `req.remote` and the pre-operation snapshot, and pass the recorded termination and reconciliation values through the dispatch result at `:196-202` (Completed).
### Method
The change is propagation only: the write handlers already validate the remote with `validate_remote()` before the pipeline, so the values passed here are the validated ones, and no outcome rule is added in this module.
### Details
Shape at HEAD `31b542d65`: `run()` received `tool_name`, `op`, `dry_run`, `allow_detached_head`, `requested_branch`, `protected_branches` and no remote; `git_pull` read `args.get("remote", "origin")` at `:338` and `git_push` at `:366`. Post-implementation: the added keyword arguments land at `git_service.py:189-192`, `git_pull` reads `req.remote` at `:337` and `git_push` at `:372`. Module size is 17,646 B against the 32768 B gate.

Deviation: `WriteOutcomeError.termination_result` was added to `scripts/mcp_servers/git/errors.py` (`:100`, `:109`), which is not a Plan target row; the dispatch boundary needs the recorded step as data, so the field was carried on the existing exception rather than re-deriving it.

### Companion test files
- `tests/mcp_servers/git/test_git_service_dispatch.py`
  - Procedure: assert the dispatch context carries the requested remote, the expected SHA, and the recorded termination result; the real-process-group case (`test_pull_timeout_terminates_process_group`, now `:1096`) asserts the term step, and the resisting-child variant `test_resistant_child_records_the_kill_step` (`:1128`) pins the escalation step through `WriteOutcomeError.termination_result`. The dispatch-context pins live in `TestDispatchContextPins` (`:1163`), which records the kwargs `pipeline.run` receives. `TestArgumentPolicyCharacterization` message-text assertions were converted to denial-code assertions per the red baseline (`_denial_code` reads `Rejection.code`; guard denials reach as `GitPolicyError`). (Completed)
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py`.

## Compatibility considerations
The `run()` signature is read only by this module and by the pipeline row, so the added keyword arguments break no other caller; the dispatch tests read the context in the same pass.

## Security considerations
N/A: no guard is relaxed; the remote value passed is the one already validated against `allowed_remote_urls`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | The context carries the remote, expected SHA, and recorded values |
| `scripts/mcp_servers/git/git_service.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every write call passes its validated remote and expected SHA to the pipeline, and the recorded values reach the call boundary without being re-derived there.

## Out of Scope
The bounded termination sequence in `scripts/mcp_servers/git/format_output.py` and the reconciliation component in `scripts/mcp_servers/git/repository_state.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-005950 | 20261212-005950 |  |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261212-005950 | 20261212-005950 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-005950 | 20261212-005950 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261212-005950 | 20261212-005950 | Documentation row is another Plan row. |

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
- **Requirement ID**: `REQ-001` (the tuple the check verifies), `REQ-004` (the recorded values reach the boundary)
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`
