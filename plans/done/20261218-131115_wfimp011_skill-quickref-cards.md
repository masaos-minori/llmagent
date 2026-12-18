## Goal
- Give each of the three pipeline skills (`issue-to-plan`, `plan-to-implementation-procedure`, `code-implementation`) a quick-reference card of at most about 4 KB (ordered commands, stop conditions, prohibitions), make its `SKILL.md` load the card first and each workflow Step only when it is reached, and add a check that keeps every card consistent with its workflow, so a session start and a recovery after context compaction cost a fraction of today's load.

## Priority
Medium

## Scope
- **In-Scope**: three cards `skills/{skill}/quickref.md`; the loading instruction in the three `SKILL.md` files and the skill rows of `routing.md`, and the on-demand load rule in `rules/skill-runtime.md`; three card rules in `tools/check_skills_references.py` (unknown tool, tool absent from the skill's workflow files, oversize card) with unit tests; the tool's row in `tools/TOOL_DESCRIPTIONS.md`; one comparative dry run on one archived Plan.
- **Out-of-Scope**: rewriting or shortening the workflows (wfimp013 audits restatements); changing the section-limited Plan read (wfimp009); changing any tool's behavior other than the three new reference rules; the `prompts/01..03` files (they point to `SKILL.md` and `workflow.md` and stay true); `rules/tool-gates.md` (its row for the checker already triggers on `skills/*.md`).
- **Dependencies**: N/A: none blocking. The Plans for wfimp009 (section-limited Plan read) and wfimp013 (restatement audit) edit the three `workflow.md` files in other places; a card quotes commands and stop conditions, not the removed restatements, so the designs are compatible. Recommended order: wfimp013 and wfimp009 first, so the cards are written from the final workflow text.

## Background
- Measured now: `skills/issue-to-plan/workflow.md` 39977 B, `skills/plan-to-implementation-procedure/workflow.md` 30824 B, `skills/code-implementation/workflow.md` 41462 B; edge files 9236, 11014, and 18381 B (`workflow-edge.md`); `SKILL.md` 7937, 4844, and 3989 B; `templates/plan.md` 14883 B; `rules/ai-execution.md` 16512 B. The Issue's 41, 40, and 34 KB figures were measured before the 2026-12-18 edits (the procedure workflow is 30.8 KB now).
- `routing.md` rows 18 to 20 name `SKILL.md` and `workflow.md` of each skill, and each `SKILL.md` ends its phase table with "See `workflow.md` for the per-step procedure" (for example `skills/issue-to-plan/SKILL.md:53`). `tools/view_md_sections.py` prints a workflow Step by its exact heading and fails closed, so a Step can be loaded on demand.
- `tools/check_skills_references.py` (10757 B) already scans `AGENTS.md`, `routing.md`, `rules/*.md`, `skills/**/*.md`, and `prompts/*.md` for backticked `.md` references (`dangling-reference`, `wrong-file-citation`) and runs as a gate when a `skills/*.md` file changes (`rules/tool-gates.md` row, `tools/_validation_gate_defs.py` (the `check_skills_references` gate, line 217), pre-commit hook). It checks `.md` paths only: no existing check verifies that a `tools/*.py` command named in a skill exists. A card in `skills/{skill}/quickref.md` falls inside the scanned glob `skills/**/*.md`.

## Problem
- A session starts by loading over 100 KB of workflow, rules, and templates, most of it unneeded at the step reached, and a context compaction drops it and forces a full reload.

## Reason for Change
- Token cost per session start and per recovery after compaction; a card is cheap to reload.

## Implementation Intent
- Write each card from the existing workflow text without adding a rule; point `SKILL.md` to the card first and to the section reader for each Step; and put the drift protection in the existing reference checker (a card must name only tools that exist, and only tools its workflow also names), so no new module, gate, or hook is needed.

## Requirements
- `REQ-001`: `tools/check_skills_references.py` reports, for each `skills/{skill}/quickref.md`, (a) an ERROR `card-unknown-tool` for a `tools/*.py` path that does not exist, (b) an ERROR `card-tool-not-in-workflow` for a tool that none of the skill's `workflow*.md` files names, and (c) an ERROR `card-too-large` when the card exceeds 4608 B; a clean card yields no finding.
- `REQ-002`: Unit tests cover each rule with a passing and a failing card, and a run over the real tree reports no card finding.
- `REQ-003`: `skills/issue-to-plan/quickref.md`, `skills/plan-to-implementation-procedure/quickref.md`, and `skills/code-implementation/quickref.md` each list the ordered commands, the stop conditions, and the prohibitions of their workflow, each at most 4608 B, and contain no rule that is absent from the workflow files.
- `REQ-004`: Each `SKILL.md` tells the reader to load its card first and to load a workflow Step only when it is reached, naming the command `uv run python tools/view_md_sections.py skills/{skill}/workflow.md --section "## Step N: ..."`; `routing.md` and `rules/skill-runtime.md` state the same loading rule once.
- `REQ-005`: The tool's index row in `tools/TOOL_DESCRIPTIONS.md` (the tool has no detail row) describes the three card rules; `uv run python tools/check_tool_descriptions_sync.py` passes.
- `REQ-006`: A comparative dry run on one archived Plan, using only the card and on-demand Steps of `plan-to-implementation-procedure`, produces the same set of documents (paths and sequence numbers) and the same gate results as the recorded cycle; the result is recorded in the Execution Status notes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_skills_references.py` | Modify: add the three card rules and wire them into `collect_issues` | The checker handles `.md` references only (`_REF_PATH_RE`, line 38); nothing verifies tool names in a card | `REQ-001`; AC-1, AC-2 | `collect_issues` at line 220 returns `check_references(...) + find_wrong_file_citations(...)`; `_SOURCE_GLOBS` already includes `skills/**/*.md`; `radon cc`: `find_wrong_file_citations` C (18) (pre-existing), `collect_issues` A (3); vulture and bandit report nothing (checked in Step 5) | `tests/tools/test_check_skills_references.py` | Verified |
| `tests/tools/test_check_skills_references.py` | Modify: add tests for the three rules and the real-tree run | The module has no card test; `_check` at line 25 builds scanned sources | `REQ-002`; AC-2 | Imports `check_references`, `collect_issues`, `find_wrong_file_citations` (lines 10-14); one real-tree test exists (checked in Step 3) | itself | Verified |
| `skills/plan-to-implementation-procedure/quickref.md` | Create: the card (ordered commands, stop conditions, prohibitions of Steps 0 to 4) | No card exists; the workflow is 30824 B | `REQ-003`, `REQ-006`; AC-3, AC-6 | `skills/plan-to-implementation-procedure/workflow.md` Steps 0-4 and `skills/plan-to-implementation-procedure/SKILL.md:39`; the path does not exist (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `skills/issue-to-plan/quickref.md` | Create: the card for Steps 0 to 10 | No card exists; the workflow is 39977 B | `REQ-003`; AC-3 | `skills/issue-to-plan/workflow.md` Steps 0-10, `skills/issue-to-plan/SKILL.md:37-53`; the path does not exist (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `skills/code-implementation/quickref.md` | Create: the card for Steps 0 to 7 | No card exists; the workflow is 41462 B | `REQ-003`; AC-3 | `skills/code-implementation/workflow.md` Steps 0-7, `skills/code-implementation/SKILL.md:23-36`; the path does not exist (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify: load the card first and each Step on demand | `skills/plan-to-implementation-procedure/SKILL.md:39` points to the whole `workflow.md` | `REQ-004`; AC-4 | `SKILL.md` is 4844 B, under the 20480 B limit (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `skills/issue-to-plan/SKILL.md` | Modify: the same loading instruction | Line 53 "See `workflow.md` for the per-step procedure" | `REQ-004`; AC-4 | `SKILL.md` is 7937 B (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `skills/code-implementation/SKILL.md` | Modify: the same loading instruction | The phase table ends with a pointer to the whole `workflow.md` | `REQ-004`; AC-4 | `SKILL.md` is 3989 B (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `rules/skill-runtime.md` | Modify: state the on-demand loading rule once | The rules file Step 0 of each skill loads has no loading-order rule | `REQ-004`; AC-4 | 4709 B, not baselined; read in Step 0 by all three skills (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `routing.md` | Modify: the three skill rows name the card before `workflow.md` | Rows 18-20 name `SKILL.md` and `workflow.md` only | `REQ-004`; AC-4 | `routing.md` lines 18-20; 12449 B, not baselined (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the checker's index row (line 225); the tool has no detail row | The row describes the two `.md` reference rules only | `REQ-005`; AC-5 | Index row at line 225; `tools/check_tool_descriptions_sync.py` guards the file (checked in Step 3) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/view_md_sections.py` | The reader the cards name for on-demand Steps; not modified | `REQ-004` |
| `skills/issue-to-plan/workflow.md` | The source text of the card for `issue-to-plan`; not modified | `REQ-003` |
| `skills/plan-to-implementation-procedure/workflow.md` | The source text of its card; not modified | `REQ-003`, `REQ-006` |
| `skills/code-implementation/workflow.md` | The source text of its card; not modified | `REQ-003` |
| `skills/issue-to-plan/workflow-edge.md` | Tool names that only the edge file names count for `card-tool-not-in-workflow`; not modified | `REQ-001` |
| `rules/tool-gates.md` | The row that runs the checker when a `skills/*.md` file changes; not modified | `REQ-001` |
| `tools/_validation_gate_defs.py` | Defines the `check_skills_references` gate (`name="check_skills_references"`, line 218); not modified | `REQ-001` |
| `tools/_docs_consistency_lib.py` | `Issue` and `report_and_exit` used by the new rules; not modified | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): A card naming a missing `tools/*.py`, a tool its skill's workflow files do not name, or exceeding 4608 B gives one ERROR per cause with the card path and line; a clean card gives none, and the exit code is 1 when any ERROR exists.
- AC-2 (`REQ-001`, `REQ-002`): The new tests fail when a rule is removed, and the run over the real tree reports no finding after the three cards exist; `find_wrong_file_citations` stays at C (18) or lower and each new function at B or lower.
- AC-3 (`REQ-003`): Each card is at most 4608 B, lists commands in workflow order with the stop conditions and prohibitions, and every command and every MUST-level statement in it appears in a workflow file of the skill (verified by reading the card against the workflow, and by `card-tool-not-in-workflow`).
- AC-4 (`REQ-004`): The three `SKILL.md`, `routing.md`, and `rules/skill-runtime.md` name the card and the on-demand Step command; `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` exit 0.
- AC-5 (`REQ-005`): The rows describe the three rules and the sync check exits 0.
- AC-6 (`REQ-006`): The dry run's document set and gate results equal the recorded cycle's, and the notes record the compared items.

