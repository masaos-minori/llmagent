## Goal

- Rewrite the one sentence in `skills/code-implementation/workflow.md` that names the baseline comparison tool, so
  it states the classification options plan `20261214-002207_basecmp001_baseline-rerun-classify` adds while keeping
  the no-skip rule and staying at or under the file's recorded size ceiling (`REQ-008`, the documentation record;
  `AC-8`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`:
  41,459 B against the ceiling recorded at `tools/check_skill_size_baseline.txt:11` (41,471 B), so 12 B of headroom;
  the sentence is line 426 of `skills/code-implementation/workflow.md`, and it is the only sentence in the skill that
  names the tool (Plan, Requirement Traceability row for this file).
- The rewrite must be size-neutral or shrink; the Plan resolves the wording question by measuring with
  `tools/check_skill_size.py --headroom` before and after (UNK-04, Design decision D7).
- The named fallback is `skills/code-implementation/workflow-edge.md` (16,059 B against the 20,480 B limit,
  4,421 B headroom), per that file's own header rule; using it would be a second target file and must be reported
  as an additional-target-file discovery rather than done here.

## Design decisions
- Rewrite the sentence in place rather than adding a new bullet, because the file has 12 B of headroom (D7).
- Keep the existing no-skip clause verbatim in meaning; only the classification options are added (`REQ-008`).

## Alternatives considered
- N/A: revert the commit; the alternatives the Plan rejected (raising the recorded ceiling, editing
  `rules/tool-gates.md`) are owner actions and out of this document's scope.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
- Phase 6 of the Plan, the skill half: one sentence rewrite.

### Method
- In the sentence at line 426, name `--rerun-alone`, `--at-ref [REF]`, and `--python` as the classification options
  that follow the default read-only comparison, and keep the sentence's exit-code statement and the no-skip rule.
- Measure with `uv run python tools/check_skill_size.py --headroom` before and after; if the sentence cannot fit,
  shorten it by removing the parenthetical that the tool-description row already carries.

### Details
- No heading, no other bullet, and no other file in the skill changes.

## Compatibility considerations
- This is the file every code-implementation cycle loads, so the wording must stay a factual statement of the tool's
  current contract, not a forward-looking claim (Medium blast radius, Plan, Affected areas).
- `rules/tool-gates.md` is not edited: its gate keeps running the unchanged default invocation, so its read-only
  claim stays true (Plan D7).

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom` reports the file at or under 41,471 B after the rewrite
  (T-006, Validation plan row 11).
- `uv run python tools/run_validation_gates.py` on the changed file after `git add -N` for the procedure docs.
- `uv run pytest tests/tools/test_check_skill_size.py -q -p no:randomly` exits 0.

## Completion criteria
- The sentence names the three options the implementation actually adds, and nothing else in the file changes
  (AC-8).
- The size gate passes with the file at or under its recorded ceiling (AC-8).

## Out of Scope
- Raising the recorded ceiling in `tools/check_skill_size_baseline.txt` (an owner action, Plan D7).
- Moving the sentence to `skills/code-implementation/workflow-edge.md` unless the measurement forces it, which
  would be an additional-target-file discovery to report.
- Editing `rules/tool-gates.md:72`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the sentence at line 426 and measure the headroom before and after | Completed | 20261215-011500 | 20261215-011500 | REQ-008; before 41,459 B (headroom 12), after 41,469 B (headroom 2). The parenthetical alone was not enough: the three option names need 61 B, so the sentence also lost `it ` and `in Notes`, the only two compressions that kept the exit-code statement, the no-skip rule, and the Notes record |
| 2 | Run the documentation checkers: `tools/check_skill_size.py --headroom` and `tools/run_validation_gates.py` | Completed | 20261215-011500 | 20261215-011500 | headroom 2 B, gate passes; `tests/tools/test_check_skill_size.py` 27 passed; the fallback to `workflow-edge.md` was not needed, so no additional-target-file discovery |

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
- **Requirement ID**: `REQ-008` (the documentation record for the new options)
- **Source issue**: `issues/20261213-170616_basecmp001_baseline-rerun-classify.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-002207_basecmp001_baseline-rerun-classify.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175533
- **Related target files**: `skills/code-implementation/workflow.md`
