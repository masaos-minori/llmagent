## Goal
Bound every step of the termination sequence and record its result, and delegate the push postcondition to the reconciliation component instead of a local tracking ref (REQ-003, REQ-001, REQ-002; AC-2, AC-3).

## Scope
**Release unit**: bounded termination

## Assumptions
- The Plan declares Phases 3 and 10 as one unit: the recorded termination result and the bounded wait break the mocked `os.killpg` assertions in the companion module until the real-child test lands, so neither phase validates alone.
- The windows are the configured values the earlier row of this Plan adds to `scripts/mcp_servers/git/git_models.py` (another row); this document reads them, it does not define them.
- The reconciliation component is defined by the earlier row of this Plan in `scripts/mcp_servers/git/repository_state.py` (another row); this document calls it, so the import direction `git_service -> format_output` stays intact.
- The condition names postcondition_unverifiable and postcondition_mismatch come from the completed policy-config-contract plan; this document reports them, it does not register them.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this Plan runs after the write-outcome-evidence plan, which removed the null-handle pass in this module's guards; the pull-preview plan adds its own formatter cases after this Plan.

## Design decisions
- The result is recorded by returncode: `-15` is the term-exited value, `-9` is the kill-exited value, and a final wait that cannot confirm the stop is the unconfirmed value, which maps to the existing `termination_unconfirmed` member and keeps a confirmed stop as the unknown outcome. No new outcome value is added.
- Message text stays out of the contract: the formatter records the termination result as data and still propagates `subprocess.TimeoutExpired`, so the pipeline owns the reconciliation decision.

## Alternatives considered
- Keeping `subprocess.run`: rejected, `run()` kills only the child on timeout, not the process group, which is why the write path uses `Popen` with `start_new_session=True`.

## Implementation
### Target file
`scripts/mcp_servers/git/format_output.py`
### Procedure
In the timeout branch at `scripts/mcp_servers/git/format_output.py:227-234`, replace the single `os.killpg()` plus the unbounded `proc.wait()` at `:233` with the bounded sequence: SIGTERM to the process group, the configured grace window, SIGKILL escalation when the child is still running, and the configured bounded final wait, and record which step confirmed the stop. Change `format_push` to delegate the postcondition to the reconciliation component instead of deciding from `_remote_ref_matches`.
### Method
The child is the group leader (`start_new_session=True`), so the group id is the pid already used at `:230`; the sequence keeps `communicate(timeout=...)` as the first bound and adds the two configured windows after it, so no timeout path waits indefinitely. The delegation passes the requested remote, branch, and expected SHA that the pipeline context carries.
### Details
Current shape at HEAD `31b542d65`: `_run_git_write` at `:194`, the timeout branch at `:227-234` with an unbounded `proc.wait()`, and `_remote_ref_matches` at `:240-264` reading a local tracking ref. Module size at HEAD is 12,842 B against the 32768 B gate; radon reports grade B (5.07 average), so the timeout branch growth must not push the module past grade B.

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: add a real child that ignores SIGTERM and assert the SIGKILL escalation, the bounded grace, the bounded final wait, and the recorded result; the existing cases at `:516-545` mock `os.killpg` only. Add the case where a successful push is followed by a remote-query failure and reports the unverifiable condition with the unknown outcome.
  - Validation: `uv run pytest tests/mcp_servers/git/test_format_output.py`.

## Compatibility considerations
The mocked-`os.killpg` assertions in the companion module break until its real-child case lands, which is why this row and that row form the release unit. The docstring claim that the formatter encodes no outcome in its result text stays true.

## Security considerations
No relaxation: the fixed argv list, `shell=False`, and the URL redaction in this module are unchanged; the query this row delegates runs against the authorized remote only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | A SIGTERM-resistant child reaches the SIGKILL escalation within the bounded windows; a query failure reports the unverifiable condition |
| `scripts/mcp_servers/git/format_output.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
No timeout path in this module waits without a bound, the termination result records which step confirmed the stop, and the push decision comes from the shared component rather than a local tracking ref.

## Out of Scope
The reconciliation component itself in `scripts/mcp_servers/git/repository_state.py` and the reconciliation under the lock in `scripts/mcp_servers/git/write_protection_pipeline.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan (companion) | Pending | — | — | Part of the declared release unit. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation row is another Plan row. |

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
- **Requirement ID**: `REQ-003` (bounded termination steps), `REQ-001` (requested remote only), `REQ-002` (query failure reports the unverifiable condition)
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `tests/mcp_servers/git/test_format_output.py`
