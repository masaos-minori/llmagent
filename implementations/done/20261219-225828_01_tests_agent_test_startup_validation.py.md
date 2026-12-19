## Goal

Add one characterizing test case that proves the behavior locked by the Plan's option-B decision (REQ-001: the real drift check through `check_config` reports no findings at the startup point when the live registry is empty).

## Scope
**Release unit**: N/A: not part of a release unit

- One new async test case in `TestCheckConfigStage` of `tests/agent/test_startup_validation.py`.

## Assumptions

- The Plan's cross-plan overlap on `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (shared with the stale-stage-comments plan, startuprev005) is judged compatible and concerns only that doc row, not this test row.
- The test locks recorded current behavior, not new behavior: the live registry is empty until the runtime discovery stage, so at the config stage the drift check has no data (Plan Design evidence).

## Design decisions

- Reuse the existing `_run_check_config` helper with the real `check_routing_safety_tiers` passed as an override, the same pattern as `test_tool_missing_from_safety_tiers_is_fatal`; no new fixture is introduced.
- Assert the absence of a routing-drift outcome plus no FATAL and no WARNING, matching the documented "silence means healthy" behavior at the startup point.

## Alternatives considered

N/A: single test case; the populated-registry counter-case already exists in this class and in `tests/agent/services/test_routing_drift.py` `test_empty_live_registry_no_findings`.

## Implementation
### Target file
`tests/agent/test_startup_validation.py`

### Procedure
Add an async test method `test_empty_live_registry_reports_no_findings_at_config_stage` (new) to `TestCheckConfigStage`.

### Method
- Build `ctx` with `_make_ctx()` and set its services object so the live registry is an empty `RuntimeToolRegistry`.
- Run `_run_check_config` with `check_routing_safety_tiers=startup_validation.check_routing_safety_tiers` (the real function, overriding the helper's default clean-pass mock).
- Assert: no outcome whose source is routing_drift, `result.has_fatal` is false, and no WARNING outcome.

### Details
- Keep the helper's other mocked config checks at their clean-pass defaults so only the drift stage is under test.
- English-only docstring and comments; 88-character line limit per `rules/coding.md`.

## Compatibility considerations

N/A: no production code change; the existing class tests keep passing unchanged.

## Security considerations

N/A: test-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_startup_validation.py` | Unit (new case + existing cases) | `uv run pytest tests/agent/test_startup_validation.py` | New case passes; `test_tool_missing_from_safety_tiers_is_fatal` still demonstrates detection through the real check at the same entry point (AC-1) |
| Changed test file | Static gates | `uv run python tools/run_validation_gates.py` | Pass (fast mode; no `scripts/` change, so diff-cover is skipped) |

## Completion criteria

- The new case exists in `TestCheckConfigStage` and passes with no FATAL and no WARNING.
- The two existing counter-case tests still pass, proving detection at the same entry point with a populated registry.

## Out of Scope

- The documentation statement (Plan row 2, covered by its own procedure document).
- Any change to `scripts/agent/services/routing_drift.py` or `scripts/agent/startup_validation.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the characterizing test case per Procedure/Method/Details | Completed | 20261220-001312 | 20261220-001312 | Changed files: `tests/agent/test_startup_validation.py` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-002340 | 20261220-002340 | Targeted scope via `select_cycle_tests.py`: 1065 passed; end-of-batch full suite pending |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (characterizing test for the config-stage drift check)
- **Source issue**: issues/done/20261219-215113_startuprev001_routing-drift-dead-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-220841_startuprev001_routing-drift-dead-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-225828
- **Related target files**: `tests/agent/test_startup_validation.py`
