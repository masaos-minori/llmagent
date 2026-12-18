## Goal
- `REQ-004`: state the on-demand loading rule once in `rules/skill-runtime.md`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new `###` section appended after `### Out-of-scope paths` (end of file).
- Not in scope: existing sections, which three of the skills' Step 0 already load (Output language, Change-impact table, Out-of-scope paths, Tool availability guard).

## Assumptions
- The file is 4709 B and not size-baselined; the section adds about 0.8 KB.
- Heading `Pipeline skill loading order` is 28 characters, so `wrong-file-citation` treats it as an owned heading: `routing.md` (document 10) cites it after `rules/skill-runtime.md`.
- The `{skill}` and `{title}` placeholders sit inside a longer backtick span, so `_REF_PATH_RE` does not read them as paths.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` reports nothing cited changed after the Plan was re-recorded at revision 91aa94037; the Plan's line citations were corrected (the three `SKILL.md` pointer lines, the gate definition) and `tools/TOOL_DESCRIPTIONS.md` has no detail row for the checker, so only the index row (line 225) changes.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plans for wfimp012 and wfimp014 also target `tools/TOOL_DESCRIPTIONS.md` and edit other rows; the Plans for wfimp009 (landed) and wfimp013 edit the three `workflow.md` files and `tools/check_skill_size_baseline.txt`, not the files of this Plan. Compatible; a later cycle re-reads the row before editing it.
- Finding (UNK-03, `rg` over `.claude/` and `prompts/`): `.claude/commands/{issue-to-plan,plan-to-implementation-procedure,code-implementation}.md` and `prompts/01..03` say to follow `SKILL.md` and `workflow.md`, Steps in order; none says to read `workflow.md` whole at session start, so they stay valid with on-demand loading. Step 0 of each `workflow.md` lists "this file" among the files to read; the `SKILL.md` text of documents 06-08 states that loading the card and each Step as reached meets that line. Neither the loaders nor the Step 0 wording is a target of this Plan; the report proposes a separate Issue.
- Card sizes were measured while drafting: plan-to-implementation-procedure card 3488 B, issue-to-plan card 3193 B, code-implementation card 3019 B, against the 4608 B limit (UNK-02 resolved: commands and stop conditions fit; prose was cut, not commands).

## Design decisions
- Append at the end so no existing heading, line citation, or anchor moves.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a card generated from the workflow, a single shared card, a larger size limit) and why they were not chosen.

## Implementation
### Target file
`rules/skill-runtime.md`

### Procedure
1. Append the section of Method after the last paragraph of `### Out-of-scope paths`, separated by a blank line.
2. Run `uv run python tools/check_skills_references.py`, `check_skills_heading_cycles.py`, `check_skill_size.py`.

### Method
Text to append (exact):
```markdown
### Pipeline skill loading order

Applies to `issue-to-plan`, `plan-to-implementation-procedure`, and `code-implementation`, the skills that have a `quickref.md`.

- Load the skill's `SKILL.md` and `quickref.md` first. The card is a navigation aid, not a rule source: `workflow.md` wins on any difference.
- Load a `workflow.md` Step only when it is reached, with `uv run python tools/view_md_sections.py skills/{skill}/workflow.md --section "## Step N: {title}"` (the exact heading of the Step). Load a `workflow-edge.md` or `workflow-path-b.md` section only when a Step names it.
- `tools/check_skills_references.py` holds each card to tools that exist and that the skill's workflow files name, and to 4608 B.
```

### Details
- `rg -n "skill-runtime.md" --glob '*.md' .` and `rg -n "Out-of-scope paths" rules skills routing.md` first: nothing cites a line number of the file's end.

## Compatibility considerations
N/A: the change adds files and instruction text; no existing command, option, or file format changes.

## Security considerations
N/A: the checker reads repository text only and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- The three checks exit 0; `git diff` shows only the appended section.

## Completion criteria
- The section exists once, with the three bullets of Method.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the section | Completed | 20261218-145545 | 20261218-145545 | Files: rules_skill-runtime.md.md; stale check clean, evidence freshness unchanged (2026-12-18) |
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
- **Related target files**: `rules/skill-runtime.md`
