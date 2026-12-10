## Goal
Move the readiness predicate pins from an independent computation to the delegation, so the predicate is proven to have one definition while the proof semantics keep their behavior (REQ-005, AC-6).

## Scope
**Release unit**: readiness derivation

The predicate is pinned here as an independent implementation today. The cases assert that `is_ready()` calls the derivation and that the proof semantics survive the delegation.

## Assumptions
- `tests/agent/test_http_lifecycle_health_check.py` covers `HealthChecker.is_ready` (`scripts/agent/http_lifecycle_health_checker.py`), including the legacy-body and no-declared-capability fallbacks and the rule that `liveness` alone is not proof.
- `tests/agent` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Finding recorded 2026-12-10: `derive_readiness()` accepts known prerequisite names only, so the sentinel and the comparison case read `audit_writer_readiness`, not `github.api`; the existing proof pins keep `github.api` because they go through the route's fallback for a required capability that is not a prerequisite name.
- Baseline at the current revision for the Agent health, discovery, and status modules: 248 passed; the delegation cases add to that count.
- Finding recorded 2026-12-10: mypy reports pre-existing errors on the unchanged `_make_cfg` helper (line 68, `Invalid "type: ignore" comment` plus `arg-type` on `McpServerConfig(**dict[str, object])`); the added lines are mypy-clean, so the finding is out of this row's scope.
- Adversarial verification against the current source, recorded 2026-12-10: the module passes at the current revision (29 test functions, 29 collected cases) because plan row 10 landed; the proof pins already read `HealthChecker.is_ready` as a delegating call. The row adds two delegation cases: the sentinel-patch case proves the call, and the comparison case proves the single definition, the same pair decision recorded for procedure 23, so the two Agent-side reader modules assert delegation in the same shape. Baseline 29 before the row, 31 with it.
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
1. Add the delegation pair recorded for procedure 23 (same shape decision): a sentinel-patch case proving `is_ready()` (`scripts/agent/http_lifecycle_health_checker.py`) calls `readiness_from_report()` (`scripts/shared/mcp_health_contract.py`) — the sentinel is built by the contract and disagrees with the report entry, so only the route call can report it — plus the comparison case that `is_ready()` equals `readiness_from_report()` for the same parsed report and required capability, with state, codes, and counts read through the route (AC-6).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 2 and 10. Files: tests/agent/test_http_lifecycle_health_check.py. Delegation pair added in the shape recorded for procedure 23 (sentinel-patch case proves the call, comparison case proves the single definition). Sentinel built on audit_writer_readiness because derive_readiness() accepts known prerequisite names only (finding). Citation typo corrected in Step 1 path (health_check.py -> health_checker.py). |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 10. Test row for plan row 10: 31 collected cases (29 before the row). Proof pins (declared capability proven ok, liveness alone not proof, legacy and no-declared-capability fallbacks) pass unchanged; poll pins unchanged; each new case names REQ-005. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; the Agent-side set runs together. . Targeted run: 31 passed; Agent-side set (health, discovery, status) 71 passed. ruff format/check pass, check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale). mypy: added lines clean; pre-existing errors on unchanged _make_cfg helper line 68 reported as finding, out of row scope. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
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
- **Related target files**: `tests/agent/test_http_lifecycle_health_check.py`
