## Goal
- Give the local full-suite run one canonical command in `rules/toolchain.md` section 6 (the filtered selection the cycle tools already use) with its output handling next to it, let `skills/python-test-and-fix/workflow.md` refer to it instead of repeating the selection, and replace the "size was not measured" sentence with the measured figures.

## Priority
Medium

## Scope
- **In-Scope**: `rules/toolchain.md` section 6 (the full-suite command line, the cycle-scope paragraph that names the two filters, and one new output-handling sentence); `skills/python-test-and-fix/workflow.md` Step 10 (the full-run sentence and the "not measured" clause)
- **Out-of-Scope**: the CI description at `rules/toolchain.md` section 7 (the Issue records it as unchanged); the "wider suite" spelling `"-m \"not integration and not production_paths_allowed\""` in `skills/python-implementation/` and `skills/python-debug-root-cause/` (a different, serial selection, not the full-suite command); changing which tests carry `integration` or `production_paths_allowed`; `addopts` or xdist options; `pyproject.toml` pytest options; test speed-ups (issues `testdur001` and `testwait001` carry them)
- **Dependencies**: Related Plan `testdur001` (compatible overlap on `rules/toolchain.md`, judged in Design: it edits the "Which test tool to use" table, this Plan the command block and cycle-scope paragraph; sequencing only, no dependency)

