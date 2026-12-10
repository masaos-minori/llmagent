## Goal
Assert that the Agent-side classification calls the shared derivation instead of recomputing the readiness predicate, so the classification result is the derivation's result for each prerequisite state (REQ-005, AC-6).

## Scope
**Release unit**: readiness derivation

This module is the only place the classification is tested, and today it asserts an independently computed result. The change is the assertion target: the classification must be shown to delegate.

## Assumptions
- `tests/agent/test_mcp_health_posture.py` is the only module citing `classify_capabilities` (plan Repository Evidence); its existing pins for the required-capability proof and the legacy-body fallback keep passing.
- `tests/agent` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Baseline at the current revision for the Agent health, discovery, and status modules: 248 passed. The plan's recorded 264 is the count at the plan's revision; the difference is scope, not failure.
- The delegation assertion reads the derivation through `scripts/shared/mcp_health_contract.py`, so the test does not re-implement the predicate to check the predicate.
- The codes asserted are the constants plan row 1 declares, read by reference.
- Adversarial verification against the current source, recorded 2026-12-10: the existing delegation pin patches `HealthChecker.is_ready`, but plan row 9 landed and moved `classify_capabilities()` to call `readiness_from_report()` directly, so the pin fails at the current revision (1 failed, 70 passed). The row retargets the patch to the route the classification calls, with a sentinel derivation built by the contract that disagrees with what a recomputed predicate would decide for the same report, so only the route call can produce the finding.
- Finding recorded 2026-12-10: `CapabilityFinding` carries the decision only, not codes or counts, so codes and counts are asserted through the route's record for the same report; the four-reader code equality is plan row 28's pin.
- Finding recorded 2026-12-10: this module has no dedup or Audit Writer cases, so Step 4 as written cannot keep pins that do not exist here; the AC-12 pins live in `tests/mcp_servers/test_mcp_dispatch.py` (plan row 27). The row keeps the existing capacity pins unchanged and asserts no new code.
- Baseline at the current revision: 67 test functions, 71 collected cases, 1 failed. After the row: 69 functions and 75 collected cases (the parametrized state case collects 3).

## Design decisions
- Assert delegation by comparing the classification output with what `derive_readiness()` (new, plan row 2) returns for the same input, so the test proves one definition rather than two matching computations.
- Decision recorded 2026-12-10: the two shapes are kept together because they prove different halves of AC-6 — the retargeted pin proves the classification calls the route (only a call can report a sentinel that disagrees with the report entry), and the comparison case proves the decision is the route's for each state; the pin keeps its patch shape, retargeted from `HealthChecker.is_ready` to `readiness_from_report()`, rather than being replaced by comparison alone.
- Keep the existing posture pins, because the required-capability proof and the legacy fallback semantics are not this Plan's decisions (plan row 10).

## Alternatives considered
- Assert only that the degraded set is non-empty for an unproven prerequisite: rejected, because AC-8 requires the same state and code across the four readers, which a membership assertion cannot show.
- Assert the classification through the display: rejected, because the display is another reader (plan row 25), and a reader asserting a reader cannot prove the definition is single.

## Implementation
### Target file
`tests/agent/test_mcp_health_posture.py`
### Procedure
1. Retarget the existing delegation pin to the route the classification calls: patch `readiness_from_report()` (`scripts/shared/mcp_health_contract.py`) as used by `classify_capabilities()` (`scripts/agent/services/mcp_health.py`) to a contract-built sentinel derivation whose decision disagrees with the report entry, and assert the finding reflects the sentinel, which proves the call (AC-6). Add the comparison case that the classification decision equals `readiness_from_report()` for the same report, with the codes and counts asserted through the route's record because `CapabilityFinding` carries the decision only.
2. Add one case per prerequisite state (ok, degraded, unavailable through the parsed entry, not_applicable through a declared capability the report does not carry), each asserting the code the route assigns for that state from the plan row 1 vocabulary (`REASON_OK` for `ok` with no code in the derivation, `REASON_CAPABILITY_UNAVAILABLE` for the unproven states, no code written for `not_applicable`) and that the classification agrees with the route (AC-8).
3. Keep the required-capability proof and legacy-body fallback pins passing unchanged.
4. Keep the existing capacity pins passing unchanged and assert no new code in this module; the dedup and Audit Writer pins named by the plan (`REQ-013`, AC-12) are not in this module (finding recorded 2026-12-10, plan row 27 owns them).
5. Name `REQ-005` in each new case.

### Method
New delegation cases in an existing module; no marker, no baseline entry, no fixture change.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 9; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan rows 1, 2, and 9 landing in plan order; the delegation cannot be asserted before the derivation exists.
- `tests/agent/services/test_agent_mcp_status.py` (plan row 25) and `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` (plan row 26) read the same classification output, so the four Agent-side modules are validated together in the readiness-derivation unit.
- `scripts/agent/shared/health_models.py` is read unchanged.

## Security considerations
- The asserted values are codes and counts, never a path or a user name (AC-5).

## Rollback considerations
N/A: remove the added cases; the existing pins are unchanged.

## Validation plan
- `uv run ruff check tests/agent/test_mcp_health_posture.py`, `uv run mypy tests/agent/test_mcp_health_posture.py`.
- `uv run pytest tests/agent/test_mcp_health_posture.py -q` (plan Validation plan).
- Agent-side set: `uv run pytest tests/agent/test_mcp_health_posture.py tests/agent/test_http_lifecycle_health_check.py tests/agent/services/test_agent_mcp_status.py tests/agent/services/test_mcp_tool_discovery_posture_gate.py -q` against the 248-passed baseline (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).

## Completion criteria
- The classification calls the shared derivation and reports its codes and counts (AC-6).
- It agrees with the display, tool availability, and dispatch for each state (AC-8).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- The display pins (plan row 25) and the gate pins (plan row 26).
- The predicate semantics owned by plan row 10.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 1, 2, and 9. Files: tests/agent/test_mcp_health_posture.py. Failing pin retargeted from HealthChecker.is_ready to readiness_from_report() as used by classify_capabilities(), with a contract-built sentinel that disagrees with the report entry (proves the call). Comparison case added; codes and counts asserted through the route record because CapabilityFinding carries the decision only. Entry-code shape corrected: the parser rejects an ok code on a capability entry, so the route assignment is read. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 9. Test row for plan row 9: 75 collected cases (71 before the row), including the 3-state parametrization and the not_applicable case. Required-capability proof and legacy fallback pins pass unchanged. No dedup/Audit Writer pins exist in this module (finding; plan row 27 owns them); capacity pins unchanged, no new code asserted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; the Agent-side set runs together. . Targeted run: 75 passed; Agent-side set 144 passed. ruff format/check pass, mypy no issues, check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Readiness statements are plan row 30; the codes are enumerated by plan row 31. N/A: no documentation row matched the scope of this procedure; readiness statements are plan row 30 and codes are enumerated by plan row 31. |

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
- **Requirement ID**: REQ-005
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/agent/test_mcp_health_posture.py`
