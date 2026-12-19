## Goal
- Lock the routing-tier-drift check's execution point as the documented config-stage position that can report findings only when the live `RuntimeToolRegistry` is populated, and prove that behavior with a characterizing test and a documentation statement.

## Priority
Medium

## Scope
- **In-Scope**:
  - Recommended decision (option B): keep the stage at its current position inside `check_config` as an exception-only gate, and state in the startup-validation documentation that the stage reports no drift findings at startup because the live registry is empty until tool discovery.
  - A characterizing unit test proving the startup point's inactivity (no findings from the real check through `check_config` with no live registry), reusing the existing populated-registry detection test as the counter-case.
  - Confirming, with current evidence, that no startup route populates the live registry before `check_config` completes; the confirmation is recorded as Design evidence, not as a separate requirement.
- **Out-of-Scope**:
  - The always-FATAL severity policy itself (recorded by the archived procedure; do not reintroduce a non-strict path).
  - New detection logic in `scripts/agent/services/routing_drift.py` (issue startuprev002 owns its hardcoded log path).
  - Relocating the stage after tool discovery, which the recommended decision rejects; it would move a config-only check into the runtime stage and contradict the recorded two-stage split.
- **Dependencies**: N/A: none.

## Background
The drift stage runs inside `check_config` (config-only stage), which `scripts/agent/startup.py` executes before `check_services` runs tool discovery. `check_routing_safety_tiers` returns findings only by comparing the reference seed registry against live declarations, so at the pre-discovery point the live registry is empty and nothing can be compared. The comment in `scripts/agent/startup_validation.py` states this, and `scripts/agent/services/routing_drift.py`'s docstring records that an empty live registry returns no findings. The check was made always-FATAL by an archived procedure, so readers of the startup report treat the stage as a hard gate even though it structurally has no data at that position.

## Problem
A FATAL gate that always passes at its current position gives false assurance: the drift it was made strict for can never be observed at startup. Only a failure of the check itself can produce a FATAL outcome at that point; a clean, empty-registry run is silence, which is indistinguishable from "checked and healthy".

## Reason for Change
The false assurance is a documentation and reporting gap that can be closed now with evidence, a test, and a documentation statement, without changing startup order or detection logic.

## Implementation Intent
Record the decision as option B, then make the behavior provable and documented: a unit test that drives the real `check_routing_safety_tiers` through `check_config` with no live registry and asserts no findings at the startup point, plus a documentation statement of the condition under which the stage can report findings. Do not add detection logic and do not relocate the stage.

## Requirements
- `REQ-001`: Add a characterizing unit test that proves the chosen behavior at the decision's execution point: the real drift check through `check_config` reports no findings when the live registry is empty at startup, while a populated registry at the same entry point still reports the seed-drift finding as FATAL.
- `REQ-002`: State in the startup-validation documentation that the config-stage drift check can report findings only when the live registry is populated, so the startup report no longer implies a check that has no data at startup.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_startup_validation.py` | Modify: add one characterizing test case in `TestCheckConfigStage` | The existing stage tests mock `check_routing_safety_tiers` in `_run_check_config`, so no test proves the startup point's inactivity through the real check | REQ-001; AC-1 | `tests/agent/test_startup_validation.py` `TestCheckConfigStage` mocks the check, while `test_tool_missing_from_safety_tiers_is_fatal` uses the real function with a populated registry (checked in Step 3) | self (row 1); existing companion `tests/agent/services/test_routing_drift.py` `test_empty_live_registry_no_findings` (checked in Step 3) | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify: add the reportability statement to the startup-validation section | The startup-validation section names `routing_drift` as a config-only check but never states that it has no data at startup | REQ-002; AC-2 | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` startup-validation section lists the config-only stage checks and states that `routing_drift` records no outcome when it finds nothing (checked in Step 3) | `tests/agent/test_startup_validation.py` (same as row 1); `uv run python tools/run_validation_gates.py` doc-quality gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup.py` | Shows the startup order: `_check_config()` runs the config stage before `check_services()`, and no line sets `runtime_tools` before discovery | REQ-001 decision basis |
| `scripts/agent/startup_validation.py` | Holds the stage position and the comment that records the empty-registry condition; read to confirm no modification is needed under the recommended decision | REQ-001 decision basis |
| `scripts/agent/services/routing_drift.py` | Its docstring is the recorded contract that an empty live registry returns no findings | REQ-001 decision basis |
| `tests/agent/services/test_routing_drift.py` | Existing unit coverage of the check itself; the new test must not duplicate its cases | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): A new test demonstrates that the real drift check through `check_config` reports no findings at the startup point with an empty live registry, and the existing populated-registry test still demonstrates detection at the same entry point.
- AC-2 (REQ-002): The startup-validation documentation states when the drift stage can report findings, and the existing always-FATAL statement is unchanged.
- AC-3 (REQ-001, REQ-002): The Design section records the decision basis, including the evidence that no startup route populates the live registry before `check_config` completes.

## Tests
- REQ-001: characterizing unit test in `tests/agent/test_startup_validation.py` `TestCheckConfigStage`, calling the real `check_routing_safety_tiers` with a context whose live registry is empty; assert no `routing_drift` outcome, no FATAL, and no WARNING.
- REQ-001: existing cases must keep passing: `tests/agent/test_startup_validation.py` `test_tool_missing_from_safety_tiers_is_fatal` and `tests/agent/services/test_routing_drift.py` `test_empty_live_registry_no_findings`.

## Documentation Impact
Documentation must be updated for REQ-002 in the startup-validation doc named by `docs/00_index.md`'s "Document References by Task" table for the "Agent startup / verification / troubleshooting" task scope. The statement to add: the config-stage drift check can report findings only when the live registry is populated; at startup it reports no drift findings because tool discovery has not run yet, and its FATAL outcome at that point comes only from a failure of the check itself.

## Assumptions
- The recommended option B is applied under the standing instruction to proceed with the recommended plan when an owner decision is needed; if the owner chooses option A, this Plan returns to Draft and `scripts/agent/startup_validation.py` becomes a modification target.
- The recommended path modifies no file under `scripts/`, so `deploy.sh` needs no change.
- Config-stage silence means healthy only for checks that have data; this Plan does not change the reporting behavior, only documents it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner intended the current position as an early sanity pass assuming an externally pre-populated registry, which is option A | No repository evidence of an external pre-population route; none found in Step 3 | Owner decision; the Plan proceeds with the recommended option B recorded in Design, and option A would add `scripts/agent/startup_validation.py` as a target row | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_startup_validation.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `docs/`) |

## Design
- Decision (option B, recommended): keep the drift stage in the config-only stage as an exception-only gate and document its no-data condition. Rationale: the recorded two-stage split places config-only checks before any MCP subprocess is spawned, so moving the check after discovery would break that split for no additional detection, and the populated-registry detection path is already covered by existing tests.
- Decision basis confirmed in Step 3: `scripts/agent/startup.py` runs the config stage before tool discovery, and `scripts/agent/startup_validation.py` assigns `runtime_tools` only in the discovery stage, so no startup route populates the live registry before `check_config` completes.
- Path A classification: 2 target rows plus one confirmation against `scripts/agent/startup_validation.py` (3 counted files); no public or runtime-facing interface change; no schema change.

## Implementation steps
1. **Phase 1: Characterizing test**
   - [ ] Add the empty-registry characterizing case to `TestCheckConfigStage` in `tests/agent/test_startup_validation.py` (REQ-001; row 1), asserting no findings through the real check at the startup point, which locks the decision recorded in Design.
2. **Phase 2: Documentation**
   - [ ] Add the reportability statement to the startup-validation section of `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (REQ-002; row 2), per the task-scope mapping in `docs/00_index.md`.
