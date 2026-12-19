## Goal
- State the pipeline loading rule once, in `rules/skill-runtime.md`, and point at it from Step 0 of the three pipeline workflows and from the six loader files, so that no loader instructs reading a whole `workflow.md`.

## Priority
Medium

## Scope
- **In-Scope**: the final clause of Step 0's read list in the three pipeline workflows; the equivalence sentence in each of the three `SKILL.md` files; the skill-citation sentence in the three `prompts/` loaders and the three `.claude/commands/` loaders; the three ceiling rows of `tools/check_skill_size_baseline.txt` and their comment lines
- **Out-of-Scope**: the content of the `quickref.md` cards and of any workflow Step; every other Step 0 read-list entry; every other skill; tightening the two unrelated `SHRUNK` baseline entries the size checker reports at HEAD (`--update-baseline` is not run); `docs/`
- **Dependencies**: N/A: none (the `wfimp011_skill-quickref-cards` Plan the Issue traces to is archived in `plans/done/`, so no ordering dependency remains)
  - **Depends on**: N/A: none

## Background
`wfimp011_skill-quickref-cards` added `skills/{issue-to-plan,plan-to-implementation-procedure,code-implementation}/quickref.md` cards, a loading instruction in each `SKILL.md`, a loading column in `routing.md`, and the `Pipeline skill loading order` section in `rules/skill-runtime.md` (lines 86-92). The workflow files were outside that change. Step 2 verified that each still instructs a full read: `skills/issue-to-plan/workflow.md:78`, `skills/plan-to-implementation-procedure/workflow.md:82`, and `skills/code-implementation/workflow.md:170` each end their read list with "`SKILL.md` (this skill), and this file.", and each `SKILL.md` carries the reconciling sentence "Loading the card and each Step as it is reached meets Step 0's instruction to read `workflow.md`." (`skills/issue-to-plan/SKILL.md:53`, `skills/plan-to-implementation-procedure/SKILL.md:39`, `skills/code-implementation/SKILL.md:36`). `routing.md:18-20` already states the rule in its canonical form: "`... SKILL.md` + `... quickref.md` + `... workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order)". The six loader files name the workflow and never the card: `prompts/01_issue-to-plan.md:3`, `prompts/02_plan-to-implementation-procedure.md:3`, `prompts/03_implementation.md:3`, and the three `.claude/commands/` files, whose body points at the matching prompt and repeats the two-file citation.

Step 2 also corrected three points in the Issue:
- The Issue's Required Changes item "Re-record the size ceilings if a workflow shrinks" is inverted. `tools/check_skill_size.py` fails a baselined file that grows past its recorded row (line 107) and reports a shrink only as an advisory `SHRUNK ... tighten the baseline` line at exit 0 (line 186). The growth is what needs re-recording. At plan time all three workflows had 0 B of headroom (`39912`, `31150`, `41398` against identical rows 29, 40, 21). Commit `cb2300ff1` (2026-12-19, workflow wording compression) shrank them to `39630`, `30943`, `40591` B, so the three rows now carry 282 B, 207 B, and 807 B of headroom and the checker reports all three as `SHRUNK` advisory entries; the re-record of `REQ-005` now lowers each row to the post-edit size instead of raising it.
- The Issue's Implementation Intent ("touch no other line") conflicts with its own optional item "Remove the equivalence sentence from the three `SKILL.md` files". This Plan resolves the conflict in favour of removing it, because after Step 0 stops instructing a full read the sentence refers to an instruction that no longer exists, which is a false statement rather than a redundant one. Recorded as `UNK-02`.
- The Issue's own Unresolved Question about `.claude/commands/*.md` is resolved: they are hand-edited (see `UNK-01`).

## Problem
A reader or agent that follows Step 0 literally reads the whole workflow file (31150-41398 B) and defeats the card it was given. Six loader files describe a two-file load, so an agent launched through a prompt or a slash command has no reason to read the card first. The rule exists in `routing.md`, `rules/skill-runtime.md`, and three `SKILL.md` files, but not where the three workflows themselves tell the reader what to load.

## Reason for Change
One loading rule, stated in one file and pointed at from everywhere else, keeps the saved tokens and removes the reconciling sentence that currently stands in for it in three places.

## Implementation Intent
Replace the "and this file" tail of each Step 0 with the card and a pointer to `rules/skill-runtime.md` "Pipeline skill loading order", using `routing.md`'s phrasing. Name `quickref.md` before `workflow.md` in the six loader files. Delete the reconciling sentence from the three `SKILL.md` files once Step 0 states the rule. Re-record the three workflow ceiling rows to the measured post-edit sizes. Keep every rule's meaning; touch no Step body, no Step heading, and no card.

