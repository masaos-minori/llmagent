## Goal

Extend `tests/shared/test_tool_routing_validation.py` with the three exits for each typed entry point added by row `01` — skipped for no discovery or no live data, failed for a mismatch, passed for a clean comparison — plus the construction guards of the typed outcome, keeping every existing test unchanged (REQ-010, AC-01, AC-08).

## Scope
**Release unit**: typed outcome and its tests

- In scope: `tests/shared/test_tool_routing_validation.py` — new test classes for `verify_routing_against_live()`, `verify_tool_safety_tiers()`, `verify_unknown_tool_safety_tiers()` and the outcome construction guards.
- Out of scope: the existing test classes `TestRoutingAuthority` (`:23`), `TestDisabledServerExclusion` (`:304`) and `TestApplyPolicyReversibility` (`:337`); `tests/shared/test_tool_registry.py` and `tests/shared/test_tool_safety_tiers.py` (regression pins, run unchanged); the module under test (row `01`).

## Assumptions

- The existing pins stay: `:95-100` pins `tool_spec_map()` shape inspection, and the retained-shape pins live in `tests/shared/test_tool_registry.py:68-71` and `tests/shared/test_tool_safety_tiers.py:53-58`; none is edited here (REQ-002, REQ-010 "keep the existing `None` pin unchanged").
- Reusable fixtures already in the file: the `_registry_with(*tools)` helper (`:17-21`) and `build_fixture_runtime_tool` from `tests.shared.runtime_tool_factory` (`:13`); new tests use them instead of re-declaring tool builders.
- The typed API names come from row `01`: status `RoutingCheckStatus` (`passed`/`skipped`/`failed`), reasons `live_data_absent` and `discovery_not_run`, check ids `routing_ownership`, `safety_tier_drift`, `unknown_safety_tier_drift`.

## Design decisions

- One test class per typed entry point asserting the full exit set, rather than extending the existing `TestStartupValidationStrictMode`-style classes: the new surface is a new contract and its failures must be attributable to the typed entry point, not to the retained function (REQ-010).
- Exit matrix per entry point (AC-01):
  - `verify_routing_against_live()`: `live_tool_lists=None` → `skipped` with `live_data_absent`; a valid live map matching the registry → `passed` with no findings; a map with a missing/extra tool → `failed` carrying the drift strings.
  - `verify_tool_safety_tiers()`: `runtime_registry=None` or an empty-but-valid `RuntimeToolRegistry({}, allowed_servers=frozenset())` → `skipped` with `discovery_not_run`; a declared tier disagreeing with the reference data → `failed` with findings; consistent declarations → `passed`.
  - `verify_unknown_tool_safety_tiers()`: same three exits, with a live tool absent from the reference registry as the mismatch case.
- Construction guards asserted directly on the outcome dataclass (AC-03): `skipped` without a reason or with a reason outside the closed set is rejected; `passed` with findings or with a reason is rejected; `failed` with no findings is rejected; each `pytest.raises(ValueError)` asserts the message names the check id and rule but not the offending value (REQ-003 no-echo rule).
- A skipped safety-tier exit is asserted to be reported as `skipped`, never as `passed` — the assertion that encodes the REQ-001 fix — alongside a comment citing the pinned retained behavior so a later reader does not "fix" the two shapes to agree.

## Alternatives considered

- Parametrize the three entry points into one table-driven test: rejected because each check's skipped precondition differs (`live_data_absent` vs `discovery_not_run`) and a table would obscure which precondition maps to which reason (AC-01 traceability).
- Edit the existing empty-container tests to expect the typed outcome: rejected by REQ-002 and the Plan assumption that the issue's tension is resolved by adding exactly one test row and keeping existing pins unchanged.

## Implementation
### Target file
`tests/shared/test_tool_routing_validation.py`

### Procedure

