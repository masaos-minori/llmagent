## Goal
- `rules/toolchain.md` states one test command per purpose, and the skills point to it.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Any command behavior, gates, historical measurements (handled by wfimp004).
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194556_wfimp001_cycle-tests-workitem-dirs.md | phase all | both edit section 6 of `rules/toolchain.md`

## Background
`code-implementation` describes the full suite three ways; section 6 lists six commands without saying when; sections 6 and 7 each run the suite.

## Problem
One reading gives two full runs in a cycle, and `uv run diff-cover` without an argument fails.

## Reason for Change
A full run is the most expensive command of a cycle.

## Implementation Intent
Group section 6 into per-step, once-per-unit, and optional runs, and make the skills cite it.

## Requirements
- `REQ-001`: Section 6 names one command per step, one per run unit, and lists the others as optional.
- `REQ-002`: Section 7 no longer reads as a second full run, and the dangling `The added command` sentence names `select_cycle_tests.py`.
- `REQ-003`: Every skill that mentions the full or wider suite names the same command or the same heading; no bare `uv run diff-cover` remains.
- `REQ-004`: Filter, `-n logical`, and coverage threshold are unchanged, and section numbers stay.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify sections 6 and 7. | The commands are listed without order. | REQ-001, REQ-002, REQ-004; AC-1, AC-2, AC-4 | `rules/toolchain.md` sections 6 and 7 (checked in Step 2) | N/A: documentation | Verified |
| `skills/code-implementation/workflow.md` | Modify the Step 4 bullets. | They describe the full run three ways. | REQ-003; AC-3 | `skills/code-implementation/workflow.md` Step 4 (checked in Step 2) | N/A: documentation | Verified |
| `skills/code-implementation/quickref.md` | Modify item 4. | It writes a bare `diff-cover`. | REQ-003; AC-3 | `skills/code-implementation/quickref.md` item 4 (checked in Step 2) | N/A: documentation | Verified |
| `skills/code-implementation/workflow-direct.md` | Modify the Step 4 paragraph. | It writes a bare `diff-cover`. | REQ-003; AC-3 | `skills/code-implementation/workflow-direct.md` line 47 (checked in Step 2) | N/A: documentation | Verified |
| `skills/python-implementation/workflow.md` | Modify the wider-suite paragraph of Phase 9. | It gives a serial suite without `repo_scan`. | REQ-003; AC-3 | `skills/python-implementation/workflow.md` Phase 9 (checked in Step 2) | N/A: documentation | Verified |
| `skills/python-debug-root-cause/workflow.md` | Modify the two wider-suite commands. | They give a serial suite without `repo_scan`. | REQ-003; AC-3 | `skills/python-debug-root-cause/workflow.md` Phase 9 and checklist (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192357_wfimp003_one-full-suite-command.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A reader can name the command for each step and for the end of a run unit from section 6 alone.
- `AC-2` (`REQ-002`): `rg -n 'The added command' rules/toolchain.md` returns nothing, and section 7 states that its suite run is the once-per-unit run.
- `AC-3` (`REQ-003`): `rg -n 'uv run diff-cover|wider suite' skills` shows one command form and no argument-less `diff-cover`.
- `AC-4` (`REQ-004`): `git diff` shows no change to a marker, `-n`, or threshold.

## Tests
- `REQ-002`, `REQ-003`: the `rg` commands above.
- `REQ-001`, `REQ-004`: diff review and `run_validation_gates.py --help` for any option written.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp001 (`rules/toolchain.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp004 (`rules/toolchain.md`): sequencing: it comes after this Plan.
- Shared with Plan wfimp006 (`skills/code-implementation/workflow.md`): sequencing: it comes after this Plan.
- Shared with Plan wfimp008 (`rules/toolchain.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp009 (`skills/python-debug-root-cause/workflow.md`, `skills/python-implementation/workflow.md`): sequencing: it comes after this Plan.
- Shared with Plan wfimp010 (`skills/python-implementation/workflow.md`): sequencing: it comes after this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Low | 16 | High (98% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Low | 27 | High (99% single author) | not applicable (not rsynced) |
| `skills/code-implementation/quickref.md` | Modify | Low | 4 | High (100% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow-direct.md` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `skills/python-implementation/workflow.md` | Modify | Low | 1 | High (96% single author) | not applicable (not rsynced) |
| `skills/python-debug-root-cause/workflow.md` | Modify | Low | 2 | High (96% single author) | not applicable (not rsynced) |

## Design
The once-per-unit command is `tools/run_validation_gates.py --full --only pytest,diff-cover`. The wider suite of the debug and implementation skills is the section 6 parallel command; `python-test-and-fix` keeps its own testmon commands. In `code-implementation/workflow.md` the edit must shorten, because the file is at its ceiling.

## Implementation steps
1. **Phase 1: Regroup sections 6 and 7**
   - [ ] Regroup sections 6 and 7 (REQ-001, REQ-002, REQ-004; `rules/toolchain.md`)
2. **Phase 2: Point the skills to section 6**
   - [ ] Point the skills to section 6 (REQ-003; `skills/code-implementation/workflow.md`, `skills/code-implementation/quickref.md`, `skills/code-implementation/workflow-direct.md`, `skills/python-implementation/workflow.md`, `skills/python-debug-root-cause/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/toolchain.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The edited pipeline `workflow.md` is exactly at its recorded size ceiling, so any growth fails `check_skill_size.py`. → **Mitigation**: replace text instead of adding it, shorten within the same section, and never raise the baseline.
- **Risk**: A moved sentence loses a condition such as the second run after a cross-file conflict. → **Mitigation**: keep every condition; only command text is replaced.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regroup sections 6 and 7 | Completed | — | 20261223-212651 |  |
| 2 | Point the skills to section 6 | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-212636_01_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212636_02_skills_code-implementation_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212636_03_skills_code-implementation_quickref.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212636_04_skills_code-implementation_workflow-direct.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212636_05_skills_python-implementation_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212636_06_skills_python-debug-root-cause_workflow.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192357_wfimp003_one-full-suite-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194609
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `rules/toolchain.md`, `skills/code-implementation/workflow.md`, `skills/code-implementation/quickref.md`, `skills/code-implementation/workflow-direct.md`, `skills/python-implementation/workflow.md`, `skills/python-debug-root-cause/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-4 | review against the grouping | Explicit in issue |
| REQ-002 | Required Changes | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-4 | rg check | Confirmed by repository evidence |
| REQ-004 | Constraints | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-4 | diff review | Explicit in issue |
| REQ-003 | Acceptance Criteria | `skills/code-implementation/workflow.md` | 2 | AC-3 | rg check | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria | `skills/code-implementation/quickref.md` | 2 | AC-3 | rg check | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria | `skills/code-implementation/workflow-direct.md` | 2 | AC-3 | rg check | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria | `skills/python-implementation/workflow.md` | 2 | AC-3 | rg check | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria | `skills/python-debug-root-cause/workflow.md` | 2 | AC-3 | rg check | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-212636 -->