## Requirements
- `REQ-001`: Step 0 of `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, and `skills/code-implementation/workflow.md` names `quickref.md`, instructs loading `workflow.md` a Step at a time, and points to `rules/skill-runtime.md` "Pipeline skill loading order". No Step 0 instructs reading `workflow.md` in full.
- `REQ-002`: `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, and `prompts/03_implementation.md` name the skill's `quickref.md` before its `workflow.md`.
- `REQ-003`: `.claude/commands/issue-to-plan.md`, `.claude/commands/plan-to-implementation-procedure.md`, and `.claude/commands/code-implementation.md` name the skill's `quickref.md` before the workflow path they already name.
- `REQ-004`: the sentence "Loading the card and each Step as it is reached meets Step 0's instruction to read `workflow.md`." is removed from `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, and `skills/code-implementation/SKILL.md`. The rest of each paragraph, including "`workflow.md` ... wins over the card on any difference", stays.
- `REQ-005`: rows 21, 29, and 40 of `tools/check_skill_size_baseline.txt` record the measured post-edit sizes of the three workflows, each with its own dated comment line in the file's existing `Re-recorded at {size} ({date}, {plan id})` form. No other row or comment changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify: the final clause of Step 0's read list | It ends with "`SKILL.md` (this skill), and this file.", which instructs reading the whole workflow (39630 B at HEAD after the `cb2300ff1` shrink) and contradicts the card-first rule | `REQ-001`; AC-1, AC-6, AC-7 | line 78 holds the tail; `wc -c` reports 39630 B and `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` reports "ceiling 39912 B (baseline), headroom 282 B" with a `SHRUNK` advisory (re-verified 2026-12-19 after `cb2300ff1`); the accepted replacement measured in Step 3 adds 111 B (checked in Step 2) | no test names this Step 0 text; gates `tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py` | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: the final clause of Step 0's read list | Same tail at line 82 instructs reading the whole workflow (30943 B at HEAD after the `cb2300ff1` shrink) | `REQ-001`; AC-1, AC-6, AC-7 | line 82 holds the tail; `wc -c` reports 30943 B, `check_skill_size.py --headroom` reports ceiling 31150 B (row 40), headroom 207 B with a `SHRUNK` advisory (re-verified 2026-12-19 after `cb2300ff1`); the same replacement adds 111 B (checked in Step 2) | no test names this Step 0 text; gates as above | Verified |
| `skills/code-implementation/workflow.md` | Modify: the final item of Step 0's read list | Same tail at line 170, and this workflow loads neither `rules/skill-runtime.md` nor the card, so the rule is unreachable from it | `REQ-001`; AC-1, AC-6, AC-7 | line 170 holds the tail; `rg -n "skill-runtime" skills/code-implementation/workflow.md` returns no line; `wc -c` reports 40591 B (shrunk by `cb2300ff1`), `check_skill_size.py --headroom` reports ceiling 41398 B (row 21), headroom 807 B with a `SHRUNK` advisory (re-verified 2026-12-19); the accepted replacement (two items, adding `rules/skill-runtime.md`) adds 115 B (checked in Step 2) | no test names this Step 0 text; gates as above | Verified |
| `skills/issue-to-plan/SKILL.md` | Modify: delete one sentence of the loading paragraph | The sentence reconciles the card rule with a Step 0 instruction to read `workflow.md`; after `REQ-001` that instruction no longer exists | `REQ-004`; AC-4, AC-6 | line 53 contains the sentence; the file is 8400 B against the 20480 B limit (headroom 12080 B, no baseline row), and deleting the sentence removes 98 B (checked in Step 3) | no test names `skills/issue-to-plan/SKILL.md`; gate `tools/check_skills_references.py` | Verified |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify: delete one sentence of the loading paragraph | Same stale reconciliation at line 39 | `REQ-004`; AC-4, AC-6 | line 39 contains the sentence; the file is 5351 B against the 20480 B limit (headroom 15129 B), deletion removes 98 B (checked in Step 3) | no test names this file; gate `tools/check_skills_references.py` | Verified |
| `skills/code-implementation/SKILL.md` | Modify: delete one sentence of the loading paragraph | Same stale reconciliation at line 36 | `REQ-004`; AC-4, AC-6 | line 36 contains the sentence; the file is 4448 B against the 20480 B limit (headroom 16032 B), deletion removes 98 B (checked in Step 3) | no test names this file; gate `tools/check_skills_references.py` | Verified |
| `prompts/01_issue-to-plan.md` | Modify: the skill-citation sentence | It names `SKILL.md` and `workflow.md` only, so an agent launched from the prompt has no reason to read the card | `REQ-002`; AC-2, AC-6, AC-7 | line 3 reads "by following `skills/issue-to-plan/SKILL.md` and `skills/issue-to-plan/workflow.md`, Steps 0 to 10 in order"; the accepted replacement measured in Step 3 adds 58 B against the file's 398 B size (limit 20480 B, headroom 20082 B) (checked in Step 2) | no test names this prompt; gates `tools/check_skills_references.py`, `tools/run_validation_gates.py` | Verified |
| `prompts/02_plan-to-implementation-procedure.md` | Modify: the skill-citation sentence | Same two-file citation at line 3 | `REQ-002`; AC-2, AC-6, AC-7 | line 3 names `SKILL.md` and `workflow.md` and Steps 0 to 4; the file is 397 B and the accepted replacement adds 42 B (checked in Step 2) | no test names this prompt; gates as above | Verified |
| `prompts/03_implementation.md` | Modify: the skill-citation sentence | Same two-file citation at line 3 | `REQ-002`; AC-2, AC-6, AC-7 | line 3 names `skills/code-implementation/SKILL.md` and `skills/code-implementation/workflow.md`, Steps 0 to 7; the file is 468 B and the accepted replacement adds 42 B (checked in Step 2) | no test names this prompt; gates as above | Verified |
| `.claude/commands/issue-to-plan.md` | Modify: the sentence that repeats the skill citation | It repeats the two-file citation of the prompt it points at and never names the card | `REQ-003`; AC-3, AC-6, AC-7 | lines 5-8 read "Read `prompts/01_issue-to-plan.md` and follow it in full for this task — it references `skills/issue-to-plan/SKILL.md` and `skills/issue-to-plan/workflow.md` for the detailed phase content"; the file is 401 B, is not covered by the size gate (`check_skill_size.py --headroom` reports "not covered by the size gate"), and the accepted replacement adds 26 B (checked in Step 2) | no test names this file; gate `tools/check_skills_references.py` | Verified |
| `.claude/commands/plan-to-implementation-procedure.md` | Modify: the sentence that repeats the skill citation | Same citation at lines 6-8 | `REQ-003`; AC-3, AC-6, AC-7 | lines 6-8 name `skills/plan-to-implementation-procedure/SKILL.md` and its `workflow.md`; the file is 499 B and the accepted replacement adds 26 B (checked in Step 2) | no test names this file; gate as above | Verified |
| `.claude/commands/code-implementation.md` | Modify: the sentence that repeats the skill citation | Same citation at lines 6-8 | `REQ-003`; AC-3, AC-6, AC-7 | lines 6-8 name `skills/code-implementation/SKILL.md` and its `workflow.md`; the file is 460 B and the accepted replacement adds 26 B (checked in Step 2) | no test names this file; gate as above | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: rows 21, 29, 40 and their comment lines | The three recorded ceilings now exceed the shrunk file sizes (`SHRUNK` advisory entries at HEAD), and the re-record sets each row to the measured post-edit size so the ceiling equals the accepted size | `REQ-005`; AC-5, AC-6 | rows 21 (`skills/code-implementation/workflow.md` 41398), 29 (`skills/issue-to-plan/workflow.md` 39912), 40 (`skills/plan-to-implementation-procedure/workflow.md` 31150) each exceed the current sizes 40591, 39630, 30943 B (shrunk by `cb2300ff1`, re-verified 2026-12-19); the comment form is `# Re-recorded at {size} ({date}, {plan id}): {cause}. The ceiling equals the accepted size.` (lines 20, 28, 39, 52); `--update-baseline` would also tighten the unrelated `SHRUNK` entries at lines 22 and 41 that the checker already reports at HEAD (checked in Step 3) | no test names this file; gate `tools/check_skill_size.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `routing.md` | Lines 18-20 hold the canonical phrasing this Plan reuses in the six loaders and the three Step 0 lines; it must not change | `REQ-001`, `REQ-002`, `REQ-003` |
| `rules/skill-runtime.md` | Lines 86-92 hold the single statement of the rule that every loader points at; it must not change | `REQ-001` |
| `skills/issue-to-plan/quickref.md` | The card the loaders begin to name; 3193 B against the 4608 B card cap, and its content is out of scope | `REQ-001`, `REQ-002`, `REQ-003` |
| `skills/plan-to-implementation-procedure/quickref.md` | The card for that skill; 3488 B against the 4608 B cap | `REQ-001`, `REQ-002`, `REQ-003` |
| `skills/code-implementation/quickref.md` | The card for that skill; 3019 B against the 4608 B cap | `REQ-001`, `REQ-002`, `REQ-003` |
| `tools/check_skill_size.py` | Defines the size semantics the Plan relies on: growth past a recorded row is a regression (line 107), a shrink is the advisory `SHRUNK` line (line 186), and `--headroom` is report-only | `REQ-005` |
| `tools/check_skills_references.py` | Holds the rules that must keep passing: `dangling-reference` and `wrong-file-citation` (lines 26, 29), `card-unknown-tool`, `card-tool-not-in-workflow`, `card-too-large` (lines 36-41) | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` |
| `plans/done/20261218-131115_wfimp011_skill-quickref-cards.md` | The Plan the Issue traces to: it created the cards, the `SKILL.md` paragraphs, the `routing.md` column, and the `rules/skill-runtime.md` section, and is archived with its procedures executed | `REQ-001`, `UNK-02` |

## Acceptance Criteria
- AC-1 (`REQ-001`): each of the three Step 0 read lists names `quickref.md` and the pointer to `rules/skill-runtime.md` "Pipeline skill loading order", and `rg -n "and this file" skills/issue-to-plan/workflow.md skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` returns no line.
- AC-2 (`REQ-002`): in each of the three prompts the skill's `quickref.md` path appears before its `workflow.md` path.
- AC-3 (`REQ-003`): in each of the three `.claude/commands/` files the skill's `quickref.md` path appears before its `workflow.md` path.
- AC-4 (`REQ-004`): `rg -n "meets Step 0's instruction" skills/issue-to-plan/SKILL.md skills/plan-to-implementation-procedure/SKILL.md skills/code-implementation/SKILL.md` returns no line, and each paragraph still states that `workflow.md` wins over the card on any difference.
- AC-5 (`REQ-005`): rows 21, 29, 40 equal the `wc -c` sizes measured after the workflow edits, each carries a new dated comment line in the file's existing form, and `git diff` of the file touches only those six rows and comments.
- AC-6 (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`): `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, and `uv run python tools/run_validation_gates.py` all exit 0, and no Step heading or Step body of the three workflows changes (`git diff` of each workflow touches only its Step 0 lines).
- AC-7 (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`): `git diff --name-only` lists exactly the 13 `Implementation Target Files` rows and nothing else.