- Append new classes after `TestApplyPolicyReversibility` (`:337`); do not touch lines `1`-`362`.
- Add the outcome imports (`RoutingCheckStatus`, the reason constants, the outcome type and the three `verify_*` functions) to the existing import block (`:7`-`13`).
- Classes to add: `TestVerifyRoutingAgainstLiveExits` (new), `TestVerifyToolSafetyTiersExits` (new), `TestVerifyUnknownToolSafetyTiersExits` (new), `TestRoutingCheckOutcomeConstruction` (new).

### Method

- Registry fixtures: `_registry_with(build_fixture_runtime_tool(...))` for non-empty cases (mirroring `:82-88`); `RuntimeToolRegistry({}, allowed_servers=frozenset())` for the empty-but-valid case (the shape already used by `tests/shared/test_tool_safety_tiers.py:57`).
- Exit assertions: check `outcome.status`, `outcome.reason`, `outcome.findings` and `outcome.check` explicitly per test; assert `outcome.findings` identity against the retained function's result for the failed case, so the delegation cannot diverge (row `01` design).
- Construction guards: `pytest.raises(ValueError, match=...)` on direct outcome construction; `match` names the rule keyword (e.g. the check id), never a supplied value, and one test asserts the message does not contain the invalid value passed in.

### Details

- Every new line must be covered: the Plan records per-file line rate 1.0 for this file and requires new code at full line coverage (`diff-cover` gate), so no branch is asserted by only one side — assert both the skipped and non-skipped side where a precondition is tested.
- Keep testdocstrings in the file's existing style (one-line docstrings naming the invariant, e.g. `AC-01: no live data → skipped`) so `check_docstrings.py` finds no new finding for tests.

## Compatibility considerations

- The file's three existing test references recorded in the Plan affected-areas (its own pins of the registry authority) are untouched; the full suite runs in Phase 6 and must show no regression beyond the new tests (AC-08).
- The new imports depend on row `01`: this document and row `01` are the release unit "typed outcome and its tests" and land in one commit pair (Phases 1 and 4).

## Security considerations

- The skipped-state tests are the executable proof that a safety-tier check that did not run cannot masquerade as a passed one (REQ-001), which is the safety-integrity assertion of the whole Plan.
- Construction-guard tests assert that no supplied value is echoed into a rejection message (REQ-003), pinning the no-leak rule.

## Rollback considerations

- Revert together with row `01`: reverting the tests alone leaves the outcome unpinned; reverting the module alone leaves these tests failing. The Plan enforces this pairing through the release unit (Phases 1 and 4).

## Validation plan

- `uv run pytest tests/shared/test_tool_routing_validation.py` — new classes pass; skipped, passed and failed exits asserted per entry point (AC-01).
- `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_safety_tiers.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py tests/agent/test_repl_health.py` — pass unchanged (REQ-002 regression pins).
- `uv run pytest` (full suite) — no regression (AC-08).
- `uv run ruff format && uv run ruff check && uv run mypy && uv run diff-cover` (new lines covered) and `uv run python tools/check_docstrings.py`.

## Completion criteria

- Each typed entry point has a test for each of the three exits, and the no-discovery, no-live-data and empty-registry cases assert `skipped`, never `passed` (AC-01).
- The construction guards for a skipped state without a reason and a passed state that did not run are asserted, with no message carrying a supplied value (AC-03).
- All pre-existing tests in the file and in the two regression pins pass unchanged (AC-02, AC-08).

## Out of Scope

- Editing any existing test in this file or in the two regression-pin files.
- Adding migration tests for the three agent-layer callers (handoff, `UNK-06`).
- Changing the retained functions or the outcome implementation itself (row `01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-031433 | 20261211-031433 |  |
| 2 | Run the paired implementation procedure `implementations/20261211-003605_01_scripts_shared_tool_routing_validation.py.md` (same release unit) | Completed | 20261211-031433 | 20261211-031433 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-031433 | 20261211-031433 |  |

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
- **Requirement ID**: `REQ-010` (three exits per check, existing pins kept, typed outcome asserted separately)
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-151040_shared002_runtime-routing-authority.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-003605
- **Related target files**: `tests/shared/test_tool_routing_validation.py`
