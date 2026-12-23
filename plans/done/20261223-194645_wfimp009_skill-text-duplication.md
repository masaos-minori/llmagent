## Goal
- The unrelated-failure definition and the marker-filter rationale are stated once.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Improvement feedback sections, toolchain tables, literal test commands, rewording a rule.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194609_wfimp003_one-full-suite-command.md | phase all | both edit the Phase 9 suite text
- **Depends on**: plans/20261223-194615_wfimp004_trim-always-loaded-rules.md | phase all | shared loading rules change there

## Background
Verification found the Improvement feedback sections and toolchain tables to be skill-specific, not duplicates.

## Problem
The unrelated-failure rule and the filter rationale are restated in several Python skills and can drift.

## Reason for Change
Drift in a safety rule is an operation-error risk.

## Implementation Intent
Keep the text in the skill that owns it and replace the other copies with a pointer.

## Requirements
- `REQ-001`: `git-commit-and-sync` Phase 4 holds the unrelated-failure definition; the other two skills point to it and keep their own action.
- `REQ-002`: `python-test-and-fix` holds the filter rationale; other skills point to it and keep their literal commands.
- `REQ-003`: Every reference resolves and no skill-specific condition is lost.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/python-implementation/workflow.md` | Modify Phase 9's restatements. | It repeats both rules. | REQ-001, REQ-002; AC-1, AC-2 | `skills/python-implementation/workflow.md` Phase 9 (checked in Step 2) | N/A: documentation | Verified |
| `skills/python-lint-typecheck/workflow.md` | Modify the unrelated-failure sentence of Step 9. | It repeats the definition. | REQ-001; AC-1 | `skills/python-lint-typecheck/workflow.md` Step 9 (checked in Step 2) | N/A: documentation | Verified |
| `skills/python-debug-root-cause/workflow.md` | Modify the filter rationale. | It repeats the rationale. | REQ-002; AC-2 | `rg -n production_paths_allowed skills` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192403_wfimp009_skill-text-duplication.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The definition appears once; the others name `git-commit-and-sync` Phase 4.
- `AC-2` (`REQ-002`): The rationale sentences appear in `python-test-and-fix` only.
- `AC-3` (`REQ-003`): `uv run python tools/check_skills_references.py` reports no finding.

## Tests
- `REQ-001`, `REQ-002`: `rg` before and after, with `wc -c`.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp003 (`skills/python-debug-root-cause/workflow.md`, `skills/python-implementation/workflow.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp010 (`skills/python-implementation/workflow.md`, `skills/python-lint-typecheck/workflow.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/python-implementation/workflow.md` | Modify | Low | 1 | High (96% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low | 4 | High (94% single author) | not applicable (not rsynced) |
| `skills/python-debug-root-cause/workflow.md` | Modify | Low | 2 | High (96% single author) | not applicable (not rsynced) |

## Design
One rule per commit. The other two skills keep what they do with an unrelated failure (record it in their report).

## Implementation steps
1. **Phase 1: Point to the unrelated-failure definition**
   - [ ] Point to the unrelated-failure definition (REQ-001, REQ-003; `skills/python-implementation/workflow.md`, `skills/python-lint-typecheck/workflow.md`)
2. **Phase 2: Point to the filter rationale**
   - [ ] Point to the filter rationale (REQ-002, REQ-003; `skills/python-implementation/workflow.md`, `skills/python-debug-root-cause/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `skills/python-implementation/workflow.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A pointer is followed less reliably than inline text. → **Mitigation**: keep the literal command and the one-line action inline.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Point to the unrelated-failure definition | Completed | — | 20261223-213334 |  |
| 2 | Point to the filter rationale | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213321_01_skills_python-implementation_workflow.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-213321_02_skills_python-lint-typecheck_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213321_03_skills_python-debug-root-cause_workflow.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192403_wfimp009_skill-text-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194645
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `skills/python-implementation/workflow.md`, `skills/python-lint-typecheck/workflow.md`, `skills/python-debug-root-cause/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `skills/python-implementation/workflow.md` | 1, 2 | AC-1, AC-2 | rg check | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/python-implementation/workflow.md` | 1, 2 | AC-1, AC-2 | rg check | Confirmed by repository evidence |
| REQ-001 | Required Changes | `skills/python-lint-typecheck/workflow.md` | 1 | AC-1 | rg check | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/python-debug-root-cause/workflow.md` | 2 | AC-2 | rg check | Confirmed by repository evidence |
| REQ-003 | Constraints | N/A: verification only, no file row | — | AC-3 | reference check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213321 -->
