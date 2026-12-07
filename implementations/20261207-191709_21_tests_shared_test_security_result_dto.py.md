## Goal
Update the pinned vocabulary size and the emitted-code parametrization for the codes this Plan adds, so the guard reflects the single definition and a code outside the set is still refused (REQ-006, AC-5).

## Scope
**Release unit**: closed vocabulary

The count guard for the codes plan row 1 declares. The refusal path is already pinned by this module, so the change is the count, the parametrization, and the acceptance of a new member.

## Assumptions
- The pin is `assert len(SECURITY_REASON_CODES) == 30` (`tests/shared/test_security_result_dto.py:80`); after plan row 1 the count is 40, the 30 current members plus the 10 codes plan row 1 declares.
- `tests/shared` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- `__post_init__` refuses a check-level `reason_code` outside the set (`scripts/shared/security/result_dto.py:141`); the existing refusal case keeps passing, so the count change is the only pin this row moves.
- Baseline at the current revision: `uv run pytest tests/shared/test_security_result_dto.py -q` passes; the parametrized codes add to the count.
- The naming convention the parametrization asserts is the module's own: constant `REASON_<NAME>` with the lowercase snake-case value (`scripts/shared/security/result_dto.py:16-44`).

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
1. Update `assert len(SECURITY_REASON_CODES) == 30` (`tests/shared/test_security_result_dto.py:80`) to 40, the count plan row 1's table states.
2. Add the 10 new codes to the emitted-code parametrization, so each is accepted as a check-level `reason_code`.
3. Keep the refusal case for a code outside the set passing unchanged (AC-5).
4. Keep the `assert_non_secret` rule pinned: no new code carries a value, a path, or a user name (`scripts/shared/security/result_dto.py:85`, AC-5).

### Method
Pin updates in an existing module; no new fixture, no marker, no baseline entry.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The count must match plan row 1's table; if the owner confirms `capability_unavailable` as a new addition rather than an existing constant, 40 is the number to pin.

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
- The set holds 40 members and each of plan row 1's codes is accepted as a check-level `reason_code` (AC-5).
- A code outside the set is still refused at `__post_init__` (AC-5).
- No new code carries a path, a value, or a user name (AC-5).

## Out of Scope
- The constants themselves (plan row 1) and the health-vocabulary membership decision (plan row 2).
- Which state each code is emitted for (plan rows 5, 6, 7, 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan row 1. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan row 1. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Closed-vocabulary unit: validation runs with plan row 20. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Vocabulary enumeration is plan row 31. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `capability_unavailable` is recorded as a new addition because no such constant or code exists in `scripts/`, `docs/`, or `tests/`, while the plan calls it the shared vocabulary constant; the pinned count depends on that decision. Needs owner confirmation. Needs-Confirmation. | No | — |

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
