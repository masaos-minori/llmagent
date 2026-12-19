# Decide the routing-tier-drift check's execution point: it can never report findings at startup

## Priority
Medium

## Summary
The routing-tier-drift stage in `StartupValidationPipeline` runs inside `check_config`, before tool discovery, so the live registry it inspects is empty at that point and the stage reports nothing during agent startup. Decide the correct execution point (or drop the startup run) and lock the decision with tests.

## Background
The stage's own comment in `scripts/agent/startup_validation.py` states that the registry is empty until tools exist, so `check_config` cannot observe findings at startup (`Explicit in code`). The check was made always-FATAL by an archived procedure (`implementations/done/20261110-154603_02_scripts_agent_startup_validation.py.md`), so it is treated as a hard gate (`Confirmed by repository evidence`).

## Problem
A FATAL security-related gate that always passes at its current position gives false assurance: drift it was made strict for can never be observed by that stage at startup (`Explicit in code`, Confidence High).

## Reason for Change
A gate that structurally cannot fail is worse than no gate: readers of the startup report assume drift is checked when the check has no data to examine.

## Implementation Intent
Verify against the current code path whether any startup route populates the registry before `check_config`. Decide with the owner: run the drift check after discovery, or keep it as an early sanity pass against a pre-populated registry and document that it reports nothing otherwise. Implement the decision with tests.

## Target Files or Areas
- `scripts/agent/startup_validation.py`
- `scripts/agent/services/routing_drift.py`

## Required Changes
- Confirm whether any live path populates the routing registry before `check_config` runs.
- Apply the owner's decision: move the check after discovery, or document the no-data behavior at its current position.
- Add a test that proves the chosen behavior (detection at the chosen point, or documented inactivity at the current one).

## Constraints
- Keep the always-FATAL behavior recorded by the archived procedure; do not reintroduce a non-strict path.
- Do not change `services/routing_drift.py` detection logic itself (its log path is a separate issue, `startuprev002`).

## Acceptance Criteria
- A test demonstrates drift detection at the decided execution point, or a documented statement that the current position cannot report findings.
- The startup report no longer implies a check that structurally has no data.

## Testing Expectations
Unit test with a populated registry at the chosen point; existing startup-validation tests must keep passing.

## Documentation Impact
Startup-validation documentation must state when the drift check can report findings.

## Out of Scope
The severity policy (FATAL) itself; `routing_drift.py`'s hardcoded log path.

## Dependencies
None.

## Unresolved Questions
Whether the owner intended the current position as an early check assuming an externally pre-populated registry — `Needs confirmation`.

## AI Implementation Instruction
Do not add new detection logic; only relocate or document the execution point, and back the choice with a test.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215113
- **Related target files**: `scripts/agent/startup_validation.py`, `scripts/agent/services/routing_drift.py`
