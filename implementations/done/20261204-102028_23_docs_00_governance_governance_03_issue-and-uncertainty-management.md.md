## Goal
- Close Known Issue `SHARED-007` in the governance file only after the failure contract, its implementation and its tests are complete, with the evidence recorded (`REQ-011` / `AC-5`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` only.

## Assumptions
- The entry is present with `Status: open` at HEAD (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:254-272`) and must stay open until this row's evidence exists (plan row 23, `AC-5`).
- The evidence is the completion of rows 7 through 10 — the contract definition, the enforcement point and the passing tests in `tests/agent/test_context_budget.py` — plus the secret-safety validation in `tests/agent/test_diagnostic_store_security.py`, which is the validation the plan names for this row.
- This row writes no document body text: the prose documentation belongs to amem009, and the plan states that only the governance entry is a document row here.
- The file is baselined for the size gate, so removal must not push it past the recorded ceiling (`check_skill_size.py`, reported as a baselined file in the plan).

## Design decisions
- Remove the entry rather than mark it resolved with a stale claim: the governance rule in the same file states that an entry is removed once it is confirmed, so the removal is the recorded action, and the evidence for `AC-5` must be stated at removal time.
- Keep the entry untouched while any part of the evidence is missing; no status change to `confirmed` is made before the tests pass.

## Alternatives considered
- Closing the entry when the contract is only decided, without the implementation and tests: rejected by `AC-5`, which requires all three.
- Leaving the entry open indefinitely and writing the contract into prose here: rejected, the prose is amem009's scope and this file holds entries, not specifications.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. Confirm the three evidence parts exist: the contract as defined by row 8, the enforcement point implemented by row 10, and the passing tests for the failure cases in `tests/agent/test_context_budget.py`.
2. Remove the `SHARED-007` entry from `### Active Items` in Part 1, following the entry shape defined by `### Entry Template` in the same file, and record the evidence reference in the commit message rather than in the document body.
3. Do not renumber or reorder the remaining entries, and do not edit Part 2.

### Method
- Entry removal only; no new entry, no status-value change, no body text.

### Details
- The commit message names the test run that provides the evidence, since the document itself carries no evidence section.

## Compatibility considerations
- `tests/agent/test_diagnostic_store_security.py` validates the same contract from the storage side; it must pass before the entry is removed.
- No other document links to `SHARED-007`; the plan's Document References record shows the entry is referenced only by its own `Related` field.

## Security considerations
- N/A: the entry records a contract status, no content, secrets or personal data (REQ-010).

## Rollback considerations
- N/A: revert the commit; the row is one entry removal.

## Validation plan
- `uv run python tools/check_docs_content_policy.py --strict` — the plan's validation for this row (`REQ-011` / `AC-5`).
- `uv run python tools/check_docs_structure.py 'docs/00_governance/*.md'` and `uv run python tools/check_docs_quality.py` for the edited document.
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- `SHARED-007` is absent from Part 1 Active Items, and its removal is supported by the contract, the implementation and a passing test run recorded in the commit message.
- The document passes the structure, quality and content-policy checks.

## Out of Scope
- Prose documentation of the contract, categories and reduction order (amem009), the contract definition itself (row 8), the enforcement implementation (row 10), the tests in `tests/agent/test_context_budget.py` (plan Tests).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the contract, implementation and tests exist | Completed | — | 20261204-175000 | All three evidence parts exist at HEAD: the contract is `scripts/agent/context_budget.py` (categories, reduction order, protected set, fail-closed conditions, `evaluate_budget()`), the enforcement point is the single check immediately before `llm.stream()` in `scripts/agent/llm_turn_runner.py` with `ContextBudgetExceededError` mapped to `context_budget_exceeded` in `scripts/agent/llm_turn_executor.py`, and the failure cases run: `tests/agent/test_context_budget.py` 28 passed, `tests/agent/test_diagnostic_store_security.py` 49 passed (20261204 targeted run, `-p no:randomly`). |
| 2 | Remove the `SHARED-007` entry and record the evidence in the commit message | Completed | — | 20261204-175200 | Removed from Part 1 Active Items in ID order without renumbering or reordering, Part 2 untouched. Verification finding: the plan's Compatibility claim that no other document references `SHARED-007` is false — four lines still describe the failure behavior as undefined and cite the entry: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:379`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md:61` and `:119`, `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md:43`. The entry's own Resolution Target also says "documented", which is amem009's open prose work. Confirmed with the user (20261204): the removal stands, the four stale lines are reported only and are not edited here, because prose is out of this row's scope; amem009 must rewrite them to the implemented contract. Evidence is recorded in the commit message, not in the document body. |
| 3 | Run the documentation checks and the validation sequence (`rules/toolchain.md`) | Completed | — | 20261204-175400 | `check_docs_content_policy.py --strict` no issues; `check_docs_structure.py 'docs/00_governance/*.md'` passes; `check_docs_quality.py` passes; `check_skill_size.py` reports no new violation with the entry removed; `check_docs_consistency.py` clean for `shared` and `db`, and the only `agent` warning is the pre-existing `/db` one, unrelated to this row. `check_known_deviation_sync.py` and `check_needs_confirmation_inventory.py` pass, so no baseline or inventory entry tracks the removed ID. Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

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
- **Requirement ID**: `REQ-011` (closure evidence for `SHARED-007`) / `AC-5`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
