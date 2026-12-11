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
In the timeout branch of `_run_git_write`, replace the single `os.killpg()` plus the unbounded `proc.wait()` with the bounded sequence: SIGTERM to the process group, the configured grace window, SIGKILL escalation when the child is still running, and the configured bounded final wait, and record which step confirmed the stop. Change `format_push` to delegate the postcondition to the reconciliation component instead of deciding from the local tracking ref, and delete the local tracking-ref comparison it decided from.
### Method
The child is the group leader (`start_new_session=True`), so the group id is the pid the sequence signals; the sequence keeps `communicate(timeout=...)` as the first bound and adds the two configured windows after it, so no timeout path waits indefinitely. The delegation passes the requested remote, branch, and expected SHA that the pipeline context carries.

Deviation (recorded while implementing): the recorded step is carried as data on the exception the timeout branch raises, `GitWriteTimeout` plus the `TerminationResult` values in `scripts/mcp_servers/git/errors.py` (the shared domain-exceptions module both the formatter and the pipeline already import), rather than on `subprocess.TimeoutExpired` itself; callers that catch `subprocess.TimeoutExpired` keep working because `GitWriteTimeout` subclasses it, and the pipeline reads the recorded value without a new `pipeline -> format_output` edge. The query bound is read from `GitConfig.query_window()` in `scripts/mcp_servers/git/git_models.py` (another row), so this module computes no bound of its own.
### Details
Shape before this row, re-verified at HEAD `8adc2362d` (the Plan cited revision `31b542d65`): `_run_git_write` had a timeout branch with a single `os.killpg()` and an unbounded `proc.wait()`, and `format_push` decided its postcondition from a local tracking-ref comparison that this row deletes. Module size at HEAD was 12,842 B against the 32768 B gate; radon reported grade B (5.07 average), so the timeout branch growth had to stay inside grade B. After the change the module is 16,395 B and radon still reports grade B (5.69 average).

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: add a real child that ignores SIGTERM and assert the SIGKILL escalation, the bounded grace, the bounded final wait, and the recorded result; the mocked-`os.killpg` cases asserted only the first signal. Add the case where a successful push is followed by a remote-query failure and reports the unverifiable condition with the unknown outcome.
  - Companion work recorded at execution time: the cases that pinned the deleted `remote_ref_shas` field were rewritten against the component with the query answer patched, and a case was added asserting the bound the formatter passes to the query. The push cases that asserted the confirmed-absence verdict from a captured tracking ref now assert the component's verdict, so the mismatch case reports the unknown outcome while the confirmed absence keeps `CONFIRMED_NOT_APPLIED`.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-232903 | 20261211-232903 | Files: scripts/mcp_servers/git/format_output.py, plus scripts/mcp_servers/git/errors.py for the exception form the Method deviation records. |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261211-232903 | 20261211-232903 | 65 passed; the mocked-killpg pins rewritten against the bounded sequence, real-child SIGKILL escalation case added, plus the query-bound case. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-232903 | 20261211-232903 | Gates pass for the changed files; module 16,395 B, radon grade B 5.69 average. Release-unit full suite: 91 failed, every one attributable to a later row or a pending baseline entry; diff-cover 91 percent on changed lines, missing lines 82-83 are the SIGKILL OSError branch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-232903 | 20261211-232903 | N/A: documentation is another Plan row (Phase 9); no docs file matched the task-scope mapping for this row. |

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
