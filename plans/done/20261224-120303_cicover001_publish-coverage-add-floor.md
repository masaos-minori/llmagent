## Goal
- A CI run keeps its test and coverage reports and fails when total coverage falls below the floor.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: issue pyproject001 is implemented first (same files).

## Background
- `[tool.coverage.report]` has no `fail_under`; CI gates changed lines only.
- `ci.yml` uploads neither `coverage.xml` nor `report.xml`.
- `ci.yml` runs its ruff and bandit steps on `scripts/` only.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: no floor and no upload.
- Refuted: `tests/` and `tools/` are not skipped by ruff, since CI runs all pre-commit hooks on all files.
- A `fail_under` in `pyproject.toml`, as the Issue proposes, would break partial local coverage runs.

## Problem
Total coverage cannot be read after a run and can fall unnoticed.

## Reason for Change
There is no record to investigate from and no floor.

## Implementation Intent
Add the floor on the CI command line and upload both reports.

## Requirements
- `REQ-001`: CI uploads both reports even when a step fails.
- `REQ-002`: Total coverage below 95% fails the job.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `.github/workflows/ci.yml` | Modify: add the floor check and the artifact upload. | Neither exists. | REQ-001, REQ-002; AC-1, AC-2 | coverage report step (checked in Step 2) | N/A: no test covers it | Verified |
| `rules/toolchain.md` | Modify: state the floor. | It lists the CI gates. | REQ-002; AC-2 | coverage section (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The workflow run lists both artifacts.
- `AC-2` (`REQ-002`): `coverage report --fail-under=95` passes on the current data and fails with a higher value.

## Tests
- Local run of the floor command; a CI run after merge.

## Documentation Impact
rules/toolchain.md states the floor.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `.github/workflows/ci.yml` | Modify | Low | N/A | N/A | not applicable |
| `rules/toolchain.md` | Modify | Low | N/A | N/A | not applicable |

## Design
After `coverage xml`, run `uv run coverage report --fail-under=95` and upload `coverage.xml` and `report.xml` with `if: always()`. The floor is not put in `[tool.coverage.report]`, because pytest-cov would then apply it to every partial local run. Measured total on 2026-12-24 was 97.35% of 35602 lines; 95 leaves room for platform differences. Ruff already covers `tests/` and `tools/` through `pre-commit run --all-files`; bandit stays on `scripts/`.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `.github/workflows/ci.yml`, `rules/toolchain.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The CI total differs from the local one → **Mitigation**: Check the first run; the margin is 2 points.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130339 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121642_01_.github_workflows_ci.yml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121642_02_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115026_cicover001_publish-coverage-add-floor.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120303
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `.github/workflows/ci.yml`, `rules/toolchain.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `.github/workflows/ci.yml` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `.github/workflows/ci.yml` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/toolchain.md` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121642 -->