## Background
- Fact: `rules/toolchain.md:121` is `uv run pytest -n logical -m "not repo_scan" -v       # full suite (parallel)`; section 7 coverage (`:161`) and `skills/python-test-and-fix/workflow.md` Step 10 use `-m "not integration and not production_paths_allowed and not repo_scan"`. The Issue's three-place / two-selection description holds verbatim at HEAD `6177a79e2`.
- Fact: `tools/select_cycle_tests.py` builds `MARKER_FILTER = "not integration and not production_paths_allowed and not repo_scan"` (`:61`) and delegates `pytest tests/ -n logical -m MARKER_FILTER` (`:152`); its docstring already calls this "the documented filtered full suite of rules/toolchain.md section 6" (`:21`), which is only true today of the section 7 command — the inconsistency the Issue describes.
- Step 3 verification (2026-12-21, this 4-CPU host): `pytest --collect-only -q` collects 20369 tests; the filtered selection collects 20214 (155 deselected). The Issue's 2026-12-20 figures (8 logical CPUs: 20156 of 20308, 114 deselected, wall 179 s, summed 897 s) still stand as its measurement date/host; counts have drifted upward since.
- Fact: `tools/compare_test_baseline.py` takes a JUnit XML path and prints verdicts against the known-failure baseline; grep for any marker filter in it returns nothing, so it assumes no selection — the Issue's Unknown resolves to "no assumption".
- Search record (the Issue's AI Implementation Instruction): the filtered string appears in `rules/toolchain.md:121` (as the `-v` full-suite line's absence), `:131-133` (the cycle-scope paragraph), `:161` (coverage command), `skills/code-implementation/workflow-edge.md:127`, `skills/python-test-and-fix/workflow-edge.md:22` (both explain the tool's shared filter, already reference-form), and `skills/python-test-and-fix/workflow.md` Step 10 (the duplicate local command this Plan replaces). The `-m "not integration and not production_paths_allowed"` (no `repo_scan` term) spellings in `skills/python-implementation/workflow.md:334,344,350,385-387` and `skills/python-debug-root-cause/workflow.md:202,505,571,575,633` are the serial "wider suite" for iteration, a different construct; unchanged.
- Size record (the Issue's Constraint): `check_skill_size.py --headroom` reports `rules/toolchain.md` 17303 B, ceiling 20480 B, headroom 3177 B; `skills/python-test-and-fix/workflow.md` 27655 B, ceiling 27655 B, headroom 0 B (the file sits exactly at its baseline row, so its edit must be net-neutral or shorter).

## Problem
Two local selections are both called "the full suite", the section 6 one is verbose with no output handling, and the skill still says the suite size was never measured. An executor following `rules/toolchain.md:121` runs 155 tests the baseline and selection tools exclude, and can dump a multi-megabyte stream into its context.

## Reason for Change
Ambiguity here costs either a different test set or a very large output in the context window; the fix is wording in two instruction files.

## Implementation Intent
Rewrite the section 6 full-suite line as `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` (no `-v`), with the redirect-and-read-the-summary instruction next to it; fix the cycle-scope paragraph so it no longer contrasts a "repo_scan-only line above"; in the skill, replace the repeated command with a reference to section 6 and the "not measured" clause with the measured figures and their host dependence.

## Requirements
- `REQ-001`: `rules/toolchain.md` section 6 carries exactly one local full-suite command: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"`, without `-v`; its selection string is identical to `tools/select_cycle_tests.py` `MARKER_FILTER` (`:61`). Decision recorded: the local full suite excludes the `integration` and `production_paths_allowed` tests (the filtered selection the trace database, the selection tool, and the coverage run already share); CI remains the place that runs everything.
- `REQ-002`: An output-handling sentence sits next to the command in section 6: run it with the output redirected to a file outside the repository (`mktemp -d`) and read only the summary line and the `FAIL`/`ERROR` lines.
- `REQ-003`: The cycle-scope paragraph of section 6 no longer contrasts "the `repo_scan`-only line above" (the line it contrasts no longer exists); the `repo_scan` marker paragraph and its local-rerun guidance are kept unchanged (the Issue's "do not weaken the repo_scan note").
- `REQ-004`: `skills/python-test-and-fix/workflow.md` Step 10 names `rules/toolchain.md` section 6 for the command instead of repeating the selection, keeps the redirect instruction and the `-m integration` opt-in sentence, and its "the suite is large; its size was not measured when this was written" clause is replaced by the measured figures with date and host (2026-12-20 run, 8 logical CPUs: 20156 of 20308 collected, 179 s wall, 897 s summed) plus the statement that all three depend on the host.
- `REQ-005`: The CI sentence stays (section 7, boundary: CI runs everything); the section 7 coverage command itself is not changed by this Plan (it is the coverage run, a different purpose with the same filter).
- `REQ-006`: Size ceilings hold after the edits: `rules/toolchain.md` at or under 20480 B; `skills/python-test-and-fix/workflow.md` at or under its 27655 B baseline row (headroom 0 today, so the edit is net-neutral or shorter — replacing the 99-character command text with a reference pays for the figures sentence).
- `REQ-007`: On the day of the implementation edit, the figures are re-verified (collect-only counts on the edit host; wall time by a filtered background full run) and the sentence quotes the re-verified numbers (the Issue's AI Implementation Instruction).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify section 6: rewrite the full-suite command line (`:121`), add the output-handling sentence, and correct the filter contrast in the cycle-scope paragraph (`:131-133`) | Two local selections and a verbose command with no output handling both live in this block | REQ-001, REQ-002, REQ-003, REQ-006; AC-001..AC-003, AC-005 | Line `:121` and paragraph `:131-133` quoted in Background; 17303 B vs 20480 B ceiling (checked in Step 3) | `uv run python tools/check_skills_references.py`, `check_skill_size.py --headroom` | Verified |
| `skills/python-test-and-fix/workflow.md` | Modify Step 10: replace the repeated full-suite command with a reference to `rules/toolchain.md` section 6 and the "not measured" clause with measured figures | The duplicate selection and the stale "not measured" sentence are in this paragraph | REQ-004, REQ-006, REQ-007; AC-004, AC-005 | Step 10 paragraph quoted in Background; 27655 B at its 27655 B baseline row, headroom 0 (checked in Step 3) | `uv run python tools/check_skills_references.py`, `check_skill_size.py --headroom` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/select_cycle_tests.py` | `MARKER_FILTER` (`:61`) and the delegated argv (`:152`) define the canonical selection string the new command must match character-for-character | REQ-001 |
| `rules/toolchain.md` | Section 7 (`:161`, `:168`): the coverage command and CI sentence that must remain unchanged | REQ-005 |
| `skills/code-implementation/workflow-edge.md`, `skills/python-test-and-fix/workflow-edge.md` | Their filter sentences (`:127`, `:22`) already reference the section; re-read to confirm they stay true after the rewrite (expected: unchanged) | REQ-003 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-005): a search of `rules/` and `skills/` for the local full-suite command finds the one section 6 command plus reference sentences (workflow-edge filter explanations, skill reference) and no second spelled-out command; the section 7 coverage line and the CI sentence are byte-identical to before.
- `AC-002` (REQ-001): the selection string in the new command equals `tools/select_cycle_tests.py` `MARKER_FILTER` (string comparison in the verification step).
- `AC-003` (REQ-002, REQ-003): the output-handling sentence is adjacent to the command; the `repo_scan` paragraph text is unchanged.
- `AC-004` (REQ-004, REQ-007): the strings "was not measured" and "expect a long run" are gone from the skill; the figures sentence names the collection counts, wall time, summed time, measurement date, host, and host dependence, with the numbers re-verified on the edit day.
- `AC-005` (REQ-006): `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/python-test-and-fix/workflow.md` exits `0` with both files at or under their ceilings; `uv run python tools/check_skills_references.py` and `uv run python tools/run_validation_gates.py` (fast) exit `0`.

## Tests
- No code tests: the change is instruction text. Verification is the gate set from the Issue's Testing Expectations plus the search and equality checks in Acceptance Criteria.
- Measurement (REQ-007): `uv run pytest --collect-only -q` and the same with the filter on the edit host; one filtered full-suite run in the background with output redirected (`mktemp -d`) to re-measure wall time, reading only the summary and `FAIL`/`ERROR` lines (exercising the new instruction itself).
- `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/python-test-and-fix/workflow.md`, `uv run python tools/check_skills_references.py`, `uv run python tools/run_validation_gates.py` (fast).

## Documentation Impact
`rules/toolchain.md` and `skills/python-test-and-fix/workflow.md`: state the intent (one selection for local full runs), the boundary (CI runs everything), and the output rule (redirect, read summary and failure lines). No `docs/*.md` change (search in Step 3 found no docs file spelling the command).

## Assumptions
- The maintainer decision on the Issue's Unknown (whether the local full suite includes integration tests) follows the source memo's owner-recommended-option instruction: exclude them (the filtered selection the tools and the coverage run already share; the Issue's own Implementation Intent).
- The section 7 coverage command counts as the coverage run, not a second "full-suite command", so AC-001 treats it as unchanged rather than a duplicate.
- `skills/python-test-and-fix/workflow.md` at headroom 0 can absorb the figures sentence because the reference replaces a longer spelled-out command; if the net text still grows, the sentence is shortened in place (no baseline raise: `check_skill_size.py` keeps baselines shrinking).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/compare_test_baseline.py` assumes the filtered selection | None remaining | Resolved in Step 3: it reads a JUnit path and names no marker filter; it assumes nothing about selection | False |
| UNK-02 | Whether summed test time is worth recording next to wall time | None | Resolved by decision: record both (wall time alone hides that a 4-worker host multiplies per-test waits; the summed figure explains the host dependence). Recorded in REQ-004 | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Medium: every validation cycle reads section 6 | 14 | High (98% single author) | not applicable (not rsynced) |
| `skills/python-test-and-fix/workflow.md` | Modify | Medium: the test workflow every test cycle reads | 3 | High (94% single author) | not applicable (not rsynced) |

## Design
Path A classification: two target rows, both verified by direct reading and the Step 3 measurement in Background.

- Canonical command text: exactly `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` — the `tests/` path and option order match `tools/select_cycle_tests.py:152` so the "documented filtered full suite" claim in the tool docstring (`:21`) becomes literally true. Keeping `-n logical` preserves the parallel-host rationale paragraph unchanged.
- Cycle-scope paragraph fix: the sentence "which is the filter of the section 7 coverage command and not the `repo_scan`-only line above" becomes a reference to "the full-suite command above" (same filter everywhere in section 6); the rest of the paragraph, the escalation table reference, and the `repo_scan` paragraph stay byte-identical (REQ-003).
- Skill reference wording: "Run the repository's full suite once ... — run the section 6 filtered full-suite command of `rules/toolchain.md` — ...; run `-m integration` too only when ..." keeps the tool-selection sentence and the redirect sentence, deletes the spelled-out command, and swaps the parenthetical "not measured" clause for the figures. Headroom 0 is paid by the deleted command text (~99 B) minus the figures sentence; the net must be ≤ 0 (REQ-006, Assumption 3).
- Figures wording in the skill: "The suite is large: measured 2026-12-20 on an 8-logical-CPU host it collected 20156 tests and took 179 s wall (897 s summed test time); all three figures depend on the host and on the archive size." The implementation step (REQ-007) replaces these numbers with the edit-day re-measurement (Step 3 collected 20214/20369, 155 deselected, on this 4-CPU host, 2026-12-21).
- Overlap judgment (Step 8b, pre-recorded): the archived Plan testdur001 (`plans/done/20261220-194523_testdur001_serial-test-duration-measurement.md`) also edits `rules/toolchain.md`. Compatible: it adds a duration row to the "Which test tool to use" table (`:148-156` area) and a caveat; this Plan edits the fenced command block (`:118-127`) and the cycle-scope paragraph (`:131-141`). No sentence is touched by both; implementation order is free.
- Predictable fallout check (Step 3): pinned counts — none pin instruction-file text; the `tools/select_cycle_tests.py` docstring sentence (`:21`) becomes accurate with no edit; the two workflow-edge filter sentences stay true (Reference Files); `check_docs_cross_references`/`check_skills_references` see the new reference string `rules/toolchain.md` section 6, already the pattern used by the skill sentence at Step 10 today; generated blocks `not affected`; tool inventory `not affected`.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`).

## Implementation steps
1. **Phase 1: Canonical command in the rule**
   - [ ] Rewrite the section 6 full-suite line to the canonical filtered command (no `-v`) and add the output-handling sentence; correct the cycle-scope paragraph contrast (`REQ-001`, `REQ-002`, `REQ-003`; File Path `rules/toolchain.md`)
   - [ ] Confirm the selection string equals `tools/select_cycle_tests.py` `MARKER_FILTER` and the section 7 / CI text is unchanged (`AC-001`, `AC-002`; verification)
2. **Phase 2: Skill reference and figures**
   - [ ] Replace the repeated command in Step 10 with the section 6 reference, replace the "not measured" clause with the figures sentence, and shorten the sentence if the file grew past 27655 B (`REQ-004`, `REQ-006`; File Path `skills/python-test-and-fix/workflow.md`)
3. **Phase 3: Re-measurement and verification**
   - [ ] Re-verify the figures on the edit day (collect-only counts; one filtered full-suite background run with redirected output) and set the skill's numbers to the re-verified values (`REQ-007`, `AC-004`; File Path `skills/python-test-and-fix/workflow.md`)
   - [ ] Run the search checks (`AC-001`, `AC-003`), `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/python-test-and-fix/workflow.md`, `uv run python tools/check_skills_references.py`, and `uv run python tools/run_validation_gates.py` (fast) (`AC-005`; verification)
   - N/A deploy step: `deploy/deploy.sh` syncs `scripts/`, `tests/`, and `docs/` only (`skills/deploy/SKILL.md` table); no target file of this Plan is rsynced.

### Release units
N/A: no release unit (each phase validates alone: Phase 1 by the equality and unchanged-text checks, Phase 2 by the headroom check, Phase 3 by the gates)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `rules/toolchain.md` | Search and equality checks | whole-word search for `not repo_scan" -v` (gone) and for the filtered command; string comparison against `MARKER_FILTER` | One local full-suite command; identical filter; section 7 and CI sentences unchanged |
| `skills/python-test-and-fix/workflow.md` | Text checks | `grep -n "was not measured\|expect a long run" skills/python-test-and-fix/workflow.md`; grep the figures sentence | grep empty; figures sentence names date, host, and host dependence |
| Both files | Size gate | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/python-test-and-fix/workflow.md` | Exit `0`; skill file at or under 27655 B |
| Both files | Reference gate | `uv run python tools/check_skills_references.py` | Exit `0` |
| Whole repository | Fast gate | `uv run python tools/run_validation_gates.py` | Same selections and `Pass` as the pre-change run |
| Suite figures | Measurement | `uv run pytest --collect-only -q` (both filters); one filtered full run with `mktemp -d` redirection | Collection counts and wall time recorded in the skill sentence match the edit-day run |

## Risks
- **Risk**: excluding integration tests from the documented local full suite hides real-subprocess failures locally → **Mitigation**: the skill keeps the `run -m integration too when the change touches code those tests cover` sentence, CI runs everything, and `tools/run_validation_gates.py --full --ci-parity` remains the opt-in unfiltered run (section 7, unchanged).
- **Risk**: the skill file at headroom 0 grows on the figures sentence → **Mitigation**: the deleted command text pays for it (REQ-006 and Assumption 3); the headroom check runs in Phase 3 and a too-long sentence is shortened in place.
- **Risk**: re-measured figures differ between hosts and the recorded sentence reads as a promise → **Mitigation**: the sentence names date, host, and explicit host dependence (REQ-004), matching the existing `:168` style ("host-dependent").

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Canonical command in the rule (command + output sentence + paragraph fix) | Completed | — | 20261222-075609 |  |
| 2 | Skill reference and figures (Step 10 wording) | Completed | — | 20261222-075609 |  |
| 3 | Re-measurement and verification (edit-day figures + gates) | Completed | — | 20261222-075609 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-120057_01_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-120057_02_skills_python-test-and-fix_workflow.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-124946_fullsuite001_one-full-suite-command.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-081001
- **Evidence revision**: d4342e9ef66f3438c5341c3709ede1b2fae4ee49
- **Related target files**: `rules/toolchain.md`, `skills/python-test-and-fix/workflow.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (single command, remove -v; decision recorded) and Summary | `rules/toolchain.md` | 1 | AC-001, AC-002, AC-003, AC-005 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes and Implementation Intent (output handling next to the command) | `rules/toolchain.md` | 1 | AC-001, AC-002, AC-003, AC-005 | N/A | Explicit in issue |
| REQ-003 | Issue Required Changes and AI Implementation Instruction (do not weaken the repo_scan note) | `rules/toolchain.md` | 1 | AC-001, AC-002, AC-003, AC-005 | N/A | Explicit in issue |
| REQ-006 | Issue Constraints (skill and rule size ceilings, headroom recorded) | `rules/toolchain.md` | 1 | AC-001, AC-002, AC-003, AC-005 | N/A | Explicit in issue |
| REQ-004 | Issue Required Changes (skill reference; measured figures replace 'not measured') | `skills/python-test-and-fix/workflow.md` | 2, 3 | AC-004, AC-005 | N/A | Explicit in issue |
| REQ-006 | Issue Constraints (skill and rule size ceilings, headroom recorded) | `skills/python-test-and-fix/workflow.md` | 2, 3 | AC-004, AC-005 | N/A | Explicit in issue |
| REQ-007 | Issue AI Implementation Instruction (verify the measured numbers again on the day of the edit) | `skills/python-test-and-fix/workflow.md` | 2, 3 | AC-004, AC-005 | N/A | Explicit in issue |
| REQ-005 | Issue Required Changes and Constraints (CI description unchanged) | N/A: verification only, no file row | 1 | AC-001 | Unchanged-text check on the section 7 and CI sentences | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-120057 -->
