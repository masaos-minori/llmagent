## Goal
- Ensure `tests/agent/test_context_assembly.py` is classified as a `contract` module with an accepted ADR-021 citation so `tools/check_test_taxonomy.py` reports no finding (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The row's change already exists at HEAD `c0fee9eb4`, implemented outside this workflow by commit `07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a` ("test(agent): classify the context assembly tests as contract tests", 2026-12-25): the docstring `Source: docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` sits at `:6`, `import pytest` at `:13`, and `pytestmark = pytest.mark.contract` at `:31`; the module has 16 test functions (`:103`-`:278`, 288 lines). No matching procedure document exists for this Plan, so the row cannot take the `Already implemented` skip; this document carries the verification-first scope instead.
- Verified in this cycle at HEAD: `uv run python tools/check_test_taxonomy.py` reports "test taxonomy: no findings" exit 0, and `uv run pytest tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py -q -n 0` reports 35 passed.
- UNK-01 judgment (non-blocking): the module-level `contract` marker implies every test traces to ADR-021; the Plan's Design lists the module's assertions against DD-03, DD-06, DD-07, DD-13 and INV-01 to INV-05, and the module name/citation pass the checker. Keep the module-level marker; resolve UNK-01 by spot-checking the assertions during implementation, and only fall back to per-test `characterization` markers if a test with no source is found.
- Overlap judgment (Step 2): `tools/check_plan_target_overlaps.py` flags this file against the `ctxasm001` Plan (`plans/20261224-230139_ctxasm001_agent-context-assembly-reduction.md`); compatible per the frozen Plan Assumptions — `ctxasm001`'s rows for this file are `Create` rows whose steps read `Completed` (files committed in `1350d356b`), and this Plan adds only a marker and a citation. No ordering constraint.
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.

## Design decisions
- Verification-first scope: re-check the committed classification against the checker instead of re-editing the file; apply the Plan's edit only if the check finds a gap (expected: none). This keeps the cycle idempotent against the external commit.

## Alternatives considered
- N/A: the classification kind is fixed by the frozen Plan and already committed.

## Implementation
### Target file
`tests/agent/test_context_assembly.py`

### Procedure
1. Verify the row's expected state at the implementation HEAD: `Source:` ADR-021 path line (`:6`), `import pytest` (`:13`), and `pytestmark = pytest.mark.contract` (`:31`) present; record the check results in the Execution Status Notes (`REQ-001`, `REQ-002`).
2. Spot-check UNK-01: read the 16 test functions (`:103`-`:278`) against ADR-021 DD-03, DD-06, DD-07, DD-13 and INV-01 to INV-05 (`docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`); if any assertion has no source, replace the module-level marker with per-test markers (module `contract` plus `characterization` on that test) per the Plan's UNK-01 resolution path.
3. Apply the Plan's edit (module-level `pytestmark` plus docstring ADR path) only if step 1 shows a gap; otherwise make no change.

### Method
- Read-and-verify against the checker output (`uv run python tools/check_test_taxonomy.py --changed tests/agent/test_context_assembly.py`); no edit expected.

### Details
- The accepted citation form is the full `docs/10_adr/adr_02_02_021_...md` path (`tools/check_test_taxonomy.py`, `ADR_PATH_RE`); a plain `ADR-021` mention does not match. The committed form (`Source: docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`) already matches.

## Compatibility considerations
- Marker-only classification: test behavior is unchanged (`REQ-003`); the module stays in the same pytest runs (the `contract` marker adds no deselection filter).

## Security considerations
- N/A: test classification only.

## Rollback considerations
- Revert commit `07bd115ea` hunk for this file if the classification must be undone; the checker finding would return (baseline behavior, not a regression).

## Validation plan
- `uv run python tools/check_test_taxonomy.py` and the `--changed` form for this module exit 0 with no finding (`AC-4`).
- `uv run pytest tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py -q -n 0` reports 35 passed (`AC-3`).
- `uv run ruff format --check tests/agent/test_context_assembly.py` and `uv run ruff check tests/agent/test_context_assembly.py` are clean (Plan Tests).
- `tools/test_taxonomy_baseline.txt` has no diff (`AC-4`); `uv run python tools/run_validation_gates.py` shows no `Fail` row (`REQ-004`).

## Completion criteria
- The module carries exactly one taxonomy marker (`contract`) with the ADR-021 path in its source, the checker reports no finding, the 35-pass run is unchanged, and the validation sequence passes.

## Out of Scope
- The other two modules (documents seq 02 and seq 03), `tools/check_test_taxonomy.py` and `tools/test_taxonomy_baseline.txt` (Plan out-of-scope), the assertions of the module, and the context-assembly production code (`ctxasm001`'s scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the committed marker, citation, and import at the implementation HEAD (`REQ-001`, `REQ-002`) | Completed | 20261225-115119 | 20261225-115245 | Cycle baseline at `c0fee9eb4`: checker exit 0; 35 passed; markers at `:31`/citation `:6`/import `:13` Re-verified at implementation HEAD c0fee9eb4: Source line at :6, import pytest at :13, pytestmark = pytest.mark.contract at :31; 16 test functions :103-:278 (288 lines); check_test_taxonomy.py whole-repo and --changed both report no findings. Evidence freshness changed entry explained: tests/agent/test_context_assembly.py changed at 07bd115ea, the external commit the Assumptions already record; baseline re-recorded |
| 2 | Spot-check UNK-01: 16 test functions against ADR-021 DD-03/DD-06/DD-07/DD-13 and INV-01-INV-05 | Completed | 20261225-115245 | 20261225-115330 | Fallback only if a test without a source is found: per-test markers per Plan UNK-01 UNK-01 spot check: all 16 tests traced to ADR-021 sources: DD-03 (test_payload_follows_the_decision_order), DD-06 (watermark/stage-order tests :136-:211), DD-07 (protected content :215-:278), DD-13 (test_report_holds_counts_only, section_tokens :267), INV-01 (:143), INV-02-INV-05 (:207-:260); the ADR-021 invariant matrix :206-:210 names these tests directly. No test without a source: module-level contract marker kept, no per-test fallback |
| 3 | Run the validation sequence (`rules/toolchain.md`): pytest trio, checker whole-repo and `--changed`, ruff, gates | Completed | 20261225-120052 | 20261225-120052 | End-of-batch full suite: filtered full suite Pass via run_validation_gates.py --full (pytest Pass; diff-cover N/A, no scripts/ Python file changed) |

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
- **Related target files**: `tests/agent/test_context_assembly.py`
