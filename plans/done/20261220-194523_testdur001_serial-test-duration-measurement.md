## Goal
- Record a serial, scoped per-test duration measurement (`-n 0 --durations=N`) in the "Which test tool to use" table of `rules/toolchain.md` with a caveat that parallel-run JUnit times are not per-test costs, so a later test-time shortening effort starts from correct data.

## Priority
Low

## Scope
- **In-Scope**: one decision record (documented command vs new tool); one new row plus the parallel-time caveat in `rules/toolchain.md` "Which test tool to use"; verification via the reference checks and gates.
- **Out-of-Scope**: shortening any test (the sibling Issue `testwait001`); changing xdist options, `addopts`, or collection time; adding duration data to `tools/compare_test_baseline.py`; adding performance guidance to `skills/python-test-and-fix/` (search in Step 3 found no existing performance-guidance place there; the `rules/toolchain.md` row is the guidance location).
- **Dependencies**: Related: the sibling Issue `testwait001` (sequencing only: it uses this measurement as its evidence base, but this Plan does not wait for it; the Issue states it does not depend on this Issue being finished).

## Background
- A test-execution-time review (2026-12-20) ranked slow tests from the JUnit XML of a parallel default-selection run (`-n logical`, 8 logical CPUs, 179 s wall, 897 s summed test time); its slowest entries were 17 s, 16 s and 12 s.
- The Issue records that the same tests took under 1 s run alone, naming `tests/tools/test_manage_workitem_stage.py::test_commit_and_stage_only_are_mutually_exclusive` (12.1 s in the parallel run). Re-measured this cycle: 0.35 s pytest-reported when run alone (checked in Step 3).
- The genuinely slow serial tests are in `tests/deploy` and `tests/eventbus/test_eventbus_subscribe_transition.py`. Re-measured this cycle: `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=5 -q` -> 70 passed in 49.82 s, top call durations 4.51 s / 3.70 s / 3.58 s (checked in Step 3).
- `rules/toolchain.md` "Which test tool to use" (section 6, table at `:148`-`:156`) has rows for scope, coverage, baseline comparison, isolation and ref runs, but none for duration; `rg "durations" tools/ skills/ rules/` returns no matches (checked in Step 3).

