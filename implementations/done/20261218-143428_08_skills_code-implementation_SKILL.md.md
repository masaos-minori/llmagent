## Goal
- `REQ-004`: `SKILL.md` tells the reader to load `quickref.md` first and a `workflow.md` Step only when it is reached, naming the section-read command.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one pointer paragraph at line 36 of `skills/code-implementation/SKILL.md`.
- Not in scope: the phase table, `workflow.md`, the card.

## Assumptions
- Finding: Step 0 of `skills/code-implementation/workflow.md` lists "this file" among the files to read. The new paragraph says that loading the card and each Step as reached meets that line, so the two do not contradict; changing the Step 0 wording is a separate Issue (the workflow files are not targets of this Plan).
- The command names `tools/view_md_sections.py`, which exists and is described in `tools/TOOL_DESCRIPTIONS.md`.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` reports nothing cited changed after the Plan was re-recorded at revision 91aa94037; the Plan's line citations were corrected (the three `SKILL.md` pointer lines, the gate definition) and `tools/TOOL_DESCRIPTIONS.md` has no detail row for the checker, so only the index row (line 225) changes.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plans for wfimp012 and wfimp014 also target `tools/TOOL_DESCRIPTIONS.md` and edit other rows; the Plans for wfimp009 (landed) and wfimp013 edit the three `workflow.md` files and `tools/check_skill_size_baseline.txt`, not the files of this Plan. Compatible; a later cycle re-reads the row before editing it.
- Finding (UNK-03, `rg` over `.claude/` and `prompts/`): `.claude/commands/{issue-to-plan,plan-to-implementation-procedure,code-implementation}.md` and `prompts/01..03` say to follow `SKILL.md` and `workflow.md`, Steps in order; none says to read `workflow.md` whole at session start, so they stay valid with on-demand loading. Step 0 of each `workflow.md` lists "this file" among the files to read; the `SKILL.md` text of documents 06-08 states that loading the card and each Step as reached meets that line. Neither the loaders nor the Step 0 wording is a target of this Plan; the report proposes a separate Issue.
- Card sizes were measured while drafting: plan-to-implementation-procedure card 3488 B, issue-to-plan card 3193 B, code-implementation card 3019 B, against the 4608 B limit (UNK-02 resolved: commands and stop conditions fit; prose was cut, not commands).

## Design decisions
- The paragraph states the order (card, then Step on demand), the command with the exact-heading rule, who wins on a difference, and the Step 0 equivalence.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a card generated from the workflow, a single shared card, a larger size limit) and why they were not chosen.

## Implementation
### Target file
`skills/code-implementation/SKILL.md`

### Procedure
1. Replace the old paragraph with the new one (Method).
2. Run `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, and `uv run python tools/check_skill_size.py`.

### Method
Old text (exact):
```
See `workflow.md` for the detailed per-step procedure and multi-file processing
rules, and `templates/implementation-procedure.md` for the input document's
structure.
```
New text (exact):
```
Load `quickref.md` first: it lists the ordered commands, stop conditions, and prohibitions of Steps 0 to 7 on one page. Then load a `workflow.md` Step only when it is reached, with `uv run python tools/view_md_sections.py skills/code-implementation/workflow.md --section "## Step N: {title}"` (the exact heading of the Step). Loading the card and each Step as it is reached meets Step 0's instruction to read `workflow.md`. `workflow.md` holds the full per-step procedure and multi-file processing rules and wins over the card on any difference.
See `templates/implementation-procedure.md` for the input document's structure.
```

### Details
- `{title}` in the command is a placeholder in backticks, not a file reference; `_REF_PATH_RE` does not match it.
- Keep the paragraph on its own lines; the phase table above it does not change.

## Compatibility considerations
N/A: the change adds files and instruction text; no existing command, option, or file format changes.

## Security considerations
N/A: the checker reads repository text only and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py`, `check_skills_heading_cycles.py`, `check_skill_size.py` exit 0.
- `git diff` shows only the paragraph.

## Completion criteria
- The paragraph names `quickref.md` before `workflow.md`, the exact command, and the Step 0 equivalence.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the pointer paragraph | Completed | 20261218-145545 | 20261218-145545 | Files: skills_code-implementation_SKILL.md.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run the reference, heading-cycle, and size checks | Completed | 20261218-145545 | 20261218-145545 | Validation: run_validation_gates.py no failing gate; check_skills_references, check_skills_heading_cycles, check_skill_size, check_tool_descriptions_sync ok; Step 4: full suite 20069 passed 1 skipped 2 failed (tests/eventbus test_health_ok and test_health_reports_slow_consumer_count, 503 under parallel load, pass alone, unrelated); Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261217-195122_wfimp011_skill-quickref-cards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131115_wfimp011_skill-quickref-cards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-143428
- **Related target files**: `skills/code-implementation/SKILL.md`
