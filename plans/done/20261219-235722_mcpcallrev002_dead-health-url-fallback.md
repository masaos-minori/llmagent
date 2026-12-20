## Goal
- Remove the dead `getattr(cfg, "health_url", _DEFAULT_HEALTH_URL)` fallback and the hardcoded default health URL from `HealthChecker.verify_running_async`, and enforce the existing caller contract (`url` supplied by the caller).

## Priority
Low

## Scope
- **In-Scope**: delete the `_DEFAULT_HEALTH_URL` constant and the `getattr` fallback; enforce the url-required contract with an explicit call-time error; update the method docstring; add one contract test.
- **Out-of-Scope**: the timeout resolution path (`get_effective_health_timeout`), which is current behavior.
- **Dependencies**: `N/A: none`

## Background
`scripts/shared/mcp_config.py` defines no `health_url` attribute on `McpServerConfig` (`Confirmed by repository evidence`). The manager call site builds the URL from `cfg.url` (`scripts/agent/http_lifecycle.py` `verify_running_async`, checked in Step 3). The Issue says the fallback shape matches a historical lookup recorded in the checker module itself; the recorded shape is the `verify_running_async` method docstring sentence "Uses the `health_url` attribute on *cfg* when available; falls back to `_DEFAULT_HEALTH_URL`" (checked in Step 3) — the Issue's "module docstring" wording names the method docstring, not the module docstring.

## Problem
A `getattr` default for an attribute that cannot exist on the `McpServerConfig` dataclass is dead code; the hardcoded port 8080 default can silently send a health request to the wrong server when a caller omits `url` (Confidence High).

## Reason for Change
Backward-compat-shape evaluation per the memo batch; remove the dead default or make the default explicit as a required contract.

## Implementation Intent
Apply the recommended decision (see Design): remove the `getattr` fallback and the default URL constant because callers already supply the URL, enforce the caller contract with an explicit error when `url` is missing, and add a test for the chosen contract.

## Requirements
- `REQ-001`: No hardcoded health URL remains in `scripts/agent/http_lifecycle_health_checker.py`; the dead `getattr` fallback and the `_DEFAULT_HEALTH_URL` constant are deleted.
- `REQ-002`: One test covers the chosen contract (calling without `url` raises an explicit error).
- `REQ-003`: The method docstring matches the decision: `url` is required, with no fallback default.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_health_checker.py` | Modify: delete `_DEFAULT_HEALTH_URL` and the `getattr` fallback in `verify_running_async`, enforce the url-required contract, update the method docstring | The `getattr` default is the only reachable path because `McpServerConfig` has no `health_url` attribute, so the hardcoded default is dead code with a wrong-server risk | REQ-001, REQ-003; AC-1, AC-3 | `scripts/agent/http_lifecycle_health_checker.py` `_DEFAULT_HEALTH_URL` (line 48), `target_url = url or getattr(cfg, "health_url", _DEFAULT_HEALTH_URL)` (line 268), the `None` guard (line 270), the method docstring fallback sentence (lines 251-252); `scripts/shared/mcp_config.py` `McpServerConfig` is a dataclass with no `health_url` (checked in Step 3) | `tests/agent/test_http_lifecycle_health_check.py` (row 2) | Verified |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify: add the contract test asserting an explicit error when `url` is omitted | No test covers the chosen contract; existing tests only reach the URL through the manager call site or an explicit `url` argument | REQ-002; AC-2 | `tests/agent/test_http_lifecycle_health_check.py` calls with `url=raw_url` (lines 896, 925) and through `mgr` (lines 253, 269, 748, 822, 845, 869), never relying on the default constant (checked in Step 3) | itself (row 2) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle.py` | The manager call site constructs `cfg.url.rstrip("/") + "/health"` and passes `url` explicitly; read to confirm the contract enforcement does not change current caller behavior (line 162 passes `url` to the checker at line 186) | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): no hardcoded health URL remains in the checker module.
- AC-2 (REQ-002): the new contract test passes and the existing health-checker tests keep passing; current callers' behavior is unchanged.
- AC-3 (REQ-003): the method docstring states that `url` is required with no fallback default.

## Tests
- T-01 (REQ-002): unit test in `tests/agent/test_http_lifecycle_health_check.py` asserting that a call without `url` raises an explicit error (ValueError).
- T-02 (REQ-002): existing health-checker tests keep passing (no existing test relies on the default URL, checked in Step 3).

## Documentation Impact
N/A: no `docs/*.md` describes the health URL fallback, so no doc requires updating; only the in-code method docstring is updated per REQ-003.

