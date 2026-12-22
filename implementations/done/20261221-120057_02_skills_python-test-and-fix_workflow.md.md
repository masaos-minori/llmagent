## Goal

- Replace the spelled-out full-suite command in Step 10 of `skills/python-test-and-fix/workflow.md` with a reference to the canonical `rules/toolchain.md` section 6 command, and replace the "not measured" clause with host-dependent measured figures re-verified on the edit day (Plan REQ-004, REQ-006, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the Step 10 paragraph (`skills/python-test-and-fix/workflow.md:296-305` area) spells out "The full run is `uv run pytest -n logical -m \"not integration and not production_paths_allowed and not repo_scan\"` (the suite is large; its size was not measured when this was written, so expect a long run)"; the redirect sentence (`mktemp -d`, read only the summary and `FAIL`/`ERROR` lines) and the `-m integration` opt-in sentence already sit in the same paragraph and stay (Plan REQ-004).
- Verified size: the file is 27655 B, exactly at its baseline ceiling (headroom 0, `check_skill_size.py --headroom` re-run this cycle), so the edit must be net-neutral or shorter (REQ-006).
- Measurement at this cycle's HEAD (2026-12-21, same 4-logical-CPU host as the Plan's Step 3): `pytest --collect-only -q` collects 20366 tests; the filtered selection collects 20211 (155 deselected). The Plan's Background figures are 20156 of 20308 collected, 179 s wall, 897 s summed, measured 2026-12-20 on an 8-logical-CPU host.
- The rule row document lands the canonical section 6 command; this document references it (Plan step order: Phase 2 after Phase 1).

## Design decisions

- Reference wording follows the Plan Design shape: the full run is "the section 6 filtered full-suite command of `rules/toolchain.md`", keeping the surrounding sentences (tool-selection sentence, redirect sentence, `-m integration` opt-in, pass/fail count recording) byte-identical (REQ-004).
- Figures sentence names collection counts, wall time, summed test time, measurement date, host, and explicit host dependence; the numbers are the edit-day re-measurement (REQ-007), replacing the Plan's older 2026-12-20 figures.
- Headroom 0 is paid by the deleted spelled-out command text (~90 B) minus the figures sentence; if the net still grows, the sentence is shortened in place — no baseline raise (Plan Assumptions 3).

## Alternatives considered

- Keeping the command spelled out in the skill with a comment that section 6 matches it: rejected — the Plan's Problem is the duplicate selection text; a reference is the only wording that cannot drift (Plan Goal).

## Implementation
### Target file
`skills/python-test-and-fix/workflow.md`

### Procedure
1. In the Step 10 paragraph, delete the spelled-out command "The full run is `uv run pytest -n logical -m ...`" and name the section 6 filtered full-suite command of `rules/toolchain.md` instead (REQ-004; run after the rule row document lands its Phase 1 edit).
2. Re-measure on the edit day (REQ-007, Plan Tests): `uv run pytest --collect-only -q` and the same with the filter (this cycle: 20366 collected, 20211 filtered, 155 deselected); one filtered full-suite run in the background with output redirected (`mktemp -d`), reading only the summary and `FAIL`/`ERROR` lines, for wall time (and summed test time from the summary).
3. Replace the clause "the suite is large; its size was not measured when this was written, so expect a long run" with the figures sentence quoting the re-verified numbers, the measurement date, the host's logical-CPU count, and host dependence (REQ-004, REQ-007, AC-004).
4. Run `uv run python tools/check_skill_size.py --headroom skills/python-test-and-fix/workflow.md`; if the file exceeds 27655 B, shorten the figures sentence in place until it fits (REQ-006).
5. Verify AC-004 strings are gone (`was not measured`, `expect a long run`) and run `uv run python tools/check_skills_references.py` and `uv run python tools/run_validation_gates.py` (fast) (AC-005).

### Method
- Only the Step 10 paragraph changes in this file; the pytest-xdist table row, the Step 11 coverage sentence, and the concurrency-check paragraph stay byte-identical.
- The redirect sentence already present is kept, so REQ-002's rule-side sentence and this skill-side sentence describe the same handling in reference style without duplication drift.

### Details
- The summary line of a filtered xdist run also yields summed per-test durations; record both wall and summed figures per Plan Unknowns resolution (UNK-02).
- Keep the existing style of naming host dependence, matching `rules/toolchain.md`'s "host-dependent" phrasing near its `:168`.

## Compatibility considerations

- `check_skills_references.py` must resolve the new reference string to `rules/toolchain.md` section 6 — the pattern the paragraph already uses today (Plan Design fallout check).
- The two workflow-edge filter sentences remain reference-form and stay true (Plan Reference Files).
- The file sits at its baseline ceiling; the size gate runs before completion (REQ-006).

## Security considerations

- N/A: instruction text in a skill workflow file; the measurement runs are read-only test collections.

## Rollback considerations

- `git revert` of the implementing commit restores the spelled-out command and the old clause.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `skills/python-test-and-fix/workflow.md` | Text checks | `grep -n "was not measured\|expect a long run" skills/python-test-and-fix/workflow.md`; read the figures sentence | grep empty; figures sentence names date, host, host dependence (AC-004) |
| `skills/python-test-and-fix/workflow.md` | Size gate | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/python-test-and-fix/workflow.md` | Exit 0, file at or under 27655 B (AC-005) |
| Suite figures | Measurement | collect-only both filters; one filtered background full run with `mktemp -d` redirection | Skill numbers equal the edit-day run (REQ-007) |
| Both files | Reference + fast gates | `uv run python tools/check_skills_references.py`; `uv run python tools/run_validation_gates.py` (fast) | Exit 0 each (AC-005) |

## Completion criteria

- Step 10 names section 6 instead of spelling a command, the strings "was not measured" and "expect a long run" are gone, the figures sentence carries edit-day re-verified numbers with host dependence named, and the size/reference/fast gates pass (Plan AC-004, AC-005 for this file).

## Out of Scope

- The rule-side command and output sentence (rule row document). The `-m "not integration and not production_paths_allowed"` serial "wider suite" spellings in other skills (Plan Out-of-Scope: a different construct). Changing which tests carry markers, addopts, or test speed-ups (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-075000 | 20261222-075700 | Files: skills/python-test-and-fix/workflow.md; 3a: claims verified (Step 10 paragraph at 300-305, spelled-out command and 'was not measured' clause present; 27655 B at ceiling, headroom 0) Step 10 paragraph now references the section 6 command; figures sentence: 20459 collected, 20304 filtered, 308 s wall, 1089 s summed (junit xml), measured 2026-12-22 on 4-logical-CPU host, host-dependent named |
| 2 | Add or update tests per Validation plan | N/A | — | — | Docs-only row; no test changes (no test row in the Validation plan) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-075730 | edit-day measurement: collect-only 20459 total, 20304 filtered (155 deselected); batch end-of-batch filtered full suite Pass: 20303 passed, 1 skipped in 308 s, junit summed 1089 s; rg: 'was not measured'/'expect a long run' gone; check_skill_size Pass (27652 B, net -3); check_skills_references Pass; run_validation_gates fast: no Fail |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The target file is the documentation itself (Step 1) |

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
- **Requirement ID**: REQ-004 (skill reference and figures), REQ-006 (size ceiling at headroom 0), REQ-007 (edit-day re-verification)
- **Source issue**: issues/20261220-124946_fullsuite001_one-full-suite-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-081001_fullsuite001_one-full-suite-command.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-120057
- **Related target files**: `skills/python-test-and-fix/workflow.md`
