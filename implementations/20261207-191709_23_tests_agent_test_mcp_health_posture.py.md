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

## Design decisions
- Assert delegation by comparing the classification output with what `derive_readiness()` (new, plan row 2) returns for the same input, so the test proves one definition rather than two matching computations.
- Keep the existing posture pins, because the required-capability proof and the legacy fallback semantics are not this Plan's decisions (plan row 10).

## Alternatives considered
- Assert only that the degraded set is non-empty for an unproven prerequisite: rejected, because AC-8 requires the same state and code across the four readers, which a membership assertion cannot show.
- Assert the classification through the display: rejected, because the display is another reader (plan row 25), and a reader asserting a reader cannot prove the definition is single.

## Implementation
### Target file
`tests/agent/test_mcp_health_posture.py`
### Procedure
1. Add the case that `classify_capabilities()` (`scripts/agent/services/mcp_health.py:217-235`) returns the state, codes, and counts `derive_readiness()` (new, plan row 2) returns for the same prerequisite input (AC-6).
2. Add one case per prerequisite state, each asserting the code plan row 1 declares for that state (AC-8).
3. Keep the required-capability proof and legacy-body fallback pins passing unchanged.
4. Keep the dedup and Audit Writer cases asserting their existing codes, not new ones (`REQ-013`, AC-12).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1, 2, and 9. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan row 9. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit; the Agent-side set runs together. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Readiness statements are plan row 30; the codes are enumerated by plan row 31. |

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
