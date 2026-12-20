## Goal
- Make `HttpServerLifecycleManager.verify_running_async` reflect the last health observation inside the rate-limit window, so a failed observation cannot be followed by a `True` verdict without a new request.

## Priority
Medium

## Scope
- **In-Scope**: cache the observation result per server and return the cached result inside the window; add a regression test for the success → failure → within-window sequence; update the rate-limit docstring wording.
- **Out-of-Scope**: the `HEALTH_RECHECK_INTERVAL_SEC` value itself; the startup readiness poll (`poll_until_ready`), which is a separate path.
- **Dependencies**: `N/A: none`

## Background
The failure path calls `_mark_health_checked` then returns `False`; a later call inside the window returns `True` before any request (`Confirmed by repository evidence`). `lifecycle_router.py` depends on `verify_running_async` for its health verdicts. The Issue states the rate-limit description lives in the module docstring; the description is actually the method docstring of `verify_running_async` (checked in Step 3), so the docstring update targets that method docstring.

## Problem
Within the recheck window, a failing server can be reported healthy by the next call, so a health decision can flip from false to true with no new evidence (Confidence High).

## Reason for Change
Runtime health decisions (tool routing and lifecycle status) inherit the stale result; the semantic gap is small but decision-relevant.

## Implementation Intent
Store the last observation result per server alongside the timestamp and return the cached result within the window instead of unconditional `True` (the recommended option; see Design). Test the sequence success → failure → within-window call.

## Requirements
- `REQ-001`: A within-window call returns the cached last observation result, not an unconditional `True`.
- `REQ-002`: A regression test covers the three-call sequence success → failure → within-window call.
- `REQ-003`: The rate-limit docstring states that the cached result, not just the timestamp, is reused.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle.py` | Modify: store the observation result per server and return it inside the window in `verify_running_async`; update its method docstring | The window branch returns `True` regardless of the last observation result | REQ-001, REQ-003; AC-1, AC-3 | `scripts/agent/http_lifecycle.py` `verify_running_async` returns `True` at the window branch (line 129) while `_mark_health_checked` stamps on both the success and failure paths (lines 138, 142); `TestHealthAndRestartTrackingCharacterization` tests live in the row-2 file (checked in Step 3) | `tests/agent/test_http_lifecycle.py` (row 2) | Verified |
| `tests/agent/test_http_lifecycle.py` | Modify: add the three-call regression case to `TestHealthAndRestartTrackingCharacterization` | No existing test proves that a within-window call after a failure returns the cached result | REQ-002; AC-2 | `tests/agent/test_http_lifecycle.py` `test_verify_running_async_stamps_time_on_http_error` asserts only the timestamp stamp on failure (line 462); no test asserts the within-window return value (checked in Step 3) | itself (row 2) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/lifecycle_router.py` | Decision consumer of `verify_running_async`; read to confirm no caller assumes the current window behavior; not modified | REQ-001 |
| `scripts/agent/http_lifecycle_health_checker.py` | Defines `HEALTH_RECHECK_INTERVAL_SEC` (line 47), the out-of-scope interval the window branch compares against | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): a within-window call returns the cached last result, not an unconditional `True`; asserted by the new regression test.
- AC-2 (REQ-002): the new three-call sequence test passes and the existing lifecycle tests keep passing.
- AC-3 (REQ-003): the method docstring states that the cached result is reused within the window.

## Tests
- T-01 (REQ-002): unit test for the three-call sequence in `tests/agent/test_http_lifecycle.py`; the existing characterization case `test_verify_running_async_stamps_time_on_http_error` must remain passing.
- T-02 (REQ-002): existing lifecycle test files (`tests/agent/test_http_lifecycle.py`, `tests/agent/test_lifecycle.py`) keep passing; they call `verify_running_async` through fresh instances or mocks, so no test currently depends on the unconditional-`True` window behavior (checked in Step 3).
- T-03 (REQ-001): the fast validation gates for the changed files.