## Tests
- No test is added or changed: this Plan changes instruction documents only, as the Issue's Testing Expectations state. `tests/` stays out of the diff (AC-7).
- `tools/check_skill_size.py` (`REQ-005`, AC-5, AC-6): the gate that fails a baselined workflow that grows past its recorded row.
- `tools/check_skills_references.py` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, AC-6): keeps `dangling-reference`, `card-unknown-tool`, `card-tool-not-in-workflow`, and `card-too-large` passing after the new `rules/skill-runtime.md` citations and the deleted sentences.
- `tools/check_skills_heading_cycles.py` (`REQ-001`, AC-6): confirms the Step 0 edits leave the heading structure intact.
- `tools/run_validation_gates.py` (AC-6): the documented whole-diff gate run for the committed change.

## Documentation Impact
N/A: no `docs/*.md` describes the loading rule (`rg -ln "quickref|Pipeline skill loading order" docs/` returns no file). The rule lives in `rules/skill-runtime.md`, which this Plan does not change.

## Assumptions
- The three workflow ceilings are re-recordable upward: the baseline file's own comments record that precedent (line 52 re-recorded `plan-to-implementation-procedure/workflow.md` from 30824 B to 31214 B because reading a Plan by sections "costs about 390 B once and saves a Plan-sized read per cycle").
- The predicted post-edit sizes were 40023 B (`skills/issue-to-plan/workflow.md`), 31261 B (`skills/plan-to-implementation-procedure/workflow.md`), and 41513 B (`skills/code-implementation/workflow.md`), from the 111 B, 111 B, and 115 B replacements measured in Step 3. Re-verified 2026-12-19 after `cb2300ff1` shrank the workflows to 39630, 30943, and 40591 B: the predictions become 39741, 31054, and 40706 B, each under its recorded ceiling. The re-recorded rows take the measured values, not these predictions.
- Loading `rules/skill-runtime.md` (5422 B) and `skills/code-implementation/quickref.md` (3019 B) in place of the whole `skills/code-implementation/workflow.md` (41398 B) lowers that skill's per-invocation Step 0 read even though the workflow itself gains 115 B.
- `.claude/commands/*.md` are hand-edited slash-command files with `description:` frontmatter, not generated output: no `tools/*.py` names `.claude/commands` (`rg -ln "claude" tools/*.py` returns no file), and their history is hand-authored (`git log --oneline -- .claude/commands/` shows `0692e72ae`, `169868d7b`).
- The size checker's advisory `SHRUNK` state already exists at HEAD for two other files (`skills/git-commit-and-sync/workflow.md`, `skills/python-debug-root-cause/workflow.md`) at exit 0, so an advisory is not a failure.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `.claude/commands/*.md` is a generated file or hand-edited (the Issue's Unresolved Question) | None: resolved from repository evidence in Step 2 | Resolved: hand-edited. They are git-tracked with hand-authored commits (`git log --oneline -- .claude/commands/` shows `169868d7b docs(workflow): load coding, toolchain, and python-design only where a step needs them`), no file under `tools/` names `.claude/commands`, and no test asserts their content | False |
| UNK-02 | Whether to remove the reconciling sentence from the three `SKILL.md` files, which the Issue lists as optional and the Issue's Implementation Intent ("touch no other line") argues against | None about the trade-off; only an owner preference could change the recommendation | Recommended and adopted: remove it. Once `REQ-001` lands, the sentence names a Step 0 instruction that no longer exists, so keeping it leaves a false statement in three files. If the owner prefers to keep it, `REQ-004` and its three target rows are dropped and the rest of the Plan is unchanged | False |
| UNK-03 | Whether the three workflow ceilings may be raised, given the baseline header's "A ceiling, not a license: lower it with --update-baseline" (line 4) | An owner decision about accepting a 337 B total growth across the three largest pipeline instruction files | Recommended and adopted: re-record them, following the file's own precedent at line 52 for a token-saving change. The alternative that keeps each ceiling is to pay for the added text by shortening other lines of the same Step 0 (the precedent at line 34), which the Issue's "touch no other line" instruction forbids. If the owner rejects the raise, the change must be re-scoped to a shorter Step 0 wording. Re-verified 2026-12-19: after the `cb2300ff1` shrink the re-recorded rows sit below the current ceilings, so no raise is needed and the decision resolves to the tightening the header itself recommends | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify | Medium: every issue-to-plan cycle reads this Step 0 | 23 | High (98% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: every plan-to-procedure cycle reads this Step 0 | 22 | High (98% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium: every procedure-implementation cycle reads this Step 0 | 21 | High (99% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/SKILL.md` | Modify | Low: one sentence deleted from a loading paragraph | 5 | High (96% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify | Low: one sentence deleted from a loading paragraph | 4 | High (95% single author) | not applicable (not rsynced) |
| `skills/code-implementation/SKILL.md` | Modify | Low: one sentence deleted from a loading paragraph | 5 | High (95% single author) | not applicable (not rsynced) |
| `prompts/01_issue-to-plan.md` | Modify | Low: one citation sentence of a prompt loader | 2 | High (90% single author) | not applicable (not rsynced) |
| `prompts/02_plan-to-implementation-procedure.md` | Modify | Low: one citation sentence of a prompt loader | 2 | High (91% single author) | not applicable (not rsynced) |
| `prompts/03_implementation.md` | Modify | Low: one citation sentence of a prompt loader | 3 | High (91% single author) | not applicable (not rsynced) |
| `.claude/commands/issue-to-plan.md` | Modify | Low: one citation sentence of a slash command | 0 | High (100% single author) | not applicable (not rsynced) |
| `.claude/commands/plan-to-implementation-procedure.md` | Modify | Low: one citation sentence of a slash command | 0 | High (100% single author) | not applicable (not rsynced) |
| `.claude/commands/code-implementation.md` | Modify | Low: one citation sentence of a slash command | 0 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Medium: the skill-size gate reads these ceiling rows | 17 | High (100% single author) | not applicable (not rsynced) |

