## Goal
Assert the record's `outcome` as the value the shared derivation rule produces from the code, with the pre-spawn and post-spawn cases, so the rule row 15 applies is proven from the writer rather than from the wire flag (REQ-011, REQ-015).

## Scope
**Release unit**: Code carrier and audit derivation
One existing test file. The file is the test row for two code rows (15 and 16), so it carries its own document rather than being a companion of either.

## Assumptions
- `tests/agent/test_tool_audit.py:735-744` asserts `outcome == "error"` for `is_error=True` with `error_code == "denied"`; `denied` is a refusal before the tool's work, so the asserted value at `:742` becomes `rejected` under the rule. The assertion is replaced, not extended (REQ-011, AC-3).
- `tests/agent/test_tool_audit.py:218-224` asserts `outcome == "ok"` for a completed call; it stays valid through the rule's completed-call branch, so it is not replaced.
- `tests/agent/test_tool_audit.py:746-756` parametrizes `error_type` over `""` and `"tool"` and asserts counting and reporting only, so it must keep passing without an outcome assertion: a non-shell consumer that reports no code is unaffected by the rule.
- The file is in a classified area (`tools/check_test_taxonomy.py:66-70`) and is tracked in the baseline at `tools/test_taxonomy_baseline.txt:153` because it carries no marker today. Marking the changed and new cases `@pytest.mark.contract` makes the module classified, which the gate reports as `baseline-entry-classified` (the baseline must shrink), so the baseline entry is removed in the same change and the module gains the requirement citation the gate requires for a `contract` module.
- The retained pins that record observed behavior with no requirement source stay `characterization`; only the cases traceable to REQ-011 are `contract`, so the two kinds do not mix inside one assertion (the gate reads the module source text for the citation).
- The assertions read the contract event through the shared audit-client fixture (`audit_client_fixture`, `_appended()`), so they assert `event.outcome` and `event.error_code`, not the detail payload.

## Design decisions
- Assert the outcome from the code with no `is_error` input in the case, so the test proves the writer no longer derives the record from the response flag; the case passes `is_error=True` and a refusal code and asserts `rejected`, which is the disagreement the plan names.
- Keep the three rule branches as three separate cases (pre-spawn refusal, post-spawn failure, completed call), so a rule that reads `is_error` fails one of them instead of passing all three.
- Keep the counting and reporting cases unchanged, so the test does not accidentally assert the rule through a path that reports no code.

## Alternatives considered
- Mark the whole module `contract`: rejected, because the module's remaining cases record observed behavior with no requirement source, and the taxonomy gate would then require a citation the module does not have for them.
- Assert `rejected` for the `denied` case through the approval writer instead of the exec writer: rejected, because the plan's rule is the one the exec writer applies to a shell refusal, and the approval path's `rejected` assertion at `:162` already records a different decision point.

## Implementation
### Target file
`tests/agent/test_tool_audit.py`
### Procedure
1. Change the assertion at `tests/agent/test_tool_audit.py:742` from `outcome == "error"` to `outcome == "rejected"` for the pre-spawn refusal case (`error_code == "denied"`) and mark the case `@pytest.mark.contract` with the REQ-011 citation.
2. Add the post-spawn case: a completed call that failed after spawn asserts `error` with a post-spawn code, so the case proves the second rule branch (REQ-011, AC-3).
3. Add the completed-call case asserting `ok` from a code, alongside the existing `:218-224` assertion, so the third rule branch is asserted from the code rather than from `is_error`.
4. Add the requirement citation to the module docstring and remove the baseline entry at `tools/test_taxonomy_baseline.txt:153` in the same change.
5. Keep `:746-756` unchanged (counting and reporting only).

### Method
Test-only change in one file; existing `audit_client_fixture` and `_appended()` helpers, no new fixture. Line-level change, not structural.

### Details
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The file is a workitem-tracked test file, so the requirement citation form the gate reads must be one of the three forms `tools/check_test_taxonomy.py` accepts.

### Companion test files
N/A: this row is the test row shared by two code rows, so it carries its own document rather than being a companion.

## Compatibility considerations
- `tests/agent` must keep passing; the assertion at `:742` is the only existing assertion this row changes.
- `tests/agent/test_tool_models.py` (Plan row 27, row 13's companion) asserts the DTO side of the same rule, so the two files must name the same codes.
- `scripts/agent/tool_audit.py` (row 15) must land in the same release unit, otherwise this file asserts behavior the writer does not implement.

## Security considerations
- The outcome is the safety record for an execution that cannot be replayed; asserting it from the code is what prevents a partially applied run from being recorded as a clean success (AC-3).

## Rollback considerations
N/A: revert the commit together with rows 15 and 16, which define the asserted behavior, and restore the baseline entry removed here.

## Validation plan
- `uv run pytest tests/agent/test_tool_audit.py -q`.
- `uv run python tools/check_test_taxonomy.py` (the baseline entry removal and the citation), `uv run python tools/check_mock_patch_targets.py` for any new patch, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The pre-spawn refusal asserts `rejected`, the post-spawn failure asserts `error`, the completed call asserts `ok`, each from the code, and no assertion derives the outcome from `is_error` (REQ-011, REQ-015, AC-3, AC-5, AC-8, AC-12).
- The taxonomy gate passes with the baseline entry removed and the citation present.

## Out of Scope
- The derivation rule itself (rows 4 and 15).
- The consumer that forwards the code (row 16).
- The documented rule statement, which is Plan row 30.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on row 15, whose derivation-rule placement is pending owner confirmation. Not blocking for the test design. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is itself the test row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 30 of the Plan. |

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
- **Requirement ID**: REQ-011, REQ-015
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `tests/agent/test_tool_audit.py`
