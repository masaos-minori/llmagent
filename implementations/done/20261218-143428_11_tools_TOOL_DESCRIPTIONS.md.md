## Goal
- `REQ-005`: describe the three card rules in the index row of `check_skills_references.py`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one index row at line 225 (`| `check_skills_references.py` | Consistency checker | ... |`); the tool has no detail row.
- Not in scope: other rows, which belong to the sibling Plans (wfimp012, wfimp014).

## Assumptions
- The row currently ends with `... headings under 12 characters are not checked)`; the sentence is appended after it, before the closing ` |`.
- `check_tool_descriptions_sync.py` guards the file by tool name, so the row keeps its first two cells.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` reports nothing cited changed after the Plan was re-recorded at revision 91aa94037; the Plan's line citations were corrected (the three `SKILL.md` pointer lines, the gate definition) and `tools/TOOL_DESCRIPTIONS.md` has no detail row for the checker, so only the index row (line 225) changes.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plans for wfimp012 and wfimp014 also target `tools/TOOL_DESCRIPTIONS.md` and edit other rows; the Plans for wfimp009 (landed) and wfimp013 edit the three `workflow.md` files and `tools/check_skill_size_baseline.txt`, not the files of this Plan. Compatible; a later cycle re-reads the row before editing it.
- Finding (UNK-03, `rg` over `.claude/` and `prompts/`): `.claude/commands/{issue-to-plan,plan-to-implementation-procedure,code-implementation}.md` and `prompts/01..03` say to follow `SKILL.md` and `workflow.md`, Steps in order; none says to read `workflow.md` whole at session start, so they stay valid with on-demand loading. Step 0 of each `workflow.md` lists "this file" among the files to read; the `SKILL.md` text of documents 06-08 states that loading the card and each Step as reached meets that line. Neither the loaders nor the Step 0 wording is a target of this Plan; the report proposes a separate Issue.
- Card sizes were measured while drafting: plan-to-implementation-procedure card 3488 B, issue-to-plan card 3193 B, code-implementation card 3019 B, against the 4608 B limit (UNK-02 resolved: commands and stop conditions fit; prose was cut, not commands).

## Design decisions
- Append one sentence; keep the existing description verbatim.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a card generated from the workflow, a single shared card, a larger size limit) and why they were not chosen.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Append the sentence of Method to the last cell of the row.
2. Run `uv run python tools/check_tool_descriptions_sync.py`.

### Method
Sentence to append (after the final `)` of the last cell, preceded by `. `): `For each `skills/*/quickref.md` it reports `card-unknown-tool` (a `tools/*.py` path that does not exist), `card-tool-not-in-workflow` (a tool that no `workflow*.md` of that skill names), and `card-too-large` (over 4608 B)`

### Details
- Keep the row on one line (the sync checker reads it by line).
- Edit the row by its content, not its line number: sibling Plans edit other rows of the file.

## Compatibility considerations
N/A: the change adds files and instruction text; no existing command, option, or file format changes.

## Security considerations
N/A: the checker reads repository text only and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0; `git diff tools/TOOL_DESCRIPTIONS.md` shows one changed line.

## Completion criteria
- The index row names the three rules; the sync check passes.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the sentence to the index row | Completed | 20261218-145545 | 20261218-145545 | Files: tools_TOOL_DESCRIPTIONS.md.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run the sync check; then the validation sequence, the full-suite run, and the comparative dry run of the Plan (`REQ-006`) on the Plan's own steps | Completed | 20261218-145545 | 20261218-145545 | Validation: run_validation_gates.py no failing gate; check_skills_references, check_skills_heading_cycles, check_skill_size, check_tool_descriptions_sync ok; Step 4: full suite 20069 passed 1 skipped 2 failed (tests/eventbus test_health_ok and test_health_reports_slow_consumer_count, 503 under parallel load, pass alone, unrelated); Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-005`, `REQ-006`
- **Source issue**: issues/20261217-195122_wfimp011_skill-quickref-cards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131115_wfimp011_skill-quickref-cards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-143428
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