## Documentation Impact
N/A: no `docs/*.md` describes the health-check rate-limit cache, so no doc requires updating (checked in Step 3 against `docs/00_index.md`'s task mapping for `http_lifecycle.py`); only the in-code method docstring is updated per REQ-003.

## Assumptions
- Recommended option is the per-server result cache (REQ-001 as worded); restricting rate-limiting to successful observations would contradict AC-1, which requires the within-window call to return the cached result, and would break the existing characterization test that asserts a stamp on the failure path.
- The implementation may add a separate result dict or extend the value stored in `_last_health_check`; either is acceptable as long as the characterization membership assertion at line 462 stays valid or the implementation phase updates that test in the same step.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the current unconditional-`True` window semantics were an intentional "assume healthy after process liveness passes" choice (the Issue's `Needs confirmation` item) | No design record states the intent; the characterization test records current behavior, not intended behavior | Resolved for planning: the method docstring describes only rate limiting and the Issue's AC defines the target semantics, so the plan proceeds with the recommended option; if the owner states the current semantics were intended, this Plan returns to Draft and the Issue is reopened | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle.py` | Modify | Low | N/A: Path A | N/A: Path A | applies to production on the next deploy (`deploy.sh` syncs `scripts/`) |
| `tests/agent/test_http_lifecycle.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |

## Design
- Path A classification: 2 target files; no signature, schema, or module-creation change; the single decision consumer `scripts/agent/lifecycle_router.py` keeps its call unchanged (checked in Step 3).
- Design decision (resolved from the Issue's open choice): store the last observation result per server alongside the timestamp and return the cached result inside the window. Chosen over restricting rate-limiting to successful observations because AC-1 requires the within-window call to return the cached result, option 2 cannot satisfy that wording, and option 2 would remove the failure-path stamp that the existing characterization test locks.
- The rate-limit purpose stays intact: the window still bounds request frequency; only the returned value changes.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Store the last observation result per server in `scripts/agent/http_lifecycle.py` and return the cached result inside the window in `verify_running_async`; update its method docstring (REQ-001, REQ-003; row 1).
2. **Phase 2: Tests**
   - [ ] Add the three-call sequence regression case (success → failure → within-window call) to `TestHealthAndRestartTrackingCharacterization` in `tests/agent/test_http_lifecycle.py` (REQ-002; row 2).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the targeted test file, then the fast validation gates for the changed files (REQ-001, REQ-002; rows 1 and 2): `uv run pytest tests/agent/test_http_lifecycle.py`, then `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for `scripts/agent/http_lifecycle.py` (row 1): the change is committed and pushed first, and deploying is the user's decision (it has an approval gate).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/http_lifecycle.py` | Static baseline | `uv run radon cc scripts/agent/http_lifecycle.py -s` | Recorded baseline in Step 3: `verify_running_async` A (4), highest in file `__init__` B (7); no change required |
| `scripts/agent/http_lifecycle.py` | Dead-code and security baseline | `uv run vulture scripts/agent/http_lifecycle.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/http_lifecycle.py` | No findings; the file was scanned in Step 5 |
| `tests/agent/test_http_lifecycle.py` | Unit | `uv run pytest tests/agent/test_http_lifecycle.py` | New three-call sequence test passes; existing characterization case stays passing |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run at plan time | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `67112f4fe` (no code change yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the change lands |

## Risks
- **Risk**: a within-window verdict that repeats a cached failure could keep a genuinely recovered server reported unhealthy until the window expires → **Mitigation**: the window is bounded by `HEALTH_RECHECK_INTERVAL_SEC` (10.0 s), so the next observation after the window reflects a new request; this is the intended rate-limit trade-off.
- **Risk**: extending the stored value shape may break the characterization membership assertion → **Mitigation**: keep `_last_health_check` membership semantics, or update the test in the same step (Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: result cache and docstring in `scripts/agent/http_lifecycle.py` | Completed | — | 20261220-092817 |  |
| 2 | Tests: three-call regression case in `tests/agent/test_http_lifecycle.py` | Completed | — | 20261220-092817 |  |
| 3 | Deployment & verification: targeted pytest, gates, deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-075720_01_scripts_agent_http_lifecycle.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261220-075720_02_tests_agent_test_http_lifecycle.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-215121_mcpcallrev001_stale-health-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-235216
- **Evidence revision**: 67112f4fe188c71e814035747b4bc1e48ffff194
- **Related target files**: `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (Confirmed by repository evidence) | `scripts/agent/http_lifecycle.py` | 1, 3 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Confirmed by repository evidence |
| REQ-003 | Documentation Impact; location corrected to the `verify_running_async` method docstring | `scripts/agent/http_lifecycle.py` | 1, 3 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes; Testing Expectations | `tests/agent/test_http_lifecycle.py` | 2 | AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-075720 -->