## Design
- Canonical wording, taken from `routing.md:18-20` and shortened to one line per loader. In the three workflows the accepted replacement of "`SKILL.md` (this skill), and this file." is "`SKILL.md` and `quickref.md` (this skill); load `workflow.md` by Step as reached (`rules/skill-runtime.md` Pipeline skill loading order), not in full." measured at +111 B; in `skills/code-implementation/workflow.md` the same content becomes a second list item that also adds `rules/skill-runtime.md` to that skill's Step 0 load, measured at +115 B. Rejected alternative: a 24 B terse variant ("`SKILL.md` and `quickref.md` (this skill), not this file in full.") — rejected because it names no rule location, so a reader who wants the rule has nothing to open.
- Architecture analysis (`workflow-path-b.md`): `N/A: no Python target file`. `rg "^from|^import"` has no target; the equivalent structure check is the reference scan of the 13 paths. Readers that name them: `routing.md`, `templates/plan.md`, `templates/implementation-procedure.md`, `templates/unknowns-issue.md`, `templates/risks-issue.md`, `templates/requirement-traceability.md`, `rules/ai-execution.md`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`, `tools/generate_workitem.py`, `tools/manage_workitem_stage.py`, `tools/check_skill_size_baseline.txt`, and the three `skills/*/SKILL.md`. Each cites a path only; none reads the edited lines, so all are `not affected: path citation only, no content parse` (checked in Step 5).
- Dependency graphing: the concrete change list is the 13 `Implementation Target Files` rows. `rg "from <dotted> import"`, `ast-grep`, `pydeps`, and `universal-ctags` are `N/A: no Python symbol or module is involved`; the dependency that matters is textual order — Step 0 first (`REQ-001`), then the sentence deletion (`REQ-004`), then the loaders, then the ceiling rows last because they record sizes that only exist after the workflow edits.
- Historical analysis: `git log --name-only --since=30.days` over the touched areas reports 23 commits for `skills/issue-to-plan/workflow.md`, 22 for `skills/plan-to-implementation-procedure/workflow.md`, 21 for `skills/code-implementation/workflow.md`, and 17 for `tools/check_skill_size_baseline.txt`; these are the highest-churn files in the change set, and `tools/check_skill_size_baseline.txt` is the file where three concurrent re-record comments would collide, which is why its row edit is a single late step. `git log -S` was not needed: the Issue describes no regression.
- Operational dependency inspection (`workflow-path-b.md`): `N/A: no service, port, database file, MCP server, or package is involved`. `ss` and `pip-audit` were not run because no such dependency is in the change set. The persisted schema check does not apply: no DDL, schema version, or migration changes.
- Consumer scan: `not affected`: no persisted schema, public API, shared constant, symbol, or rename changes (checked in Step 3).
- Predictable fallout check (checked in Step 3):
  - Module size: `not affected`: no `scripts/` or `tools/*.py` file gains code.
  - Skill size: at plan time `check_skill_size.py --headroom` reported 0 B for each of the three workflows (39912/39912, 31150/31150, 41398/41398), so the planned +111 B, +111 B, and +115 B exceeded the ceilings and produced the `tools/check_skill_size_baseline.txt` target row. Re-verified 2026-12-19 after `cb2300ff1`: headroom is 282 B, 207 B, and 807 B, the additions fit under the recorded ceilings, and the ceiling re-record row stays required to set each row to the measured post-edit size and clear its `SHRUNK` advisory. The three `SKILL.md` files are gated by the 20480 B limit, not by a row, and each shrinks 98 B. The three prompts are covered by the limit (398, 397, 468 B, headroom above 20000 B) and grow 58, 42, 42 B. The three `.claude/commands/` files are `not covered by the size gate`. `tools/check_skill_size_baseline.txt` itself is not a covered file.
  - Pinned counts: `not affected`: no test asserts a count or the wording of a Step 0 read list, a prompt, or a command file (`rg -ln "check_skill_size_baseline" tests/` and `rg -n "and this file" tests/` return nothing; the only test that names a workflow path, `tests/tools/test_generate_workitem.py`, cites Step 6 and Step 3 in docstrings).
  - Tool inventory: `not affected`: no `tools/*.py` is added or removed, and `check_tool_descriptions_sync.py` compares file names against the document, not prose.
  - Generated blocks: `not affected`: none of the 13 files is generated output; `.claude/commands/` has no generator and `docs/` reference tables are produced only from `scripts/` sources.
- Size accounting for the Decision in `UNK-03`: the change adds about 337 B to the three workflow files and removes 294 B from the three `SKILL.md` files, while removing a full read of 31150-41398 B from every pipeline invocation that follows Step 0.

## Implementation steps
1. **Phase 1: State the rule in the three Step 0 lists**
   - [ ] In `skills/issue-to-plan/workflow.md`, replace the Step 0 tail "`SKILL.md` (this skill), and this file." (line 78) with the canonical clause; touch no other line of Step 0 and no Step body or heading (`REQ-001`; `skills/issue-to-plan/workflow.md`)
   - [ ] In `skills/plan-to-implementation-procedure/workflow.md`, apply the same replacement at line 82 (`REQ-001`; `skills/plan-to-implementation-procedure/workflow.md`)
   - [ ] In `skills/code-implementation/workflow.md`, replace the Step 0 item at line 170 with the card item and the `rules/skill-runtime.md` item that states the by-Step load (`REQ-001`; `skills/code-implementation/workflow.md`)
2. **Phase 2: Drop the reconciling sentence**
   - [ ] Delete "Loading the card and each Step as it is reached meets Step 0's instruction to read `workflow.md`." from `skills/issue-to-plan/SKILL.md` (line 53), keeping the surrounding paragraph (`REQ-004`; `skills/issue-to-plan/SKILL.md`)
   - [ ] Delete the same sentence from `skills/plan-to-implementation-procedure/SKILL.md` (line 39) (`REQ-004`; `skills/plan-to-implementation-procedure/SKILL.md`)
   - [ ] Delete the same sentence from `skills/code-implementation/SKILL.md` (line 36) (`REQ-004`; `skills/code-implementation/SKILL.md`)
3. **Phase 3: Name the card in the three prompts**
   - [ ] In `prompts/01_issue-to-plan.md`, change the citation at line 3 to name `skills/issue-to-plan/quickref.md` before `skills/issue-to-plan/workflow.md`, keeping "Steps 0 to 10 in order, one Issue at a time" (`REQ-002`; `prompts/01_issue-to-plan.md`)
   - [ ] In `prompts/02_plan-to-implementation-procedure.md`, apply the same change to the citation at line 3 (`REQ-002`; `prompts/02_plan-to-implementation-procedure.md`)
   - [ ] In `prompts/03_implementation.md`, apply the same change to the citation at line 3 (`REQ-002`; `prompts/03_implementation.md`)
4. **Phase 4: Name the card in the three commands**
   - [ ] In `.claude/commands/issue-to-plan.md`, change the citation sentence to name `skills/issue-to-plan/quickref.md` before the workflow path, keeping the `description:` frontmatter and the `Read prompts/01_issue-to-plan.md` pointer (`REQ-003`; `.claude/commands/issue-to-plan.md`)
   - [ ] In `.claude/commands/plan-to-implementation-procedure.md`, apply the same change (`REQ-003`; `.claude/commands/plan-to-implementation-procedure.md`)
   - [ ] In `.claude/commands/code-implementation.md`, apply the same change (`REQ-003`; `.claude/commands/code-implementation.md`)
5. **Phase 5: Re-record the three ceilings**
   - [ ] After Phase 1 sizes are final, set rows 21, 29, and 40 of `tools/check_skill_size_baseline.txt` to the `wc -c` values of the three workflows and add one dated comment line above each row in the file's `Re-recorded at {size} ({date}, {plan id}): {cause}. The ceiling equals the accepted size.` form. Do not run `--update-baseline`: it would rewrite the file and tighten the two unrelated `SHRUNK` entries (`REQ-005`; `tools/check_skill_size_baseline.txt`)
6. **Phase 6: Verification**
   - [ ] Run every Validation plan command, including the `rg` sweeps for "and this file" and for the quickref-before-workflow order, and confirm `git diff --name-only` lists only the 13 target rows. No deploy step: no `scripts/` or `config/` file changes, and `skills/`, `prompts/`, `.claude/`, and `tools/` are not rsynced to a service (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`; `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md`, `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`, `.claude/commands/issue-to-plan.md`, `.claude/commands/plan-to-implementation-procedure.md`, `.claude/commands/code-implementation.md`, `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md` | Wording sweep | `rg -n "and this file" skills/issue-to-plan/workflow.md skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` | no line (AC-1) |
| the six loader files | Order sweep | `rg -n "quickref\.md|workflow\.md" prompts/01_issue-to-plan.md prompts/02_plan-to-implementation-procedure.md prompts/03_implementation.md .claude/commands/issue-to-plan.md .claude/commands/plan-to-implementation-procedure.md .claude/commands/code-implementation.md` | in each file the `quickref.md` path is named before its `workflow.md` path (AC-2, AC-3) |
| the three `SKILL.md` files | Wording sweep | `rg -n "meets Step 0's instruction" skills/issue-to-plan/SKILL.md skills/plan-to-implementation-procedure/SKILL.md skills/code-implementation/SKILL.md` | no line, and each paragraph still states that `workflow.md` wins on any difference (AC-4) |
| the three workflows and `tools/check_skill_size_baseline.txt` | Gate (skill size) | `wc -c` of each workflow, then `uv run python tools/check_skill_size.py` and `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` | exit 0 with no "grew from" regression; each row equals the measured size and headroom is 0 or positive (AC-5) |
| all 13 target files | Gate (reference integrity) | `uv run python tools/check_skills_references.py` | `No issues found.`, exit 0: no `dangling-reference`, no `card-tool-not-in-workflow`, no `card-too-large` (AC-6) |
| the three workflows | Gate (heading structure) | `uv run python tools/check_skills_heading_cycles.py` | `No issues found.`, exit 0: Step headings and their load cycles are unchanged (AC-6) |
| all 13 target files | Gate (whole diff) | `uv run python tools/run_validation_gates.py` | every applicable gate passes (AC-6) |
| all 13 target files | Diff scope | `git diff --name-only` | exactly the 13 target rows, no `tests/` or `docs/` file (AC-7) |

- Validation baseline (checked in Step 5): `N/A: no Python target` — no `Implementation Target Files` row is a Python file under `scripts/` or `tools/`, so `radon`, `vulture`, `bandit`, and the `rules/toolchain.md` section 7 diff-cover sequence are not run (`diff-cover` measures only changed lines of `scripts/`).

## Risks
- **Risk**: re-recording three ceilings upward would weaken the size gate's ratchet → **Mitigation**: re-verified 2026-12-19 — after the `cb2300ff1` shrink the re-recorded rows (predicted 39741, 31054, 40706 B) land below the recorded ceilings, tightening the ratchet instead of weakening it; the rows are set to the exact measured sizes with dated comment lines naming the cause, following the file's own precedent at line 52, and `UNK-03` makes the decision visible at Plan review.
- **Risk**: 13 edited files drift apart and the six loaders state the rule in six different ways → **Mitigation**: every loader sentence is the shortened form of `routing.md:18-20`, and AC-2, AC-3, and AC-7 check both the wording order and the exact file set.
- **Risk**: deleting the `SKILL.md` sentence or rewriting Step 0 breaks a reference, card, or heading gate → **Mitigation**: Step 3 confirmed no test asserts this text, `tools/check_skills_references.py` checks path existence rather than prose, and AC-6 runs the reference, heading-cycle, and full gate suites; the `card-tool-not-in-workflow` rule stays satisfied because no tool name is removed from a workflow file.
- **Risk**: the late ceiling re-record is done with `--update-baseline` and silently tightens or rewrites unrelated rows → **Mitigation**: Phase 5 forbids `--update-baseline` and AC-5 limits the diff of `tools/check_skill_size_baseline.txt` to the three rows and their comment lines.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | State the card-first loading rule in the Step 0 list of the three workflows | Completed | — | 20261219-143512 | procedures 115355_01/02/03: Step 0 tails of `skills/issue-to-plan/workflow.md` 39630 -> 39741 B, `skills/plan-to-implementation-procedure/workflow.md` 30943 -> 31054 B, `skills/code-implementation/workflow.md` 40591 -> 40719 B; `check_skill_size.py` exits 0 with no new violation |
| 2 | Delete the reconciling sentence from the three `SKILL.md` files | Completed | — | 20261219-143512 | procedures 115355_04/05/06: the reconciling sentence deleted from `skills/issue-to-plan/SKILL.md` 8400 -> 8302 B, `skills/plan-to-implementation-procedure/SKILL.md` 5351 -> 5253 B, `skills/code-implementation/SKILL.md` 4448 -> 4350 B |
| 3 | Name `quickref.md` before `workflow.md` in the three prompts | Completed | — | 20261219-143526 | procedures 115355_07/08/09: `quickref.md` named between SKILL and workflow in `prompts/01_issue-to-plan.md` 398 -> 435 B, `prompts/02_plan-to-implementation-procedure.md` 397 -> 453 B, `prompts/03_implementation.md` 468 -> 511 B |
| 4 | Name `quickref.md` before `workflow.md` in the three commands | Completed | — | 20261219-143526 | procedures 115355_10/11/12: the same citation order applied in `.claude/commands/issue-to-plan.md` 401 -> 438 B, `.claude/commands/plan-to-implementation-procedure.md` 499 -> 555 B, `.claude/commands/code-implementation.md` 460 -> 503 B; frontmatter and the `$ARGUMENTS` lines untouched |
| 5 | Re-record the three workflow ceiling rows with dated comments | Completed | — | 20261219-143526 | procedure 115355_13: `tools/check_skill_size_baseline.txt` rows re-recorded 39912 -> 39741, 31150 -> 31054, 41398 -> 40719 with dated wfload001 comments; `--update-baseline` not run, so the two unrelated SHRUNK advisories (git-commit-and-sync, python-debug-root-cause) stay visible; the gate exits 0 with no advisory naming the three targets |
| 6 | Run the validation plan commands and confirm the diff scope | Completed | 20261219-143526 | 20261219-153216 | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005` validation run complete: `wc -c` reports 39741 / 31054 / 40719 B; `check_skill_size.py` exits 0 with no new violation and `--headroom` reports 0 B on each of the three workflows; `check_skills_references.py` and `check_skills_heading_cycles.py` report `No issues found.`; the order sweep lists SKILL then quickref then workflow in all six loader files; the `and this file` and `meets Step 0's instruction` sweeps return no line; `run_validation_gates.py` Pass. Batch end-of-run: 10 consecutive filtered full parallel runs each 20160 passed 1 skipped; `diff-cover` exits 0 with no lines carrying coverage information |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-115355_01_skills_issue-to-plan_workflow.md.md | 1,3,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_02_skills_plan-to-implementation-procedure_workflow.md.md | 1,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_03_skills_code-implementation_workflow.md.md | 1,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_04_skills_issue-to-plan_SKILL.md.md | 2,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_05_skills_plan-to-implementation-procedure_SKILL.md.md | 2,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_06_skills_code-implementation_SKILL.md.md | 2,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_07_prompts_01_issue-to-plan.md.md | 3,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_08_prompts_02_plan-to-implementation-procedure.md.md | 3,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_09_prompts_03_implementation.md.md | 3,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_10_.claude_commands_issue-to-plan.md.md | 4,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_11_.claude_commands_plan-to-implementation-procedure.md.md | 4,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_12_.claude_commands_code-implementation.md.md | 4,6 | Procedure | Completed | — | — |
| implementations/20261219-115355_13_tools_check_skill_size_baseline.txt.md | 5,6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261218-151609_wfload001_step0-load-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-082624
- **Evidence revision**: 988211d88ce78e311d5b574eb6c16e4b62701f89
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md`, `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`, `.claude/commands/issue-to-plan.md`, `.claude/commands/plan-to-implementation-procedure.md`, `.claude/commands/code-implementation.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Summary`, `Problem`, and `Required Changes`; the Step 0 tails at skills/issue-to-plan/workflow.md:78, skills/plan-to-implementation-procedure/workflow.md:82, skills/code-implementation/workflow.md:170 | `skills/issue-to-plan/workflow.md` | 1, 3, 6 | AC-1, AC-6, AC-7 | `rg -n "and this file"` sweep; `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py` | Explicit in issue |
| REQ-001 | Issue `Summary`, `Problem`, and `Required Changes`; the Step 0 tails at skills/issue-to-plan/workflow.md:78, skills/plan-to-implementation-procedure/workflow.md:82, skills/code-implementation/workflow.md:170 | `skills/plan-to-implementation-procedure/workflow.md` | 1, 6 | AC-1, AC-6, AC-7 | `rg -n "and this file"` sweep; `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py` | Explicit in issue |
| REQ-001 | Issue `Summary`, `Problem`, and `Required Changes`; the Step 0 tails at skills/issue-to-plan/workflow.md:78, skills/plan-to-implementation-procedure/workflow.md:82, skills/code-implementation/workflow.md:170 | `skills/code-implementation/workflow.md` | 1, 6 | AC-1, AC-6, AC-7 | `rg -n "and this file"` sweep; `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` optional item, adopted per `UNK-02`; the sentence at skills/issue-to-plan/SKILL.md:53, skills/plan-to-implementation-procedure/SKILL.md:39, skills/code-implementation/SKILL.md:36 | `skills/issue-to-plan/SKILL.md` | 2, 6 | AC-4, AC-6 | `rg -n "meets Step 0's instruction"` sweep; `uv run python tools/check_skills_references.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` optional item, adopted per `UNK-02`; the sentence at skills/issue-to-plan/SKILL.md:53, skills/plan-to-implementation-procedure/SKILL.md:39, skills/code-implementation/SKILL.md:36 | `skills/plan-to-implementation-procedure/SKILL.md` | 2, 6 | AC-4, AC-6 | `rg -n "meets Step 0's instruction"` sweep; `uv run python tools/check_skills_references.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` optional item, adopted per `UNK-02`; the sentence at skills/issue-to-plan/SKILL.md:53, skills/plan-to-implementation-procedure/SKILL.md:39, skills/code-implementation/SKILL.md:36 | `skills/code-implementation/SKILL.md` | 2, 6 | AC-4, AC-6 | `rg -n "meets Step 0's instruction"` sweep; `uv run python tools/check_skills_references.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Target Files or Areas` and `Required Changes`; the citation sentence at line 3 of each prompt | `prompts/01_issue-to-plan.md` | 3, 6 | AC-2, AC-6, AC-7 | `rg` order sweep in the Validation plan; `uv run python tools/check_skills_references.py` | Explicit in issue |
| REQ-002 | Issue `Target Files or Areas` and `Required Changes`; the citation sentence at line 3 of each prompt | `prompts/02_plan-to-implementation-procedure.md` | 3, 6 | AC-2, AC-6, AC-7 | `rg` order sweep in the Validation plan; `uv run python tools/check_skills_references.py` | Explicit in issue |
| REQ-002 | Issue `Target Files or Areas` and `Required Changes`; the citation sentence at line 3 of each prompt | `prompts/03_implementation.md` | 3, 6 | AC-2, AC-6, AC-7 | `rg` order sweep in the Validation plan; `uv run python tools/check_skills_references.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` optional item, adopted per `UNK-01`; the citation sentence of each command file | `.claude/commands/issue-to-plan.md` | 4, 6 | AC-3, AC-6, AC-7 | `rg` order sweep in the Validation plan; `uv run python tools/check_skills_references.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` optional item, adopted per `UNK-01`; the citation sentence of each command file | `.claude/commands/plan-to-implementation-procedure.md` | 4, 6 | AC-3, AC-6, AC-7 | `rg` order sweep in the Validation plan; `uv run python tools/check_skills_references.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` optional item, adopted per `UNK-01`; the citation sentence of each command file | `.claude/commands/code-implementation.md` | 4, 6 | AC-3, AC-6, AC-7 | `rg` order sweep in the Validation plan; `uv run python tools/check_skills_references.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` (corrected direction, see Background); rows 21, 29, 40 of tools/check_skill_size_baseline.txt equal the current sizes | `tools/check_skill_size_baseline.txt` | 5, 6 | AC-5, AC-6 | `wc -c` then `uv run python tools/check_skill_size.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-115355 -->
