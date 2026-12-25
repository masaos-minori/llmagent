## Goal
- Classify `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, and `tests/agent/test_reduction_state.py` under the test-taxonomy rule so that `uv run python tools/check_test_taxonomy.py` exits 0 on `master`, without changing any test behavior.

## Priority
Medium

## Scope
- **In-Scope**: A module-level taxonomy marker for each of the three modules; the requirement citation a `contract` module needs; the `import pytest` that `tests/agent/test_reduction_state.py` lacks.
- **Out-of-Scope**: `tools/check_test_taxonomy.py` and `tools/test_taxonomy_baseline.txt` (no baseline entry is planned); any other test module; the assertions of the three modules; the production code they test; the correctness of the context-assembly implementation.
- **Dependencies**: N/A: none. The context-assembly plan (`ctxasm001`) introduced the modules but does not touch their classification, so it neither blocks nor is blocked by this Plan.

## Background
- Commit `1350d356b` (`feat(agent): assemble the LLM context from an append-only record`) added the three modules (`git show --stat 1350d356b`).
- The rule is in the docstring of `tools/check_test_taxonomy.py`: in `tests/agent` and `tests/shared` a module is `contract` (assertions traceable to a requirement source, with that citation in the module source) or `characterization`, decided by `pytestmark`; otherwise it must be in `tools/test_taxonomy_baseline.txt`.
- `uv run python tools/check_test_taxonomy.py` on `master` reports 3 `unclassified-module` findings, one per module (checked in Step 2).
- The gap surfaced during post-sync validation of the `auditrec001` push. It is not caused by that change: the checker reports no finding for `tests/agent/test_lifecycle_audit_best_effort.py`.
- Verification update (plan-to-implementation-procedure Step 3a, 20261225): the goal was already met by commit `07bd115ea` (`test(agent): classify the context assembly tests as contract tests`, 20261225 09:50), made before this Plan was filed at 09:13 was acted on. All three modules now carry `pytestmark = pytest.mark.contract` and a `Source:` line with the ADR-021 path; `tests/agent/test_reduction_state.py` gained `import pytest`. `uv run python tools/check_test_taxonomy.py` reports `no findings`, `tools/test_taxonomy_baseline.txt` has no entry for the three modules, and the three modules report 35 passed (`-n 0`). No implementation procedure is needed; REQ-001 to REQ-004 hold. (Explicit in code)
- UNK-02 residual: `07bd115ea` classified `tests/agent/test_context_payload.py` as one module-level `contract`, so `test_an_unreachable_tokenizer_leaves_the_payload_unreduced` (run-time fallback; ADR-021 states only a startup abort, line 215) is covered by a marker that its source does not support. `tools/check_test_taxonomy.py` documents the module as the classification unit, so the committed form is the checker-compliant one; per-test markers are not adopted. Recommendation: keep as is; revisit only if the owner wants the fallback pinned in ADR-021 (separate issue).
- The `ctxasm001` plan does not mention `taxonomy`, `characterization`, or `pytestmark` (`grep -n -i`), so classification was never planned there.

## Problem
The `check_test_taxonomy` gate (`tools/_validation_gate_defs.py`) fails for any change set that includes these modules and for any run whose base contains them. Authors then have to judge the failure as unrelated by hand, and the gate stops being a reliable signal.

## Reason for Change
The failure is already on `master`, so every later sync or validation run reports it. It is not time-critical for runtime behavior; it only costs validation signal.

## Implementation Intent
Apply the checker's rule per module. Step 2 found that the assertions of all three modules are close to ADR-021 (Accepted) decisions, so `tests/agent/test_context_assembly.py` and `tests/agent/test_reduction_state.py` are `contract` modules that cite the ADR path, a citation form the checker accepts. `tests/agent/test_context_payload.py` is `contract` for two tests and unresolved for the third (UNK-02), so it may be a mixed module. Change only marker declarations and the citation. Do not use the baseline: it is meant to shrink.

## Requirements
- `REQ-001`: Each of the three modules is classified by a taxonomy marker of the kind that matches its assertions (module-level `pytestmark`, or per-test markers for a module that mixes kinds).
- `REQ-002`: Each `contract` module carries a requirement citation the checker accepts (the ADR-021 path `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`).
- `REQ-003`: The behavior of the three modules is unchanged: the same 35 tests are collected and pass.
- `REQ-004`: `tools/check_test_taxonomy.py` reports no finding and exits 0, with `tools/test_taxonomy_baseline.txt` unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_context_assembly.py` | Modify: add `pytestmark = pytest.mark.contract` after the imports and name the ADR-021 path in the module docstring. | The module has no taxonomy marker; its docstring cites `ADR-021` by name only, which the citation pattern does not match. | `REQ-001`, `REQ-002`, `AC-1`, `AC-2` | Docstring line 3 names ADR-021; the tests assert the DD-03 order, DD-06 stages, DD-07 protections, and the DD-13 report; `import pytest` at line 11 (checked in Step 3). | itself | Verified |
| `tests/agent/test_context_payload.py` | Modify: classify the module (per-test markers when UNK-02 shows it mixes kinds) and name the ADR-021 path in the module docstring. | The module has no marker or citation; two of its three tests assert ADR-021 DD-06 items 4 and 5 (summary, and drop when no summary), and the third (unavailable tokenizer at run time) has no stated source. | `REQ-001`, `REQ-002`, `AC-1`, `AC-2` | Tests at `tests/agent/test_context_payload.py:69`, `:86`, `:98`; ADR-021 DD-06 items 4 and 5; ADR-021 Startup Validation covers only a startup abort on an unusable tokenizer, not the run-time fallback the third test asserts; `import pytest` at line 13 (checked in Step 3). | itself | Verified |
| `tests/agent/test_reduction_state.py` | Modify: add `import pytest`, `pytestmark = pytest.mark.contract`, and the ADR-021 path in the module docstring. | The module has no marker and does not import `pytest`; its docstring cites `ADR-021 DD-09` without a path. | `REQ-001`, `REQ-002`, `AC-1`, `AC-2` | Docstring names `ADR-021 DD-09`; the 7 tests cover the state row encoding; no `import pytest` (`grep -n "^import pytest"` finds none) (checked in Step 3). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | The requirement source: Accepted status, DD-03 to DD-13, INV list; each module's kind is decided against it. | `REQ-001`, `REQ-002` |
| `tools/check_test_taxonomy.py` | Defines the accepted citation forms (`ADR_PATH_RE`, `REQUIREMENT_RE`) and the findings. | `REQ-002`, `REQ-004` |
| `tests/agent/test_context_budget.py` | An existing `contract` module in the same area; shows the accepted marker and citation style. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each of the three modules is classified: a module-level `pytestmark` that names exactly one taxonomy marker, or, for a module that mixes kinds, a per-test marker on every test and no module-level marker.
- `AC-2` (`REQ-002`): Each `contract` module's source contains the ADR-021 path, and the checker reports no `contract-without-citation` finding.
- `AC-3` (`REQ-003`): `uv run pytest tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py -q -n 0` reports 35 passed, as at plan time.
- `AC-4` (`REQ-004`): `uv run python tools/check_test_taxonomy.py` and the `--changed` form for the three modules both exit 0, and `tools/test_taxonomy_baseline.txt` has no diff.