## Problem
- The already-produced JUnit XML of the full parallel run (`tools/compare_test_baseline.py`'s input) points a slow-test search at the wrong tests, because parallel per-test times include worker contention; a shortening effort based on it wastes work.

## Reason for Change
- Test time is a recurring review axis; the wrong-data trap was hit once in the 2026-12-20 review and costs a wasted change each time it recurs.

## Implementation Intent
- Documentation first: one row in the "Which test tool to use" table plus a short caveat note; a new `tools/` script only if a plain command is not enough. This Plan records the decision as a documented command (see Design).

## Requirements
- `REQ-001`: Add a serial duration-measurement row to the "Which test tool to use" table of `rules/toolchain.md` naming the command, when to use it, its runtime cost, and its scope limit (a directory or file set per run, never the whole suite serially).
- `REQ-002`: State in `rules/toolchain.md` that per-test times from a parallel run include worker contention and must not be used to select slow tests.
- `REQ-003`: Decide between a documented command and a new tool with a recorded reason, and realize the decision in the table row.
- `REQ-004`: Pass the reference checks (`tools/check_skills_references.py`, `tools/check_tool_descriptions_sync.py`, `tools/run_validation_gates.py`) with no `check_skill_size` regression (headroom 3177 B recorded in Risks).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify the "Which test tool to use" table and its surrounding note area | The table has no duration row and no parallel-time caveat; add one row (command, when to use, runtime cost) and the caveat sentence | REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-3 | Section "#### Which test tool to use" at `:148` with rows `:152`-`:156`, no duration row; `rg "durations" tools/ skills/ rules/` no matches; `check_skill_size.py --headroom` reports 17303 B, ceiling 20480 B (checked in Step 3) | `uv run python tools/check_skills_references.py`, `uv run python tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/compare_test_baseline.py` | The caveat names it as the consumer of the parallel JUnit XML; the wording must match its actual role (classification against the known-failure baseline, `rules/toolchain.md:154`) | REQ-002 |
| `tests/deploy/test_setup_services_eventbus.py` | Holds the two slowest tests of the measured sample (`test_setup_services_connection_failure_aborts` 4.51 s, `test_setup_services_healthy_start_passes` 3.70 s) that anchor the row's runtime-cost and scope examples | REQ-001 |
| `tests/eventbus/test_eventbus_subscribe_transition.py` | The second named scope example of the measurement (part of the 70-test, 49.82 s sample) | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rules/toolchain.md` names the measurement command and its scope limit, and states the parallel-time caveat.
- `AC-2` (REQ-003): The documented-command-vs-new-tool decision is recorded with its reason (Design section; the row itself carries the chosen command).
- `AC-3` (REQ-004): The reference checks pass (`tools/check_skills_references.py`, `tools/check_tool_descriptions_sync.py`, `tools/run_validation_gates.py`).
- `AC-4` (REQ-003): N/A: no tool is added, so the Issue's "if a tool is added" criterion (tests, description row, size baseline) does not apply.

## Tests
- Documentation-only path: `uv run python tools/run_validation_gates.py` plus `uv run python tools/check_skills_references.py` and `uv run python tools/check_tool_descriptions_sync.py` (REQ-004).
- Manual scoped run proving the documented command: `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=10 -q` lists the slowest serial entries and finishes in about a minute; the whole suite is never run serially (REQ-001).
- No new Python file exists, so the Issue's tool-path tests (unit tests, `ruff`, `mypy` on a new script) do not apply (REQ-003).

## Documentation Impact
Yes: `rules/toolchain.md` (Intent: find slow tests; boundary: serial, scoped; caveat: parallel JUnit times are not per-test costs). `tools/TOOL_DESCRIPTIONS.md` is not touched because no tool is added.

## Assumptions
- A documented command is sufficient: pytest's built-in `--durations=N` already produced the slowest-entry ranking during this cycle's Step 3 measurement, so no wrapper tool is needed (the Design section records the reason; owner can override).
- The scope convention is one or more top-level `tests/` directories or an explicit file set per measurement run: the two-directory sample above measured 49.82 s, under the "a few minutes" bound, while the full serial suite (~15 min summed test time per the Issue) stays excluded by the row's scope limit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a documented command is enough or a tool is justified (Issue Unresolved Questions) | Owner preference statement | Recommend the documented command; the Step 3 measurement demonstrates `--durations=N` ranks slow tests without a wrapper, and a new tool would trigger the `rules/pipeline.md` "Adding a new tool" obligations (tests, `tools/TOOL_DESCRIPTIONS.md` row, module size gate) for no added capability; owner can override at review | False |
| UNK-02 | The scope convention that keeps one measurement under a few minutes | A maintained directory list in the rules | Recommend the per-directory/file-set convention with the measured two-directory sample as the example; no fixed directory list is needed because each run names its own scope | False |
| UNK-03 | The sibling Issue `testwait001` is still open (Issue Dependencies) | — | This Plan does not wait for it: the dependency direction is reversed (that Issue consumes this measurement). Recorded per Step 6 with the sibling Issue's path as the resolution path: `issues/20261220-121041_testwait001_slow-test-real-waits.md` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Decision (REQ-003): documented command, not a new tool. Reason: the planning-time command run `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=5 -q` already emitted the required ranking (70 passed, 49.82 s; 4.51 / 3.70 / 3.58 / 3.58 / 3.03 s) with zero new code; re-measured 20261221 with the same command (70 passed, 52.82 s; 4.52 / 3.72 / 3.71 / 3.68 / 3.03 s), so the figures are reproducible; a wrapper script would add tests, a `tools/TOOL_DESCRIPTIONS.md` row and a module-size baseline entry (`rules/pipeline.md` "Adding a new tool", `:9`) for output pytest already provides.
- Table row shape: the existing table is two columns (`Need`, `Tool`), so the row names the need (per-test duration of a scoped serial run) in `Need` and the command with its runtime cost and scope limit inline in the `Tool` cell, e.g. `uv run pytest <dirs> -n 0 --durations=10` — a directory or file set per run; never the whole suite serially — with the measured cost (~50 s for `tests/deploy` plus one eventbus file). Exact wording is procedure-level detail.
- Caveat placement: one short note at the table (row cell or a line directly after it) stating that per-test times in a parallel run's JUnit XML include worker contention and must not select slow tests; the Issue's evidence pair (12.1 s recorded in the parallel run versus 0.35 s measured alone this cycle for `tests/tools/test_manage_workitem_stage.py::test_commit_and_stage_only_are_mutually_exclusive`) supports the wording.
- Size headroom: `check_skill_size.py --headroom` reports `rules/toolchain.md` at 17303 B under the 20480 B ceiling (3177 B headroom, checked in Step 3); the row plus caveat is roughly a few hundred bytes, and `tools/check_skill_size_baseline.txt` has no per-file row for `rules/toolchain.md`, so no baseline row moves.
- No production code, config, or `addopts` change (Issue Constraints); the documented command passes `-n 0` explicitly instead of altering defaults.

## Implementation steps
1. **Phase 1: Record the decision and add the guidance**
   - [ ] Add the serial duration-measurement row and the parallel-time caveat to the "Which test tool to use" section of `rules/toolchain.md`, realizing the documented-command decision recorded in Design (REQ-001, REQ-002, REQ-003; `rules/toolchain.md`)
2. **Phase 2: Verification**
   - [ ] Run `uv run python tools/check_skills_references.py`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py`, and re-run `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; prove the documented command with the scoped serial run over `tests/deploy` and `tests/eventbus/test_eventbus_subscribe_transition.py` listing the three slowest tests, without running the whole suite serially (REQ-004; `rules/toolchain.md`)
   - N/A deploy step: no `scripts/` or `config/` change, so the `skills/deploy/SKILL.md` hand-off does not apply.

### Release units
N/A: no release unit (a single documentation row validates alone)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `rules/toolchain.md` | Doc reference check | `uv run python tools/check_skills_references.py` | No findings |
| `rules/toolchain.md` | Tool description sync | `uv run python tools/check_tool_descriptions_sync.py` | No findings (no tool added, so no new row is required) |
| `rules/toolchain.md` | Validation gates | `uv run python tools/run_validation_gates.py` | Exit 0 |
| `rules/toolchain.md` | Size headroom | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Still under the 20480 B ceiling; headroom reduced by the added text only |
| Documented command | Manual integration (scoped, serial) | `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=10 -q` | Slowest three serial entries listed (around 4.5 s / 3.7 s / 3.6 s), total about 50 s |
| Caveat wording | Manual review against the measured pair | compare 12.1 s parallel record vs 0.35 s solo run of `tests/tools/test_manage_workitem_stage.py::test_commit_and_stage_only_are_mutually_exclusive` | Caveat matches the measured contention gap |

## Risks
- **Risk**: the added text exceeds the `rules/toolchain.md` skill-size ceiling → **Mitigation**: 3177 B headroom recorded (`check_skill_size.py --headroom`, Step 3); the change is a row plus one sentence; Phase 2 re-runs the headroom check.
- **Risk**: guidance staleness if test directories are renamed or pytest's flag changes → **Mitigation**: the row names pytest's long-standing `--durations` flag and a convention (name your scope) rather than a frozen directory list; Phase 2's manual run proves the command at implementation time.
- **Risk**: a reader applies `--durations` in a parallel run and misreads the times as serial costs → **Mitigation**: the row's command carries `-n 0` explicitly and the caveat sentence states the contention effect and the prohibition.
- **Risk**: `tools/check_tool_descriptions_sync.py` treats the new command mention as a tool reference and reports drift → **Mitigation**: the row cites pytest itself, not a `tools/*.py` script; the check is run in Phase 2 and a finding there would be fixed within the same step scope (wording), not by adding a tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the decision and add the guidance to `rules/toolchain.md` | Completed | — | 20261221-175456 |  |
| 2 | Verification (reference checks, gates, size, scoped serial run) | Completed | — | 20261221-175456 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-095607_01_rules_toolchain.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-121037_testdur001_serial-test-duration-measurement.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-194523
- **Evidence revision**: db6101017e06964da57bd388cf928f22b6c523f4
- **Related target files**: `rules/toolchain.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes ("Add the measurement row ... to the table"), Target Files or Areas | `rules/toolchain.md` | 1, 2 | AC-1 | Validation plan rows 5, 6 | Explicit in issue |
| REQ-002 | Required Changes ("State that per-test times from a parallel run ...") | `rules/toolchain.md` | 1, 2 | AC-1 | Validation plan row 6 | Explicit in issue |
| REQ-003 | Required Changes ("Decide, with a recorded reason, between a documented command and a new tool") | `rules/toolchain.md` | 1 | AC-2, AC-4 | Design decision record; Validation plan row 2 | Explicit in issue |
| REQ-004 | Acceptance Criteria ("The reference checks pass") | `rules/toolchain.md` | 2 | AC-3 | Validation plan rows 1-4 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-095607 -->
