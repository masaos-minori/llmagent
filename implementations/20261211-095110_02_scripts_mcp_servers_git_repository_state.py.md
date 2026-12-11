## Goal
Own the one push reconciliation component the formatter and Stage 7 both call, verify only the requested (remote, branch, expected SHA) tuple, and capture merge and rebase state, so a local tracking ref from another remote can no longer satisfy a push (REQ-001, REQ-002, REQ-005; AC-1, AC-2).

## Scope
**Release unit**: reconciliation component and its pins

## Assumptions
- The Plan lists Phase 2 in the declared unit: the component delegation fails the two-remote case until Phase 10 lands, so this row cannot be validated alone.
- This Plan runs after the completed write-outcome-evidence plan (`plans/done/20261211-075616_gitreview002_git-write-outcome-evidence.md`), whose procedure added the captured evidence fields and the structured postcondition result to this module; this document re-reads the file before editing and extends that shape rather than replacing it.
- The condition names postcondition_unverifiable and postcondition_mismatch are registered by the completed policy-config-contract plan; this document decides which one applies, it does not register codes.
- The remote query uses only the already-configured authorized remote through its existing remote configuration (the Plan's recommended option for UNK-02); a query failure reports the unverifiable condition and never widens the authorized set.
- The import direction `git_service -> format_output` is the architectural rule in `skills/DESIGN.md`, so a component both the formatter and Stage 7 call must sit at this level or below; `format_output.py` imports this module, and this module cannot import `format_output.py`.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this row owns the reconciliation unit; the sibling Git MCP plans re-read this file.

## Design decisions
- The component is the only place the push decision exists: the formatter delegates to it, and the `git_push` branch of `verify_postcondition` delegates to it, so no second copy of the rule can drift.
- The expected SHA is the local HEAD captured at snapshot time, so the comparison needs no live handle; the authoritative value is the bounded remote query.
- Query failure is the evidence-gap condition and a confirmed different SHA is the contradiction condition, because remote state cannot be proven unchanged from a local snapshot; both report the unknown outcome.
- The all-remote scan is deleted rather than narrowed, because any remote that shares a branch name can satisfy it today.

## Alternatives considered
- Keeping the scan and adding a remote-name filter in the formatter: rejected, the decision would then live at the formatter level while Stage 7 keeps its own copy, which AC-1 and the import contract both forbid.

## Implementation
### Target file
`scripts/mcp_servers/git/repository_state.py`
### Procedure
Add the requested remote and the expected SHA to the evidence set read by the push branch, capture merge state and rebase state at snapshot time, add the reconciliation component (new) that takes the (remote, branch, expected SHA) tuple, delete the all-remote scan at `scripts/mcp_servers/git/repository_state.py:266-294`, and make the push branch delegate to the component.
### Method
The component resolves the requested remote by the canonical identity the completed policy-config-contract plan defines, runs a bounded `git ls-remote` under the existing per-call timeout window plus the two configured windows, and returns the structured postcondition result the earlier plan established; capture stays in `_query_or_default`, so an unreadable fact is the gap case at snapshot time.
### Details
Current shape at HEAD `31b542d65`: the push branch scans `list(repo.remotes)` and every `remote.refs` through the live handle (`:266-294`) and receives no remote name; the module has no merge or rebase capture. Module size at HEAD is 17,665 B against the 32768 B gate, and this module is the widest fan-in in the Git package (6 importers, fan-out 0), so the component must stay a leaf.

### Companion test files
- `tests/mcp_servers/git/test_repository_state.py`
  - Procedure: add the two-remote case where both remotes share a branch name and only the requested remote satisfies the postcondition, plus merge and rebase evidence cases; keep the captured-fact cases the earlier plan added.
  - Validation: `uv run pytest tests/mcp_servers/git/test_repository_state.py`.

## Compatibility considerations
The formatter and the pipeline call this component through the rows of this Plan, so the delegation lands in the same pass; the push verdict changes for tests that accepted any remote's tracking ref, which is the intended narrowing.

## Security considerations
No relaxation: the query runs against the authorized remote only, the canonical path and URL guards in this module are untouched, and an unreadable fact still fails closed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/repository_state.py` | Unit | `uv run pytest tests/mcp_servers/git/test_repository_state.py` | Only the requested remote satisfies the push postcondition; two remotes sharing a branch name are decided independently |
| `scripts/mcp_servers/git/repository_state.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
One component decides the push outcome from the requested tuple plus captured merge and rebase state, and no push branch reads a tracking ref from a remote it was not asked about.

## Out of Scope
The bounded termination sequence in `scripts/mcp_servers/git/format_output.py` and the lock-scope change in `scripts/mcp_servers/git/write_protection_pipeline.py` (other rows of this Plan).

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
| 1 | Query credentials are `Needs confirmation` (UNK-02); proceeding with the authorized-remote-only recommendation | no | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (requested remote only), `REQ-002` (remote SHA comparison), `REQ-005` (reconciliation from captured state or a bounded query)
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `scripts/mcp_servers/git/repository_state.py`, `tests/mcp_servers/git/test_repository_state.py`
