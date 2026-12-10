## Goal
Update the pinned vocabulary size and the emitted-code parametrization for the codes this Plan adds, so the guard reflects the single definition and a code outside the set is still refused (REQ-006, AC-5).

## Scope
**Release unit**: closed vocabulary

The count guard for the codes plan row 1 declares. The refusal path is already pinned by this module, so the change is the count, the parametrization, and the acceptance of a new member.

## Assumptions
- The pin is `assert len(SECURITY_REASON_CODES) == 38` (`tests/shared/test_security_result_dto.py`), not 30: the plan's 30 was the count at the plan's revision, and the set already carried other plans' codes before this Plan. Adversarial verification against the current source, recorded 2026-12-10: the set holds 51 members, so the pin reads the current count, which is the assertion that keeps the vocabulary closed at this revision. Plan row 1's codes are the 9 prerequisite codes plus the 3 availability-hint codes confirmed as this Plan's additions to the same set (decision recorded 2026-12-09), which is 12 codes, not 10.
- The count is asserted against the set the constants compose, so the test holds no definition of its own; the parametrization names the constants rather than string values.
- `tests/shared` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- `__post_init__` refuses a check-level `reason_code` outside the set (`scripts/shared/security/result_dto.py`); the existing refusal case keeps passing, so the count change is the only pin this row moves.
- Finding recorded 2026-12-10: this module has one pre-existing mypy error on an unchanged line (`assert_non_secret(...) is None`, `func-returns-value`). The fix is not this row's scope, so the row reports the error; the added lines are mypy-clean on their own.
- Baseline at the current revision: `uv run pytest tests/shared/test_security_result_dto.py -q` fails only on the pinned count (39 passed, 1 failed) because plan row 1 landed before this row; the parametrized codes add to the count. Observed 39 cases before this row and 51 with it.
- The naming convention the parametrization asserts is the module's own: constant `REASON_<NAME>` with the lowercase snake-case value (`scripts/shared/security/result_dto.py`).

## Design decisions
- Assert the count against the table plan row 1 declares rather than against a locally written list, so the test cannot hold a definition of its own.
- Assert each new code as an accepted check-level value through the existing parametrization, because that is the assertion that proves a code is a member, not merely a constant.

## Alternatives considered
- Drop the pinned count and compare the set against the constants: rejected, because the pinned count is the guard the plan names, and removing it would let a code be added to the constants without entering the set.
- Assert only the count: rejected, because AC-5 requires every emitted code to be a member, which the parametrization is the only assertion for.

## Implementation
### Target file
`tests/shared/test_security_result_dto.py`
### Procedure
1. Update `assert len(SECURITY_REASON_CODES) == 38` (`tests/shared/test_security_result_dto.py`) to 51, the count the current set holds, which includes the 12 codes plan row 1 declares.
2. Add the 12 codes plan row 1 declares — the 9 prerequisite codes and the 3 availability-hint codes confirmed as this Plan's additions — to the emitted-code parametrization, so each is accepted as a check-level `reason_code`.
3. Keep the refusal case for a code outside the set passing unchanged (AC-5).
4. Keep the `assert_non_secret` rule pinned: no new code carries a value, a path, or a user name (`scripts/shared/security/result_dto.py`, AC-5).

### Method
Pin updates in an existing module; no new fixture, no marker, no baseline entry.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The count must match the set at the current revision, 51. The blocker's decision was confirmed on 2026-12-09: `capability_unavailable` and the two other availability-hint codes are members owned by `scripts/shared/security/result_dto.py`, which `scripts/shared/mcp_health.py` and `scripts/shared/mcp_health_contract.py` reference rather than redefine, so the pinned count includes them.

### Companion test files
N/A: this row is the test row for plan row 1; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan row 1 landing in plan order: the count fails until the constants exist, which is why the closed-vocabulary unit includes phases 1 and 6.
- `tests/shared/test_mcp_health_contract.py` (plan row 20) pins the health vocabulary from the other side; both pins must agree on names and membership.
- Existing shellmcp001 pins for its own codes are unchanged.

## Security considerations
- The count guard is what keeps the vocabulary closed: an unlisted code cannot be emitted, so a state is either named or reported through an existing code (AC-5).

## Rollback considerations
N/A: restore the count to 30 and remove the parametrized codes; no production behavior changes from this row.

## Validation plan
- `uv run ruff check tests/shared/test_security_result_dto.py`, `uv run mypy tests/shared/test_security_result_dto.py`.
- `uv run pytest tests/shared/test_security_result_dto.py -q` (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).
- `uv run python tools/run_validation_gates.py` after `git add -N` for this document.

## Completion criteria
- The set holds 51 members and each of plan row 1's 12 codes is accepted as a check-level `reason_code` (AC-5).
- A code outside the set is still refused at `__post_init__` (AC-5).
- No new code carries a path, a value, or a user name (AC-5).

## Out of Scope
- The constants themselves (plan row 1) and the health-vocabulary membership decision (plan row 2).
- Which state each code is emitted for (plan rows 5, 6, 7, 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan row 1. Files: tests/shared/test_security_result_dto.py. Pin count corrected against the source: 38 at the current revision, 51 now. Parametrization gains the 12 codes plan row 1 declares (9 prerequisite + 3 availability-hint), each named through the result_dto constants. Blocker resolved by the 2026-12-09 owner decision that result_dto owns the three availability-hint codes. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 1. Test row for plan row 1. 53 collected cases (39 before the row). Refusal case for a code outside the set and the assert_non_secret pins pass unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Closed-vocabulary unit: validation runs with plan row 20. . Targeted run: 53 passed. ruff format/check pass, mypy reports only the pre-existing error on the unchanged assert_non_secret line (recorded as a finding), check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Vocabulary enumeration is plan row 31. N/A: no documentation row matched the scope of this procedure; the vocabulary enumeration is plan row 31 with its own procedure document. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `capability_unavailable` is recorded as a new addition because no such constant or code exists in `scripts/`, `docs/`, or `tests/`, while the plan calls it the shared vocabulary constant; the pinned count depends on that decision. Needs owner confirmation. Needs-Confirmation. | Yes | 2026-12-09 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-006
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/shared/test_security_result_dto.py`