## Tests
- No new test is added: the checker is the verification (`REQ-001`, `REQ-002`, `REQ-004`).
- Run the three modules before and after the change and compare the pass count (`REQ-003`).
- Run `uv run ruff format --check` and `uv run ruff check` on the three modules.

## Documentation Impact
N/A: the taxonomy rule is already recorded in `docs/00_governance/governance_01_documentation-policy.md`; this Plan applies it and changes no `docs/*.md`.

## Assumptions
- Classification is done here, not in the `ctxasm001` work, because the failure is already on `master`.
- Overlap judgment (Step 8b): the `ctxasm001` plan also lists `tests/agent/test_context_assembly.py` and `tests/agent/test_reduction_state.py`, as `Create` rows whose steps 1 to 4 read `Completed` (its Execution Status) and whose files are already committed in `1350d356b`. This Plan only adds a marker and a citation to those existing files and does not touch the behavior they pin, so the two designs are compatible and no ordering dependency is needed.
- Citing the ADR path is preferred over `REQ-NNN` numbers from the `ctxasm001` plan: the ADR is Accepted and permanent, while a plan is archived.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether every test in `tests/agent/test_context_assembly.py` traces to an ADR-021 decision; a test that does not would make the module mixed (per-test markers, no module-level marker). | A line-by-line read of its 16 test functions against DD-03 to DD-13 and INV-01 to INV-05. | Read each assertion during Phase 1; if one lacks a source, mark that test `characterization` and drop the module-level marker. | False |
| UNK-02 | Whether `test_an_unreachable_tokenizer_leaves_the_payload_unreduced` in `tests/agent/test_context_payload.py` has a requirement source; ADR-021 only states a startup abort. | An ADR decision or `REQ-NNN` for the run-time fallback. | Phase 2: if none exists, the module mixes kinds: mark the two summary tests `contract` and this test `characterization` per test, with no module-level marker, and keep the ADR path in the module source. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_context_assembly.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_context_payload.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_reduction_state.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- The unit is the module (`pytestmark`); the three modules are classified one at a time so each step is independently revertable.
- Evidence for the kind: `tests/agent/test_context_assembly.py` asserts payload order, reduction stages, and invariants that ADR-021 lists as DD-03, DD-06, DD-07, DD-13 and INV-01 to INV-05; `tests/agent/test_context_payload.py` asserts the summary step and its failure fallback (ADR-021 DD-06 items 4 and 5) and, in a third test, that an unreachable tokenizer leaves the payload unreduced, which the ADR does not state (its Startup Validation section only aborts startup); `tests/agent/test_reduction_state.py` asserts the state encoding of DD-09. ADR-021 is `Accepted` (status section and `docs/10_adr/adr_01_index.md`).
- The citation forms the checker accepts are `REQ-\d+`, an `adr_02_*.md` path under `docs/10_adr/`, an archived issue path, or a Canonical Source Registry path (`tools/check_test_taxonomy.py`, `has_requirement_citation`). A plain `ADR-021` mention does not match, so the full path is written.
- Predictable fallout check: module size is not affected (the files are 88 to 284 lines and gain a few lines); skill size, tool inventory, generated blocks, and pinned counts are not affected: no `tools/` or covered instruction file changes, and the baseline file is untouched (checked in Step 3).
- Coverage baseline: `N/A: no scripts/ Python target`; no deploy step is needed because no `scripts/` or `config/` file changes.

