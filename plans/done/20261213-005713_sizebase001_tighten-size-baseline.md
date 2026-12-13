## Goal
- Tighten the `detect_stale_references.py` row of `tools/check_module_size_tools_baseline.txt` from the recorded 40884 B to the file's measured 40812 B, so the tools size gate no longer grants 72 bytes of unnoticed growth, and decide where the "a shrinking tool's Plan may carry the baseline row" guidance belongs, filing a separate Issue for it as the Issue's Required Changes direct.

## Priority
Low (the Issue's priority)

## Scope
- **In-Scope**: the one `detect_stale_references.py` row of `tools/check_module_size_tools_baseline.txt`; the gate re-run before and after; the decision on the guidance placement with a recommended option; filing one sibling Issue via `tools/generate_workitem.py` recording that decision.
- **Out-of-Scope**: any other baseline row (the gate currently also reports `check_docs_consistency.py` 40574 -> 40565, `check_docs_quality.py` 34267 -> 33789, and `generate_reference_table.py` 53657 -> 53651 as tightenable; those are a separate class of work); the 32768 B limit; editing `templates/plan.md` or any `skills/issue-to-plan/` file in this Plan (the Issue routes that wording to a separate Issue); a `--update-baseline` rewrite of the whole file.
- **Dependencies**: `N/A: none` (the Issue states `N/A: none`; Step 6 found no Plan or Issue this Plan must wait for).

## Background
- `tools/check_module_size.py` measures every `.py` file under a directory against a limit (default 32768 B) and grandfathers existing oversize files through a baseline file of `<relpath>\t<byte size>` rows. Its docstring (lines 11-15) states the baseline contract: "The baseline is a ceiling, not a license": growth past the recorded size fails, "a baselined file that shrank is reported so the baseline can be tightened", and a stale entry fails (confirmed in Step 2).
- The `tools/` instance of the gate runs with `--scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (the `check_module_size_tools` gate in `tools/_validation_gate_defs.py` lines 138-154, which auto-selects on the patterns `tools/*.py` and `tools/check_module_size_tools_baseline.txt` itself), is a pre-commit hook (`check-module-size-tools`, `.pre-commit-config.yaml` line 155), and is a CI `lint` step (`rules/tool-gates.md` row 22: the baseline "only shrinks").
- The stale001 change shrank `tools/detect_stale_references.py` from 40884 B to 40812 B while its Plan listed the baseline file as a read-only reference ("read to measure against it, never edited") and its `REQ-003` said the baseline file `MUST NOT` be edited (`plans/done/20261211-090423_stale001_stale-refs-mutants-noise.md` lines 30, 69; confirmed in Step 2). The ceiling therefore still records 40884 (line 6 of the baseline file, confirmed in Step 2).
- At HEAD `125121392` the gate prints `IMPROVED BASELINE ENTRIES (4) - tighten with --update-baseline:` including `detect_stale_references.py: 40884 B -> 40812 B` and then `OK - no new violations` with exit 0 (measured in Step 2), so the slack is advisory, not enforced.
- Re-measurement at HEAD `6004242a7` on 2026-12-13 (Step 3a adversarial verification) found the row already corrected: commit `ce010ca13` ("chore(tools): correct the detect_stale_references module size baseline row", cites `REQ-001`) changed line 6 in a one-insertion/one-deletion diff, `cat -A` now reads `detect_stale_references.py\t40812`, and `wc -c tools/detect_stale_references.py` reports 40812, so the row equals the file and the 72 B of slack is closed (AC-1 and AC-2 hold, with the commit as the AC-2 diff evidence).
- The same re-measurement re-ran the Plan's validation items at HEAD: the gate prints `IMPROVED BASELINE ENTRIES (3)` (`check_docs_consistency.py` 40574 -> 40565, `check_docs_quality.py` 34267 -> 33789, `generate_reference_table.py` 53657 -> 53651) then `OK - no new violations (7 baselined module(s) at or below their recorded size)`, exit 0; the T-2 mutation check on the copy `/tmp/opencode/tightened_probe.txt` with the row set to 40811 printed `BASELINE REGRESSIONS (1) - split the module: detect_stale_references.py: grew from 40811 B to 40812 B since it was baselined` and exited 1; `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q` reported 144 passed, exit 0 (AC-3 holds).
- Headroom measured at HEAD for the three placements UNK-01 considered: `templates/plan.md` 13207 B of a 20480 B ceiling (7273 B headroom), `rules/tool-gates.md` 20470 B of 20480 B (10 B headroom), and `skills/issue-to-plan/workflow.md` 40003 B of its 40003 B baseline ceiling (0 B headroom), so the workflow placement cannot receive a sentence without a baseline-ceiling change (measured with `uv run python tools/check_skill_size.py --headroom`, 2026-12-13).

## Problem
The recorded ceiling (40884) is 72 B above the file's real size (40812), so 72 bytes of growth would pass the gate unnoticed, defeating the baseline's stated purpose of shrink-only.

## Reason for Change
The Issue records that the gate itself reports the tightening opportunity after every run, and the stale001 Plan's no-edit constraint is exactly the practice gap that left the slack behind; tightening it now costs one row.

## Implementation Intent
Edit the single row in place to the byte size measured immediately before the edit (measured 40812 B at the evidence revision) rather than running `--update-baseline`, because the update path rewrites the whole file and would tighten the three unrelated rows the Issue excludes. Then decide the guidance-placement question with a recommended option and file one sibling Issue for that wording. The decision was taken in the earlier cycle and re-verified at HEAD `6004242a7`: the placement is `templates/plan.md`, not the `issue-to-plan` workflow (see UNK-01).

## Requirements
- `REQ-001`: `tools/check_module_size_tools_baseline.txt` line 6 records `detect_stale_references.py` at the byte size measured with `wc -c` immediately before the edit (40812 at the evidence revision), keeping the `<relpath>\t<byte size>` tab form and the other six rows byte-identical.
- `REQ-002`: `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0, reports `OK - no new violations`, and no longer lists `detect_stale_references.py` among the IMPROVED entries; the three remaining IMPROVED entries (`check_docs_consistency.py`, `check_docs_quality.py`, `generate_reference_table.py`) stay advisory and their rows stay unchanged.
- `REQ-003`: `git diff` over the file shows exactly one changed row.
- `REQ-004`: The guidance-placement decision is recorded in this Plan with the recommended option, and one sibling Issue is filed with `uv run python tools/generate_workitem.py --kind issue` whose filename satisfies `tools/_workitem_slug_rules.py`; no guidance file is edited by this Plan.
- `REQ-005`: `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q` exits 0 after the change (the module's tests use `tmp_path` fixtures and never read the live baseline file; `test_run_validation_gates.py` pins the gate mapping whose pattern already includes the baseline file path).

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on the row at Step 8b: the path
exists, the Reason for Modification states a concrete content change to line 6, the
Repository Evidence row cites `cat -A` row 6 output, `wc -c` 40812, and the gate command
output measured in Step 2, and the row links REQ-001/REQ-002/REQ-003 and AC-1/AC-2
defined in this Plan; no path appears in both tables). Revalidated at HEAD `6004242a7` per `rules/workflow-lifecycle.md` Revalidation: the row's Repository Evidence now records that the change already landed in commit `ce010ca13`, so the row is covered by this cycle's procedure document as a measurement-and-repair step rather than as an outstanding edit.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Modify | Line 6 must record 40812 instead of 40884 so the recorded ceiling matches the file and the 72 B of slack is closed | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | At `125121392`: line 6 read `detect_stale_references.py\t40884` (`cat -A` shows the tab), `wc -c tools/detect_stale_references.py` reported 40812, and the gate printed `IMPROVED BASELINE ENTRIES (4)` naming this row, exit 0 (measured in Step 2). At HEAD `6004242a7`: commit `ce010ca13` applied the one-row edit, line 6 reads `detect_stale_references.py\t40812`, `wc -c` reports 40812, and the gate prints `IMPROVED BASELINE ENTRIES (3)` with `OK - no new violations`, exit 0 (measured in Step 3a) | `tests/tools/test_check_module_size.py` | Verified |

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
| `tools/check_module_size.py` | Its docstring (lines 11-15) is the baseline contract, and `write_baseline` (lines 91-98) plus the `--update-baseline` path (line 159) show why a whole-file rewrite is rejected in favor of a one-row edit | REQ-001, REQ-002 |
| `tools/_validation_gate_defs.py` | The `check_module_size_tools` gate (lines 138-154) auto-selects on the baseline file path itself, so `run_validation_gates.py` re-runs the gate for this edit | REQ-002, REQ-005 |
| `plans/done/20261211-090423_stale001_stale-refs-mutants-noise.md` | Records the 40884 ceiling it forbade editing (lines 30, 69) and the gate commands that passed under it; the slack this Plan closes is the residue of that constraint | REQ-001 |
| `implementations/done/20261211-213915_05_tools_check_skill_size_baseline.txt.md` | The precedent that rejects a `--update-baseline` rewrite tightening unrelated rows ("a separate class of work", lines 30-36) and names this Issue as the same class for the module baseline | REQ-001 |
| `tools/_workitem_slug_rules.py` | The Issue filename slug rule (`ISSUE_SLUG_RE`, four-word cap) that the sibling Issue's generated filename must satisfy | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-002): the gate command exits 0, prints `OK - no new violations`, lists three (not four) IMPROVED entries, and none of them is `detect_stale_references.py`.
- AC-2 (REQ-001, REQ-003): `git diff -- tools/check_module_size_tools_baseline.txt` shows exactly one changed line, and its byte value equals `wc -c tools/detect_stale_references.py` measured at the same moment.
- AC-3 (REQ-005): `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q` exits 0.
- AC-4 (REQ-004): one sibling Issue exists under `issues/` with a `generate_workitem.py`-generated filename, it states the placement decision (recommended: `issue-to-plan` workflow guidance) and its evidence, and `uv run python tools/check_workitem_structure.py` exits 0.

## Tests
No new test module: the change edits a data file read by an existing checker. The existing tests are the regression guard and MUST pass before and after.
- T-1 (REQ-001, REQ-002): the gate before/after comparison (Issue `Testing Expectations`): run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` before (expect the four-entry IMPROVED block, exit 0) and after (expect three entries, exit 0), and inspect `git diff` (expect one changed row).
- T-2 (REQ-005): `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q` exits 0 after the edit.
- Mutation check (Issue `Testing Expectations`, adapted to a data-file change): setting the row to a value 1 B below the file size must make the gate report a regression and exit 1 — validate on a copy (`cp` to `/tmp/opencode/`, `--baseline` the copy), never on the live file.

## Documentation Impact
`docs/*.md`: N/A: no documentation page requires updating. No active document cites the 40884 value (`grep -rn "40884" docs/ rules/ skills/ routing.md tools/TOOL_DESCRIPTIONS.md` matched only archived `plans/done/` records, checked in Step 3), and `rules/tool-gates.md` row 22 states the gate rule without per-file sizes. The guidance wording the Issue raises for the Plan template or the `issue-to-plan` workflow is routed to the sibling Issue (`REQ-004`), not edited here.

## Assumptions
- The row value must equal the byte size measured immediately before the edit; the measured value is 40812 at the evidence revision. Falsifiable: if `tools/detect_stale_references.py` size changes before implementation, the measured value at edit time replaces 40812 and AC-2 pins the row to that measurement.
- A direct one-row edit is required instead of `--update-baseline`: the update path rewrites the whole file sorted by relpath (`tools/check_module_size.py` lines 91-98, 159) and at HEAD would also tighten the three unrelated improved rows, which the Issue's Constraints and Out of Scope exclude. Falsifiable: the `git diff` after a direct edit (AC-2) shows exactly one changed row.
- The three remaining IMPROVED entries stay advisory and do not fail the gate today (measured: the gate exits 0 with the four-entry IMPROVED block). Falsifiable: the after-edit gate run in T-1.
- The row edit itself already landed in commit `ce010ca13`, so no outstanding byte change remains for this row; what remains is the Plan's own verification contract (the same-moment `wc -c` comparison, the before/after gate reading, the diff-scope check, the copy-based mutation check, and the two test modules) and repairing the row if the tool's size drifts again before implementation. The procedure document is therefore scoped to measurement, verification, and conditional repair, not to a fresh edit. Falsifiable: `wc -c tools/detect_stale_references.py` differs from `sed -n '6p' tools/check_module_size_tools_baseline.txt` at implementation time, which turns the conditional repair into a required edit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the "a shrinking tool's Plan may carry the baseline row as a target" sentence belongs in `templates/plan.md`, in the `issue-to-plan` workflow, or nowhere (the Issue states `不明`). The Plan first recommended the `issue-to-plan` workflow guidance; that recommendation is corrected at HEAD `6004242a7` to `templates/plan.md`, because `skills/issue-to-plan/workflow.md` sits at its 40003 B baseline ceiling with 0 B headroom (measured), `rules/tool-gates.md` has 10 B, and only `templates/plan.md` has 7273 B; the template is also the canonical source of the `Implementation Target Files` row rules that the workflow defers to, so the rule must not be stated in both places. Two recorded cycles handled it ad hoc instead (`plans/done/20261211-090423_stale001_stale-refs-mutants-noise.md` forbade the edit; `implementations/done/20261211-213915_05_tools_check_skill_size_baseline.txt.md` rejected the broad rewrite) | No owner decision is recorded in the repository; the placement wording is not yet in any guidance file (`templates/plan.md` and `skills/issue-to-plan/` do not mention baseline tightening) | Resolved for this cycle: the sibling Issue `issues/20261213-001008_planbase001_baseline-row-shrinking-tool.md` already records the `templates/plan.md` recommendation with its evidence and the rejected alternatives, and the owner confirms the wording at that Issue's review | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Modify | Low: read only by `tools/check_module_size.py --baseline`, the `check_module_size_tools` gate (hook `check-module-size-tools` and CI lint step), and `run_validation_gates.py`; no test reads the live file | 37 | High (100% single author) | not applicable (not rsynced) |

## Design
**Path classification.** Path A: one `Implementation Target Files` row (within `SKILL.md` Routing's bound), no new module, no public interface change. The validation quality baseline ran where applicable: no Python target file exists, so the `radon`/`vulture`/`bandit`/`diff-cover` baseline is recorded as `N/A: no Python target` per `workflow.md` "Validation quality analysis"; the Issue's own before/after gate comparison and the two existing test modules replace it. `lint-imports` was not run (no import changes); consumer scan: the file is referenced by `tools/_validation_gate_defs.py`, `rules/tool-gates.md`, and `rules/toolchain-extras.md`, of which only the gate mapping names the path and none records a per-file size, so `not affected: no consumer cites 40884` (grep measured in Step 3). Operational dependency inspection: not applicable — no service, port, database file, or dependency is touched.

**One-row edit vs `--update-baseline`.** `--update-baseline` rewrites the entire baseline from the live scan (`tools/check_module_size.py` `write_baseline`, lines 91-98, and the update path at line 159). At the evidence revision the live scan reports four improved entries, so the rewrite would tighten `check_docs_consistency.py` (40574 -> 40565), `check_docs_quality.py` (34267 -> 33789), and `generate_reference_table.py` (53657 -> 53651) alongside the target row — a broader effect than one row, excluded by the Issue's Constraints and Out of Scope, and the same rejection already recorded in `implementations/done/20261211-213915_05_tools_check_skill_size_baseline.txt.md` for the sibling skill baseline. The implementation therefore edits line 6 in place (exact-text replacement of `detect_stale_references.py\t40884`, tab preserved, no re-sorting needed because the file is already sorted by relpath with no comment lines: seven rows, verified with `cat -A`).

**Row value.** The row is a ceiling, and a value 1 B below the file size fails as a regression, so the value must be the `wc -c` measurement taken immediately before the edit (40812 at the evidence revision). The pre-edit measurement is a written step, so a size change to the tool between freeze and implementation cannot strand the row.

**Gate behavior after the edit.** `tools/_validation_gate_defs.py` lines 138-154 auto-select the `check_module_size_tools` gate for the baseline file path itself, so `uv run python tools/run_validation_gates.py` re-runs it for this diff without being told. After the edit the gate must print `OK - no new violations` with a three-entry IMPROVED block (exit 0); the remaining three entries are tightenable work outside this Plan's scope, recorded here so the residual advisory output is not mistaken for a failure of this change.

**Sibling Issue.** The Issue's Required Changes route the guidance question to a separate Issue when the decision is affirmative. The decision is affirmative and the Issue is already filed: `issues/20261213-001008_planbase001_baseline-row-shrinking-tool.md` (added in commit `828417462`), whose recommended placement is `templates/plan.md` and whose Constraints forbid `rules/tool-gates.md` from receiving the sentence (10 B headroom). This Plan records that placement as its own recommendation (UNK-01) so the two documents do not carry different recommendations; the wording change itself is scoped and reviewed in that Issue's own cycle, and no guidance file is modified here. `uv run python tools/check_workitem_structure.py --file issues/20261213-001008_planbase001_baseline-row-shrinking-tool.md --kind issue` reports No findings.

## Implementation steps
1. **Phase 1: tighten the row and confirm the gate** (row 1)
   - [ ] Run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` and record the before output (four IMPROVED entries, exit 0) (REQ-002).
   - [ ] Measure `wc -c tools/detect_stale_references.py` immediately before the edit and replace line 6 of `tools/check_module_size_tools_baseline.txt` (`detect_stale_references.py\t40884`) with the measured value, keeping the tab (REQ-001).
   - [ ] Re-run the gate and `git diff -- tools/check_module_size_tools_baseline.txt`; confirm the after gate (three IMPROVED entries, exit 0) and exactly one changed row (REQ-002, REQ-003); run the T-2 mutation check on a copy under `/tmp/opencode/`.
2. **Phase 2: file the sibling Issue and run the regression guard** (no target row — a work-item filing action per the Issue's Required Changes)
   - [ ] File the sibling Issue with `uv run python tools/generate_workitem.py --kind issue` recording the UNK-01 decision (recommended: `issue-to-plan` workflow guidance) with its cited evidence, and confirm `uv run python tools/check_workitem_structure.py` exits 0 (REQ-004).
   - [ ] Run `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q`, then `uv run python tools/run_validation_gates.py` for the changed file; no deploy step: `scripts/` and `config/` are not touched, so there is nothing for `skills/deploy/SKILL.md` to sync (REQ-005).

### Release units
N/A: no release unit — each phase passes validation alone: Phase 1 is one data row validated by the gate that reads it, and Phase 2 files a work item that no gate cross-checks against the row.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Gate before/after (Issue `Testing Expectations`) | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` before and after the edit | before: four IMPROVED entries including `detect_stale_references.py: 40884 B -> 40812 B`, exit 0; after: three IMPROVED entries without `detect_stale_references.py`, `OK - no new violations (7 baselined module(s) at or below their recorded size)`, exit 0 |
| `tools/check_module_size_tools_baseline.txt` | Diff scope | `git diff -- tools/check_module_size_tools_baseline.txt` | exactly one changed line, tab form intact, value equals the `wc -c` measurement |
| `tools/check_module_size.py` behavior | Mutation check on a copy | `cp tools/check_module_size_tools_baseline.txt /tmp/opencode/tightened_probe.txt`, set the copy's `detect_stale_references.py` row 1 B below the file size, run `uv run python tools/check_module_size.py --scripts-dir tools --baseline /tmp/opencode/tightened_probe.txt` | the copy reports a size regression for `detect_stale_references.py` and exits 1 (the live file is never edited for the probe) |
| `tests/tools/test_check_module_size.py` and `tests/tools/test_run_validation_gates.py` | Regression | `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q` | exit 0; neither module reads the live baseline file, so the edit cannot break them and a breakage means an unplanned dependency |
| All changed files | Gate | `uv run python tools/run_validation_gates.py` | the `check_module_size_tools` gate is auto-selected for the baseline path and exits 0 |

## Risks
- **Risk**: a `--update-baseline` run rewrites all seven rows and silently tightens the three unrelated improved rows, violating the Issue's Constraints → **Mitigation**: edit line 6 in place (Design: one-row edit); AC-2 requires the diff to show exactly one changed row, and the constraint's verification (inspecting the diff) is a written step.
- **Risk**: `tools/detect_stale_references.py` changes size between this Plan's evidence revision and implementation, stranding a stale row value (too small fails the gate, too large reopens the slack) → **Mitigation**: the value is the `wc -c` measurement taken immediately before the edit (Assumption 1), and AC-2 pins the row to that same-moment measurement.
- **Risk**: a too-small row (even 1 B) makes the gate report a regression and block every later `tools/` edit → **Mitigation**: run the gate after the edit before finishing (AC-1, T-1), and prove the regression mechanism on the `/tmp/opencode/` copy first (T-2 mutation check).
- **Risk**: the residual three-entry IMPROVED advisory block could be mistaken for a failure introduced by this change → **Mitigation**: the Design and Validation plan record that the block existed with four entries before the change (measured at HEAD `125121392`) and remains advisory (exit 0); the other three tightenings are recorded as out-of-scope work.
- **Risk**: filing the sibling Issue without the owner's confirmation of the placement choice could bake in an unapproved policy direction → **Mitigation**: the filed Issue states the choice as the recommended option with its evidence and the rejected alternatives (Plan template, no change), keeping the decision itself reviewable in that Issue's cycle (UNK-01).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tighten `tools/check_module_size_tools_baseline.txt` line 6 with before/after gate runs, diff check, and the copy-based mutation check | Completed | — | 20261213-170221 | REQ-001, REQ-002, REQ-003 |
| 2 | File the sibling Issue for the guidance placement (recommended: `issue-to-plan` workflow) and run the regression guard | Pending | — | — | REQ-004, REQ-005 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-115059_01_tools_check_module_size_tools_baseline.txt.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261211-104232_sizebase001_tighten-size-baseline.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-005713
- **Evidence revision**: 6004242a70b5a2da7efcf5079bafaea50b31eaca
  Recorded by `uv run python tools/check_evidence_freshness.py record` after the Step 3a re-measurement; the Step 2 evidence was verified at `125121392ae92ef92cdf703df6b444bee538a9e2`.
- **Related target files**: `tools/check_module_size_tools_baseline.txt` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` ("Set the `detect_stale_references.py` row to its current size (40812)"); baseline row 6 and `wc -c` 40812 measured in Step 2 | `tools/check_module_size_tools_baseline.txt` | 1 | AC-2 | T-1; Validation plan rows 1, 2 | Confirmed by repository evidence |
| REQ-002 | Issue `Acceptance Criteria` (gate passes); gate output `IMPROVED BASELINE ENTRIES (4)` at HEAD `125121392` measured in Step 2 | `tools/check_module_size_tools_baseline.txt` | 1 | AC-1 | T-1, T-2 mutation check; Validation plan rows 1, 3, 5 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` ("Only the one row changes") and `Acceptance Criteria` ("`git diff` shows one changed row") | `tools/check_module_size_tools_baseline.txt` | 1 | AC-2 | Validation plan row 2 | Explicit in issue |
| REQ-004 | Issue `Required Changes` ("Decide whether `templates/plan.md` or the issue-to-plan workflow should mention the baseline row ... and file a separate Issue if so") and `Unresolved Questions` (`不明`) | N/A: work-item filing action, not a file target row | 2 | AC-4 | `check_workitem_structure.py` run (Implementation steps Phase 2) | Explicit in issue |
| REQ-005 | Issue `Testing Expectations` (gate before/after and diff inspection); `tests/tools/test_check_module_size.py` fixtures use `tmp_path` (verified in Step 3) | N/A: regression guard on existing tests, no file edited | 2 | AC-3 | T-2; Validation plan row 4 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-115059 -->
