## Goal
- The implementation and lint skills list each check once.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: The gate set, the hooks, gate speed.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194609_wfimp003_one-full-suite-command.md | phase all | both edit Phase 9

## Background
Fast-mode gates run `ruff` and `check_compat_shims.py` but no `mypy`, `lint-imports`, or `pytest`; the `mypy` hook runs under `pre-commit`.

## Problem
Phase 9 runs `ruff`, `mypy`, and `check_compat_shims.py` more than once, and Step 9 adds a serial `tox` run.

## Reason for Change
Repeated runs cost time, and a list of seven commands reads as `run all seven`.

## Implementation Intent
Remove only commands another listed command covers; keep what no gate or hook covers.

## Requirements
- `REQ-001`: Phase 9 keeps targeted tests, `lint-imports`, the gate tool, the wider suite, and `pre-commit run --files`; `ruff`, `mypy`, and the compat check are marked for diagnosis.
- `REQ-002`: The `tox` line runs only when the user asks.
- `REQ-003`: The git skill states that the commit hooks rerun shared checkers and are not disabled.
- `REQ-004`: No check that ran before stops running.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/python-implementation/workflow.md` | Modify the Phase 9 command block. | It repeats covered commands. | REQ-001, REQ-004; AC-1, AC-4 | `tools/_validation_gate_defs.py` `check_compat_shims`; `.pre-commit-config.yaml` `mypy`, `ruff` (checked in Step 2) | N/A: documentation | Verified |
| `skills/python-lint-typecheck/workflow.md` | Modify the `tox` paragraph of Step 9. | It repeats the lint and type runs. | REQ-002; AC-2 | `skills/python-lint-typecheck/workflow.md` Step 9 (checked in Step 2) | N/A: documentation | Verified |
| `skills/git-commit-and-sync/workflow.md` | Modify Phase 6 with one sentence on the hooks. | The overlap is unstated. | REQ-003; AC-3 | `skills/git-commit-and-sync/workflow.md` Phases 4 and 6 (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192404_wfimp010_redundant-validation-runs.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each command of the block is either unique or marked diagnosis-only.
- `AC-2` (`REQ-002`): The paragraph carries the condition.
- `AC-3` (`REQ-003`): The sentence is present.
- `AC-4` (`REQ-004`): The commit message holds a table of command, gate, and hook.

## Tests
- `REQ-001`, `REQ-004`: `run_validation_gates.py` gate selection for a `scripts/` path, and the hook ids.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp002 (`skills/git-commit-and-sync/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp003 (`skills/python-implementation/workflow.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp009 (`skills/python-implementation/workflow.md`, `skills/python-lint-typecheck/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp014 (`skills/git-commit-and-sync/workflow.md`): sequencing: it comes after this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/python-implementation/workflow.md` | Modify | Low | 1 | High (96% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low | 4 | High (94% single author) | not applicable (not rsynced) |
| `skills/git-commit-and-sync/workflow.md` | Modify | Low | 6 | High (97% single author) | not applicable (not rsynced) |

## Design
`pre-commit run --files` must stay after the edit, because it is what runs `mypy`. Verify the hook ids before editing; if the `mypy` hook does not run for the changed files, keep the explicit command.

## Implementation steps
1. **Phase 1: Reduce Phase 9 and record the coverage table**
   - [ ] Reduce Phase 9 and record the coverage table (REQ-001, REQ-004; `skills/python-implementation/workflow.md`)
2. **Phase 2: Condition the `tox` line and state the hook overlap**
   - [ ] Condition the `tox` line and state the hook overlap (REQ-002, REQ-003; `skills/python-lint-typecheck/workflow.md`, `skills/git-commit-and-sync/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `skills/python-implementation/workflow.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: `mypy` is dropped from a path where no hook runs it. → **Mitigation**: the explicit command is kept for diagnosis and the hook coverage is checked first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reduce Phase 9 and record the coverage table | Completed | — | 20261223-213416 |  |
| 2 | Condition the `tox` line and state the hook overlap | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213402_01_skills_python-implementation_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213402_02_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-213402_03_skills_git-commit-and-sync_workflow.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192404_wfimp010_redundant-validation-runs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194651
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `skills/python-implementation/workflow.md`, `skills/python-lint-typecheck/workflow.md`, `skills/git-commit-and-sync/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `skills/python-implementation/workflow.md` | 1 | AC-1, AC-4 | coverage table | Confirmed by repository evidence |
| REQ-004 | Constraints | `skills/python-implementation/workflow.md` | 1 | AC-1, AC-4 | coverage table | Explicit in issue |
| REQ-002 | Required Changes | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | text review | Explicit in issue |
| REQ-003 | Constraints | `skills/git-commit-and-sync/workflow.md` | 2 | AC-3 | text review | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213402 -->
