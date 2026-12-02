## Goal
- Remove every citation in the pipeline instructions that names a section absent from the cited file, make the stated scope of the two shared rules files match how skills use them, and add a low-noise check so a section cited against the wrong file fails the existing reference gate.

## Priority
Medium

## Scope
- **In-Scope**: correct the four `skills/DESIGN.md` citations of sections that live in `rules/skill-runtime.md`; retarget the three entry-prompt "Out of Scope" pointers to the heading that exists; reconcile the scope statements of `skills/code-implementation/workflow.md` Step 7, `rules/workflow-lifecycle.md`, and `rules/skill-runtime.md`; add a wrong-file-citation rule to `tools/check_skills_references.py` with tests and a corrected tool description.
- **Out-of-Scope**: reducing what each stage loads at Step 0; restructuring or retiring the entry prompts; a general heading-level citation check; changing any workflow step order or rule text beyond the pointer and scope statements.
- **Dependencies**: N/A: none. This Plan is a prerequisite for the Step 0 load-reduction Plan (pipeaudit004) and the entry-prompt Plan (pipeaudit005), which are named by id only.

## Background
Verified against master on 2026-12-02 (checked in Step 2 and Step 3):
- `skills/issue-to-plan/SKILL.md` cites `skills/DESIGN.md` for "Analysis-only phase constraint" (Purpose) and "Tool availability guard" (Path B note). `skills/DESIGN.md` has neither heading; both are headings of `rules/skill-runtime.md`.
- `skills/python-debug-root-cause/workflow.md` (Toolchain fallback sentence) and `skills/python-lint-typecheck/workflow.md` (tool-start fallback sentence) cite `skills/DESIGN.md` for "Tool availability guard". The lint paragraph already cites `rules/skill-runtime.md` for the same section one sentence earlier.
- `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, and `prompts/03_implementation.md` each end an "Out of scope" block with a pointer to "`workflow.md` Out of Scope"; none of the three workflow files has such a heading (they have "Allowed file operations").
- `skills/code-implementation/workflow.md` Step 0 lists `rules/workflow-lifecycle.md` as required reading, and its Step 7 says the rules file "is scoped to `issue-to-plan`/`plan-to-impl-procedure`" with only Target Validation (Step 1) and the Correction-and-Recheck Cycle Bound applying; the same workflow also cites "Plan Amendment Approval Classes" (Step 3 amendment text).
- The intro of `rules/workflow-lifecycle.md` names two workflows; its Target Validation section states it also applies to `code-implementation`. The intro of `rules/skill-runtime.md` names two pipeline skills although `issue-creator`, `python-design`, `python-code-review`, `python-debug-root-cause`, and `python-lint-typecheck` also cite its sections.
- `tools/check_skills_references.py` checks only that a referenced file exists; its docstring records that a general heading match was dropped after about 290 mostly false positives. `tools/check_skills_heading_cycles.py` already provides `split_sections` and `resolve_heading`, which map text after a file reference to a heading of that file.
- A throwaway prototype of the narrower rule (a quoted or unquoted section name that is a heading of another file but is not found in the cited file) found seven hits at five distinct locations, all genuine, and no false positive.
- Ceilings: `skills/python-debug-root-cause/workflow.md` and `skills/code-implementation/workflow.md` have zero headroom against `tools/check_skill_size_baseline.txt`; `rules/tool-gates.md` has 4 B headroom. `tools/check_skills_references.py` has no dedicated test module.
This Plan was derived from the Issue verified in Step 2; the Issue's claims were re-read against current files in this cycle.

## Problem
An AI that follows a citation to a missing section guesses, skips the rule, or loads extra files. A scope statement that contradicts the same file's own citations leaves the AI unsure which sections apply. The reference gate cannot see either defect, so they accumulated through earlier file splits and will recur.

## Reason for Change
Low-cost fixes with a direct effect on how reliably the pipeline is followed, plus a guard against recurrence. Medium priority: documentation structure that affects AI usability, with no destructive wrong action observed.

## Implementation Intent
- Point each citation at the file that owns the section; state each shared rules file's scope once and neutrally, without a user list that goes stale.
- Keep edits byte-neutral or smaller in the two files that sit at their ceilings.
- Extend the existing reference checker with the narrow wrong-file rule only, reusing the heading parser of the sibling checker; do not revive the dropped general heading match.

## Requirements
- `REQ-001`: Replace the four wrong-file `skills/DESIGN.md` citations (issue-to-plan `SKILL.md` twice, python-debug-root-cause `workflow.md`, python-lint-typecheck `workflow.md`) with `rules/skill-runtime.md`.
- `REQ-002`: Retarget the three entry-prompt "Out of Scope" pointers to the "Allowed file operations" heading that exists in the cited workflow files.
- `REQ-003`: Make `skills/code-implementation/workflow.md` Step 7 name the sections of `rules/workflow-lifecycle.md` the workflow actually uses, and align the intros of `rules/workflow-lifecycle.md` and `rules/skill-runtime.md` with their actual users.
- `REQ-004`: Add the wrong-file-citation rule to `tools/check_skills_references.py` (ERROR, reusing `split_sections` and `resolve_heading`), and update the tool docstring that says a heading match was dropped.
- `REQ-005`: Add tests for the rule: a true positive, a negative for a phrase that is no heading anywhere, a phrase wrapped across a line break, and a clean pass on the current tree.
- `REQ-006`: Update the `tools/TOOL_DESCRIPTIONS.md` row of the tool to describe the new rule.
- `REQ-007`: Keep every covered instruction file at or below its recorded ceiling; the two files with zero headroom must not grow.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`; every row is `Verified`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/SKILL.md` | Modify: change two citations from `skills/DESIGN.md` to `rules/skill-runtime.md` | Purpose and Path B note cite sections that exist only in the rules file | REQ-001 / AC-1 | Both sections are headings of `rules/skill-runtime.md`, absent from `skills/DESIGN.md`; headroom 12555 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `skills/python-debug-root-cause/workflow.md` | Modify: change one citation; net size must not grow | Toolchain fallback sentence cites the wrong file | REQ-001, REQ-007 / AC-1, AC-6 | Sentence reads "apply `skills/DESIGN.md` Tool availability guard"; ceiling 30767 B, headroom 0 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skill_size.py` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Modify: change the second citation to `rules/skill-runtime.md` | Same paragraph cites two different files for one section | REQ-001 / AC-1 | Paragraph cites `rules/skill-runtime.md` then `skills/DESIGN.md`; headroom 2622 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `prompts/01_issue-to-plan.md` | Modify: retarget the "Out of Scope" pointer | The cited heading does not exist in the issue-to-plan workflow | REQ-002 / AC-2 | Workflow headings contain "Allowed file operations" and no "Out of Scope" (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `prompts/02_plan-to-implementation-procedure.md` | Modify: retarget the "Out of Scope" pointer | Same defect for the plan-to-implementation workflow | REQ-002 / AC-2 | Same finding in that workflow (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `prompts/03_implementation.md` | Modify: retarget the "Out of Scope" pointer | Same defect for the code-implementation workflow | REQ-002 / AC-2 | Same finding in that workflow (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `skills/code-implementation/workflow.md` | Modify: rewrite the Step 7 scope sentence; net size must not grow | Step 7 contradicts the sections cited elsewhere in the same file | REQ-003, REQ-007 / AC-3, AC-6 | Step 0 requires the rules file; Step 7 limits it to two sections while Step 3 cites Plan Amendment Approval Classes; ceiling 41471 B, headroom 0 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skill_size.py` | Verified |
| `rules/workflow-lifecycle.md` | Modify: state that Target Validation, Plan Amendment Approval Classes, and the Correction-and-Recheck Cycle Bound also serve `code-implementation` | Title and intro name two workflows only | REQ-003 / AC-3 | Title "(Shared: issue-to-plan, plan-to-impl-procedure)"; Target Validation states it also applies to `code-implementation`; headroom 9167 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `rules/skill-runtime.md` | Modify: replace the two-skill user list in the intro with a neutral scope statement | Intro lists two skills though more cite its sections | REQ-003 / AC-3 | Intro names `issue-to-plan` and `plan-to-implementation-procedure`; other skills cite its sections (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `tools/check_skills_references.py` | Modify: add the wrong-file-citation rule and update the docstring | The gate checks only that a referenced file exists | REQ-004 / AC-4, AC-5 | Source read in full: `_REF_PATH_RE`, `check_references`, `collect_issues`; size 5612 B, gate 24576 B; imports `tools._docs_consistency_lib` (checked in Step 3) | `tests/tools/test_check_skills_references.py` | Verified |
| `tests/tools/test_check_skills_references.py` | Create: tests for the new rule and the existing dangling-reference rule | The tool has no dedicated test module | REQ-005 / AC-4, AC-5 | `ls tests/tools` shows no such file; pattern file `tests/tools/test_check_skills_heading_cycles.py` (checked in Step 3). New file; directory exists | N/A: companion test of the tool row; exercised by that row's validation | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: update the row of `check_skills_references.py` | The row states only the file-existence check | REQ-006 / AC-7 | One row names the tool; it describes only existing-file resolution (checked in Step 3) | N/A: tool inventory; checked by `tools/check_tool_descriptions_sync.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/DESIGN.md` | Confirms that the cited sections are absent from it | REQ-001 |
| `tools/check_skills_heading_cycles.py` | Provides `split_sections` and `resolve_heading`, reused by the new rule | REQ-004 |
| `tests/tools/test_check_skills_heading_cycles.py` | Test pattern to follow (helper that builds a file map from keyword arguments) | REQ-005 |
| `tools/_docs_consistency_lib.py` | Defines `Issue` and `report_and_exit` used by the tool | REQ-004 |
| `tools/check_skill_size_baseline.txt` | Ceilings of the covered instruction files | REQ-007 |
| `.pre-commit-config.yaml` | The `skills-references` hook runs the tool on changes under `skills/`, `rules/`, `prompts/`, `templates/`, `AGENTS.md`, `routing.md` | REQ-004 |
| `rules/tool-gates.md` | Its gate-table row stays accurate and is not edited (4 B headroom) | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001): no file under `skills/` cites `skills/DESIGN.md` for "Analysis-only phase constraint" or "Tool availability guard"; each cites `rules/skill-runtime.md`.
- AC-2 (REQ-002): each entry prompt's scope pointer names a heading that exists in the cited workflow file.
- AC-3 (REQ-003): `skills/code-implementation/workflow.md`, `rules/workflow-lifecycle.md`, and `rules/skill-runtime.md` state one consistent scope that includes every section the workflow cites.
- AC-4 (REQ-004, REQ-005): `uv run python tools/check_skills_references.py` fails on a reintroduced wrong-file citation and reports `No issues found.` on the corrected tree.
- AC-5 (REQ-004, REQ-005): the rule reports no finding for a phrase that is not a heading of any scanned file, and reports one for a phrase wrapped across a line break.
- AC-6 (REQ-007): `uv run python tools/check_skill_size.py` passes and no ceiling in `tools/check_skill_size_baseline.txt` is raised.
- AC-7 (REQ-006): the `tools/TOOL_DESCRIPTIONS.md` row describes both rules and `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-004`, `REQ-005`: `tests/tools/test_check_skills_references.py` with a true positive (`skills/DESIGN.md` citing a heading of `rules/skill-runtime.md`), a negative (a phrase that is no heading), a wrapped phrase, a same-file citation (no finding), a dangling-path case (existing rule), and a run over the current tree expecting no issues.
- `REQ-001` to `REQ-003`, `REQ-007`: instruction-text edits are checked by `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/check_skill_size.py`; no unit test applies.

## Documentation Impact
N/A: no `docs/*.md` change. The affected documents are instruction files (`skills/`, `rules/`, `prompts/`) and the tool description in `tools/TOOL_DESCRIPTIONS.md`, all listed as target rows.

## Assumptions
- The "Out of Scope" pointers are fixed by retargeting to "Allowed file operations", the smaller of the two options in the Issue; adding a heading to three workflows would grow two files that sit at their ceilings.
- `rules/skill-runtime.md` is stated as a shared runtime-rules file without a list of users, so a later change of users does not make the intro stale.
- `code-implementation` keeps reading `rules/workflow-lifecycle.md` in full at Step 0; reducing that load belongs to the Step 0 load-reduction Plan.
- The rule applies only to the quoted-heading and unquoted-heading forms of `resolve_heading`, not to `Step N` forms, because many files share `Step N` headings.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `code-implementation` should load `rules/skill-runtime.md` at Step 0 (its entry prompt and `SKILL.md` cite its "Out-of-scope paths" section) | An owner statement; the file at ceiling cannot take a new Step 0 line | Leave Step 0 unchanged; the cited section stays reachable by citation; revisit in the Step 0 load-reduction Plan | False |
| UNK-02 | Whether the rule produces a false positive on the whole tree beyond the seven prototype hits | Run results of the final implementation over all scanned files | Run the tool over the tree after the fixes and triage every hit; add a negative test for any false-positive class found | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/SKILL.md` | Modify | Low | 3 | High (96% single author) | not applicable (not rsynced) |
| `skills/python-debug-root-cause/workflow.md` | Modify | Low | 1 | High (96% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low | 3 | High (93% single author) | not applicable (not rsynced) |
| `prompts/01_issue-to-plan.md` | Modify | Low | 1 | High (90% single author) | not applicable (not rsynced) |
| `prompts/02_plan-to-implementation-procedure.md` | Modify | Low | 1 | High (91% single author) | not applicable (not rsynced) |
| `prompts/03_implementation.md` | Modify | Low | 2 | High (90% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium | 30 | High (99% single author) | not applicable (not rsynced) |
| `rules/workflow-lifecycle.md` | Modify | Medium | 2 | High (95% single author) | not applicable (not rsynced) |
| `rules/skill-runtime.md` | Modify | Medium | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skills_references.py` | Modify | Medium | 0 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_skills_references.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 115 | High (100% single author) | not applicable (not rsynced) |

## Design
Path B (more than three files). Analysis recorded in this cycle:
- Architecture: the tool imports `tools._docs_consistency_lib` (`Issue`, `report_and_exit`); the new rule adds an import of `split_sections` and `resolve_heading` from `tools.check_skills_heading_cycles`. That module does not import `check_skills_references` (only its docstring mentions it), so there is no import cycle. `.importlinter` has no contract over `tools/`.
- Dependency graph: the tool is referenced by `.pre-commit-config.yaml` (hook `skills-references`), `tools/_validation_gate_defs.py` (gate), `tests/tools/test_run_validation_gates.py` (gate definition), `rules/tool-gates.md` (row), and `tools/TOOL_DESCRIPTIONS.md` (row). None pins a count of rules, so the new rule needs no change in those files; the `rules/tool-gates.md` row ("verifies every backtick-quoted file reference still resolves") stays true and is not edited because the file has 4 B headroom.
- Rule design: for each backticked reference in a scanned source, take the text after it up to the next reference in the same section, collapse whitespace (so a phrase wrapped across lines matches), and call `resolve_heading` against the cited file; if it does not resolve, call it against every other scanned file and the template files; report an ERROR `wrong-file-citation` only when exactly the unquoted or quoted heading form resolves to a heading of at least 12 characters in another file and the phrase text is absent from the cited file. `Step N` forms are skipped. The message names the phrase, the cited file, and the file that owns the heading.
- Placement: the rule lives in `check_skills_references.py`, as the Issue states, and reuses the sibling parser instead of copying it.
- Predictable fallout check (recorded per `workflow-edge.md`): module size of `tools/check_skills_references.py` 5612 B against the 24576 B gate, planned growth about 2.5 KB, no split needed; skill-size headroom: debug-root-cause 0 B and code-implementation 0 B (both edits must be net zero or smaller), lint-typecheck 2622 B, issue-to-plan `SKILL.md` 12555 B, prompts 14 to 17 KB, `rules/workflow-lifecycle.md` 9167 B, `rules/skill-runtime.md` 16505 B, `rules/tool-gates.md` 4 B (not edited); pinned counts: none found in `tests/` for this tool; tool inventory: no tool added or removed, one description row changed; generated blocks: none affected.
- Persisted schema check: not applicable (no DDL).
- Historical analysis (30 days): `skills/code-implementation/workflow.md` 30 commits, `skills/python-lint-typecheck/workflow.md` 3, `skills/issue-to-plan/SKILL.md` 3, `rules/workflow-lifecycle.md` 2, `rules/skill-runtime.md` 2, `prompts/03_implementation.md` 2, `prompts/02_plan-to-implementation-procedure.md` 1, `prompts/01_issue-to-plan.md` 1, `skills/python-debug-root-cause/workflow.md` 1, `tools/check_skills_references.py` 0. High churn on `skills/code-implementation/workflow.md` means the edit must stay minimal and be rebased on current content.
- Operational dependency inspection: no MCP server, port, or database is touched.
- Validation quality baseline (recorded before the change, Python target `tools/check_skills_references.py`): `radon cc` highest complexity A (4); `vulture --min-confidence 80` no findings; `bandit` no issues. Diff coverage: N/A: `[tool.coverage.run] source` is `scripts`, and no target row is under `scripts/`, so `diff-cover` has no measured lines.
- Edit accounting for the two files at their ceiling: replacing "`skills/DESIGN.md`" with "`rules/skill-runtime.md`" adds 6 bytes, so the debug-root-cause sentence must drop at least 6 bytes elsewhere in the same sentence (for example the clause "and use the fallback", since the table that follows lists the fallback); the Step 7 sentence of `skills/code-implementation/workflow.md` is rewritten to name the third section within the length of the original.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Correct wrong-file citations in the skills**
   - [ ] In `skills/issue-to-plan/SKILL.md`, cite the shared runtime rules file that owns the two sections (REQ-001)
   - [ ] In `skills/python-debug-root-cause/workflow.md`, cite that rules file with a net size of zero or less (REQ-001, REQ-007)
   - [ ] In `skills/python-lint-typecheck/workflow.md`, cite that rules file for the second mention (REQ-001)
2. **Phase 2: Retarget the entry-prompt scope pointers**
   - [ ] In `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, and `prompts/03_implementation.md`, name "Allowed file operations" instead of "Out of Scope" (REQ-002)
3. **Phase 3: Reconcile scope statements**
   - [ ] In `skills/code-implementation/workflow.md`, rewrite the Step 7 scope sentence to name the three cited sections with a net size of zero or less (REQ-003, REQ-007)
   - [ ] In `rules/workflow-lifecycle.md`, state which sections also serve `code-implementation` (REQ-003)
   - [ ] In `rules/skill-runtime.md`, replace the user list in the intro with a neutral scope statement (REQ-003)
4. **Phase 4: Add the check, tests, and tool description**
   - [ ] In `tools/check_skills_references.py`, add the wrong-file-citation rule reusing the sibling parser and update the docstring (REQ-004)
   - [ ] Create `tests/tools/test_check_skills_references.py` (REQ-005)
   - [ ] In `tools/TOOL_DESCRIPTIONS.md`, update the tool row (REQ-006)
5. **Phase 5: Verification** (no deployment: no `scripts/` or `config/` file changes; hand-off to `git-commit-and-sync`)
   - [ ] Run `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/check_skill_size.py`, `tools/check_tool_descriptions_sync.py`, ruff, mypy, bandit on the tool, `uv run pytest tests/tools/test_check_skills_references.py`, and `uv run python tools/run_validation_gates.py` (REQ-004 to REQ-007)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_skills_references.py` | Unit and tree run | `uv run pytest tests/tools/test_check_skills_references.py -v`; `uv run python tools/check_skills_references.py` | New tests pass; the tool reports `No issues found.` |
| `tools/check_skills_references.py` | Static | `uv run ruff format --check tools/check_skills_references.py`; `uv run ruff check tools/check_skills_references.py`; `uv run mypy --no-namespace-packages tools`; `uv run bandit tools/check_skills_references.py -c pyproject.toml` | Clean; no new findings against the recorded baseline |
| `skills/code-implementation/workflow.md`, `skills/python-debug-root-cause/workflow.md` | Size | `uv run python tools/check_skill_size.py --headroom <file>` | Size at or below the recorded ceiling |
| Skills, prompts, rules edits | Consistency | `uv run python tools/check_skills_references.py`; `uv run python tools/check_skills_heading_cycles.py`; `uv run python tools/check_skill_size.py` | No findings |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory | `uv run python tools/check_tool_descriptions_sync.py` | Passes |
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No `Fail` or `Blocked` |

## Risks
- **Risk**: the new rule flags a legitimate citation (false positive) → **Mitigation**: restrict it to the quoted and unquoted heading forms with a 12-character minimum, run it over the whole tree before committing, and add a negative test for each false-positive class found.
- **Risk**: an edit grows `skills/code-implementation/workflow.md` or `skills/python-debug-root-cause/workflow.md` past its ceiling and fails `check_skill_size.py` → **Mitigation**: check `--headroom` before and after each edit; the Plan states the byte accounting and requires a net size of zero or less.
- **Risk**: `skills/code-implementation/workflow.md` has the highest churn of the targets, so a concurrent edit conflicts → **Mitigation**: edit the Step 7 sentence only and re-read the file immediately before the edit.
- **Risk**: importing the sibling checker couples two tools → **Mitigation**: import only the two pure functions, and keep a test that fails if their signatures change.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct wrong-file citations in the skills | Completed | — | 20261202-163810 |  |
| 2 | Retarget the entry-prompt scope pointers | Completed | — | 20261202-163810 |  |
| 3 | Reconcile scope statements | Completed | — | 20261202-163810 |  |
| 4 | Add the check, tests, and tool description | Completed | — | 20261202-163810 |  |
| 5 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-160933_01_skills_issue-to-plan_SKILL.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-160933_02_skills_python-debug-root-cause_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-160933_03_skills_python-lint-typecheck_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-160933_04_prompts_01_issue-to-plan.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160933_05_prompts_02_plan-to-implementation-procedure.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160933_06_prompts_03_implementation.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160933_07_skills_code-implementation_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-160933_08_rules_workflow-lifecycle.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-160933_09_rules_skill-runtime.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-160933_10_tools_check_skills_references.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261202-160933_12_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-154136
- **Evidence revision**: e611c12eb5826cef9b701f29ad33a339dea1fc3b
- **Related target files**: `skills/issue-to-plan/SKILL.md`, `skills/python-debug-root-cause/workflow.md`, `skills/python-lint-typecheck/workflow.md`, `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`, `skills/code-implementation/workflow.md`, `rules/workflow-lifecycle.md`, `rules/skill-runtime.md`, `tools/check_skills_references.py`, `tests/tools/test_check_skills_references.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Background and Required Changes (wrong-file citations) | `skills/issue-to-plan/SKILL.md` | 1 | AC-1 | Validation plan: consistency row | Confirmed by repository evidence |
| REQ-001 | Issue Background and Required Changes (wrong-file citations) | `skills/python-debug-root-cause/workflow.md` | 1 | AC-1, AC-6 | Validation plan: consistency row | Confirmed by repository evidence |
| REQ-007 | Issue Constraints (size ceilings) | `skills/python-debug-root-cause/workflow.md` | 1 | AC-1, AC-6 | Validation plan: size row | Confirmed by repository evidence |
| REQ-001 | Issue Background and Required Changes (wrong-file citations) | `skills/python-lint-typecheck/workflow.md` | 1 | AC-1 | Validation plan: consistency row | Confirmed by repository evidence |
| REQ-002 | Issue Background and Required Changes (Out of Scope pointers) | `prompts/01_issue-to-plan.md` | 2 | AC-2 | Validation plan: consistency row | Confirmed by repository evidence |
| REQ-002 | Issue Background and Required Changes (Out of Scope pointers) | `prompts/02_plan-to-implementation-procedure.md` | 2 | AC-2 | Validation plan: consistency row | Confirmed by repository evidence |
| REQ-002 | Issue Background and Required Changes (Out of Scope pointers) | `prompts/03_implementation.md` | 2 | AC-2 | Validation plan: consistency row | Confirmed by repository evidence |
| REQ-003 | Issue Background and Required Changes (scope statements) | `skills/code-implementation/workflow.md` | 3 | AC-3, AC-6 | Validation plan: consistency and size rows | Confirmed by repository evidence |
| REQ-007 | Issue Constraints (size ceilings) | `skills/code-implementation/workflow.md` | 3 | AC-3, AC-6 | Validation plan: size row | Confirmed by repository evidence |
| REQ-003 | Issue Background and Required Changes (scope statements) | `rules/workflow-lifecycle.md` | 3 | AC-3 | Validation plan: consistency and size rows | Confirmed by repository evidence |
| REQ-003 | Issue Background and Required Changes (scope statements) | `rules/skill-runtime.md` | 3 | AC-3 | Validation plan: consistency and size rows | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (wrong-file rule) and Background (prototype) | `tools/check_skills_references.py` | 4 | AC-4, AC-5 | `tests/tools/test_check_skills_references.py` | Explicit in issue |
| REQ-005 | Issue Required Changes and Testing Expectations | `tests/tools/test_check_skills_references.py` | 4 | AC-4, AC-5 | `tests/tools/test_check_skills_references.py` | Explicit in issue |
| REQ-006 | Issue Documentation Impact (tool row) | `tools/TOOL_DESCRIPTIONS.md` | 4 | AC-7 | Validation plan: inventory row | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-160933 -->
