## Goal
Guard the closed health vocabulary this Plan extends and pin the derivation's shape, so a code that is not a member cannot be reported and the state, codes, and counts are asserted as one result (REQ-005, REQ-006, AC-5).

## Scope
**Release unit**: closed vocabulary

The only guard on the closed health vocabulary. The pinned literal set, the emitted-code parametrization, and the derivation shape are updated together, because the pinned count fails until plan row 2 lands.

## Assumptions
- The pin is `assert HEALTH_DEGRADED_REASON_CODES == {...}` (`tests/shared/test_mcp_health_contract.py`), a literal set equality of 4 members; after plan row 2 it holds 13 members, the current 4 plus the 9 prerequisite codes plan row 1 declares (decision recorded 2026-12-09, plan row 2).
- Adversarial verification against the current source, recorded 2026-12-10: the contract composes the set from `PREREQUISITE_RULE_REASON_CODES` (9) and `PREREQUISITE_REASON_CODES` (9), which sums to 22, so a pin enumerating all members would restate two sets the contract already owns. The 13-member criterion is the one that matches the plan decision, so the pin asserts the 4 existing members plus the 9 codes plan row 1 declares, and the rule codes are checked through membership rather than a third enumeration. Assumptions and Completion criteria now agree on 13.
- The literal set must reference the constants from `scripts/shared/security/result_dto.py` rather than duplicate string values, so the single-definition rule plan row 2 states is visible in the test.
- `REASON_STATIC_PREREQUISITE_DENIED` is a member of `SECURITY_REASON_CODES` and of `PREREQUISITE_RULE_REASON_CODES`, but not of `PREREQUISITE_REASON_CODES`, which is the health path's vocabulary; that is the assertion Step 4 makes. `REASON_OK` and `REASON_NOT_APPLICABLE` are vocabulary members outside the degraded set, so the pin does not enumerate them.
- Finding recorded 2026-12-10: `tests/shared/test_mcp_health_contract.py` has two pre-existing mypy errors on unchanged lines (`report.capabilities["x"] = ...` at line 66 and `parse_health_body([...])` at line 102), and `tests/shared` is outside mypy's CI-covered set (`pyproject.toml` `files`), so this row does not change those lines; the added cases must be mypy-clean on their own.
- `tests/shared` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Baseline at the current revision: `uv run pytest tests/shared/test_mcp_health_contract.py -q` passes; the derivation-shape cases add to the count. Observed 18 cases before this row and 40 with it, of which 13 are the emitted-code parametrization.
- Finding recorded 2026-12-10: the sibling pins in the same release unit fail until their own rows land. `tests/shared/test_security_result_dto.py` pins the count as 38, not 30, so procedure 21's row must read the current source; `tests/shared/test_security_posture_contract.py`'s shell inventory pin asserts an exact ordered tuple rather than presence, so procedure 22's row must decide whether the pin changes shape or the added ids are appended to the expected tuple. Both are recorded in their own procedure documents.
- The round-trip tests for the capability entry shape keep passing unchanged, so the counts ride at the report level, not inside a capability entry (plan row 8).

## Design decisions
- Assert the subset relation rather than a second definition: the test asserts that every code the derivation emits is a member of `SECURITY_REASON_CODES`, and that `static_prerequisite_denied` is not in the health vocabulary, because `REQ-007` keeps a bind refusal out of a runtime degradation.
- Assert the shape as one record (state, codes, counts), because a shape test that reads only the state would not detect a consumer recomputing the codes (AC-6).
- Decision recorded 2026-12-10: the pinned equality covers the 13 members this Plan names, and the 9 rule codes the contract composes into the same set are asserted through membership, not restated as literals, so the module keeps one enumeration of the plan's decision and does not become a third definition of the contract's own sets.
- Decision recorded 2026-12-10: the emitted-code parametrization covers all 13 pinned codes rather than only the added ones, because AC-5 is about the closed set as a whole; a case for a code that the pin already names would not show that the parser accepts it.

## Alternatives considered
- Keep the literal set as the definition and let the code read it: rejected, because the plan names `scripts/shared/security/result_dto.py` as the single owner of code values and `scripts/shared/mcp_health_contract.py` as the reader, and a test that redefines the values is a third definition.
- Pin only the count, as the sibling module does: rejected, because the membership decision — which codes may appear in `degraded_reasons` — is this Plan's decision and needs an assertion.

## Implementation
### Target file
`tests/shared/test_mcp_health_contract.py`
### Procedure
1. Update the pinned set (`tests/shared/test_mcp_health_contract.py`) to the 13 members plan row 2 defines — the 4 existing members plus the 9 codes plan row 1 declares — referencing the `scripts/shared/security/result_dto.py` constants for the added codes, so the single definition is visible in the test.
2. Add the emitted-code parametrization over the 13 pinned codes, so each code is parsed through `parse_health_body()` (`scripts/shared/mcp_health_contract.py:470`) against the closed set (AC-5). No emitted-code parametrization existed in the module before this row, so this step is an added case rather than an update.
3. Add the derivation-shape case: `derive_readiness()` (new, plan row 2) returns state, codes, and counts as one record for each prerequisite state, and a ready derivation carries no code (AC-2, AC-5). The codes are the derivation's in name order, so the case asserts the order rather than a message.
4. Add the case that `static_prerequisite_denied` (plan row 1) is not a member of `HEALTH_DEGRADED_REASON_CODES`, which is the assertion that keeps `REQ-007` decidable, and the case that `derive_readiness()` refuses a prerequisite result carrying it.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 1 and 2. Files: tests/shared/test_mcp_health_contract.py. The pin reads the plan decision as a 13-member enumeration (4 existing + 9 prerequisite codes) and asserts the composed set against the contract-owned rule codes rather than restating them; the emitted-code parametrization covers all 13; derivation-shape cases assert state, codes in name order, and counts as one record; ready derivation carries no code; static_prerequisite_denied is asserted outside the health set and refused by derive_readiness(). Counts were corrected against the source (19 -> 13) and the missing parametrization finding recorded. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 2. Test row for plan row 2: 40 collected cases (18 before this row), including the 13-case parametrization. Sibling pins in the same unit fail until rows 21 and 22 land; both failures are recorded as findings in those procedure documents. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Closed-vocabulary unit: validation runs with plan row 21. . Targeted run: 40 passed (baseline 18 test functions). ruff format/check pass, mypy added lines clean, check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Vocabulary enumeration is plan row 31. N/A: no documentation row matched the scope of this procedure; vocabulary enumeration is plan row 31. |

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