3. **Phase 3: Verification**
   - [ ] Run the targeted test file, then the fast validation gates for the changed test and documentation files (REQ-001, REQ-002; rows 1 and 2): `uv run pytest tests/agent/test_startup_validation.py`, then `uv run python tools/run_validation_gates.py`.
   - [ ] No `scripts/` or `config/` change under the recommended decision, so no deployment step applies; if the owner selects option A, this Plan returns to Draft and a deployment hand-off to `skills/deploy/SKILL.md` is added together with the moved stage row.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_startup_validation.py` | Unit (characterizing) | `uv run pytest tests/agent/test_startup_validation.py` | New case passes: no `routing_drift` outcome at the empty-registry startup point; the existing populated-registry case still passes |
| `scripts/agent/startup_validation.py` (reference under option B) | Static baseline | `uv run radon cc scripts/agent/startup_validation.py -s` | Recorded baseline in Step 5: highest complexity C (18) at `check_services`, `check_config` B (7); no change required under option B |
| `scripts/agent/startup_validation.py` | Dead-code and security baseline | `uv run vulture scripts/agent/startup_validation.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/startup_validation.py` | No findings; the file was scanned in Step 5 |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Documentation gate | `uv run python tools/run_validation_gates.py` | Doc-quality gate passes; no stale claim introduced |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run in Step 5 | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `003da1d63` (no `scripts/` Python change under option B); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the test change lands |

## Risks
- **Risk**: The decision can be overturned by the owner in favor of option A, which makes the added test's premise wrong. → **Mitigation**: The characterizing test asserts observed behavior at the current position rather than a policy, so it stays valid under both options; option A would add the stage row to this Plan through a Plan amendment.
- **Risk**: The new test could pass for the wrong reason if the check is mocked. → **Mitigation**: Use the real `check_routing_safety_tiers` in the new case, as `test_tool_missing_from_safety_tiers_is_fatal` already does.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the empty-registry characterizing case to `tests/agent/test_startup_validation.py` (row 1) | Completed | — | 20261220-002349 |  |
| 2 | Add the reportability statement to `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (row 2) | Completed | — | 20261220-002349 |  |
| 3 | Run the targeted test file and the fast validation gates for rows 1 and 2 | Completed | — | 20261220-002349 | Targeted startup_validation scope 1065 passed; end-of-batch full suite 20308 passed / 10 skipped (382s); gates Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; the owner decision is recorded as a recommendation, not a blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-225828_01_tests_agent_test_startup_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-225828_02_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215113_startuprev001_routing-drift-dead-check.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-220841
- **Evidence revision**: 003da1d637776ccbb7073bfa348eb2aaa31662ab
- **Related target files**: `tests/agent/test_startup_validation.py`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Testing Expectations | `tests/agent/test_startup_validation.py` | 1 | AC-1 | `tests/agent/services/test_routing_drift.py` | Confirmed by repository evidence |
| REQ-002 | Documentation Impact | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 2 | AC-2 | `tests/agent/test_startup_validation.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-225828 -->
