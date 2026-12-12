## Goal
Show at the Git call boundary that a write whose recorded outcome is the uncertain member is refused and routed to reconciliation, and that the stored outcome column carries the attributed outcome (REQ-004, REQ-005; AC-4, AC-5).

## Scope
**Release unit**: Git behavior proofs

## Assumptions
- The attributed outcome value is decided by the completed write-outcome-evidence plan; this row asserts that the value reaches the stored row through the call boundary, it does not re-decide attribution.
- This row is a standalone document because no single code row names it; the current module reaches `dispatch_tool()` through the server call path and supplies an idempotency key only in the reachability probe `test_advertised_enabled_registered_reachable_sets_match` at `tests/mcp_servers/git/test_mcp_git.py:461`, with no case asserting the stored outcome or a refusal.
- The stored outcome is read through `scripts/shared/mcp_dedup_rows.py` per the Plan's Reference Files; no schema change is involved, so `rules/persisted-schema-change.md` does not apply.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sibling Git MCP plans add their own cases to this module after this Plan.

## Design decisions
- The cases run at the integration level through the same server fixture the module already uses, so the boundary proves the whole path from the declared policy through the gate refusal, matching the Plan's Validation plan row for this module.
- The refusal case asserts the stored row is not mutated by the refusal, following the terminal-row immutability pin kept in `tests/shared/test_mcp_dedup.py` (another row of this Plan).

## Alternatives considered
- Asserting only the response shape: rejected — the issue asks that the recorded outcome be readable through the stored row, so the case must read the row, not only the response.

## Implementation
### Target file
`tests/mcp_servers/git/test_mcp_git.py`
### Procedure
Add to `TestDispatchContract` at `tests/mcp_servers/git/test_mcp_git.py:402`: `test_git_write_with_uncertain_recorded_outcome_is_refused_and_routed (new)` — a Git write call that records the uncertain outcome for a key is refused on a repeat call with the same key and routed to reconciliation, and the refusal leaves the stored row unchanged; `test_git_write_stored_outcome_carries_the_attributed_value (new)` — after a dispatched Git write, the stored outcome column read through `scripts/shared/mcp_dedup_rows.py` carries the attributed outcome.
### Method
Both cases key the call with an idempotency key so the dedup gate engages, use the module's existing fixture, and assert the refusal code and routing the existing no-auto-retry rule produces; no other server's path is involved (AC-6).
### Details
Current shape at HEAD `31b542d65`: `TestDispatchContract` at `:402`, the single key-bearing probe case at `:431-464` with the header at `:461`; the module is 465 lines. No case currently asserts the stored outcome or a dedup refusal.

Re-verified at the working revision (20261212): the class is at `tests/mcp_servers/git/test_mcp_git.py:458` and the probe case at `:487`; the module was 794 lines before these two cases were added. The claims hold, only the line numbers drifted. Both cases were added after the probe case in the class.

## Compatibility considerations
The cases cannot pass before the declaration row lands, which is why this row is inside the declared release unit. Existing cases in this module keep their meaning.

## Security considerations
N/A: test only; the cases use a temporary repository fixture, not a production path.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_mcp_git.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | A Git write with a recorded uncertain outcome is refused, and the stored outcome column carries the attributed outcome |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Both cases pass and show that the refusal and the stored outcome come from the existing rules applied to a Git tool name, with no schema change.

## Out of Scope
The outcome attribution rules (the completed write-outcome-evidence plan), the gate permission pins in `tests/shared/test_mcp_dedup.py`, and the dispatch decision cases in `tests/mcp_servers/test_mcp_dispatch.py` (other rows and plans).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-081342 | 20261212-090348 | Files: `tests/mcp_servers/git/test_mcp_git.py`. Added `test_git_write_with_uncertain_recorded_outcome_is_refused_and_routed` and `test_git_write_stored_outcome_carries_the_attributed_value` to `TestDispatchContract` (now at `:458`, probe case at `:487`), with a per-test durable store and the injected policy map carrying `never` for the Git tool under test. |
| 2 | Add or update tests per Validation plan | Completed | 20261212-090348 | 20261212-090348 | Both cases pass; the existing contract case in the class is unchanged (3 passed for the class). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | ruff format + check clean; check_module_size OK; gates Pass. Full suite run 2: 21 failures, all baseline-known. Run 1's 3 new failures were load flaky and not baselined. diff-cover: no measurable lines in the diff. |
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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `tests/mcp_servers/git/test_mcp_git.py`