## Tests
- `REQ-001`, `REQ-002`: unit tests with a temporary tree of a card plus workflow files: unknown tool, tool not in any `workflow*.md`, oversize card, a clean card, a card for a skill without a workflow file, and the real tree.
- `REQ-003`, `REQ-004`: `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/check_skill_size.py`; a manual read of each card against its workflow.
- `REQ-005`: `uv run python tools/check_tool_descriptions_sync.py`.
- `REQ-006`: the comparative dry run (Validation plan).

## Documentation Impact
- `N/A: no docs/*.md describes skill loading`; the documentation changes are the cards, the `SKILL.md` files, `routing.md`, `rules/skill-runtime.md`, and the `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-003` to `REQ-005`).

## Assumptions
- The Issue's open question (whether a stronger card/workflow divergence check is needed) is answered with two mechanical checks beyond the Issue's command-existence check: a tool named in a card must also be named by the skill's workflow files, and the card has a size ceiling. A rule that a card sentence matches a workflow sentence is not decidable by a script on this prose, so the "no rule absent from the workflow" constraint is held by those checks plus review (UNK-01).
- "About 4 KB" is set to 4608 B (4096 B plus 512 B), a ceiling constant of the checker.
- The Issue's comparative acceptance ("produces the same documents as before") is read as the same set of documents (paths and sequence numbers) and the same gate results, not byte-identical text, because document bodies are authored text; the dry run is made by the agent on one archived Plan with `tools/generate_procedures_from_spec.py --dry-run` or the recorded cycle's inputs, and recorded in the notes. This host cannot reach the LLM runtime, which this dry run does not need.
- The Issue said "add a check"; the check is added to the existing `check_skills_references.py` (already the gate for `skills/*.md` changes) and not to a new module, which avoids a new tool row, verb gate entry, gate definition, and `rules/tool-gates.md` edit (that file's ceiling row is at its current size).
- The card's file name `quickref.md` is chosen so the existing glob `skills/**/*.md` scans it; `skills/DESIGN.md` conventions (one `SKILL.md` and one `workflow.md` per skill) are not changed.
- Step 3a finding (plan-to-implementation-procedure, 2026-12-18): the wfimp009 Plan landed after this Plan was written: Step 2 of `skills/plan-to-implementation-procedure/workflow.md` now reads the Plan by sections with `view_md_sections.py`, so that card names this command in its Step 2 line; the workflow is 31214 B and `skills/plan-to-implementation-procedure/SKILL.md` is 4879 B. The tool has no detail row in `tools/TOOL_DESCRIPTIONS.md` (one row, line 225), so REQ-005, the row 11 text, and step 5 now name the index row only. Line citations were corrected against the current files (pointer lines 39, 53, and 36 of the three `SKILL.md` files; the gate definition at line 218 of `tools/_validation_gate_defs.py`).
- Overlap judgment (Step 8b): the Plans for wfimp009 and wfimp013 edit the three `workflow.md` files and `tools/check_skill_size_baseline.txt`, not the files of this Plan; compatible. The Plan for wfimp009 also edits `skills/plan-to-implementation-procedure/SKILL.md`, in the Phase overview Step 2 row (line 38), while this Plan edits the pointer at line 39; compatible. The Plans for wfimp009 and wfimp012 also target `tools/TOOL_DESCRIPTIONS.md`: they edit the rows of `view_md_sections.py`, `run_validation_gates.py`, `check_plan_target_rows.py`, and `_validation_gate_report.py`, while this Plan edits the `check_skills_references.py` rows; compatible, no ordering needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the two mechanical checks are enough to keep a card from drifting | No history of card drift exists; the cards are new | Review at the next workflow edit; a stronger check would be a separate Issue | False |
| UNK-02 | Whether a card of 4608 B can hold all ordered commands of `code-implementation` (41462 B workflow) | The cards are not written yet | The implementation step measures; commands outrank prose; a card that cannot fit lists the Steps and names the on-demand Step for details | False |
| UNK-03 | Whether other readers (hooks, CI, agent definitions) assume `workflow.md` is read in full at session start | `rg` was run over `skills/`, `rules/`, `prompts/`, and `routing.md` | The implementation step repeats the `rg` over `.claude/` and `.github/` before editing | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_skills_references.py` | Modify | Low: callers are its gate, the pre-commit hook, and its test | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_skills_references.py` | Modify | Low: one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `skills/plan-to-implementation-procedure/quickref.md` | Create | Low: new file, read by one skill | 0 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/quickref.md` | Create | Low: new file, read by one skill | 0 | High (100% single author) | not applicable (not rsynced) |
| `skills/code-implementation/quickref.md` | Create | Low: new file, read by one skill | 0 | High (100% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify | Medium: entry point of every cycle of the skill | 2 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/SKILL.md` | Modify | Medium: entry point of every cycle of the skill | 4 | High (100% single author) | not applicable (not rsynced) |
| `skills/code-implementation/SKILL.md` | Modify | Medium: entry point of every cycle of the skill | 4 | High (100% single author) | not applicable (not rsynced) |
| `rules/skill-runtime.md` | Modify | Medium: loaded by the three skills in Step 0 | 4 | High (100% single author) | not applicable (not rsynced) |
| `routing.md` | Modify | Medium: loaded by every task | 9 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | 139 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B: 11 target rows. No public or runtime interface of `scripts/` changes and no schema changes; the CLI of the checker is unchanged (same command, same exit codes, new finding names).
- Architecture: `tools/check_skills_references.py` imports `tools._docs_consistency_lib` and `tools.check_skills_heading_cycles` only; the new rules use `_repo_glob` and `_rel`. `lint-imports` covers `scripts/`, which does not change.
- Dependency graphing: consumers of the checker are `tools/_validation_gate_defs.py` (the `check_skills_references` gate at line 217, command only), `.pre-commit-config.yaml` (hook `skills-references`, line 80) (`python -m tools.check_skills_references`), and `tests/tools/test_check_skills_references.py`, `tests/tools/test_run_validation_gates.py` (gate list); none imports a symbol that changes. Consumer scan: not applicable, no symbol is renamed or removed; `collect_issues` keeps its signature.
- Historical analysis: churn per target file in Affected areas (30 days, from `git log`).
- Chosen approach: (1) the card rules in `check_skills_references.py` as three small functions (`_card_paths`, `find_card_issues(texts, tools_exist)` with an injected existence function for tests) added to `collect_issues`; (2) the cards, written last-but-one from the final workflow text; (3) the loading text. Card layout: the ordered commands per Step as one line each, then "Stop when", then "Never".
- Alternatives not chosen: (a) a new `tools/check_skill_cards.py` with its own gate: a second tool row, verb gate entry, gate definition and a `rules/tool-gates.md` row that moves its baselined size; (b) generating the card from the workflow: the workflow has no machine-readable command list, so the generator would be a parser of prose; (c) a sentence-level divergence check: not decidable on this prose.
- Predictable fallout check (checked in Step 3): module size gate: the checker is 10757 B and the test 5310 B against 32768 B; skill size: three `SKILL.md` and `rules/skill-runtime.md` and `routing.md` are not baselined and stay under 20480 B after about 400 B each, and the cards are new files under the default limit; `tools/check_skill_size_baseline.txt` needs no row; pinned counts: `tests/tools/test_run_validation_gates.py` lists gate names, none added; tool inventory: no tool added, one existing row changes; generated blocks: none.
- Validation baseline (checked in Step 5): `radon cc tools/check_skills_references.py -s`: `find_wrong_file_citations` C (18), `_owning_heading` B (6), others A; `vulture --min-confidence 80`: no finding; `bandit`: no issue; diff-cover reads `scripts/` only, baseline `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: Card rules**
   - [ ] In `tools/check_skills_references.py`, add the three card rules and call them from `collect_issues` (`REQ-001`; `tools/check_skills_references.py`)
2. **Phase 2: Card rule tests**
   - [ ] In `tests/tools/test_check_skills_references.py`, add the tests and confirm they fail against the unchanged checker (`REQ-002`; `tests/tools/test_check_skills_references.py`)
3. **Phase 3: Cards**
   - [ ] Write `skills/plan-to-implementation-procedure/quickref.md` (`REQ-003`; `skills/plan-to-implementation-procedure/quickref.md`)
   - [ ] Write `skills/issue-to-plan/quickref.md` (`REQ-003`; `skills/issue-to-plan/quickref.md`)
   - [ ] Write `skills/code-implementation/quickref.md` (`REQ-003`; `skills/code-implementation/quickref.md`)
4. **Phase 4: Loading instructions**
   - [ ] Edit the three `SKILL.md` files (`REQ-004`; `skills/plan-to-implementation-procedure/SKILL.md`, `skills/issue-to-plan/SKILL.md`, `skills/code-implementation/SKILL.md`)
   - [ ] State the loading rule once in `rules/skill-runtime.md` and in the three skill rows of `routing.md` (`REQ-004`; `rules/skill-runtime.md`, `routing.md`)
5. **Phase 5: Tool documentation and verification**
   - [ ] Update the checker's index row (`REQ-005`; `tools/TOOL_DESCRIPTIONS.md`), run the validation plan commands and the comparative dry run (`REQ-006`); no deploy step: no `scripts/` or `config/` file changes

### Release units
**Unit**: card-rules-and-cards | **Phases**: 1, 3 | **Reason**: once the card rules exist, every card must satisfy them; the real-tree test fails until all three cards exist and name only tools their workflows name, so the phases land together in one commit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_check_skills_references.py` | Unit and integration | `uv run pytest tests/tools/test_check_skills_references.py -v` | New and existing tests pass; the new tests fail when a rule is removed |
| `tools/check_skills_references.py` | Static | `uv run ruff format` and `uv run ruff check` on both files, `uv run mypy tools/check_skills_references.py`, `uv run bandit tools/check_skills_references.py`, `uv run radon cc tools/check_skills_references.py -s`, `uv run vulture tools/check_skills_references.py --min-confidence 80` | No findings; each new function at B or lower |
| three cards, `SKILL.md`, `routing.md`, `rules/skill-runtime.md` | Consistency | `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, `uv run python tools/check_skill_size.py` | Exit 0 |
| `skills/plan-to-implementation-procedure/quickref.md` | Comparative dry run | Pick one archived Plan with at least three documents, follow the card and load only the Steps it names with `view_md_sections.py`, and compare the document set and `uv run python tools/finalize_procedures.py` result with the recorded cycle | Same document set and gate results |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of the new files) | Exit 0 |

## Risks
- **Risk**: A card diverges from its workflow and a rule is skipped → **Mitigation**: the two mechanical checks; the workflow stays the source of truth and the card states that; the card names the Step to load for any rule it summarizes.
- **Risk**: A card is read instead of the Steps and a MUST-level rule is missed → **Mitigation**: the card lists the prohibitions and stop conditions of every Step and names the Step to load before acting; `SKILL.md` keeps the Core Execution Rules.
- **Risk**: The card size ceiling forces dropping a prohibition → **Mitigation**: UNK-02; prohibitions outrank explanation; an overflow is reported, not silently cut.
- **Risk**: The wfimp013 Plan removes a workflow statement a card cites → **Mitigation**: `card-tool-not-in-workflow` fails when a tool disappears from the workflow files; the recommended order puts wfimp013 first.
- **Risk**: The comparative dry run is not representative → **Mitigation**: one Plan with at least three documents; the result is recorded, and a divergence is reported as a defect of the card.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Card rules in `tools/check_skills_references.py` | Completed | — | 20261218-145546 |  |
| 2 | Tests in `tests/tools/test_check_skills_references.py` | Completed | — | 20261218-145546 |  |
| 3 | Three `quickref.md` cards | Completed | — | 20261218-145546 |  |
| 4 | Loading instructions in `SKILL.md`, `rules/skill-runtime.md`, `routing.md` | Completed | — | 20261218-145546 |  |
| 5 | Tool rows, verification, and dry run | Completed | — | 20261218-145546 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-143428_01_tools_check_skills_references.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-143428_03_skills_plan-to-implementation-procedure_quickref.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-143428_04_skills_issue-to-plan_quickref.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-143428_05_skills_code-implementation_quickref.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-143428_06_skills_plan-to-implementation-procedure_SKILL.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261218-143428_07_skills_issue-to-plan_SKILL.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261218-143428_08_skills_code-implementation_SKILL.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261218-143428_09_rules_skill-runtime.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261218-143428_10_routing.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261218-143428_11_tools_TOOL_DESCRIPTIONS.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195122_wfimp011_skill-quickref-cards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-131115
- **Evidence revision**: 91aa940371701bd85ca93656a989d23e48a23e4e
- **Related target files**: `tools/check_skills_references.py`, `tests/tools/test_check_skills_references.py`, `skills/plan-to-implementation-procedure/quickref.md`, `skills/issue-to-plan/quickref.md`, `skills/code-implementation/quickref.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/issue-to-plan/SKILL.md`, `skills/code-implementation/SKILL.md`, `rules/skill-runtime.md`, `routing.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes (command-existence check), Unresolved Questions (stronger check); `tools/check_skills_references.py:38,220` | `tools/check_skills_references.py` | 1 | AC-1, AC-2 | `tests/tools/test_check_skills_references.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Testing Expectations (the card check as a unit test); `tests/tools/test_check_skills_references.py` | `tests/tools/test_check_skills_references.py` | 2 | AC-2 | `tests/tools/test_check_skills_references.py` | Explicit in issue |
| REQ-003 | Issue: Implementation Intent, Required Changes (write three cards), Constraints (no rule absent from the workflow) | `skills/plan-to-implementation-procedure/quickref.md` | 3 | AC-3, AC-6 | N/A | Explicit in issue |
| REQ-006 | Issue: Acceptance Criteria (comparative dry run on one plan), Testing Expectations (one comparative run) | `skills/plan-to-implementation-procedure/quickref.md` | 3 | AC-3, AC-6 | N/A | Derived from confirmed evidence |
| REQ-003 | Issue: Implementation Intent, Required Changes (write three cards), Constraints (no rule absent from the workflow) | `skills/issue-to-plan/quickref.md` | 3 | AC-3 | N/A | Explicit in issue |
| REQ-003 | Issue: Implementation Intent, Required Changes (write three cards), Constraints (no rule absent from the workflow) | `skills/code-implementation/quickref.md` | 3 | AC-3 | N/A | Explicit in issue |
| REQ-004 | Issue: Required Changes (update SKILL.md loading), Target Files (`rules/skill-runtime.md`, `routing.md`); `routing.md:18-20` | `skills/plan-to-implementation-procedure/SKILL.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes (update SKILL.md loading), Target Files (`rules/skill-runtime.md`, `routing.md`); `routing.md:18-20` | `skills/issue-to-plan/SKILL.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes (update SKILL.md loading), Target Files (`rules/skill-runtime.md`, `routing.md`); `routing.md:18-20` | `skills/code-implementation/SKILL.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes (update SKILL.md loading), Target Files (`rules/skill-runtime.md`, `routing.md`); `routing.md:18-20` | `rules/skill-runtime.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes (update SKILL.md loading), Target Files (`rules/skill-runtime.md`, `routing.md`); `routing.md:18-20` | `routing.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md:225` | `tools/TOOL_DESCRIPTIONS.md` | 5 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-143428 -->
