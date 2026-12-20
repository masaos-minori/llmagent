# Procedure: skills/issue-to-plan/quickref.md

## Goal

Bring the step-5 card entry in `skills/issue-to-plan/quickref.md` to the removed-baseline scope: the Step 5 baseline is the `diff-cover` number recording, not the `radon`/`vulture`/`bandit` trio (Plan REQ-003).

## Scope
**Release unit**: baseline-removal
- In scope: the step-5 line of the card (line 12).
- Out of this document: `skills/issue-to-plan/workflow.md` (row 1), `skills/issue-to-plan/SKILL.md` (row 3), `tools/check_skill_size_baseline.txt` (row 4).

## Assumptions

- Line 12 is the card's only `radon`/`vulture`/`bandit` mention (`Verified by grep`, 2026-12-20); the rest of the line (timestamp command, Step 1b repeat, scaffold command, fill guidance) stays byte-identical.
- The card is not size-baselined: 3123 B against the 20480 B limit, no row in `tools/check_skill_size_baseline.txt` (Explicit in code, re-verified 2026-12-20), so the longer replacement sentence needs no ceiling change.

## Design decisions

- Name the gate owner (`rules/toolchain.md` section 7) and the new run condition inside the card sentence: `rules/skill-runtime.md` treats the card as a pointer, not a rule source, so the sentence must point at `workflow.md`/`rules/toolchain.md` rather than restate the command sequence.

## Alternatives considered

N/A: the card line has one scope statement; the Plan (Decision D1) already fixed its content.

## Implementation
### Target file
`skills/issue-to-plan/quickref.md`

### Procedure
1. In the step-5 line (line 12), replace the opening sentence

   ```text
   Baseline `radon cc`, `vulture`, `bandit` (only for a Python target under `scripts/` or `tools/`).
   ```

   with

   ```text
   Record the `diff-cover` baseline number (`rules/toolchain.md` section 7; run it only when a target row changes a `scripts/` Python file).
   ```

   and keep the remainder of the line (`date +%Y%m%d-%H%M%S`; repeat 1b; the scaffold command; the fill guidance) unchanged.

### Method
One sentence replacement on one line.

### Details
- Wording must stay compatible with row 1's re-scoped subsection: the Plan's AC-2 requires card, `SKILL.md`, and `workflow.md` to state the same Step 5 scope, so use the same condition phrase ("a target row changes a `scripts/` Python file") that row 1 writes into `skills/issue-to-plan/workflow.md`.

## Compatibility considerations

- Lands in the same commit as rows 1, 3, and 4 (baseline-removal unit); landing alone breaks AC-2's agreement check the cross-reference gate reports.

## Security considerations

N/A: documentation-only edit.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `skills/issue-to-plan/quickref.md` | Residual-reference scan | `rg -n "radon\|vulture\|bandit" skills/issue-to-plan/quickref.md` | No match (REQ-006) |
| `skills/issue-to-plan/quickref.md` | Skill gates | `uv run python tools/check_skills_references.py` then `uv run python tools/check_skill_size.py` | No finding; size stays under 20480 B (AC-3) |

## Completion criteria

- The card's step-5 line names only the `diff-cover` recording with the `scripts/` condition, and both gates pass (AC-2, AC-3).

## Out of Scope

- `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/SKILL.md`, `tools/check_skill_size_baseline.txt`, and the diff-cover threshold value.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-153016 | 20261220-153016 | Step-5 line opening sentence replaced; remainder unchanged. Lands in the same commit as rows 1, 3, 4 (see Compatibility) |
| 2 | Add or update tests per Validation plan | N/A | — | — | Docs-only row: no test names the card line (Plan row 2 Related Tests) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-153016 | 20261220-153016 | Residual scan: no match; `check_skills_references.py` and `check_skill_size.py` clean |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the instruction file itself |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`, `REQ-006`
- **Source issue**: issues/20261219-180137_wfopt004_plan-baseline-purpose.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-100426_wfopt004_plan-baseline-purpose.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-142602
- **Related target files**: `skills/issue-to-plan/quickref.md`
