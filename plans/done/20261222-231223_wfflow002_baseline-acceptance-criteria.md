## Goal
- Every command-based acceptance criterion has a recorded baseline before the plan is frozen, and the three mdq tests pass on a host without `/opt/llm/docs`.

## Priority
Medium

## Scope
- **In-Scope**: Baseline step and wording rule in the plan stage; a baseline column in the plan template; the mdq host dependency of the test suite.
- **Out-of-Scope**: Changing the coverage threshold; editing `tools/known_test_failures_baseline.txt`; skipping or deselecting a test; changing `.github/workflows/ci.yml`.
- **Dependencies**: N/A: none

## Background
A 2026-12-22 review found a criterion of three passing full-suite runs that could not be met, and a stress loop that reported 0 failures before the fix.

## Problem
Criteria are written without a baseline. Three mdq tests fail on this host because `config/mdq_mcp_server.toml` allows `/opt/llm/docs`, which does not exist here; CI creates the directory.

## Reason for Change
An implementer must reinterpret the criteria during implementation.

## Implementation Intent
Add the baseline step to the plan stage, and make the test suite hermetic for the mdq allowed directory instead of baselining the failures.

## Requirements
- `REQ-001`: The plan stage runs each command-based acceptance criterion once before the freeze, or records it as not runnable on the host with a named hand-off.
- `REQ-002`: A full-suite criterion is phrased as no new failure against `tools/known_test_failures_baseline.txt`, and a detector counts as evidence only if it fails before the fix.
- `REQ-003`: The plan template has a place for the baseline result.
- `REQ-004`: The test suite points the mdq allowed directory at an existing directory inside the isolation root.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `templates/plan.md` | Modify the Validation plan table and its guidance | There is no place for the baseline result | `REQ-003` | `## Validation plan` in `templates/plan.md` has four columns (checked in Step 3) | N/A: template | Verified |
| `skills/issue-to-plan/workflow-edge.md` | Modify by adding a baseline section | `workflow.md` has 0 B of headroom | `REQ-001`, `REQ-002` | `check_skill_size.py --headroom`: 9236 B of 20480 B (checked in Step 3) | N/A: instruction text | Verified |
| `skills/issue-to-plan/workflow.md` | Modify Step 5 by replacing text with a pointer to the new section, adding no bytes | The rule must be reached from Step 5 | `REQ-001` | `#### Validation quality analysis` in Step 5; size 39583 B equals its ceiling (checked in Step 3) | N/A: instruction text | Verified |
| `tests/conftest.py` | Modify `_build_isolated_root` to point the copied `mdq_mcp_server.toml` allowed directory at a `docs` directory under the isolation root | Three mdq tests depend on a host directory | `REQ-004` | `_build_isolated_root` in `tests/conftest.py` already rewrites one value of `git_mcp_server.toml` this way; `test_roots_match_the_conftest_roots` pins `_WRITABLE_STATE_RE` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Fails today with `allowed_dir_invalid`; passes after the change. | `REQ-004` |
| `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` | Fails today with status 503; passes after the change. | `REQ-004` |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Its mdq entry-module test fails today. | `REQ-004` |
| `config/mdq_mcp_server.toml` | Holds the `/opt/llm/docs` value that the test copy rewrites. | `REQ-004` |
| `tools/compare_test_baseline.py` | Reads the baseline that the wording rule cites. | `REQ-002` |
| `tests/tools/test_run_tests_isolated.py` | Pins the writable-state regex that this change must not alter. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The workflow states the rule.
- `AC-2` (`REQ-002`): The workflow states both wording rules.
- `AC-3` (`REQ-003`): The `Validation plan` table of `templates/plan.md` has a baseline column.
- `AC-4` (`REQ-004`): The three mdq tests pass on a host without `/opt/llm/docs`.

## Tests
- `REQ-001`: `run_validation_gates.py` passes.
- `REQ-002`: `run_validation_gates.py` passes.
- `REQ-003`: tests of the plan scaffold and structure checker pass.
- `REQ-004`: run the three test files.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the files in Implementation Target Files.

