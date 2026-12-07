## Goal
Guard the closed health vocabulary this Plan extends and pin the derivation's shape, so a code that is not a member cannot be reported and the state, codes, and counts are asserted as one result (REQ-005, REQ-006, AC-5).

## Scope
**Release unit**: closed vocabulary

The only guard on the closed health vocabulary. The pinned literal set, the emitted-code parametrization, and the derivation shape are updated together, because the pinned count fails until plan row 2 lands.

## Assumptions
- The pin is `assert HEALTH_DEGRADED_REASON_CODES == {...}` (`tests/shared/test_mcp_health_contract.py:113`), a literal set equality of 4 members; after plan row 2 it holds 13 members, the current 4 plus the 9 prerequisite codes plan row 1 declares.
- The literal set must reference the constants from `scripts/shared/security/result_dto.py` rather than duplicate string values, so the single-definition rule plan row 2 states is visible in the test.
- `tests/shared` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Baseline at the current revision: `uv run pytest tests/shared/test_mcp_health_contract.py -q` passes; the derivation-shape cases add to the count.
- The round-trip tests for the capability entry shape keep passing unchanged, so the counts ride at the report level, not inside a capability entry (plan row 8).

## Design decisions
- Assert the subset relation rather than a second definition: the test asserts that every code the derivation emits is a member of `SECURITY_REASON_CODES`, and that `static_prerequisite_denied` is not in the health vocabulary, because `REQ-007` keeps a bind refusal out of a runtime degradation.
- Assert the shape as one record (state, codes, counts), because a shape test that reads only the state would not detect a consumer recomputing the codes (AC-6).

## Alternatives considered
- Keep the literal set as the definition and let the code read it: rejected, because the plan names `scripts/shared/security/result_dto.py` as the single owner of code values and `scripts/shared/mcp_health_contract.py` as the reader, and a test that redefines the values is a third definition.
- Pin only the count, as the sibling module does: rejected, because the membership decision — which codes may appear in `degraded_reasons` — is this Plan's decision and needs an assertion.

## Implementation
### Target file
`tests/shared/test_mcp_health_contract.py`
### Procedure
1. Update the pinned set at `tests/shared/test_mcp_health_contract.py:113` to the 13 members plan row 2 defines, referencing the `scripts/shared/security/result_dto.py` constants for the added codes.
2. Update the emitted-code parametrization to the added codes, so each code is parsed through `parse_health_body()` (`scripts/shared/mcp_health_contract.py:98`) against the closed set (AC-5).
3. Add the derivation-shape case: `derive_readiness()` (new, plan row 2) returns state, codes, and counts for each prerequisite state, and a ready derivation carries no code (AC-2, AC-5).
4. Add the case that `static_prerequisite_denied` (plan row 1) is not a member of `HEALTH_DEGRADED_REASON_CODES`, which is the assertion that keeps `REQ-007` decidable.
5. Keep the capability entry shape and legacy-body round-trip cases passing unchanged.

### Method
Pin updates plus shape cases in an existing module; no marker, no baseline entry, no fixture change.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 2; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan rows 1 and 2 landing in plan order; the pinned count fails until both land, which is why the closed-vocabulary unit includes phases 1 and 6.
- `tests/shared/test_security_result_dto.py` (plan row 21) pins the same code values from the other side, so the two pins must agree on the count and the names.
- `tests/mcp_servers/test_health_response.py` is not a target row and must keep passing unchanged.

## Security considerations
- The closed set is the enforcement point AC-5 depends on; the pinned test is what makes an unlisted code impossible to report.

## Rollback considerations
N/A: restore the pinned set to the 4 members; the added cases have no production dependency.

## Validation plan
- `uv run ruff check tests/shared/test_mcp_health_contract.py`, `uv run mypy tests/shared/test_mcp_health_contract.py`.
- `uv run pytest tests/shared/test_mcp_health_contract.py -q` (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).
- `uv run python tools/run_validation_gates.py` after `git add -N` for this document.

## Completion criteria
- The pinned set holds 13 members and every code the derivation emits is a member (AC-5).
- A ready derivation contains no prerequisite code (AC-2).
- `static_prerequisite_denied` is not in the health vocabulary (`REQ-007`).

## Out of Scope
- The derivation implementation (plan row 2) and the code constants (plan row 1).
- The payload shape in the builder (plan row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1 and 2. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan row 2. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Closed-vocabulary unit: validation runs with plan row 21. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Vocabulary enumeration is plan row 31. |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/shared/test_mcp_health_contract.py`
