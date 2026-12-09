## Goal
Assert the record's `outcome` as the value the shared derivation rule produces from the code, with the pre-spawn and post-spawn cases, so the rule row 15 applies is proven from the writer rather than from the wire flag (REQ-011, REQ-015).

## Scope
**Release unit**: Code carrier and audit derivation
One existing test file. The file is the test row for two code rows (15 and 16), so it carries its own document rather than being a companion of either.

## Assumptions
- `tests/agent/test_tool_audit.py:734-744` asserts `outcome == "error"` (`:742`) for `is_error=True` with `error_code == "denied"` (`:741`); `denied` is a refusal before the tool's work, so the asserted value at `:742` becomes `rejected` under the rule. The assertion is replaced, not extended (REQ-011, AC-3). The pinned `error_code` is already a domain-code member of the closed set (the derived `ERROR_CODES` at `scripts/audit_store/events.py:64`, whose source is `scripts/shared/error_codes.py` where `denied` is at `:49`; the pre-execution citation `scripts/audit_store/events.py:73` named an entry inside the set — Step 3b correction, plan amendment row 35), so this case asserts the domain code, not the security reason code (`scripts/shared/security/result_dto.py:59`), which stays in `details_json`. Post-execution: row 15 already aligned the value, so the case is `:734-747` with `error_code` at `:741` and the outcome assertion at `:745`; this row adds the marker and the citation, not the value.
- `tests/agent/test_tool_audit.py:218-224` asserts `outcome == "ok"` for a completed call (`:223`); it stays valid through the rule's completed-call branch, so it is not replaced.
- `tests/agent/test_tool_audit.py:746-757` parametrizes `error_type` over `""` and `"tool"` and asserts counting and reporting only (`assert not fixture.events` at `:757`), so it must keep passing without an outcome assertion: a non-shell consumer that reports no code is unaffected by the rule.
- The file is in a classified area (`tools/check_test_taxonomy.py:66-70`) and is tracked in the baseline at `tools/test_taxonomy_baseline.txt:153` because it carries no marker today. Marking the changed and new cases `@pytest.mark.contract` makes the module classified, which the gate reports as `baseline-entry-classified` (the baseline must shrink), so the baseline entry is removed in the same change and the module gains the requirement citation the gate requires for a `contract` module.
- The retained pins that record observed behavior with no requirement source stay `characterization`; only the cases traceable to REQ-011 are `contract`, so the two kinds do not mix inside one assertion (the gate reads the module source text for the citation).
- The assertions read the contract event through the shared audit-client fixture (`audit_client_fixture`, `_appended()`), so they assert `event.outcome` and `event.error_code`, not the detail payload.

## Design decisions
- Assert the outcome from the code with no `is_error` input in the case, so the test proves the writer no longer derives the record from the response flag; the case passes `is_error=True` and a refusal code and asserts `rejected`, which is the disagreement the plan names.
- Keep the three rule branches as three separate cases (pre-spawn refusal, post-spawn failure, completed call), so a rule that reads `is_error` fails one of them instead of passing all three.
- The post-spawn case is asserted with `is_error=False`, because that is the disagreement the plan names: a handler that returned normally after the spawn recorded `ok` from the flag, so the case proves the code decides. The completed-call case takes the `tool` fallback code (`scripts/shared/error_codes.py:69`), which names no failure stage, because no stage code can belong to a completed call; the assertion is the rule's completed branch read through a code rather than through the absence of one.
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
3. Add the completed-call case asserting `ok` from a code, alongside the existing `:218-224` assertion, so the third rule branch is asserted from the code rather than from `is_error`. The code the case uses is the `tool` fallback, which names no failure stage.
4. Add the requirement citation to the module docstring and remove the baseline entry at `tools/test_taxonomy_baseline.txt:153` in the same change.
5. Keep `:746-757` unchanged (counting and reporting only).

### Method
Test-only change in one file; existing `audit_client_fixture` and `_appended()` helpers, no new fixture. Line-level change, not structural.

### Details
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The file is a workitem-tracked test file, so the requirement citation form the gate reads must be one of the three forms `tools/check_test_taxonomy.py` accepts.

### Companion test files
N/A: this row is the test row shared by two code rows, so it carries its own document rather than being a companion.

## Compatibility considerations
- The assertion at `tests/agent/test_tool_audit.py:778` is the only existing assertion this row changes (the value was aligned by row 15; this row adds the marker and the citation), and `tests/agent` must keep passing.
- `tests/agent/test_tool_models.py` (Plan row 27, row 13's companion) asserts the DTO side of the same rule, so the two files must name the same codes.
- `scripts/agent/tool_audit.py` (row 15) must land in the same release unit, otherwise this file asserts behavior the writer does not implement.
- Finding recorded 2026-12-08: the writer's own docstring for `audit_tool_exec()` still states that `is_error` becomes `outcome`, which is the behavior row 15 replaced. Row 15's procedure contained no docstring statement and row 30 covers `docs/`, so that wording has no owner in this plan; it is reported to the owner as 不明 and this row does not change it. Resolved the same day by the owner's decision to treat it as row 15's file change: the docstring at `scripts/agent/tool_audit.py:427-430` now states that `outcome` is the value the shared rule produces from the reported code and that `is_error` is the rule's `failed` input, read only when no code is reported.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-235500 | 20261209-000500 | Step 3b recorded before implementation. Citation corrected: the pinned error_code is a domain-code member of the derived set at scripts/audit_store/events.py:64, whose source is scripts/shared/error_codes.py (denied at :49), so the pre-execution citation scripts/audit_store/events.py:73 named an entry inside the set. Implemented: pytestmark = pytest.mark.characterization at tests/agent/test_tool_audit.py:55, the module docstring carries the REQ-011 citation, and the three rule branches are three contract cases (pre-spawn refusal at :765-778 with the outcome assertion at :778, post-spawn failure at :238-248 asserted with the flag clear, completed call at :250-260 through the tool fallback code that names no stage), so no case derives the outcome from is_error. The baseline entry for this module at tools/test_taxonomy_baseline.txt:153 is removed in the same change, which the gate reports as baseline-entry-classified while the marker is present. The existing completed-call pin moved from :223 to :230 and stays. One finding recorded in Compatibility and reported to the owner as 不明: the writer docstring in scripts/agent/tool_audit.py still states that is_error becomes outcome, which row 15 replaced, and no row in this plan owns that wording. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row is itself the test row, so the change described in step 1 is the test. No new fixture: the cases use the existing audit_client_fixture and _appended() helper, and _make_ctx with the registry so the append path is the one under test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-000500 | 20261209-001500 | ruff format --check and ruff check pass, mypy with the CI invocation reports no issues, check_test_taxonomy reports no findings with the baseline entry removed and the citation present, check_mock_patch_targets no findings, check_docstrings no new violations, run_validation_gates pass. tests/agent/test_tool_audit.py passes 67 tests (65 plus the two added cases), three consecutive runs with the same result. mark_procedure_new_symbols list reports no missing-symbol findings for this document. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 30 of the Plan, which has its own procedure document. |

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
