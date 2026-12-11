## Goal
Remove the null-handle pass in the formatter's remote-ref and conflict guards so a snapshot without captured facts fails instead of succeeding, and read the captured evidence rather than the live handle (REQ-002, an evidence gap is a failure; REQ-003, checks read only captured facts).

## Scope
**Release unit**: fail-open removal and attribution

## Assumptions
- The condition names postcondition_unverifiable and postcondition_mismatch are registered in `scripts/shared/error_codes.py`. Verification (20261211): they are **not registered yet** — the policy-config-contract plan (`plans/20261211-072357_gitreview006_git-policy-config-contract.md`) has generated its procedures but its batch has not landed. Row `implementations/20261211-091411_01_scripts_shared_error_codes.py.md` of that plan registers exactly these codes; this batch lands that registration additively as a prerequisite step (recorded in the repository-state row's Notes); this document reports them, it does not register them.
- The captured facts are the fields the earlier row of this Plan adds to `scripts/mcp_servers/git/repository_state.py` (another row); this document reads them through the snapshot, so the import direction stays `git_service -> format_output`.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the pull-preview and push-verification plans add their own formatter cases to the same companion module after this Plan.

## Design decisions
- A guard that cannot read its fact returns the unverifiable condition, keeping it distinguishable from a contradiction, which is what AC-2 requires in the result, the audit record, and the tests.

## Alternatives considered
- Keeping the pass for test doubles: rejected, the pass is what turns a missing fact into a success; the companion fixtures give explicit facts instead.

## Implementation
### Target file
`scripts/mcp_servers/git/format_output.py`
### Procedure
In `_remote_ref_matches`, replace the early return for a handleless snapshot (`scripts/mcp_servers/git/format_output.py:248-249`) with a failure that reports the unverifiable condition, and read the tracking-ref map captured in the snapshot. In `format_pull`, drop the `post._repo is not None` guard at `:294` so the captured conflict count is always evaluated.
### Method
Both guards decide from fields, not from a handle: the missing-remote and missing-ref cases stay failures, and an unreadable captured fact is the gap case, so the two conditions remain distinguishable.
### Details
Current shape at HEAD `31b542d65`: `:248-249` returns True for a handleless snapshot; `:294` skips the conflict check silently when the handle is None. Both are reachable from `format_push` and `format_pull` inside the per-repository lock.

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: invert the pass-through assertion at `:661` to an unverifiable failure, and add per-tool captured-evidence cases for the remote-ref and conflict guards.
  - Validation: `uv run pytest tests/mcp_servers/git/test_format_output.py`.

## Compatibility considerations
The inverted assertion changes behaviour other tests reach through doubles that default to success; the sibling test rows replace those doubles with fixtures that give explicit facts in the same pass.

## Security considerations
No relaxation: remote allowlisting and URL redaction in this module are unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | A handleless snapshot fails the remote-ref and conflict checks instead of passing |
| `scripts/mcp_servers/git/format_output.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Neither guard can pass on missing facts, and both decide from fields captured at snapshot time.

## Out of Scope
The captured-field definitions in `scripts/mcp_servers/git/repository_state.py` (another row of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-163906 | 20261211-163906 | format_pull and format_push read the captured facts and raise WriteOutcomeError with the attributed pair; the null-handle pass in _remote_ref_matches was removed. |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261211-163906 | 20261211-163906 | Companion test row landed in the same batch. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163906 | 20261211-163906 | Targeted pytest, ruff, mypy, full suite, coverage xml, diff-cover --fail-under=90 (100% on the git target files), check_module_size. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-163906 | 20261211-163906 | docs/22_mcp/mcp_04_05_git.md is the documentation row of this plan. |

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
- **Requirement ID**: `REQ-002` (an evidence gap is a failure), `REQ-003` (checks read captured facts)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `tests/mcp_servers/git/test_format_output.py`
