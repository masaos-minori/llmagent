## Goal
- The unused public function `recovery.backup_is_usable` no longer exists.

## Priority
Low

## Scope
- **In-Scope**: Deleting `backup_is_usable` from `scripts/db/recovery.py`.
- **Out-of-Scope**: `_backup_is_usable`, `run_integrity_check`, `verify_domain_identity` and recovery policy.
- **Dependencies**: N/A: none

## Background
`backup_is_usable` is a thin delegation to `_backup_is_usable` with no caller in `scripts/`, `tests/`, `deploy/`, `tools/` or `docs/`.

## Problem
A public one-line function exists for a use that never appeared.

## Reason for Change
An unused entry point adds surface without behavior.

## Implementation Intent
Delete the public function only.

## Requirements
- `REQ-001`: Delete `backup_is_usable`; `_backup_is_usable`, `run_integrity_check` and `verify_domain_identity` stay.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/recovery.py` | Modify: delete the function `backup_is_usable`. | No caller. | REQ-001 / AC-1, AC-2 | `def backup_is_usable(backup: Path, target: str)` returns `_backup_is_usable(backup, target)`; `rg -nw backup_is_usable` finds only the definition; no `__all__` (checked in Step 2) | `tests/db/test_db_recovery.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/db/test_db_recovery.py` | Uses `_backup_is_usable` only; its test names contain the word as part of a longer identifier. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -nw backup_is_usable scripts tests deploy tools docs` returns nothing.
- `AC-2` (REQ-001): `uv run pytest tests/db` passes unchanged.

## Tests
- `REQ-001`: existing recovery tests; no new test for a deletion.

## Documentation Impact
N/A: no document names the function (`db_07` names `_run_integrity_check` and `_backup_is_usable`, which stay).

## Assumptions
- No caller outside the repository: the module is internal to the deployed `scripts/` tree.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/recovery.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one file; removal of an uncalled function. Consumer scan (`rg -nw`, checked in Step 2): none.

## Implementation steps
1. **Phase 1: Delete the function**
   - [ ] Delete `backup_is_usable` from `scripts/db/recovery.py` (REQ-001).
2. **Phase 2: Verification**
   - [ ] Run the Validation plan for `scripts/db/recovery.py` (REQ-001).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/recovery.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/recovery.py` | Static | `rg -nw backup_is_usable scripts tests deploy tools docs` | No match | 1 match (the definition) |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 769 passed (`tests/db` with the two capacity test modules) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A caller built by name exists. → **Mitigation**: `rg` over all code and docs found none; mypy and tests run.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete backup_is_usable | Completed | — | 20261223-165630 |  |
| 2 | Run the checks | Completed | — | 20261223-165630 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-164101_01_scripts_db_recovery.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004404_dbref005_recovery-passthrough-wrappers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-023010
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/db/recovery.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/db/recovery.py` | 1, 2 | AC-1, AC-2 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-164101 -->
