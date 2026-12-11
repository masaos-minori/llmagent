## Goal
Reconcile a timed-out pull or push before the repository lock is released, and carry the recorded termination result into the pipeline result (REQ-005, REQ-003; AC-3, AC-5).

## Scope
**Release unit**: reconciliation component and its pins

## Assumptions
- The Plan lists Phase 4 in the declared unit: the lock-scope case lands in Phase 10, so this row cannot be validated alone.
- The reconciliation component is defined by the earlier row of this Plan in `scripts/mcp_servers/git/repository_state.py` (another row); this document calls it inside the lock block.
- The attribution rules and the structured postcondition result come from the completed write-outcome-evidence plan (`plans/done/20261211-075616_gitreview002_git-write-outcome-evidence.md`); this document carries its result, it does not decide an outcome here.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the dedup plan reads the retryability this attribution produces but owns its own retry-policy rows.
- `tests/shared/test_tool_constants.py` pins no value in this module, so the retryability gate is unaffected.

## Design decisions
- The reconciliation runs inside the existing per-canonical-path lock block (`:203`), so a reconciled outcome cannot be observed by a racing writer; the query inside it is bounded by the existing per-call timeout window plus the two configured windows, so no new unbounded wait is introduced.
- The pipeline result gains the termination result as data, so the call boundary reads the recorded value rather than inferring it from the exception.

## Alternatives considered
- Reconciling after the lock is released: rejected, AC-5 requires the reconciled outcome to be decided before release, and a post-release reconciliation would let another writer change the facts the decision read.

## Implementation
### Target file
`scripts/mcp_servers/git/write_protection_pipeline.py`
### Procedure
In the Stage 6 timeout branch at `scripts/mcp_servers/git/write_protection_pipeline.py:218-234`, run the reconciliation component inside the lock block before returning the rejection, and add the recorded termination result (new) to `PipelineResult` so the branch passes it through `_record_or_reject`.
### Method
The branch keeps its fail-closed shape: the outcome it reports is the one the component attributed from captured state or the bounded query, so this file adds no attribution rule of its own, and the dry-run and no-write paths are unchanged.
### Details
Current shape at HEAD `31b542d65`: the timeout branch at `:218-234` reports the unknown outcome with a snapshot and no reconciliation; `PipelineResult` at `:71-81` has no field that can carry a termination result; the lock is taken at `:203` and released when the block ends. Module size at HEAD is 12,938 B against the 32768 B gate.

### Companion test files
- `tests/mcp_servers/git/test_git_write_postconditions.py`
  - Procedure: assert reconciliation runs inside the lock block before release; the mocked timeout at `:410-416` runs no reconciliation today, and the mapping assertion at `:109` is the one the earlier plan replaced.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py`.

## Compatibility considerations
The timeout outcome value for a confirmed stop stays the unknown member, so the dedup gate and the agent recorder see the same vocabulary; only the evidence behind it changes, and an unconfirmed termination becomes distinguishable.

## Security considerations
No relaxation: the lock scope widens, which strengthens serialization; the query runs against the authorized remote only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` | Reconciliation completes before the lock is released |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
A timed-out pull or push is reconciled from captured state or a bounded query before the lock is released, and the pipeline result carries the termination result the formatter recorded.

## Out of Scope
The reconciliation component in `scripts/mcp_servers/git/repository_state.py` and the bounded termination sequence in `scripts/mcp_servers/git/format_output.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan (companion) | Pending | — | — | |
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
- **Requirement ID**: `REQ-005` (reconciliation under the lock), `REQ-003` (bounded steps feeding the recorded result)
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`