## Assumptions
- Recommended option is deletion (option A per the Issue's owner decision): keeping and documenting the default leaves the decision-relevant wrong-server risk the Problem names, and the `getattr` shape is a compat leftover for an attribute that cannot exist on the dataclass.
- Current callers always pass `url`, so enforcing the contract changes behavior only for the nonexistent omitted-`url` path.
- `tools/check_compat_shims.py` currently reports no leftover in the checker file, so deleting the shape adds no baseline change; keeping it would preserve an unrecorded compat-shape debt.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any external caller relies on the default URL (the Issue's `Needs confirmation` item) | Repository evidence covers in-repo callers only; out-of-repo callers are not inspectable from this repository | In-repo scan found no caller relying on the default (checked in Step 3); the plan proceeds with the recommended deletion per the memo batch instruction; the implementation phase starts only after the owner confirms deletion, as the Issue's AI Implementation Instruction requires | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Low | N/A: Path A | N/A: Path A | applies to production on the next deploy (`deploy.sh` syncs `scripts/`) |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |

## Design
- Path A classification: 2 target files; no signature, schema, or module-creation change; the decision is the Issue's owner decision and the plan proceeds with the recommended option per the memo batch instruction.
- Design decision (resolved): delete the fallback and the constant, and raise an explicit error when `url` is missing, so the caller contract becomes a required contract rather than a silent default. Chosen over keep-and-document because the default cannot serve any real config (no `health_url` attribute exists) and the wrong-server risk in the Problem remains under option B.
- The explicit error keeps the error-handling style local to the call site; no new exception type is introduced.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Delete `_DEFAULT_HEALTH_URL` and the `getattr` fallback in `scripts/agent/http_lifecycle_health_checker.py`, raise an explicit error when `url` is missing, and update the `verify_running_async` method docstring (REQ-001, REQ-003; row 1).
2. **Phase 2: Tests**
   - [ ] Add the contract test asserting an explicit error when `url` is omitted to `tests/agent/test_http_lifecycle_health_check.py` (REQ-002; row 2).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the targeted test file, then the fast validation gates for the changed files (REQ-001, REQ-002; rows 1 and 2): `uv run pytest tests/agent/test_http_lifecycle_health_check.py`, then `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for `scripts/agent/http_lifecycle_health_checker.py` (row 1): the change is committed and pushed first, and deploying is the user's decision (it has an approval gate).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/http_lifecycle_health_checker.py` | Static baseline | `uv run radon cc scripts/agent/http_lifecycle_health_checker.py -s` | Recorded baseline in Step 3: `verify_running_async` B (7), highest in file `poll_until_ready` B (10); deletion lowers the branch count, no change required |
| `scripts/agent/http_lifecycle_health_checker.py` | Dead-code and security baseline | `uv run vulture scripts/agent/http_lifecycle_health_checker.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/http_lifecycle_health_checker.py` | No findings; the file was scanned in Step 5 |
| `tests/agent/test_http_lifecycle_health_check.py` | Unit | `uv run pytest tests/agent/test_http_lifecycle_health_check.py` | New contract test passes; existing tests stay passing |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run at plan time | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `67112f4fe` (no code change yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the change lands |

## Risks
- **Risk**: an out-of-repo caller that omitted `url` would break when the contract is enforced → **Mitigation**: no in-repo caller relies on the default (checked in Step 3); the implementation waits for owner confirmation per the Issue's instruction (UNK-01).
- **Risk**: enforcing the contract changes the error path from silent defaulting to raising → **Mitigation**: current production callers always pass `url`, so no reachable production path changes behavior; the new test locks the raised error.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: delete the fallback and constant, enforce the contract, update docstring in `scripts/agent/http_lifecycle_health_checker.py` | Completed | — | 20261220-093656 |  |
| 2 | Tests: contract test in `tests/agent/test_http_lifecycle_health_check.py` | Completed | — | 20261220-093656 |  |
| 3 | Deployment & verification: targeted pytest, gates, deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-080151_01_scripts_agent_http_lifecycle_health_checker.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261220-080151_02_tests_agent_test_http_lifecycle_health_check.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-215122_mcpcallrev002_dead-health-url-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-235722
- **Evidence revision**: 67112f4fe188c71e814035747b4bc1e48ffff194
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`, `tests/agent/test_http_lifecycle_health_check.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background; Problem (Confirmed by repository evidence) | `scripts/agent/http_lifecycle_health_checker.py` | 1, 3 | AC-1, AC-3 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-003 | Documentation Impact; location corrected to the `verify_running_async` method docstring | `scripts/agent/http_lifecycle_health_checker.py` | 1, 3 | AC-1, AC-3 | `tests/agent/test_http_lifecycle_health_check.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes; Testing Expectations | `tests/agent/test_http_lifecycle_health_check.py` | 2 | AC-2 | `tests/agent/test_http_lifecycle_health_check.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-080151 -->
