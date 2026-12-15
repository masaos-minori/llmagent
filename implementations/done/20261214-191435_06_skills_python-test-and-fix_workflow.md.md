## Goal

- Replace Step 10's prose scope rules in `skills/python-test-and-fix/workflow.md` with the tool reference and move
  the testmon notes out of it (Plan `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` row 6,
  Phase 6), so the file comes to at or below its baseline and the new edge file holds the detail (`REQ-004`, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 6: the Step 10 iteration guidance, plus one pointer line to the edge file created by row 7.

## Assumptions
- Measured at HEAD `1a78c38db`: 27,812 B, so headroom is 0 B and any addition must be paid for by removing text.
- The recorded row for `skills/python-test-and-fix/workflow.md` is `tools/check_skill_size_baseline.txt:30`.
- The iteration guidance is at `skills/python-test-and-fix/workflow.md:298-299` and the plain-`--testmon` note at
  `:318-321`, confirmed by re-reading at HEAD; the plan's first pass read the note at `:316-321`.
- `skills/python-test-and-fix/SKILL.md` is not a target row, so its Step 10 summary line stays and must still agree
  with the rewritten workflow text.

## Design decisions
- The policy sentence lives once here, in short form, matching the code-implementation side (Plan D6).
- The testmon detail moves out, because the file cannot hold both the reference and the notes at its baseline.

## Alternatives considered
- Keeping the notes and shortening elsewhere in the file — rejected: the Plan's own size analysis routes the detail
  to the edge file, and the file has no headroom.
- Leaving the prose rules and not referencing the tool — rejected: the Issue asks for one documented scope decision
  path, and two sources for the same rule is what this Plan closes.

## Implementation
### Target file
`skills/python-test-and-fix/workflow.md`

### Procedure
- Phase 6 of the Plan, first part.

### Method
- Rewrite the Step 10 iteration guidance at `skills/python-test-and-fix/workflow.md:298-299` to name the tool as the
  source of the cycle scope.
- Move the testmon notes out of the file and add one pointer line to the edge file created by row 7.

### Details
- The rewrite must end at or below the recorded baseline; measure
  `uv run python tools/check_skill_size.py --headroom skills/python-test-and-fix/workflow.md` before and after.
- Keep the plain-`--testmon` fact available through the edge-file pointer, since it is the rule that prevents a
  selection run from silently running every test.

## Compatibility considerations
- `skills/python-test-and-fix/SKILL.md` row 10 in the load table summarizes the rule and points at `workflow.md`;
  it is not modified here, so its summary must remain true after the move.
- `rules/toolchain.md` section 6 is the canonical command list and is row 8's scope.
- Documentation impact: N/A, no `docs/*.md` change.

## Security considerations
- N/A: instruction text only.

## Rollback considerations
- Revert the rewrite; the baseline row re-recorded by row 9's document returns to the pre-move figure.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/python-test-and-fix/workflow.md` before and after, then
  `uv run python tools/check_skill_size.py`: at or below the baseline, gate exits 0 (T-004, AC-4).
- Manual read: Step 10 states the policy once and the pointer resolves to the file row 7 creates.

## Completion criteria
- Step 10 names the tool, states the cycle and end-of-batch policy once, and the size gate passes (AC-4).

## Out of Scope
- The new edge file (row 7), the code-implementation side (rows 4 and 5), `rules/toolchain.md` section 6 (row 8),
  the baseline file (row 9), `skills/python-test-and-fix/SKILL.md`, the tool (row 1), and the inventory row (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 6: the Step 10 rewrite and the edge-file pointer | Completed | — | — | REQ-004 verified at HEAD 0b16e382a: 27,812 B, headroom 0 B, recorded row at tools/check_skill_size_baseline.txt:30, notes paragraph at :318-321. Anchor correction: the iteration-guidance paragraph is :298-303, its first sentence :298-301, so the recorded :298-299 is short by two lines. SKILL.md is not modified; finding: its Step 10 load-table row still restates the plain --testmon deactivation fact that now also lives in the edge file, a duplication this cycle cannot fix because SKILL.md is not a target row. The rewrite states the policy once and cites the filter through rules/toolchain.md section 6, which row 8 documents; the suite-size sentence and the background-run instructions stay unchanged. |
| 2 | Add or update tests per Validation plan | N/A | — | — | covered by the size gate no test node owns instruction text; the Validation plan assigns the size gate as the checker |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | T-004 size before 27,812 B (headroom 0 B), after 27,804 B (8 B), at or below the recorded baseline, check_skill_size.py exit 0. check_skills_references reported 1 finding, dangling-reference at :320 for skills/python-test-and-fix/workflow-edge.md, which is row 7's own scope; the file is below the default ceiling so row 9 needs no row for it. Per the owner's confirmed ordering decision the cycle was processed alone with the finding recorded and the commit held until row 7 landed, so rows 6 and 7 land in one commit; the gate is green on the combined state. The file is now below its recorded ceiling, so row 9 can tighten :30 to 27,804 B. Manual read: Step 10 states the policy once and the pointer resolves after row 7. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-004` (the policy statement in the python-test-and-fix skill)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `skills/python-test-and-fix/workflow.md`