## Assumptions
- Other plans that edit `templates/plan.md`, `workflow.md`, or `workflow-edge.md` (wfflow005, wfflow003, wfflow001) edit other sections; the overlaps are compatible.
- This plan uses at most 700 B of the size headroom of `templates/plan.md`.
- Only the mdq-related test files were run on 2026-12-22 (3 failed, 3606 passed). Other host failures of the full suite were not measured.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the full suite has other host failures | no full run was made in planning | Run the full suite in Phase 3 and report each remaining failure with its cause. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `templates/plan.md` | Modify | Medium | 11 | High | not applicable |
| `skills/issue-to-plan/workflow-edge.md` | Modify | Low | 6 | High | not applicable |
| `skills/issue-to-plan/workflow.md` | Modify | Medium | 25 | High | not applicable |
| `tests/conftest.py` | Modify | High | 9 | High | not applicable |

## Design
- Fix the cause instead of baselining: the baseline file needs the owner's approval per entry, and CI already passes because it creates `/opt/llm/docs`.
- Replace the quoted `/opt/llm/docs` value in the copied `mdq_mcp_server.toml` only, after the `git_mcp_server.toml` replacement, and create the directory. `_WRITABLE_STATE_RE` stays unchanged: `test_roots_match_the_conftest_roots` requires it to equal `WRITABLE_STATE_ROOTS` of `tools/run_tests_isolated.py`, and `docs` is a read-only resource there. Tests that pass `/opt/llm/docs` as a literal string do not read the config copy.
- No parser reads the columns of the Plan's `Validation plan`, so adding a column keeps existing plans valid.
- Architecture, dependency, and operational analysis: the change touches instruction text and test setup only; no service, port, or database. `tests/conftest.py` triggers `check_conftest_integrity`.
- Consumer scan: no public symbol changes. Skill size: `workflow.md` must stay at or below 39583 B.

## Implementation steps
1. **Phase 1: Template**
   - [ ] Add the baseline column and its guidance to the Validation plan of `templates/plan.md` (REQ-003).
2. **Phase 2: Plan-stage rule**
   - [ ] Add the baseline section with the wording rules to `skills/issue-to-plan/workflow-edge.md` (REQ-001, REQ-002).
   - [ ] Replace text in Step 5 of `skills/issue-to-plan/workflow.md` with a pointer to that section, adding no bytes (REQ-001).
3. **Phase 3: Test isolation and verification**
   - [ ] Set the copied mdq allowed directory to an isolated `docs` directory in `tests/conftest.py` (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| mdq tests | Integration | `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py tests/mcp_servers/mdq/test_mdq_capacity_wiring.py tests/mcp_servers/test_posture_gate_start_path.py` | all pass (baseline: 3 fail) |
| suite | Integration | full run with `--junitxml`, then `uv run python tools/compare_test_baseline.py` | no unexplained failure (baseline: not measured) |
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail |

## Risks
- **Risk**: A test relies on `/opt/llm/docs` staying literal in the config copy → **Mitigation**: run the full suite in Phase 3.
- **Risk**: The pointer grows `workflow.md` → **Mitigation**: Check `tools/check_skill_size.py` before commit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Template | Completed | — | 20261223-003305 |  |
| 2 | Plan-stage rule | Completed | — | 20261223-003305 |  |
| 3 | Test isolation and verification | Completed | — | 20261223-003305 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-001731_01_templates_plan.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-001731_02_skills_issue-to-plan_workflow-edge.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-001731_03_skills_issue-to-plan_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-001731_04_tests_conftest.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-225612_wfflow002_baseline-acceptance-criteria.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-231223
- **Evidence revision**: f922e82e17321cb018b1a0f921ed91b116344c16
- **Related target files**: `templates/plan.md`, `skills/issue-to-plan/workflow-edge.md`, `skills/issue-to-plan/workflow.md`, `tests/conftest.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Acceptance Criteria: template place | `templates/plan.md` | 1 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes: baseline step | `skills/issue-to-plan/workflow-edge.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: wording rule | `skills/issue-to-plan/workflow-edge.md` | 2 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes: baseline step | `skills/issue-to-plan/workflow.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-004 | Unresolved Questions: owner decision, fix the host dependency | `tests/conftest.py` | 3 | AC-4 | `tests/mcp_servers/mdq/test_mdq_health_posture.py`, `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`, `tests/mcp_servers/test_posture_gate_start_path.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-001731 -->
