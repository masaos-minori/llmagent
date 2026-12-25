## Goal
- Ensure `tests/agent/test_context_payload.py` is classified under the test-taxonomy rule with an accepted ADR-021 citation so `tools/check_test_taxonomy.py` reports no finding (`REQ-001`, `REQ-002`), resolving the UNK-02 mixed-kind question.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The row's change already exists at HEAD `c0fee9eb4`, implemented outside this workflow by commit `07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a`: the docstring `Source: docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` sits at `:6`, `import pytest` at `:16`, and `pytestmark = pytest.mark.contract` at `:25`; the module has 3 test functions (`:74`, `:91`, `:103`, 116 lines). No matching procedure document exists for this Plan, so the row cannot take the `Already implemented` skip; this document carries the verification-first scope instead.
- Verified in this cycle at HEAD: `uv run python tools/check_test_taxonomy.py` reports "test taxonomy: no findings" exit 0, and the three-module `-q -n 0` run reports 35 passed.
- UNK-02 recorded deviation and chosen resolution (recommended, per the owner's committed state): the external commit applied a module-level `contract` marker, covering `test_an_unreachable_tokenizer_leaves_the_payload_unreduced` (`:103`), whose run-time fallback ADR-021 does not state (its Startup Validation covers only a startup abort). The Plan's fallback (per-test markers: `contract` on the two summary tests, `characterization` on `:103`) was not applied. Keep the module-level marker — the checker accepts it and the owner's commit is the deliberate state; if the owner later judges `:103` untraceable, re-mark per test per the Plan's UNK-02 path. UNK-02 is non-blocking.
- Overlap judgment (Step 2): `tools/check_plan_target_overlaps.py` flags no overlap for this file; the `ctxasm001` Plan's amendments introduced it but do not touch classification (frozen Plan Assumptions).
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.

## Design decisions
- Verification-first scope: re-check the committed classification against the checker instead of re-editing the file; apply an edit only if the check finds a gap (expected: none).

## Alternatives considered
- Per-test markers per the Plan's UNK-02 fallback — not taken: it would rewrite the owner's committed classification without a blocking reason; recorded above as the retained contingency.

## Implementation
### Target file
`tests/agent/test_context_payload.py`

### Procedure
1. Verify the row's expected state at the implementation HEAD: `Source:` ADR-021 path line (`:6`), `import pytest` (`:16`), and a single taxonomy marker (`pytestmark = pytest.mark.contract` at `:25`) present; record the check results in the Execution Status Notes (`REQ-001`, `REQ-002`).
2. Resolve UNK-02 for `test_an_unreachable_tokenizer_leaves_the_payload_unreduced` (`:103`): keep the module-level `contract` marker (recommended); only if the owner rules the test has no requirement source, replace the module-level marker with per-test markers (`contract` on `:74` and `:91`, `characterization` on `:103`) while keeping the ADR path in the module source.
3. Apply an edit only if step 1 shows a gap or step 2 rules for per-test reclassification; otherwise make no change.

### Method
- Read-and-verify against the checker output (`uv run python tools/check_test_taxonomy.py --changed tests/agent/test_context_payload.py`); no edit expected.

### Details
- The accepted citation forms are `REQ-\d+`, an `adr_02_*.md` path under `docs/10_adr/`, an archived issue path, or a Canonical Source Registry path (`tools/check_test_taxonomy.py`, `has_requirement_citation`); the committed `Source:` line already matches `ADR_PATH_RE`. The two summary tests trace to ADR-021 DD-06 items 4 and 5 (Plan Design).

## Compatibility considerations
- Marker-only classification: test behavior is unchanged (`REQ-003`); the `contract` marker adds no deselection filter.

## Security considerations
- N/A: test classification only.

## Rollback considerations
- Revert commit `07bd115ea` hunk for this file if the classification must be undone; the checker finding would return (baseline behavior, not a regression).

## Validation plan
- `uv run python tools/check_test_taxonomy.py` and the `--changed` form for this module exit 0 with no finding (`AC-4`).
- `uv run pytest tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py -q -n 0` reports 35 passed (`AC-3`).
- `uv run ruff format --check tests/agent/test_context_payload.py` and `uv run ruff check tests/agent/test_context_payload.py` are clean (Plan Tests).
- `tools/test_taxonomy_baseline.txt` has no diff (`AC-4`); `uv run python tools/run_validation_gates.py` shows no `Fail` row (`REQ-004`).

## Completion criteria
- The module carries exactly one taxonomy kind (`contract`, module-level or per-test with full coverage) with the ADR-021 path in its source, the checker reports no finding, the 35-pass run is unchanged, and the validation sequence passes.

## Out of Scope
- The other two modules (documents seq 01 and seq 03), `tools/check_test_taxonomy.py` and `tools/test_taxonomy_baseline.txt` (Plan out-of-scope), the assertions of the module, and the `scripts/agent/context_payload.py` implementation it tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the committed marker, citation, and import at the implementation HEAD (`REQ-001`, `REQ-002`) | Completed | 20261225-115421 | 20261225-115445 | Cycle baseline at `c0fee9eb4`: checker exit 0; 35 passed; markers at `:25`/citation `:6`/import `:16` Re-verified at implementation HEAD c0fee9eb4: Source line at :6, import pytest at :16, pytestmark = pytest.mark.contract at :25; 3 test functions at :74, :91, :103 (116 lines); check_test_taxonomy.py --changed reports no findings |
| 2 | Resolve UNK-02 for the run-time-fallback test (`:103`): keep module-level `contract` (recommended) or re-mark per test on an owner ruling | Completed | 20261225-115445 | 20261225-115450 | Recorded deviation: external commit chose module-level `contract`; Plan fallback was per-test markers UNK-02 resolution: kept the module-level contract marker (recommended option, owner's committed state in 07bd115ea). Confirmed :103 test_an_unreachable_tokenizer_leaves_the_payload_unreduced asserts a run-time fallback (unreachable tokenizer leaves payload unreduced); ADR-021 Startup Validation covers only the startup abort, so the Plan per-test fallback remains the recorded contingency if the owner later rules the test untraceable |
| 3 | Run the validation sequence (`rules/toolchain.md`): pytest trio, checker whole-repo and `--changed`, ruff, gates | Completed | 20261225-120052 | 20261225-120052 | Trio run 35 passed (20261225-115349); checker whole-repo and --changed no findings; ruff format/check clean; baseline no diff; gates fast 0 Fail. Row 3 stays In Progress until end-of-batch full run; End-of-batch full suite: filtered full suite Pass via run_validation_gates.py --full (pytest Pass; diff-cover N/A, no scripts/ Python file changed) |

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
- **Related target files**: `tests/agent/test_context_payload.py`
