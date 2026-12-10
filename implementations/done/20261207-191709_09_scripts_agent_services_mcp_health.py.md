## Goal
Make the Agent-side classification call the shared derivation instead of recomputing the readiness predicate, so the Agent's view of a server is the same result the server reported (REQ-005, REQ-008, AC-6).

## Scope
**Release unit**: readiness derivation

`classify_capabilities()` is the second independent implementation of the predicate. The change is a delegation; the parsed report DTO and the classification output shape stay as they are.

## Assumptions
- `scripts/agent/services/mcp_health.py` calls `HealthChecker.is_ready` and then rebuilds the degraded set from the body. After this row it calls `derive_readiness()` (plan row 2) and reports what the derivation returned.
- The input is the parsed report, so the derivation reads the capability states and the codes the body carries; the classification no longer needs its own comparison.
- The closed vocabulary is the guard: an unlisted code is refused at parse time, so this row adds no code and no fallback value (`REQ-006`).
- `scripts/agent/shared/health_models.py` is read unchanged.

## Design decisions
- Delegation, not a shared helper in the Agent layer: `scripts/shared/mcp_health_contract.py` is the single definition (plan Design, AC-6), and the Agent side already imports it through the parsed report.
- The legacy-body fallback stays where the derivation decides it, so `is_legacy` bodies are read the same way as before (AC-6).

## Alternatives considered
- Keep the classification and make the derivation read it: rejected, because the plan names the derivation as the definition and this module as a reader.
- Compare capability states locally for the degraded set: rejected, because that is the recomputation AC-6 removes and the source of the disagreement AC-8 tests.

## Implementation
### Target file
`scripts/agent/services/mcp_health.py`
### Procedure
1. Replace the local recomputation in `classify_capabilities()` (`scripts/agent/services/mcp_health.py`) with a call to `derive_readiness()` (plan row 2).
2. Report the derivation's state, codes, and counts unchanged, with no value derived from a path or a username (AC-5).
3. Keep the required-capability proof and the legacy fallback behavior as the derivation reads them, so `tests/agent/test_mcp_health_posture.py` keeps its existing pins except the delegation assertion (plan row 23).

### Method
Read-through change: one call replaces one computation. No new state, no I/O, no configuration read.

### Details
- Import direction stays inside the `agent` layer reading `shared`, which the import-layer contract allows; `uv run lint-imports` must stay at 10 kept contracts (REQ-014).
- Decision recorded 2026-12-09: this row calls `readiness_from_report()` (plan row 2), the route that reads the parsed report as prerequisite results and owns the D-6 fallback, so `classify_capabilities()` does not keep its own legacy rule. The optional-loss names stay this module's contribution: the derivation proves prerequisites and the declared required capability, and it does not decide which optional capability a tool depends on, so the degraded set is read from the parsed entries as before. The proof is `derivation.proven(required_capability)`.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the delegation assertion is plan row 23 and carries its own document; this row writes no test.

## Compatibility considerations
- Consumers of the classification output are the Agent status display (plan row 11) and the discovery gates (plan row 12); both must read the derivation in the same unit, otherwise the display shows a value the derivation did not produce.
- `tests/agent/test_mcp_health_posture.py` keeps its baseline classification (`tools/test_taxonomy_baseline.txt`); no taxonomy marker is added.

## Security considerations
- Codes and counts only, so the classification cannot expose a configured path or a user name (AC-5).

## Rollback considerations
N/A: revert the commit; the module has no state.

## Validation plan
- `uv run ruff check scripts/agent/services/mcp_health.py`, `uv run mypy scripts/agent/services/mcp_health.py`, `uv run bandit -r scripts/agent/services/mcp_health.py`.
- `uv run pytest tests/agent/test_mcp_health_posture.py -q` (plan Validation plan).
- Agent-side set: `uv run pytest tests/agent/test_mcp_health_posture.py tests/agent/test_http_lifecycle_health_check.py tests/agent/services/test_agent_mcp_status.py tests/agent/services/test_mcp_tool_discovery_posture_gate.py -q` (plan Validation plan).

## Completion criteria
- The predicate is defined once and this module calls it (AC-6).
- The classification reports the derivation's codes and counts for every prerequisite state, and agrees with the other readers (AC-8).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- The status display (plan row 11) and the discovery gates (plan row 12).
- Other servers' readiness behavior beyond the shared contract they already read.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Consumes `derive_readiness()` from plan row 2. Files: scripts/agent/services/mcp_health.py. classify_capabilities() now calls readiness_from_report() and reports derivation.proven(required_capability); the HealthChecker import is removed, so the module owns no copy of the predicate. The optional-loss names stay this module's contribution (the derivation does not decide which optional capability a tool depends on). Decision recorded 2026-12-09 in Details: the route owns the D-6 fallback, which is what keeps test_optional_loss_is_reported_without_affecting_readiness valid. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Delegation assertion is plan row 23. N/A: this row writes no test; the delegation assertion is plan row 23 and carries its own document. Existing classification pins stay green, and the delegation pin is allowed red until plan row 23 rewrites it to the route. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit. Targeted run (Validation plan Agent-side set plus the contract and health_response): 338 passed, 3 failed, all allowed red pins: the delegation pin in tests/agent/test_mcp_health_posture.py (patches HealthChecker.is_ready, red until plan row 23 rewrites it to the route), procedure 20 pinned set, procedure 21 pinned size. Validators: ruff format/check pass, mypy pass, bandit 0 Medium/High (1 pre-existing Low B404 subprocess import), lint-imports 10 kept/0 broken, check_module_size pass, run_validation_gates pass (only plan row 4 new_target_exists state remains, resolved at batch close). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. Line citations in the notes are symbol-only so the checker does not resolve the step description as a citation file. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Readiness statements are plan row 30; the codes are enumerated by plan row 31. N/A: no documentation row matched this procedure's scope; the readiness statements are plan row 30 and the codes are enumerated by plan row 31, each carrying its own procedure document. |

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
- **Requirement ID**: REQ-005, REQ-008
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/agent/services/mcp_health.py`
