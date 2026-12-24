## Goal
- Every path and section that `pyproject.toml` or the CI command names exists.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `[tool.mypy] exclude` and the coverage `omit` name `scripts/agent.py`; `omit` also names `scripts/db/store.py`. Neither file exists.
- CI runs `bandit -c pyproject.toml`, but there is no `[tool.bandit]` section.
- `[tool.setuptools.packages.find] include` lists no `audit_store*`, although `scripts/audit_store` is a package.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed all three.
- `audit_store` imports in production through `PYTHONPATH`, although the editable-install finder is built from the include list.

## Problem
Readers cannot tell which settings are in force.

## Reason for Change
The entries have no effect or look like omissions.

## Implementation Intent
Remove dead entries, stop pointing bandit at an absent section, and list `audit_store` with the other packages.

## Requirements
- `REQ-001`: No entry names a missing file, and no command names a missing section.
- `REQ-002`: `audit_store*` is in the package include list, and mypy, bandit, and coverage results are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `pyproject.toml` | Modify: delete dead paths and add `audit_store*`. | They have no effect or omit a package. | REQ-001, REQ-002; AC-1, AC-2 | mypy exclude, coverage omit, packages.find (checked in Step 2) | N/A: no test covers it | Verified |
| `.github/workflows/ci.yml` | Modify: drop `-c pyproject.toml` from bandit. | The section does not exist. | REQ-001; AC-1 | bandit step (checked in Step 2) | N/A: no test covers it | Verified |
| `rules/toolchain.md` | Modify: drop `-c pyproject.toml` from the bandit commands. | It must match CI. | REQ-001; AC-1 | security scan section (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A path check over `pyproject.toml` finds only existing files.
- `AC-2` (`REQ-002`): mypy, bandit, and the full suite give the same results as before.

## Tests
- Before and after results of mypy, bandit, and coverage.

## Documentation Impact
rules/toolchain.md bandit commands.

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
| `pyproject.toml` | Modify | Low | N/A | N/A | not applicable |
| `.github/workflows/ci.yml` | Modify | Low | N/A | N/A | not applicable |
| `rules/toolchain.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Delete `scripts/agent\.py` from the mypy exclude and `scripts/agent.py`, `scripts/db/store.py` from the coverage omit. Drop `-c pyproject.toml` from the bandit commands in CI and `rules/toolchain.md`. Add `audit_store*` to `packages.find.include`; deploy scripts set `PYTHONPATH`, so this is consistency, not a current failure.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `pyproject.toml`, `.github/workflows/ci.yml`, `rules/toolchain.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Bandit behavior changes → **Mitigation**: Without a `[tool.bandit]` section the option has no effect.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130322 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121623_01_pyproject.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121623_02_.github_workflows_ci.yml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121623_03_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115032_pyproject001_prune-stale-pyproject-entries.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120255
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `pyproject.toml`, `.github/workflows/ci.yml`, `rules/toolchain.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `pyproject.toml` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `pyproject.toml` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `.github/workflows/ci.yml` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `rules/toolchain.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121623 -->