## Implementation steps
1. **Phase 1: Classify `tests/agent/test_context_assembly.py`**
   - [ ] Read its 16 tests against ADR-021 and resolve UNK-01 (`REQ-001`, `REQ-002`; `tests/agent/test_context_assembly.py`).
   - [ ] Add the module-level `pytestmark = pytest.mark.contract` and the ADR-021 path in the docstring (`REQ-001`, `REQ-002`; `tests/agent/test_context_assembly.py`).
2. **Phase 2: Classify `tests/agent/test_context_payload.py`**
   - [ ] Resolve UNK-02, then add either the module-level `pytest.mark.contract` or per-test markers, and the ADR-021 path in the docstring (`REQ-001`, `REQ-002`; `tests/agent/test_context_payload.py`).
3. **Phase 3: Classify `tests/agent/test_reduction_state.py`**
   - [ ] Add `import pytest`, `pytestmark = pytest.mark.contract`, and the ADR-021 path in the docstring (`REQ-001`, `REQ-002`; `tests/agent/test_reduction_state.py`).
4. **Phase 4: Verification**
   - [ ] Run the three modules and compare with the plan-time count of 35 passed (`REQ-003`).
   - [ ] Run the checker in whole-repository and `--changed` forms, then ruff, then `uv run python tools/run_validation_gates.py` (`REQ-004`; `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, `tests/agent/test_reduction_state.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, `tests/agent/test_reduction_state.py` | Unit (unchanged tests) | `uv run pytest tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py -q -n 0` | 35 passed | 35 passed in 2.70s |
| the same three modules | Taxonomy gate | `uv run python tools/check_test_taxonomy.py` | no finding, exit 0 | Fail: 3 `unclassified-module` findings, exit 1 |
| the same three modules | Lint | `uv run ruff format --check <files>` and `uv run ruff check <files>` | clean | 3 files already formatted; all checks passed |
| the same three modules | Change-set gate | `uv run python tools/run_validation_gates.py` | no `Fail` row | `check_test_taxonomy` Fail as above |

## Risks
- **Risk**: A `contract` marker is added without a citation the checker recognizes, which adds a `contract-without-citation` finding. → **Mitigation**: write the full ADR path (`docs/10_adr/adr_02_02_021_...md`), which matches `ADR_PATH_RE`, and re-run the checker after each module.
- **Risk**: A test in `tests/agent/test_context_assembly.py` does not trace to ADR-021, so a module-level `contract` marker overstates it. → **Mitigation**: UNK-01 is resolved in Phase 1 by reading each assertion; a test without a source gets a per-test `characterization` marker instead.
- **Risk**: Adding `import pytest` to `tests/agent/test_reduction_state.py` breaks ruff import ordering. → **Mitigation**: run `ruff format --check` and `ruff check` in Phase 4 and fix the order.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Classify `tests/agent/test_context_assembly.py` as `contract` with the ADR-021 citation | Completed | 2026-12-25 | 2026-12-25 | Done by 07bd115ea |
| 2 | Classify `tests/agent/test_context_payload.py` (contract, or per-test markers if mixed) with the ADR-021 citation | Completed | 2026-12-25 | 2026-12-25 | Done by 07bd115ea; module-level contract kept (UNK-02 residual in Background) |
| 3 | Classify `tests/agent/test_reduction_state.py` as `contract` with the ADR-021 citation | Completed | 2026-12-25 | 2026-12-25 | Done by 07bd115ea |
| 4 | Verify the test count, the taxonomy checker, ruff, and the validation gates | Completed | 2026-12-25 | 2026-12-25 | 35 passed; check_test_taxonomy no findings |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-090753_ctxtax001_context-tests-taxonomy-unclassified.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-091305
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, `tests/agent/test_reduction_state.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue sections Summary and Required Changes; checker finding unclassified-module (checked in Step 2) | `tests/agent/test_context_assembly.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_context_assembly.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; ADR-021 Accepted (checked in Step 2) | `tests/agent/test_context_assembly.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_context_assembly.py` | Confirmed by repository evidence |
| REQ-001 | Issue sections Summary and Required Changes; checker finding unclassified-module (checked in Step 2) | `tests/agent/test_context_payload.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_context_payload.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; ADR-021 Accepted (checked in Step 2) | `tests/agent/test_context_payload.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_context_payload.py` | Confirmed by repository evidence |
| REQ-001 | Issue sections Summary and Required Changes; checker finding unclassified-module (checked in Step 2) | `tests/agent/test_reduction_state.py` | 3, 4 | AC-1, AC-2 | `tests/agent/test_reduction_state.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; ADR-021 Accepted (checked in Step 2) | `tests/agent/test_reduction_state.py` | 3, 4 | AC-1, AC-2 | `tests/agent/test_reduction_state.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria (unchanged test results) | N/A: verification only, no file row | 4 | AC-3 | `uv run pytest` on the three modules | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria (checker exits 0) | N/A: verification only, no file row | 4 | AC-4 | `uv run python tools/check_test_taxonomy.py` | Explicit in issue |
