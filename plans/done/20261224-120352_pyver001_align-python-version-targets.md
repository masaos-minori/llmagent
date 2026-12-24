## Goal
- The interpreter that `uv run` selects matches the 3.13 that the project declares and checks.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `uv run python -V` prints 3.14.10.
- `requires-python` is `>=3.13`; ruff targets `py313`; mypy and pyright use 3.13.
- `AGENTS.md` states that `uv run` and builds use 3.13.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed the mismatch: dev and production venvs run 3.14.10 while CI and every tool target run 3.13.
- Refuted the earlier recommendation to move to 3.14: with ruff `target-version = py314`, 67 files are reformatted and `except (A, B):` becomes `except A, B:`, which 3.13 cannot parse, so `requires-python`, CI, and seven workflows would also have to move.

## Problem
Static analysis checks semantics that differ from the runtime, and the stated fact is wrong.

## Reason for Change
A version-specific problem can pass analysis.

## Implementation Intent
Pin the venvs to 3.13 instead of moving every target to 3.14.

## Requirements
- `REQ-001`: `uv run python -V` reports 3.13 in the repository and in the deployed tree.
- `REQ-002`: The full suite and static checks pass on 3.13.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `.python-version` | Create: new file that pins `3.13`. | uv otherwise selects 3.14. | REQ-001, REQ-002; AC-1, AC-2 | `uv run python -V` is 3.14.10 (checked in Step 2) | N/A: no test covers it | Verified |
| `deploy/deploy.sh` | Modify: copy `.python-version` to `/opt/llm/`. | Production has its own venv. | REQ-001; AC-1 | `cp pyproject.toml /opt/llm/` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run python -V` after `uv sync`.
- `AC-2` (`REQ-002`): Full suite, ruff, mypy, lint-imports.

## Tests
- Interpreter version and the existing suite on 3.13.

## Documentation Impact
None: the documents already say 3.13.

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
| `.python-version` | Create | Low | N/A | N/A | not applicable |
| `deploy/deploy.sh` | Modify | Low | N/A | N/A | rsynced |

## Design
Add `.python-version` containing `3.13`, and copy it in `deploy/deploy.sh` next to `pyproject.toml`, so dev and production venvs are created with 3.13. `requires-python`, ruff, mypy, pyright, CI, `AGENTS.md`, and `rules/env.md` already say 3.13. Recreating the production venv is an operator step at the next deployment.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `.python-version`, `deploy/deploy.sh`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/shared` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A dependency or the sqlite-vec build behaves differently on 3.13 → **Mitigation**: CI already tests on 3.13.
- **Risk**: No 3.13 interpreter is installed on this host (`uv python find 3.13` fails on 2026-12-24) → **Mitigation**: Install it with `uv python install 3.13` and confirm that the host can download it.
- **Risk**: The production venv is rebuilt at deploy → **Mitigation**: Call it out to the operator before deploying.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130444 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121818_01_.python-version.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121818_02_deploy_deploy.sh.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115037_pyver001_align-python-version-targets.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120352
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `.python-version`, `deploy/deploy.sh`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `.python-version` | — | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `.python-version` | — | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `deploy/deploy.sh` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121818 -->
