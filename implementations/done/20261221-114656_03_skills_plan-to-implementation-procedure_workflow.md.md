## Goal

- Record the structured Delete-row mapping rule in the Step 4 mapping-rule paragraph of `skills/plan-to-implementation-procedure/workflow.md` so the written rule matches the tool's behavior after the tool change (Plan REQ-006, AC-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the Step 4 mapping-rule paragraph spans `skills/plan-to-implementation-procedure/workflow.md:425-430` (propose verdicts, mapped-step status handling, and the `Plan Gap: no Implementation step modifies {path}` reporting sentence); the file is 30904 B, under the 32768 B skill-size gate enforced by `tools/check_skill_size.py`.
- The sentence decision itself is a Plan decision (REQ-006: decided yes), not a repository convention lookup.
- The overlap report for this Plan finds no shared target file (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle).

## Design decisions

- One sentence, placed immediately after the sentence that reports the Plan Gap candidate, stating the structured rule: a step that cites an `Implementation Target Files` row whose Change Responsibility starts with Delete counts as modifying that file, and an uncited such row remains a gap candidate (Plan REQ-001 wording translated to the rule text).
- Plain wording (no new backticked tool identifiers beyond those the paragraph already uses) to keep the skills-reference gates and the sentence size minimal.

## Alternatives considered

- Rewriting the whole Step 4 rule around the structured data: rejected — the Plan fixes one behavior of the rule; a rewrite would touch executor-facing text far beyond the one clarification (Plan Out-of-Scope).

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. Insert one sentence into the mapping-rule paragraph (the block spanning lines 425-430) recording the Delete-row rule above, keeping the paragraph's existing sentences byte-identical (Plan REQ-006: "one sentence").

### Method
- No other section of the skill file changes; the sentence must not introduce claims about tools other than `tools/propose_step_mapping.py` already named in the paragraph.

### Details
- The file gained 29 commits in the last 30 days (Plan Affected areas), so re-check the paragraph location at implementation time before inserting.

## Compatibility considerations

- `tools/check_skills_references.py` and `tools/check_skill_size.py` gate this change (AC-004); the added sentence (~150 B) keeps the file well under 32768 B.
- Deviation recorded at implementation: `check_skill_size.py` also enforces the shrink-only ceiling in `tools/check_skill_size_baseline.txt` (the Plan's Assumptions cited only the 32768 B limit), so the entry was re-recorded 30904 -> 31110 with a dated note in the baseline file, matching the established re-record precedents (for example the crawlrev005 note).
- The fast gate selects the skills-reference gate for `skills/**` changes; no new gate registration is needed.

## Security considerations

- N/A: documentation sentence in a skill workflow file.

## Rollback considerations

- `git revert` of the implementing commit removes the sentence.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Gates | `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py`; `uv run python tools/run_validation_gates.py` | Exit 0 each (AC-004) |

## Completion criteria

- The Step 4 paragraph names the Delete-row rule in exactly one new sentence and both skill gates pass (Plan REQ-006, AC-004).

## Out of Scope

- The tool behavior itself (the tool row document). Any other text in the skill file (Plan Out-of-Scope: changing the rule beyond the one sentence).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | N/A | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — |  |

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
- **Requirement ID**: REQ-006 (skill rule sentence matching the tool behavior)
- **Source issue**: issues/20261220-122354_stepmap001_step-map-deletions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-075451_stepmap001_step-map-deletions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-114656
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
