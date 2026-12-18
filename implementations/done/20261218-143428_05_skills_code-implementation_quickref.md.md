## Goal
- `REQ-003`: create the card of `code-implementation` (Steps 0 to 7) with the ordered commands, stop conditions, and prohibitions of `skills/code-implementation/workflow.md`, within 4608 B, with no rule absent from the workflow.

## Scope
**Release unit**: card-rules-and-cards

- In scope: the new file `skills/code-implementation/quickref.md` (new), with the exact text of Method.
- Not in scope: `skills/code-implementation/workflow*.md` and `SKILL.md` (document 08).

## Assumptions
- The text was drafted in this cycle and checked line by line against `skills/code-implementation/workflow.md` (and its `workflow-edge.md` pointers): every command and stop condition below appears there; a prohibition not found in the workflow was removed.
- The card names no tool that the skill's workflow files do not name (`card-tool-not-in-workflow`); the section-read command is therefore left to `SKILL.md`.
- Release unit: with document 01 the real-tree test passes only when all three cards exist.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` reports nothing cited changed after the Plan was re-recorded at revision 91aa94037; the Plan's line citations were corrected (the three `SKILL.md` pointer lines, the gate definition) and `tools/TOOL_DESCRIPTIONS.md` has no detail row for the checker, so only the index row (line 225) changes.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plans for wfimp012 and wfimp014 also target `tools/TOOL_DESCRIPTIONS.md` and edit other rows; the Plans for wfimp009 (landed) and wfimp013 edit the three `workflow.md` files and `tools/check_skill_size_baseline.txt`, not the files of this Plan. Compatible; a later cycle re-reads the row before editing it.
- Finding (UNK-03, `rg` over `.claude/` and `prompts/`): `.claude/commands/{issue-to-plan,plan-to-implementation-procedure,code-implementation}.md` and `prompts/01..03` say to follow `SKILL.md` and `workflow.md`, Steps in order; none says to read `workflow.md` whole at session start, so they stay valid with on-demand loading. Step 0 of each `workflow.md` lists "this file" among the files to read; the `SKILL.md` text of documents 06-08 states that loading the card and each Step as reached meets that line. Neither the loaders nor the Step 0 wording is a target of this Plan; the report proposes a separate Issue.
- Card sizes were measured while drafting: plan-to-implementation-procedure card 3488 B, issue-to-plan card 3193 B, code-implementation card 3019 B, against the 4608 B limit (UNK-02 resolved: commands and stop conditions fit; prose was cut, not commands).

## Design decisions
- The card is a navigation aid, not a rule source: its first paragraph says `workflow.md` wins, so a difference is a card defect.
- Commands outrank prose (UNK-02): the file is a numbered command order, a `Stop` list, and a `Never` list.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a card generated from the workflow, a single shared card, a larger size limit) and why they were not chosen.

## Implementation
### Target file
`skills/code-implementation/quickref.md` (new)

### Procedure
1. Create the file with the exact text of Method.
2. `git add -N` the new file; run `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py`.
3. Verify the size: `wc -c` at most 4608.
4. Re-verify each command line against the workflow (Details).

### Method
Exact file content (English):
````markdown
# code-implementation: quick reference

A card, not a rule source: `workflow.md` owns every rule and wins on any difference. Load a Step only when it is reached, with the section-read command that `SKILL.md` names (the exact heading of the Step). Read a `workflow-edge.md` section only when a Step names it.

## Order (one procedure at a time, Steps 1-7)
0. Load once per session: `routing.md`, `rules/coding.md`, `rules/toolchain.md`, `rules/workflow-lifecycle.md`, `rules/ai-execution.md`, `templates/implementation-procedure.md`, `templates/execution-status.md`, `SKILL.md`, this card. The Python skills load at the end of Step 2, only for a code change.
1. Confirm `implementations/{filename}.md` exists. Gate: `uv run python tools/view_workitem.py list --kind implementation-procedure --prefix {timestamp} --format json`, then `uv run python tools/compute_plan_dependency_order.py --plan {plan_path}` (`gated` or a `Gated:` marker: report, do not start).
2. `uv run python tools/check_workitem_structure.py --file {procedure_path}`; read the procedure in full; `uv run python tools/detect_stale_references.py {procedure_path}` (any mismatch: abort and report).
3a. `uv run python tools/check_evidence_freshness.py check {procedure_path}`; verify the claims against source. 3b. Correct the procedure on a finding. 3c. Cross-file conflict check. 3d. `git status --short` baseline, then implement; record the file list in the Notes. 3e. Formatting, lint, types, `uv run mypy {file}` for a `tools/*.py` file, then `uv run python tools/run_validation_gates.py` once (`git add -N` new files first; never `--full`).
4. `uv run python tools/select_cycle_tests.py` for the targeted scope; the full suite exactly once per run unit (`rules/toolchain.md` section 6), coverage with `uv run diff-cover` when `scripts/` changed. A documentation-only cycle runs `run_validation_gates.py` instead.
5. Update `docs/*.md` only for a changed file with a `docs/00_index.md` task-scope row. 6. `uv run python tools/run_validation_gates.py`; confirm structure, links, and fences.
7. `uv run python tools/close_procedures_batch.py {procedures...} --plan {plan_path} --plan-steps {N,M}` (`--dry-run` first), or `uv run python tools/manage_workitem_stage.py close-implementation {procedure_path}`. Then the Final Report (compact form unless a deviation).

## Stop
- `Blocked`: a file with uncommitted changes not from this cycle; a cross-file conflict; a validator or test at the 3-attempt limit (Rollback on Failure in `workflow-edge.md`); an unmet completion criterion; a move that fails.
- Abort and report: stale references. Ask: an ambiguous procedure.

## Never
- Correct a stale procedure and continue; implement around a stale description.
- Change anything under the procedure's `## Out of Scope`; edit docs before Step 5.
- Treat a 0-collected run as a pass; run tests in Step 6; run `run_validation_gates.py` with `--full` in Step 3e.
- Move the procedure before Steps 5 and 6 are complete or while a row is `Pending`; use `mv`.
````

### Details
- Verify with `rg -n "<command>" skills/code-implementation/workflow*.md` that every `tools/*.py` name of the card appears in a workflow file (the checker of document 01 does it once it exists).
- The file is new: the stale detector skips its existence check; the size gate reads it (`skills/**/*.md`, limit 20480 B, no baseline row needed).
- Do not add a heading that another file owns (`wrong-file-citation`).

## Compatibility considerations
N/A: the change adds files and instruction text; no existing command, option, or file format changes.

## Security considerations
N/A: the checker reads repository text only and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `wc -c skills/code-implementation/quickref.md` is at most 4608.
- `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, `uv run python tools/check_skill_size.py` exit 0.

## Completion criteria
- The file equals Method, is at most 4608 B, and every tool it names exists and is named by the skill's workflow files.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the card from Method | Completed | 20261218-145545 | 20261218-145545 | Files: skills_code-implementation_quickref.md.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run the reference, heading-cycle, and size checks; verify the byte count | Completed | 20261218-145545 | 20261218-145545 | Done with the change; checks recorded in the last row |
| 3 | Re-verify each command against the workflow | Completed | 20261218-145545 | 20261218-145545 | Validation: run_validation_gates.py no failing gate; check_skills_references, check_skills_heading_cycles, check_skill_size, check_tool_descriptions_sync ok; Step 4: full suite 20069 passed 1 skipped 2 failed (tests/eventbus test_health_ok and test_health_reports_slow_consumer_count, 503 under parallel load, pass alone, unrelated); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; wc -c within 4608; comparative dry run on the wfimp009 Plan: same 4 documents (seq 01-04) and finalize_procedures.py OK |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261217-195122_wfimp011_skill-quickref-cards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131115_wfimp011_skill-quickref-cards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-143428
- **Related target files**: `skills/code-implementation/quickref.md`
