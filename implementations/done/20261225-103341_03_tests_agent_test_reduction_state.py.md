## Goal
- Ensure `tests/agent/test_reduction_state.py` is classified as a `contract` module with an accepted ADR-021 citation and the `import pytest` the module needed (`REQ-001`, `REQ-002`) so `tools/check_test_taxonomy.py` reports no finding.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The row's change already exists at HEAD `c0fee9eb4`, implemented outside this workflow by commit `07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a`: the docstring `Source: docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` sits at `:5`, `import pytest` at `:10` (the Plan's row noted the module lacked it), and `pytestmark = pytest.mark.contract` at `:22`; the module has 7 test functions (`:33`-`:83`, 93 lines). No matching procedure document exists for this Plan, so the row cannot take the `Already implemented` skip; this document carries the verification-first scope instead.
- Verified in this cycle at HEAD: `uv run python tools/check_test_taxonomy.py` reports "test taxonomy: no findings" exit 0, and the three-module `-q -n 0` run reports 35 passed.
- The Plan's risk that the added `import pytest` breaks ruff import ordering is closed by the committed state: the import sits between the future-annotations import and the local imports (`:10`); ruff runs are part of this document's Validation plan.
- Overlap judgment (Step 2): `tools/check_plan_target_overlaps.py` flags this file against the `ctxasm001` Plan; compatible per the frozen Plan Assumptions — `ctxasm001`'s row for this file is a `Create` row whose steps read `Completed` (file committed in `1350d356b`), and this Plan adds only an import, a marker, and a citation. No ordering constraint.
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.

## Design decisions
- Verification-first scope: re-check the committed classification against the checker instead of re-editing the file; apply the Plan's edit only if the check finds a gap (expected: none).

## Alternatives considered
- N/A: the classification kind (module-level `contract`, DD-09 state encoding) is fixed by the frozen Plan and already committed.

## Implementation
### Target file
`tests/agent/test_reduction_state.py`

### Procedure
1. Verify the row's expected state at the implementation HEAD: `Source:` ADR-021 path line (`:5`), `import pytest` (`:10`), and `pytestmark = pytest.mark.contract` (`:22`) present; record the check results in the Execution Status Notes (`REQ-001`, `REQ-002`).
2. Apply the Plan's edit (`import pytest`, module-level `pytestmark`, docstring ADR path) only if step 1 shows a gap; otherwise make no change.

### Method
- Read-and-verify against the checker output (`uv run python tools/check_test_taxonomy.py --changed tests/agent/test_reduction_state.py`); no edit expected.

### Details
- The 7 tests cover the DD-09 state-row encoding (`docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`); the accepted citation form is the full ADR path (`ADR_PATH_RE`), which the committed `Source:` line matches.

## Compatibility considerations
- Marker-only classification: test behavior is unchanged (`REQ-003`); the `contract` marker adds no deselection filter.

## Security considerations
- N/A: test classification only.

## Rollback considerations
- Revert commit `07bd115ea` hunk for this file if the classification must be undone; the checker finding would return (baseline behavior, not a regression).

## Validation plan
- `uv run python tools/check_test_taxonomy.py` and the `--changed` form for this module exit 0 with no finding (`AC-4`).
- `uv run pytest tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py -q -n 0` reports 35 passed (`AC-3`).
- `uv run ruff format --check tests/agent/test_reduction_state.py` and `uv run ruff check tests/agent/test_reduction_state.py` are clean (Plan Tests; closes the import-ordering risk).
- `tools/test_taxonomy_baseline.txt` has no diff (`AC-4`); `uv run python tools/run_validation_gates.py` shows no `Fail` row (`REQ-004`).

## Completion criteria
- The module carries exactly one taxonomy marker (`contract`) with the ADR-021 path in its source and `import pytest`, the checker reports no finding, the 35-pass run is unchanged, and the validation sequence passes.

## Out of Scope
- The other two modules (documents seq 01 and seq 02), `tools/check_test_taxonomy.py` and `tools/test_taxonomy_baseline.txt` (Plan out-of-scope), the assertions of the module, and the reduction-state storage implementation it tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the committed marker, citation, and import at the implementation HEAD (`REQ-001`, `REQ-002`) | Completed | 20261225-115421 | 20261225-115530 | Cycle baseline at `c0fee9eb4`: checker exit 0; 35 passed; markers at `:22`/citation `:5`/import `:10` Re-verified at implementation HEAD c0fee9eb4: Source line at :5, import pytest at :10 (the import the Plan row noted as missing is committed), pytestmark = pytest.mark.contract at :22; 7 test functions :33-:83 (93 lines); check_test_taxonomy.py --changed reports no findings |
| 2 | Run the validation sequence (`rules/toolchain.md`): pytest trio, checker whole-repo and `--changed`, ruff, gates | Completed | 20261225-120052 | 20261225-120052 | Trio run 35 passed (20261225-115349); checker whole-repo and --changed no findings; import-ordering risk closed (see ruff note this cycle); baseline no diff; gates fast 0 Fail. Row 2 stays In Progress until end-of-batch full run; End-of-batch full suite: filtered full suite Pass via run_validation_gates.py --full (pytest Pass; diff-cover N/A, no scripts/ Python file changed) |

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
- **Requirement ID**: `REQ-001` (taxonomy marker), `REQ-002` (accepted citation)
- **Source issue**: issues/20261225-090753_ctxtax001_context-tests-taxonomy-unclassified.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091305_ctxtax001_context-tests-taxonomy-unclassified.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-103341
- **Related target files**: `tests/agent/test_reduction_state.py`
