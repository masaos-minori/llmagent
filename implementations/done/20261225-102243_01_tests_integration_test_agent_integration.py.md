## Goal
- Add a module-level `integration` marker to `tests/integration/test_agent_integration.py` so `-m "not integration"` deselects its real-subprocess tests, per `REQ-001` (add the marker line) and `REQ-002` (re-measure subprocess use and collect count before marking).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified in this cycle at HEAD `c2ac7f14f` (post-rebase): `rg -c 'subprocess|Popen'` reports 6 hits, the file has 3 defs, and no `pytestmark` line — unchanged from the Plan's frozen evidence at `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`.
- Plan-level overlap judgment: `tools/check_plan_target_overlaps.py` reports no overlap candidate naming this Plan; this file is targeted by no other Frozen Plan.
- Gated Plan (see Execution Status Notes): the Plan's `Depends on` bullet sequences it after `taudit001` for the shared `rules/toolchain.md` section 6 region (document seq 04). This document's file shares no target with `taudit001`, so only the seq-04 document's edit is prose-sensitive to the sequencing.

## Design decisions
- Copy the module-level `pytestmark = pytest.mark.integration` style from `tests/integration/test_audit_capacity_roundtrip.py:40` (precedent of the 12 already-marked `tests/integration/` modules).
- One module-level marker, not per-test markers: all 3 defs use real subprocesses or real DB stores under the Plan's Path-B verdict.

## Alternatives considered
- N/A: single-line marker addition fixed by the frozen Plan.

## Implementation
### Target file
`tests/integration/test_agent_integration.py`

### Procedure
1. Re-measure at the implementation HEAD and record both values in the Execution Status Notes before any edit (`REQ-002`): `rg -c 'subprocess|Popen' tests/integration/test_agent_integration.py` (cycle baseline: 6) and `uv run pytest tests/integration/test_agent_integration.py --collect-only -q` (cycle baseline: 3 tests collected).
2. Insert one line `pytestmark = pytest.mark.integration` after the import block — last top-level import `from agent.memory.scoring import score` at `:13` — before the first class `TestMemoryScoringWithRealDB` at `:16` (`REQ-001`).

### Method
- Single-line Edit insertion; `import pytest` already exists at `:12` (checked this cycle), so no import change is needed.

### Details
- Subprocess spawn site `:83` `asyncio.create_subprocess_exec` inside `test_memory_scoring_with_real_subprocess`; marker definition lives at `pyproject.toml:149` and must not change.

## Compatibility considerations
- The marker deselects this file's 3 tests from local filtered runs (`tools/select_cycle_tests.py:64`, `tools/_validation_gate_toolchain.py:19`); CI runs the suite unfiltered (`.github/workflows/ci.yml:95`), so CI coverage is unchanged. The whole-`tests/` denominator delta is recorded by the Plan's Phase 5 (`REQ-004`), not by this document.

## Security considerations
- N/A: test-selection marker only, no behavior change.

## Rollback considerations
- N/A: revert the commit (single added line).

## Validation plan
- `uv run pytest tests/integration/test_agent_integration.py -m integration --collect-only -q` collects 3 tests instead of 0 (`AC-6`).
- `grep -c 'pytest.mark.integration' tests/integration/test_agent_integration.py` reports 1.
- Filtered full suite and `uv run python tools/run_validation_gates.py` stay green against `tools/known_test_failures_baseline.txt` (`REQ-005`, Plan Phase 5).

## Completion criteria
- The file carries exactly one `pytestmark = pytest.mark.integration` line, `-m integration` collects its 3 tests, the def count is unchanged (3), and the validation sequence passes.

## Out of Scope
- The other two marked modules (documents seq 02 and seq 03), the `rules/toolchain.md` exception record (document seq 04), whole-suite denominator recording (Plan Phase 5), and any reclassification of the nine kept-unmarked modules (`UNK-01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure subprocess use and collect count; record both in Notes before editing (`REQ-002`) | Completed | 20261225-110851 | 20261225-110851 | Gated: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md phase all - shared rules/toolchain.md section 6 edit region with the unexecuted taudit001 Plan; this document's file has no shared target with taudit001 Step 2 stale check: not stale; REQ-002 measured at implementation HEAD: rg subprocess/Popen count = 6, collect-only = 3 tests |
| 2 | Add the module-level `pytestmark = pytest.mark.integration` line (`REQ-001`) | Completed | 20261225-110851 | 20261225-112049 | Gated: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md phase all - shared rules/toolchain.md section 6 edit region with the unexecuted taudit001 Plan; this document's file has no shared target with taudit001 Edited tests/integration/test_agent_integration.py (1 line pytestmark). Files: tests/integration/test_agent_integration.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114815 | 20261225-114815 | 3e gates Pass (fast, incl. ruff format/check, taxonomy, archived-status). Validation plan: collect-only -m integration = 3 tests, grep pytest.mark.integration = 1. Targeted select run (freshness, testmon rebuilt): 20502 passed, 1 skipped, 75 warnings, 7:52. Row 3 stays In Progress until end-of-batch full run. Docs: Step 5 - no docs task-scope row match expected, recorded there Step 5-6: N/A: no docs/00_index.md task-scope mapping for tests/integration/test_agent_integration.py; no docs edited |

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
- **Requirement ID**: `REQ-001` (add marker line), `REQ-002` (re-measure before marking)
- **Source issue**: issues/20261225-072351_integmark001_tests-integration-marker-consistency.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-090535_integmark001_tests-integration-marker-consistency.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-102243
- **Related target files**: `tests/integration/test_agent_integration.py`
