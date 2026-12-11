## Goal
Capture the per-tool evidence once at snapshot time and return a structured postcondition result whose outcome follows the captured facts, so a missing fact is an unverifiable failure rather than a pass (REQ-003, facts carried in the snapshot; REQ-002, evidence gap named separately; REQ-001, attribution from evidence).

## Scope
**Release unit**: fail-open removal and attribution

## Assumptions
- The condition names postcondition_unverifiable and postcondition_mismatch are registered in `scripts/shared/error_codes.py`. Verification (20261211): they are **not registered yet** — the policy-config-contract plan (`plans/20261211-072357_gitreview006_git-policy-config-contract.md`) has generated its procedures but its batch has not landed, and `scripts/shared/error_codes.py` at HEAD contains no `postcondition_*` code. Row `implementations/20261211-091411_01_scripts_shared_error_codes.py.md` of that plan registers exactly these codes; this batch registers them additively in the row 6 step, before any audit-boundary use, and the Plan target-table row 6 records the added file. `scripts/audit_store/events.py:242` validates every reported `error_code` against `shared.error_codes.ERROR_CODES`, so an unregistered code raises `ValueError` there.
- The outcome vocabulary and `NO_AUTO_RETRY_OUTCOMES` in `scripts/shared/write_outcome.py` are unchanged (REQ-006), so the result carries only values that already exist.
- A fact that cannot be read at snapshot time is stored as None and reads as an evidence gap, which is the same rule `_query_or_default` already applies to snapshot queries.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this Plan owns the attribution unit first; the push-verification plan adds its remote-authority check after it.
- The module is the widest fan-in in the Git package (6 importers), so the returned shape change must be read by the sibling rows in the same pass.

## Design decisions
- `PostconditionResult` (new) is the single return shape of `verify_postcondition`: ok, message, condition, outcome. The caller stops mapping a rejection to one outcome.
- `confirmed_not_applied` is kept only when the captured facts prove the state is unchanged (nothing staged for add, HEAD unchanged for commit when the failure is the nothing-changed rule itself); a failure whose own evidence shows a change is the unknown outcome, and an evidence gap is the unknown outcome too, because no fact proves non-application.
- Condition selection is decided here and nowhere else: postcondition_mismatch when a captured fact contradicts the expectation, postcondition_unverifiable when a fact is missing or unreadable.

## Alternatives considered
- Keeping `(ok, message)` and letting the pipeline decide the outcome from the message text: rejected, message text is not a contract (`REQ-005` of the completed plan) and the pipeline cannot tell an evidence gap from a contradiction without re-reading the repository.

## Implementation
### Target file
`scripts/mcp_servers/git/repository_state.py`
### Procedure
Add the frozen evidence fields to the dataclass and capture them in `snapshot()` once: commit author name (new), staged entry count (new), unmerged entry count (new), and the per-remote tracking-ref hexsha map (new) for the requested remote. Return `PostconditionResult` (new) from `verify_postcondition`, and delete the null-handle success branch at `scripts/mcp_servers/git/repository_state.py:213-214`.
### Method
Every branch reads the captured fields instead of `post_state._repo`, so a closed or absent handle cannot change a verdict; a None field is the gap marker and yields the unverifiable condition. Keep the existing `_query_or_default` helper for capture, so bare repositories and API variance fail closed at snapshot time rather than at check time.
### Details
Current shape at HEAD `31b542d65`: the fail-open branch at `:213-214`; commit author, staged entries, unmerged entries, and remote tracking refs are read live through the handle (`:217`, `:230-252`, `:273-294`). The fields that already carry facts are `is_dirty`, `active_branch`, and `head_commit_hexsha`. Module size at HEAD is 17,665 B against the 32768 B gate, so the added frozen fields must stay data-only.

### Companion test files
- `tests/mcp_servers/git/test_repository_state.py`
  - Procedure: replace the unconditional mapping assertions at `:227,1034,1078,1100,1125,1156,1199` and the 5 conditional-assertion forms with per-tool evidence cases; a null handle or an unreadable captured fact asserts the unverifiable condition.
  - Validation: `uv run pytest tests/mcp_servers/git/test_repository_state.py`.

## Compatibility considerations
`verify_postcondition`'s return shape is read by the pipeline row and by 21 assertions in `tests/mcp_servers/git/test_git_service_dispatch.py`; both are rows of this Plan and change in the same pass. Callers that compared the message string are affected only in tests, since message text stays as detail.

## Security considerations
No relaxation: an evidence gap fails closed, and the protected-branch and ref-validity rules are untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/repository_state.py` | Unit | `uv run pytest tests/mcp_servers/git/test_repository_state.py tests/mcp_servers/git/test_git_write_postconditions.py` | Null handle and unreadable facts fail with the unverifiable condition; evidence-proven unchanged state still yields `confirmed_not_applied` |
| `scripts/mcp_servers/git/repository_state.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
No postcondition branch can pass on a missing handle, every branch reads only fields captured at snapshot time, and the result carries the condition name and the attributed outcome.

## Out of Scope
The Stage 7 mapping in `scripts/mcp_servers/git/write_protection_pipeline.py` and the formatter guards in `scripts/mcp_servers/git/format_output.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-163906 | 20261211-163906 | Captured-fact fields (head_commit_author, staged_entry_count, unmerged_entry_count, remote_ref_shas) added, the null-handle pass removed, and verify_postcondition returns PostconditionResult(ok, message, condition, outcome); the two condition codes were registered in scripts/shared/error_codes.py in this batch because the policy-config-contract registration row had not landed. |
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
- **Requirement ID**: `REQ-001` (evidence-based attribution), `REQ-002` (unverifiable versus mismatch), `REQ-003` (facts captured at snapshot time)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `scripts/mcp_servers/git/repository_state.py`, `tests/mcp_servers/git/test_repository_state.py`
