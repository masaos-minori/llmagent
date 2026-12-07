## Goal
Move the readiness predicate pins from an independent computation to the delegation, so the predicate is proven to have one definition while the proof semantics keep their behavior (REQ-005, AC-6).

## Scope
**Release unit**: readiness derivation

The predicate is pinned here as an independent implementation today. The cases assert that `is_ready()` calls the derivation and that the proof semantics survive the delegation.

## Assumptions
- `tests/agent/test_http_lifecycle_health_check.py` covers `HealthChecker.is_ready` (`scripts/agent/http_lifecycle_health_checker.py:117-129`), including the legacy-body and no-declared-capability fallbacks and the rule that `liveness` alone is not proof.
- `tests/agent` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Baseline at the current revision for the Agent health, discovery, and status modules: 248 passed; the delegation cases add to that count.
- The public signature is unchanged, so the existing call-shape pins keep their form; only the source of the returned value is asserted.

## Design decisions
- Assert the semantics, not the mechanism, for the proof cases: a declared `required_capability` must be proven `ok` and `liveness` alone is not proof, because those are the rules the existing pins record and the delegation must preserve (AC-6).
- Add the delegation case beside them rather than replacing them, because removing a proof pin would remove the only evidence that the fallbacks still work.

## Alternatives considered
- Replace the proof cases with a single delegation assertion: rejected, because the legacy and no-declared-capability cases are the pins that prove the derivation owns the fallback, and AC-6 is only decidable if the fallback behavior is asserted.
- Assert the delegation through the discovery gate: rejected, because the gate is another reader (plan row 26), and its agreement is asserted by that row.

## Implementation
### Target file
`tests/agent/test_http_lifecycle_health_check.py`
### Procedure
1. Add the case that `is_ready()` (`scripts/agent/http_lifecycle_health_check.py:117-129`) returns the state `derive_readiness()` (new, plan row 2) returns for the parsed report and the required capability (AC-6).
2. Keep the proof cases: a declared `required_capability` proven `ok`, `liveness` alone not proof, and the legacy-body and no-declared-capability fallbacks (AC-6).
3. Keep `poll_until_ready` behavior pins unchanged.
4. Name `REQ-005` in each new case.

### Method
New delegation cases in an existing module; existing proof pins unchanged; no marker, no baseline entry.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 10; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan rows 2 and 10 landing in plan order.
- `scripts/agent/services/mcp_tool_discovery.py` uses the same predicate (plan row 12), so its gate pins (plan row 26) are validated in the same unit.
- `scripts/agent/shared/health_models.py` is read unchanged.

## Security considerations
- The asserted values are states, codes, and counts, no path or user name (AC-5).

## Rollback considerations
N/A: remove the added delegation cases; the existing proof pins are unchanged.

## Validation plan
- `uv run ruff check tests/agent/test_http_lifecycle_health_check.py`, `uv run mypy tests/agent/test_http_lifecycle_health_check.py`.
- `uv run pytest tests/agent/test_http_lifecycle_health_check.py -q` (plan Validation plan).
- Agent-side set: `uv run pytest tests/agent/test_mcp_health_posture.py tests/agent/test_http_lifecycle_health_check.py tests/agent/services/test_agent_mcp_status.py tests/agent/services/test_mcp_tool_discovery_posture_gate.py -q` against the 248-passed baseline (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).

## Completion criteria
- `is_ready()` calls the shared derivation and no longer recomputes the predicate (AC-6).
- The required-capability proof and the legacy fallback behave as before (AC-6).

## Out of Scope
- The derivation itself (plan row 2).
- The discovery gates (plan row 26) and the display pins (plan row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 2 and 10. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan row 10. |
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
- **Related target files**: `tests/agent/test_http_lifecycle_health_check.py`
