# Procedure: skills/issue-to-plan/SKILL.md

## Goal

Bring `skills/issue-to-plan/SKILL.md` to the removed-baseline scope: the Path A "Execution Path" phrase names the diff-cover recording, and the Tool Availability Guard example no longer names `radon` (Plan REQ-004).

## Scope
**Release unit**: baseline-removal
- In scope: the Path A Execution Path sentence and the Tool Availability Guard block in the Routing section.
- Out of this document: `skills/issue-to-plan/workflow.md` (row 1), `skills/issue-to-plan/quickref.md` (row 2), `tools/check_skill_size_baseline.txt` (row 4).

## Assumptions

- The guard currently reads "applies to `pydeps`, `radon`, and any other tool used in `workflow.md` / `workflow-path-b.md`" (line 86, Explicit in code, re-verified 2026-12-20): `pydeps` is already in the list, so the edit removes `radon` rather than substituting a new name (Plan Decision D4, corrected in Step 3a).
- The guard's "any other tool" clause keeps covering tools the skill still runs, so removing `radon` narrows no protection: after row 1 lands, no Step of this skill runs `radon`, and `skills/issue-to-plan/workflow-path-b.md`'s own tool line (its lines 23-24) is a pointer to `workflow.md`, not a command list (Explicit in code; that file is Plan Out-of-Scope).
- The Path B Execution Path sentence ("then `workflow.md` Step 5's validation quality analysis") stays byte-identical: row 1 keeps that subsection and its heading, so the reference remains accurate.

## Design decisions

- Only the trio-dependent words change (Plan Risk 4: the guard itself must not read as removed): the guard sentence structure and its `rules/skill-runtime.md` pointer stay, and the Execution Path arrow chain keeps its three links.

## Alternatives considered

N/A: the Plan (Decision D4) fixed the mechanism; the substitution form was corrected against the current text, not chosen between designs.

## Implementation
### Target file
`skills/issue-to-plan/SKILL.md`

### Procedure
1. In the Path A block's `**Execution Path:**` sentence, replace

   ```text
   historical/operational analysis) → establish the validation quality baseline in
   Step 5 → Steps 6-10 run unconditionally.
   ```

   with

   ```text
   historical/operational analysis) → record the validation quality baseline in
   Step 5 (the `diff-cover` number) → Steps 6-10 run unconditionally.
   ```
2. In the block quote that starts `> Tool Availability Guard: applies to`, replace its first line

   ```text
   > Tool Availability Guard: applies to `pydeps`, `radon`, and any other tool
   ```

   with

   ```text
   > Tool Availability Guard: applies to `pydeps` and any other tool
   ```

   and leave the guard's second and third lines unchanged.

### Method
Two sentence-level replacements in the Routing section.

### Details
- The wording must match row 1's re-scoped Step 5: the Plan's AC-2 checks card, `SKILL.md`, and `workflow.md` for the same Step 5 scope, so the phrase stays "validation quality baseline ... Step 5" with the recording narrowed to the `diff-cover` number rather than renamed.

## Compatibility considerations

- Lands in the same commit as rows 1, 2, and 4 (baseline-removal unit). The file is not size-baselined (6654 B against the 20480 B limit, no row in `tools/check_skill_size_baseline.txt`), and both edits shrink it, so no ceiling row moves because of this file.

## Security considerations

N/A: documentation-only edit.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `skills/issue-to-plan/SKILL.md` | Residual-reference scan | `rg -n "radon\|vulture\|bandit" skills/issue-to-plan/SKILL.md` | No match (REQ-006) |
| `skills/issue-to-plan/SKILL.md` | Skill gates | `uv run python tools/check_skills_references.py` then `uv run python tools/check_skill_size.py` | No finding (AC-2, AC-3) |

## Completion criteria

- The Path A Execution Path names the `diff-cover` recording, the guard no longer names `radon` while keeping the guard sentence, and both gates pass (AC-2, AC-3).

## Out of Scope

- `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/quickref.md`, `skills/issue-to-plan/workflow-path-b.md`, `tools/check_skill_size_baseline.txt`, and the Path B analysis wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-153016 | 20261220-153016 | Both Routing edits applied. Lands in the same commit as rows 1, 2, 4 (see Compatibility) |
| 2 | Add or update tests per Validation plan | N/A | — | — | Docs-only row: no test names this wording (Plan row 3 Related Tests) |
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
- **Requirement ID**: `REQ-004`, `REQ-006`
- **Source issue**: issues/20261219-180137_wfopt004_plan-baseline-purpose.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-100426_wfopt004_plan-baseline-purpose.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-142602
- **Related target files**: `skills/issue-to-plan/SKILL.md`
