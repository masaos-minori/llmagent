## Goal
- Add a module-level `integration` marker to `tests/integration/test_production_security_regression.py` so `-m "not integration"` deselects its real-subprocess tests, per `REQ-001` (add the marker line) and `REQ-002` (re-measure subprocess use and collect count before marking).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified in this cycle at HEAD `c2ac7f14f` (post-rebase): `rg -c 'subprocess|Popen'` reports 14 hits, the file has 9 defs, and no `pytestmark` line — unchanged from the Plan's frozen evidence at `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`.
- Plan-level overlap judgment: `tools/check_plan_target_overlaps.py` reports no overlap candidate naming this Plan for this file; this file is targeted by no other Frozen Plan (`taudit002` owns `tests/integration/test_rag_llm_integration.py` and `tests/integration/test_robustness_chaos.py`, not this file).
- Gated Plan (see Execution Status Notes): the Plan's `Depends on` bullet sequences it after `taudit001` for the shared `rules/toolchain.md` section 6 region (document seq 04); this document's file shares no target with `taudit001`.

## Design decisions
- Copy the module-level `pytestmark = pytest.mark.integration` style from `tests/integration/test_audit_capacity_roundtrip.py:40` (precedent of the 12 already-marked `tests/integration/` modules).
- One module-level marker, not per-test markers: the module spawns subprocesses that bind real TCP sockets under the Plan's Path-B verdict.

## Alternatives considered
- N/A: single-line marker addition fixed by the frozen Plan.

## Implementation
### Target file
`tests/integration/test_production_security_regression.py`

### Procedure
1. Re-measure at the implementation HEAD and record both values in the Execution Status Notes before any edit (`REQ-002`): `rg -c 'subprocess|Popen' tests/integration/test_production_security_regression.py` (cycle baseline: 14) and `uv run pytest tests/integration/test_production_security_regression.py --collect-only -q` (cycle baseline: 9 tests collected).
2. Insert one line `pytestmark = pytest.mark.integration` after the import block — last top-level import `from tests.shared.runtime_tool_factory import build_fixture_runtime_tool` at `:27` — before the section comment block at `:29` and the first def `test_strict_configuration_validation_via_real_startup` at `:33` (`REQ-001`).

### Method
- Single-line Edit insertion; `import pytest` already exists at `:25` and `import subprocess` at `:20` (checked this cycle), so no import change is needed.

### Details
- Spawn sites per the Plan's frozen evidence: `:20` `import subprocess`, `:72-83` spawns a subprocess binding a real TCP socket via `asyncio.create_subprocess_exec`, `:371,:406` `subprocess.run` (the Plan's Background re-measurement at `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` places the `asyncio.create_subprocess_exec` calls at `:77` and `:293`); marker definition lives at `pyproject.toml:149` and must not change.

## Compatibility considerations
- The marker deselects this file's 9 tests from local filtered runs (`tools/select_cycle_tests.py:64`, `tools/_validation_gate_toolchain.py:19`); CI runs the suite unfiltered (`.github/workflows/ci.yml:95`), so CI coverage is unchanged. The whole-`tests/` denominator delta is recorded by the Plan's Phase 5 (`REQ-004`), not by this document.

## Security considerations
- N/A: test-selection marker only, no behavior change. The module's own security-regression content is untouched.

## Rollback considerations
- N/A: revert the commit (single added line).

## Validation plan
- `uv run pytest tests/integration/test_production_security_regression.py -m integration --collect-only -q` collects 9 tests instead of 0 (`AC-6`).
- `grep -c 'pytest.mark.integration' tests/integration/test_production_security_regression.py` reports 1 (`AC-1`).
- Filtered full suite and `uv run python tools/run_validation_gates.py` stay green against `tools/known_test_failures_baseline.txt` (`REQ-005`, Plan Phase 5).

## Completion criteria
- The file carries exactly one `pytestmark = pytest.mark.integration` line, `-m integration` collects its 9 tests, the def count is unchanged (9), and the validation sequence passes.

## Out of Scope
- The other two marked modules (documents seq 01 and seq 02), the `rules/toolchain.md` exception record (document seq 04), whole-suite denominator recording (Plan Phase 5), and the `security_contract` / `production_paths_allowed` marker families the module also uses (Plan Scope out-of-scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure subprocess use and collect count; record both in Notes before editing (`REQ-002`) | Completed | 20261225-112929 | 20261225-112929 | Gated: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md phase all - shared rules/toolchain.md section 6 edit region with the unexecuted taudit001 Plan; this document's file has no shared target with taudit001 Stale check clean; REQ-002 measured: rg subprocess/Popen count = 14, collect-only = 9 tests |
| 2 | Add the module-level `pytestmark = pytest.mark.integration` line (`REQ-001`) | Completed | 20261225-112929 | 20261225-113620 | Gated: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md phase all - shared rules/toolchain.md section 6 edit region with the unexecuted taudit001 Plan; this document's file has no shared target with taudit001 Edited tests/integration/test_production_security_regression.py (1 line pytestmark). Files: tests/integration/test_production_security_regression.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114815 | 20261225-114815 | 3e gates Pass (8 automated gates, ruff included). Validation plan: collect-only -m integration = 9 tests, grep pytest.mark.integration = 1. Targeted select run: empty-selection guard -> filtered full suite 20489 passed, 77 warnings, 6:30 (1 previously-skipped test not shown this run). Row 3 stays In Progress until end-of-batch full run. Step 5-6: N/A: no docs/00_index.md task-scope mapping for the changed test file |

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
- **Related target files**: `tests/integration/test_production_security_regression.py`
