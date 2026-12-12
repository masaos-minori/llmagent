## Goal
Prove that the gate refuses reacquisition of an interrupted Git write through the already-resolved non-retryable flag, with no Git branch added to the decision logic (REQ-002, REQ-004; AC-2, AC-4).

## Scope
**Release unit**: Git behavior proofs

## Assumptions
- The row adds no branch: the refusal for Git comes from the flag value the dispatcher resolves from the `never` declaration in the earlier row of this Plan, so this document only proves the existing path with Git tool names.
- The outcome-based refusal already routes every member of the no-auto-retry set to reconciliation regardless of retry class (`scripts/mcp_servers/dedup_gate.py:188-250`), so no new rule is added for the recorded-outcome condition either.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the audit intent-before-dispatch work also touches this module, but this Plan changes no decision logic here, so the overlap is test coverage only; the file is re-read before editing as the issue requires.

## Design decisions
- The gate never reads the tool-policy map itself (D-4, recorded at `scripts/mcp_servers/dedup_gate.py:270-271`); the proof must exercise the flag as the dispatcher resolves it, not a Git special case.
- The companion proof uses Git tool names so the pins name the tools the Plan decides about; existing cases use `web_search`, which proves the mechanism but not the Git membership.

## Alternatives considered
- Adding a Git-specific refusal branch: rejected — the declared policy is already the authority, and a branch would duplicate an existing rule while breaking D-4.

## Implementation
### Target file
`scripts/mcp_servers/dedup_gate.py`
### Procedure
Re-read the module at the working revision and confirm the acquisition call at `scripts/mcp_servers/dedup_gate.py:281` passes the already-resolved declared policy as the interrupted-recovery permission with no tool-name branch; the decision logic is not edited. The row is carried by the companion module, which adds the Git-name cases for the interrupted-row reopen refusal and the attempt cap.
### Method
The proof asserts the refusal shape the existing no-auto-retry rule already produces (code dedup_unreplayable, routed to reconciliation, stored row not mutated) for a Git tool name once the declaration lands, so the assertion is on the flag's resolved value, not on a new code path.
### Details
Current shape at HEAD `31b542d65`: `_persisted_outcome` at `:188-201`, `_no_auto_retry_refusal` at `:203-249`, D-4 comment at `:270-271`, the flag pass-through at `:281`. Module size at HEAD is 17,478 B against the 32768 B gate; radon reports grade A (2.81 average). No edit is made, so both stay unchanged.

### Companion test files
- `tests/shared/test_mcp_dedup.py`
  - Procedure: add Git tool-name cases following the existing permission pins at `tests/shared/test_mcp_dedup.py:458-504`: `test_git_name_interrupted_row_refused_without_permission (new)` asserts the reopen refusal leaves the row and appends no history entry, and `test_git_name_attempt_cap_reports_uncertain_outcome (new)` asserts the capped row reports the uncertain outcome regardless of permission; the refusal must not mutate the stored row.
  - Validation: `uv run pytest tests/shared/test_mcp_dedup.py`.
  - Batch note (owner decision, 20261212): row 09 (`tests/shared/test_mcp_dedup.py`) is not in the current batch, so these two cases are not added here; the procedure will be generated separately. The Git-name proof for the same two conditions in this cycle is the case pair added by row 08 (`tests/mcp_servers/test_mcp_dispatch.py::TestDurableDedupGitToolNames::test_interrupted_row_refuses_reacquisition` and `::test_attempt_cap_reports_uncertain_outcome`), which exercises the flag as the dispatcher resolves it. `tests/shared/test_mcp_dedup.py` was re-run unchanged and stays green.

## Compatibility considerations
The proof cannot pass before the declaration row lands, which is why this row, the dispatch row, and the test rows form the declared release unit. No existing case changes meaning.

## Security considerations
No change: the fail-closed posture the component registry records for `git-mcp` is strengthened only through the declaration, not through new gate logic.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/dedup_gate.py` | Unit | `uv run pytest tests/shared/test_mcp_dedup.py` | An interrupted Git row is refused and routed to reconciliation; the stored row is not mutated |
| `scripts/mcp_servers/dedup_gate.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The interrupted-recovery refusal for Git tool names is proven through the resolved flag with no Git branch in the module, and the stored-row immutability pin passes.

## Out of Scope
The dispatch storeless decision in `scripts/mcp_servers/dispatch.py` and the dispatch decision cases in `tests/mcp_servers/test_mcp_dispatch.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-081342 | 20261212-090348 | Files: `scripts/mcp_servers/dedup_gate.py`, `tests/shared/test_mcp_dedup.py`. No edit: re-read at the working revision and confirmed the acquisition call at `:281` passes the already-resolved declared policy as `allow_interrupted_recovery=retryable` with no tool-name branch. Details claims hold (188, 203, 271, 281; module 17,478 B). |
| 2 | Add or update tests per Validation plan (companion) | N/A | — | — | Row 09 was excluded from this batch by owner decision, so its two Git-name cases were not added here; the procedure will be generated separately. The Git-name proof for the same two conditions in this cycle is row 08's pair in `TestDurableDedupGitToolNames`. `tests/shared/test_mcp_dedup.py` was re-run unchanged and stays green. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | ruff + mypy clean; check_module_size OK; gates Pass. Full suite run 2: 21 failures, all baseline-known. Run 1's 3 new failures were load flaky and not baselined. diff-cover: no measurable lines in the diff. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows (rows 05, 06). |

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
- **Requirement ID**: `REQ-002`, `REQ-004`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`, `tests/shared/test_mcp_dedup.py`
