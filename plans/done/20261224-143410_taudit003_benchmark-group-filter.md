## Goal
- Stop the 45-test `benchmark` group from being paid for in every documented full-suite run, where it
  cannot measure anything, and give it its own documented step, run in the mode where it does measure.
  Concretely: append `and not benchmark` to the three documented filter commands and to the three
  hard-coded marker constants that mirror them, re-point the six `skills/` quotes at the changed string,
  and write the decision plus the measured cost of both modes into `rules/toolchain.md` section 6.

## Priority
Medium

## Scope
- **In-Scope**: the filter-string change in the two `rules/toolchain.md` commands and the `tox.ini` `cov`
  command; the same change in the three `tools/` marker constants and the `adapt_ci_parity` docstring that
  names the deselected markers; the seven verbatim quotes in the six `skills/` files; a new benchmark note
  and a new on-demand benchmark step in `rules/toolchain.md` section 6; the marker-name assertions in
  `tests/tools/test_run_tests_isolated.py`; the numeric rule-file citations in
  `tools/run_tests_isolated.py` that the inserted lines shift; the before-and-after selection counts and
  wall times recorded in the change summary.
- **Out-of-Scope**: choosing the p50/p95/p99 threshold values the measurements inform; changing what the
  benchmark module measures or how long each measurement runs; adding or removing the group in the CI
  matrix beyond what the filter decision implies; the `repo_scan` marker boundary question; the
  short-form `-m "not integration and not production_paths_allowed"` commands used for targeted runs;
  installing a Python 3.13 interpreter on this host.
- **Dependencies**: N/A: none. This Plan is executed before the repo_scan marker normalization Plan because it
  owns the filter strings, and both edit `rules/toolchain.md` section 6 and `tox.ini`; that Plan's own
  Constraints leave the filter strings here. The overlap judgement and the line-shift consequence are recorded
  in Assumptions, and no ordering is needed for correctness.

## Background
`pyproject.toml:154` declares the marker: `benchmark: measurement tests run outside xdist;
pytest-benchmark disables itself under xdist`. One module uses it:
`tests/mcp_servers/mdq/test_mdq_benchmark.py:40` (`pytestmark =
[pytest.mark.characterization, pytest.mark.benchmark]`), and its docstring (lines 12-17) states the
prescribed run is `uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p no:randomly`
with no `-n`, because under `-n logical` "the plugin disables itself and each call runs once, so every row
reports `not measured`", and "a passing test's captured output is not surfaced per worker, so CI shows no
report at all". Counts at HEAD `69fb93ecf`: `uv run pytest tests/ -m benchmark --collect-only -q` →
`45/20762 tests collected (20717 deselected)`; `uv run pytest tests/ -m "not integration and not
production_paths_allowed and not repo_scan" --collect-only -q` → `20601/20762 tests collected (161
deselected)`; the same filter with `and not benchmark` added → `20556/20762 tests collected (206
deselected)`. `rg -n -F 'not repo_scan' rules/toolchain.md tox.ini` → the three documented filters
(`rules/toolchain.md:98`, `rules/toolchain.md:139`, `tox.ini:26`) all end at `not repo_scan` and name no
`benchmark` exclusion; `rg -n -i benchmark rules/toolchain.md tox.ini` → no match in either file. The
filter string is hard-coded outside the rule documents too:
`rg -c -F 'and not production_paths_allowed and not repo_scan"' . --glob '!plans/**' --glob
'!implementations/**' --glob '!issues/**'` → 11 files, 13 occurrences — `rules/toolchain.md` twice, six
`skills/` files seven times (`skills/python-test-and-fix/workflow.md:316` and `:408`,
`skills/python-test-and-fix/workflow-edge.md:22`, `skills/python-implementation/workflow.md:349`,
`skills/python-debug-root-cause/workflow.md:574`, `skills/git-commit-and-sync/workflow.md:342`,
`skills/code-implementation/workflow-edge.md:127`), `tox.ini:26`, and the three constants
(`tools/_validation_gate_toolchain.py:19` `TOOLCHAIN_MARKER`, `tools/run_tests_isolated.py:66` `MARKER_EXPRESSION`,
`tools/select_cycle_tests.py:64` `MARKER_FILTER`). `rg -c -F repo_scan .github` → no
match, so no CI workflow hard-codes the filter: `.github/workflows/ci.yml:95` runs `uv run pytest -v -n
logical --cov=scripts --cov-report= --junitxml=report.xml tests/` with no marker filter, and its comment at
line 90 states "All tests run, none deselected".

Measured at HEAD `69fb93ecf`, both runs `--durations=40` in the same session and on the same host:
- kept the group: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed
  and not repo_scan"` → `17 failed, 20583 passed, 1 skipped, 52 warnings in 313.36s`, with 8 of the 40
  reported durations belonging to `test_mdq_benchmark.py` and summing to 71.72 s.
- dropped the group: the same command with `and not benchmark` added → `17 failed, 20538 passed, 1 skipped,
  52 warnings in 226.61s`, with 0 benchmark rows in the durations. 86.75 s of wall time and exactly 45
  tests separate the two runs.
- the module alone under the same xdist mode: `45 passed, 5 warnings in 109.51s`, preceded by
  `PytestBenchmarkWarning: Benchmarks are automatically disabled because xdist plugin is active.`
- the module in its prescribed mode (`uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m
  benchmark -p no:randomly`, output to `/tmp/opencode/bench_head.txt`): `45 passed, 1 warning in 352.79s`
  with every row measured — `test_index[concurrency-32]` reports a mean of 25,333 ms, `test_index[
  chunk_count-200]` a mean of 3,630 ms.

Corrections recorded during verification (Step 2, superseding the Issue's citations at the current HEAD):
- The marker declaration is at `pyproject.toml:154`, not `:155`; the CI comment "All tests run, none
  deselected" is at `.github/workflows/ci.yml:90`, not `:91`.
- The collected total moved from 20718 to 20762 and the `-m benchmark` deselection from 20673 to 20717.
- The Issue's cost figures (`414.55 s` filtered, `336.27 s` repeat, `239.53 s` excluded, `137.53 s` module
  alone, `18` benchmark duration rows summing `168.63 s`) are superseded by the HEAD figures above:
  `313.36 s`, `226.61 s`, `109.51 s`, `352.79 s`, and 8 rows summing `71.72 s`.
- The Issue's Constraint that the benchmark module "carries both markers" (`characterization` and
  `contract`) is wrong: `pytestmark` at `:40` carries `characterization` and `benchmark`, so it holds
  exactly one taxonomy marker. The claim's conclusion still holds for a different reason:
  `tools/check_test_taxonomy.py` reads markers from the AST (`TAXONOMY_MARKERS` at `:77`, the attribute
  read at `:180`) rather than from a pytest selection, so no filter change reaches it.

Corrections recorded during the 2026-12-24 re-verification at HEAD `3ed3f89d0` (supersede
the counts above wherever they are used as criteria):
- The collected total moved from 20762 to 20785 (tests added after `69fb93ecf`); the
  `-m benchmark` selection is still exactly 45, both documented filters' deselection counts
  are unchanged (161 and 206), and their delta is still exactly 45. Re-recorded at HEAD
  `3ed3f89d0`: `-m benchmark` → `45/20785 (20740 deselected)`; old filter →
  `20624/20785 (161 deselected)`; new filter → `20579/20785 (206 deselected)`;
  `-m characterization` → `682/20785 (20103 deselected)` (the 682 count unchanged).
- UNK-04 is resolved by `876b3a668` (build: migrate the project to Python 3.14):
  `.python-version` now carries `3.14`, all 17 previously failing `tests/deploy/` tests
  pass, and `uv run tox -e cov -- tests/mcp_servers/mdq -q` completes (`cov: OK`, 86.02 s).
  `AC-8` and the Phase 5 gate steps expect a clean full gate.
- The name loop in `tests/tools/test_run_tests_isolated.py` spans `:254-259` (the Design
  citation `:253-257` was off by one); the three marker names sit at `:255-257`, so the
  target row's `:250-257` evidence range still covers them.
- Every line citation re-verified at HEAD `3ed3f89d0`: the only commit since `69fb93ecf`
  touching any target path is `876b3a668`, and it shifted none of them — `pyproject.toml:60`
  and `:154`, `.github/workflows/ci.yml:90` and `:95`, `tox.ini:26`, `.gitignore:252`,
  `rules/toolchain.md:98`, `:105-106`, `:120`, `:138` (the section 7 code fence), `:139`,
  `:152-153`, the three tool constants and their citation lines, the seven `skills/` quotes,
  and the three test citations all match.

## Problem
The module exists to publish p50/p95/p99 measurements for the MDQ search, grep, index, refresh, and rebuild
operations, and `docs/22_mcp/mcp_04_04_mdq.md` states the need plainly: "Performance — unmeasured: no
percentile threshold agreed" while "values come from a run outside xdist, where the plugin measures". Every
documented run contradicts that sentence. In the filtered local run and in the `run_validation_gates.py`
full-mode gate the group runs under `-n logical`, where the plugin disables itself: it costs 71.72 s of the
top-40 reported call time, 86.75 s of wall time between the two measured HEAD runs, and 45 of the 20601
selected tests, and publishes nothing. CI runs the same 45 tests unfiltered and also publishes nothing,
because a passing test's captured output is not surfaced per worker. The one mode that does measure — the
module's own command, 352.79 s at HEAD — is written nowhere except the module's own docstring, so the
owner decision the module exists to inform is never informed.

## Reason for Change
The cost is paid by every local full run, by `tools/run_validation_gates.py --full`, and by `tox -e cov`,
and the decision the module exists to inform (the `REQ-002`/`AC-2` percentile thresholds) cannot be made
from the runs that actually happen. The marker's own declaration says the group runs outside xdist, and the
documented commands are the only place in the repository that decides what a full run contains, so the
contradiction has to be settled in those commands rather than left to the module's docstring.

## Implementation Intent
Exclude the group from the documented filters and give it an explicit, on-demand step: append
`and not benchmark` to the three documented filter commands, to the three `tools/` constants in the same
commit as the rule text, and to the six `skills/` quotes; add a benchmark note next to the existing
`repo_scan` note in `rules/toolchain.md` section 6, stating where the group still runs (CI and
`--ci-parity`) and that those rows measure nothing; and add the module's own no-`-n` command to the same
section's optional commands with its measured cost. If the owner instead decides the group belongs inside
the filtered run, the same note is where that decision and its reason get written, and the filter change
does not happen.

## Requirements
- `REQ-001`: Append `and not benchmark` to the two documented filter commands in `rules/toolchain.md` —
  the section 6 optional full-suite run and the section 7 coverage run — so the canonical local selection no
  longer includes the group.
- `REQ-002`: Apply the same exclusion to the `cov` environment command in `tox.ini`, so the coverage
  environment selects the same set as the rule it mirrors.
- `REQ-003`: Apply the same exclusion to the three marker constants in the same commit as the rule text —
  `TOOLCHAIN_MARKER`, `MARKER_EXPRESSION`, `MARKER_FILTER` — and update the `adapt_ci_parity` docstring,
  which names the deselected markers, so it names `benchmark` too while still removing the whole `-m` pair.
- `REQ-004`: Update the seven verbatim quotes of the filter string in the six `skills/` files to the
  changed string, so no quoted command drifts from the canonical one.
- `REQ-005`: Record the decision in `rules/toolchain.md` section 6: a benchmark note next to the `repo_scan`
  note that says the group is excluded locally, still runs in CI and under `--full --ci-parity`, and measures
  nothing in either, plus one optional benchmark step using the module's own invocation without `-n`, with
  the measured cost of each mode and where its output goes.
- `REQ-006`: Keep the gate machinery's own tests and citations aligned with the constants: assert the new
  marker name in `tests/tools/test_run_tests_isolated.py`'s selection check, and replace the numeric
  `rules/toolchain.md:138` citations in `tools/run_tests_isolated.py` with the section name so the lines
  this Plan inserts cannot make them stale.
- `REQ-007`: Record the before-and-after selection counts and both wall times in the change summary, and
  state there that recorded history keeps the pre-change string literally.
- `REQ-008`: Leave `.github/workflows/ci.yml`, the `pyproject.toml` marker declaration, the benchmark module
  itself, and every short-form `-m "not integration and not production_paths_allowed"` targeted command
  unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify: append `and not benchmark` to the section 6 optional full-suite command and the section 7 coverage command; add the benchmark note next to the `repo_scan` note; add the optional benchmark step with its measured cost. | It is the canonical source of the filter string that three tools copy and six skill files quote, and it is where the marker's "run outside xdist" declaration is contradicted today. | REQ-001, REQ-005, REQ-007; AC-1, AC-2, AC-3, AC-4 | `rules/toolchain.md:98` and `:139`; the `repo_scan` note at `:120`; the CI-parity sentence at `:152-153`; `rg -n -i benchmark` → no match | `tests/tools/test_run_validation_gates.py` | Verified |
| `tox.ini` | Modify: append `and not benchmark` to the `cov` environment command. | `cov` is the same documented coverage run as `rules/toolchain.md` section 7 and would otherwise select a different set. | REQ-002; AC-1 | `tox.ini:26` | N/A: no test asserts this command string | Verified |
| `tools/_validation_gate_toolchain.py` | Modify: append `and not benchmark` to `TOOLCHAIN_MARKER`; extend the `adapt_ci_parity` docstring so it names `benchmark` among the markers whose `-m` pair is removed in CI-parity mode. | The constant is the gate's own pytest command, and its docstring lists the deselected markers by name; leaving it at three names makes it a stale claim. | REQ-003; AC-1, AC-5 | `tools/_validation_gate_toolchain.py:19`, the gate command at `:109-133`, the docstring at `:187-190`, the removal at `:196-201` | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/run_tests_isolated.py` | Modify: append `and not benchmark` to the marker constant; re-point the two numeric citations of the rule file in its module and `build_pytest_argv` docstrings to the section name. | The tool runs the documented local selection; its rule-file citations point at a rule line this Plan shifts (they already land on the code fence above the section 7 command rather than on the command). | REQ-003, REQ-006; AC-1, AC-7 | `tools/run_tests_isolated.py:4`, `:66`, `:108`, `:119` | `tests/tools/test_run_tests_isolated.py` | Verified |
| `tools/select_cycle_tests.py` | Modify: append `and not benchmark` to `MARKER_FILTER`. | The constant is declared "kept identical" to the documented filtered suite, so it must move with the rule text. | REQ-003; AC-1, AC-2 | `tools/select_cycle_tests.py:24`, `:62`, `:64`, `:161` | `tests/tools/test_select_cycle_tests.py` | Verified |
| `skills/python-test-and-fix/workflow.md` | Modify: update the testmon selection command and the Step 10 completion bullet to the new filter string. | Both quote the canonical string verbatim; leaving them stale is the command-drift the Issue names. | REQ-004; AC-6 | `skills/python-test-and-fix/workflow.md:316`, `:408` | N/A: prose in a skill file | Verified |
| `skills/python-test-and-fix/workflow-edge.md` | Modify: update the quoted filter string. | It quotes the canonical string verbatim. | REQ-004; AC-6 | `skills/python-test-and-fix/workflow-edge.md:22` | N/A: prose in a skill file | Verified |
| `skills/python-implementation/workflow.md` | Modify: update the "wider suite" command that cites the rule section. | It quotes the canonical string verbatim and cites the rule it copies. | REQ-004; AC-6 | `skills/python-implementation/workflow.md:349` | N/A: prose in a skill file | Verified |
| `skills/python-debug-root-cause/workflow.md` | Modify: update the "wider suite" command. | It quotes the canonical string verbatim. | REQ-004; AC-6 | `skills/python-debug-root-cause/workflow.md:574` | N/A: prose in a skill file | Verified |
| `skills/git-commit-and-sync/workflow.md` | Modify: update the post-sync full-suite command. | It quotes the canonical string verbatim; this is the command the sync workflow tells the implementer to run. | REQ-004; AC-6 | `skills/git-commit-and-sync/workflow.md:342` | N/A: prose in a skill file | Verified |
| `skills/code-implementation/workflow-edge.md` | Modify: update the cycle-scope section's quoted filter string. | It quotes the canonical string verbatim, and the cycle-scope tool it describes is a constant this Plan changes. | REQ-004; AC-6 | `skills/code-implementation/workflow-edge.md:127` | N/A: prose in a skill file | Verified |
| `tests/tools/test_run_tests_isolated.py` | Modify: add `not benchmark` to the marker-name list the selection assertion checks. | The test pins the constant's content by name (`MARKER` at `:29` is `rti.MARKER_EXPRESSION`, the name loop at `:253-257`); without the new name the pin no longer proves the exclusion. | REQ-006; AC-7 | `tests/tools/test_run_tests_isolated.py:29`, `:250-257` | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_benchmark.py` | The prescribed invocation, the "not measured" behavior, and the `pytestmark` pair live in this module; the new step command must copy its docstring wording rather than invent one. | REQ-005, REQ-008 |
| `pyproject.toml` | The marker declaration at `:154`, the `pytest-benchmark>=4.0` dependency at `:60`, and the marker list order — the declaration is what the new note must agree with. | REQ-001, REQ-005 |
| `.github/workflows/ci.yml` | The unfiltered test step at `:95` and the "All tests run, none deselected" comment at `:90` are what the decision must state it does not change. | REQ-008; AC-5 |
| `tools/run_validation_gates.py` | The only importer of `TOOLCHAIN_MARKER`'s module (`:83`), so the gate table the constant feeds is read here before the constant is edited. | REQ-003 |
| `tools/check_test_taxonomy.py` | `TAXONOMY_MARKERS` at `:77` and the AST attribute read at `:180` show the taxonomy gate is static, which is why no filter change can disturb it. | REQ-001 |
| `docs/22_mcp/mcp_04_04_mdq.md` | "Performance — unmeasured: no percentile threshold agreed" and "values come from a run outside xdist" are the documented reason the group needs a working run. | REQ-005 |
| `tests/tools/test_select_cycle_tests.py` | `_FILTER` at `:23` and the argv assertion at `:149` pin the constant the cycle-scope tool passes to pytest. | REQ-003; AC-7 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`): `rg -n -F 'and not benchmark' rules/toolchain.md
  tox.ini tools/` reports six hits — the two `rules/toolchain.md` commands, the `tox.ini` command, and the
  three constants — and `rg -n -F 'and not production_paths_allowed and not repo_scan"' . --glob
  '!plans/**' --glob '!implementations/**' --glob '!issues/**'` reports no match, so rule text and gate
  machinery moved in the same commit.
- `AC-2` (`REQ-001`, `REQ-002`): `uv run pytest tests/ -m "not integration and not production_paths_allowed
  and not repo_scan and not benchmark" --collect-only -q` reports `20579/20785 tests collected (206
  deselected)` against the HEAD baseline `20624/20785 (161 deselected)`, a difference of exactly the 45
  tests `uv run pytest tests/ -m benchmark --collect-only -q` selects.
- `AC-3` (`REQ-001`, `REQ-007`): the benchmark-excluded filtered run finishes faster than the HEAD run that
  kept the group (baseline `313.36 s`; the measured excluded run was `226.61 s`), and the change summary
  records the new wall time, the summary line, the collected count, and the pre-change string's status in
  recorded history.
- `AC-4` (`REQ-005`): the benchmark step as written in `rules/toolchain.md` reports measured rows — its
  output contains no `not measured` row — with its wall time recorded (HEAD: `45 passed, 1 warning in
  352.79s`), captured to a file outside the repository, and the section gains a benchmark note that names
  the mode the group runs in and the mode it measures in.
- `AC-5` (`REQ-003`, `REQ-008`): `tests/tools/test_run_validation_gates.py`'s CI-parity tests pass, showing
  the adaptation still removes the whole `-m` pair, and `.github/workflows/ci.yml` is absent from the diff.
- `AC-6` (`REQ-004`): each of the six `skills/` files quotes the changed string, and
  `uv run python tools/check_skill_size.py` and `uv run python tools/check_skills_references.py` report no
  finding.
- `AC-7` (`REQ-003`, `REQ-006`): `uv run pytest tests/tools/test_run_tests_isolated.py
  tests/tools/test_select_cycle_tests.py tests/tools/test_run_validation_gates.py -q` passes (HEAD baseline:
  192 passed in 24.09 s) with the new marker name asserted, and `uv run python tools/check_test_taxonomy.py`
  still reports no findings (HEAD baseline: no findings).
- `AC-8` (`all`): `uv run python tools/run_validation_gates.py --full` adds no failure — the 17
  `tests/deploy/` failures recorded in Unknowns pass at HEAD `3ed3f89d0` (UNK-04 resolved by
  `876b3a668`) — and no `scripts/` file appears in the diff, so
  `--cov` and `diff-cover` stay skipped (`rules/toolchain.md` section 7).

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`, `REQ-006` — selection contract: `uv run pytest tests/ -m benchmark
  --collect-only -q` and the collected counts of the old and new filters, recorded before and after;
  `tests/tools/test_run_tests_isolated.py` gains `not benchmark` to its marker-name list so the constant's
  content is pinned, not just its shape.
- `REQ-001`, `REQ-007` — cost measurement: `uv run pytest tests/ -n logical -m "not integration and not
  production_paths_allowed and not repo_scan" --durations=40` and the same command with `and not benchmark`,
  both recorded with their summary lines and duration rows.
- `REQ-005` — the measuring mode: `uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p
  no:randomly` redirected to a file outside the repository; the run is asserted to contain measured rows.
- `REQ-002` — the coverage environment: `uv run tox -e cov -- tests/mcp_servers/mdq -q` — with the direct
  pytest fallback `uv run pytest tests/mcp_servers/mdq -n logical --cov=scripts --cov-report= -m "<new filter>"`
  kept as a precaution; `tox -e cov` failed at the plan-time HEAD for the UNK-04 environment reason, but
  `876b3a668` resolved it and the `tox` run now completes at HEAD `3ed3f89d0` (`cov: OK`).
- `REQ-003`, `REQ-006` — the tools that store the constants: `uv run pytest tests/tools/test_run_tests_isolated.py
  tests/tools/test_select_cycle_tests.py tests/tools/test_run_validation_gates.py -q`.
- `REQ-008` — regression guard: the six `skills/` files' short-form targeted commands, the CI step, and the
  benchmark module are byte-identical in the diff.
- Flakiness: not applicable beyond the existing runs — this Plan changes no test body other than the marker-name
  list, and no timing assertion anywhere.

## Documentation Impact
`rules/toolchain.md` section 6 gains the benchmark note and the benchmark step, and section 7's command gains
the exclusion; those are the only documentation surfaces this Plan changes, driven by `REQ-001` and `REQ-005`.
No `docs/*.md` file is required: `docs/00_index.md`'s "Document References by Task" table has no row mapping a
`rules/toolchain.md` change to a document, and `docs/22_mcp/mcp_04_04_mdq.md` already states that the values
come from a run outside xdist. `docs/test_audit_report.md` quotes commands from a past audit pass with a
different filter (`-m "not repo_scan"`) and stays as recorded history.

## Assumptions
- The owner-confirmation decision is taken as the recommended option (exclude the group and add the step), per
  `memo1.md`'s instruction to proceed with the recommended option; the alternative (document its inclusion)
  is recorded in Design with the evidence that would support it, and `UNK-01` keeps the decision reviewable.
- The overlap with the repo_scan marker normalization Plan is compatible: that Plan's own Constraints say it
  does not change the filter strings, and it edits the `repo_scan` boundary sentence and test decorators while
  this Plan edits the filter commands and adds a new note and step. `tools/finalize_plan.py --stage
  post-freeze` reports no overlap with another Frozen Plan at this freeze, because that Plan is not written
  yet; only a line-shift risk in `rules/toolchain.md` section 6 follows, so Phase 1 re-verifies every line
  citation at the then-current HEAD.
- Recorded history stays literal: `plans/done/`, `implementations/`, `issues/`, and `docs/test_audit_report.md`
  keep the pre-change filter string because those documents reproduce runs as executed; the change summary
  states that rather than rewriting them.
- The short-form `-m "not integration and not production_paths_allowed"` commands (4 `skills/` files: 19
  occurrences) stay unchanged: they scope targeted runs by path, and a benchmark test run without `-n` is the
  mode that measures, so excluding it there would remove the only place the group currently measures.
- `-m characterization tests/` (the characterization-only command in `rules/toolchain.md` section 6) also
  selects the 45 benchmark tests today (`uv run pytest tests/ -m characterization --collect-only -q` →
  `682/20785`), but it is a serial run, so those tests do measure there; changing it is out of scope.
- The benchmark module keeps both its markers and needs no edit: it is not in the CI matrix decision, and its
  docstring already states the prescribed mode and the xdist limitation.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Needs confirmation: exclude the `benchmark` group from the documented filters, or document that it belongs inside them. The Issue asks for one of the two; no owner decision record exists in the repository. | No ADR, governance record, or `rules/` sentence states where the benchmark group is meant to run. | Proceed with the recommended option — exclude it and add the on-demand step — and record it in Design. Reasons: the marker's own declaration at `pyproject.toml:154` says the group runs outside xdist; under `-n logical` the plugin disables itself (PytestBenchmarkWarning, as emitted in the module-alone run) and the group produces no report while costing 86.75 s and 45 tests of the filtered run; the one mode that measures already costs 352.79 s, so it belongs in a deliberate step rather than in every run. If the owner instead chooses inclusion, `REQ-001` to `REQ-004` are dropped, `REQ-005`'s note records the inclusion and its reason, and this Plan shrinks to a documentation change. | False |
| UNK-02 | Needs confirmation: should CI keep collecting the 45 tests that measure nothing under `-n logical`, or run them serially in a dedicated job? | No CI job or artifact captures the benchmark output today; the module's docstring records only that CI "shows no report at all". | Proceed with the recommended option — leave `.github/workflows/ci.yml` unchanged and record in the `rules/toolchain.md` note that CI and `--full --ci-parity` still collect the group and that those rows measure nothing. CI is documented to run every test (`rules/toolchain.md:152-153`, `.github/workflows/ci.yml:90`), a dedicated measurement job is named in the Issue's Out-of-Scope, and the CI-parity adaptation already mirrors CI's unfiltered selection (`tools/_validation_gate_toolchain.py:196-201`). If the owner wants a measurement job, it is a separate Issue for the CI workflow. | False |
| UNK-03 | Needs confirmation: where the measurement output should be recorded durably, given a passing test's captured output is not surfaced. | No run artifact directory exists in the repository, and `.benchmarks/` is gitignored at `:252`, so nothing durable is written today. | Proceed with the recommended option — capture the step's output to a file outside the repository with `mktemp -d`, following the existing redirect rule for full-suite runs at `rules/toolchain.md:105-106`, and record the observed p50/p95/p99 rows in the Plan or Issue evidence that needs them. Committing a benchmark artifact would age into a stale claim; `--benchmark-save` baselines already live in the gitignored `.benchmarks/` per `skills/python-implementation/workflow.md`. If the owner wants a durable table, the place for it is `docs/22_mcp/mcp_04_04_mdq.md`'s "Measured scale" section, which is a documentation task of its own. | False |
| UNK-04 | Resolved at HEAD `3ed3f89d0` by `876b3a668` (build: migrate the project to Python 3.14). The original unknown: 17 tests failed at HEAD `69fb93ecf` and `uv run tox -e cov` failed on this host, all for one environment cause — aab8774d2 added `.python-version` containing 3.13 while the host has only 3.14, so every `uv run` resolving the project pin failed; the failing set was `tests/deploy/test_setup_services_eventbus.py` (7), `tests/deploy/test_setup_services_llm_gate.py` (6), `tests/deploy/test_load_env_gate.py` (4), each spawning through the minimal environment at `tests/deploy/test_setup_services_eventbus.py:146-147`, which carries PATH, HOME, and the DEPLOY_* entries but not UV_PYTHON. | Resolution evidence recorded 2026-12-24 at HEAD `3ed3f89d0`: `.python-version` now carries 3.14; all three deploy files pass (29 tests, one session); `uv run tox -e cov -- tests/mcp_servers/mdq -q` completes (`cov: OK`, 86.02 s). | Closed — the follow-up finding this row asked the owner for no longer exists; `AC-8` and the Phase 5 gate steps now expect a clean full gate, and the `tox -e cov` verification needs no fallback. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Medium: the canonical filter string that three tools copy verbatim and six skill files quote; changing it changes what every documented local full run and the full-mode gate select | 21 | High (98% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: one command line in the `cov` environment; the `tests`, `lint`, and `typecheck` environments are untouched | 0 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: feeds the pytest gate `tools/run_validation_gates.py` runs in full mode, and the CI-parity adaptation reads the same constant | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/run_tests_isolated.py` | Modify | Low: the documented isolation runner's selection string plus two docstring citations; no production module imports it | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/select_cycle_tests.py` | Modify | Low: the cycle-scope tool's filter constant; its run scope is unchanged apart from the 45 deselected tests | 2 | High (100% single author) | not applicable (not rsynced) |
| `skills/python-test-and-fix/workflow.md` | Modify | Low: two quoted command strings in one skill file | 5 | High (94% single author) | not applicable (not rsynced) |
| `skills/python-test-and-fix/workflow-edge.md` | Modify | Low: one quoted command string | 1 | High (100% single author) | not applicable (not rsynced) |
| `skills/python-implementation/workflow.md` | Modify | Low: one quoted command string | 4 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-debug-root-cause/workflow.md` | Modify | Low: one quoted command string | 4 | High (96% single author) | not applicable (not rsynced) |
| `skills/git-commit-and-sync/workflow.md` | Modify | Low: one quoted command string in the post-sync validation step | 9 | High (97% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow-edge.md` | Modify | Low: one quoted command string in the cycle-scope section | 9 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_run_tests_isolated.py` | Modify | Low: one name added to a marker assertion list; no production behavior change | 1 | High (100% single author) | not applicable (rsynced) |

## Design
Path B analyses (all measured at HEAD `69fb93ecf`).

- Architecture analysis. The change touches no import edge: the only importer of the gate module is
  `tools/run_validation_gates.py:83` (`from tools._validation_gate_toolchain import ...`), and the only
  importers of the two runner tools are their tests (`tests/tools/test_run_tests_isolated.py:23`,
  `tests/tools/test_select_cycle_tests.py:20`). No file under `scripts/` references any of the three
  constants. `uv run lint-imports` → "Contracts: 10 kept, 0 broken" at HEAD, and this Plan adds no import,
  so the layer contract is untouched. Decision: keep the filter as one shared string per consumer rather than
  introducing a shared module — the constants are deliberately independent (`TOOLCHAIN_MARKER`'s comment
  states that the copies in `tools/run_tests_isolated.py` and the skill files are out of its scope), and a new
  shared module would move the problem rather than solve the four-site coupling the Issue names.
- Dependency graphing. The 11 files holding the exact string (`rg -c -F 'and not production_paths_allowed and
  not repo_scan"'` outside `plans/`, `implementations/`, `issues/`: 13 occurrences) are the whole change set
  for the string. Consumer classes: two rule commands and one `tox.ini` command (canonical), three Python
  constants (gate machinery — `_validation_gate_toolchain.py` feeds `run_validation_gates.py`;
  `run_tests_isolated.py` is the documented isolation mechanism; `select_cycle_tests.py` is the cycle-scope
  decision), and seven prose quotes in six `skills/` files. The four `skills/` files that use the short
  two-marker form, `docs/test_audit_report.md`, `plans/`, `implementations/`, and `issues/` are deliberately
  outside the change. `tools/_validation_gate_toolchain.py:183-201` (`adapt_ci_parity`) removes the `-m` pair
  by value, so a longer string is stripped as one token and CI-parity behavior is preserved automatically.
- Historical analysis. The filter was assembled by the test-loop-speed work: `a4e5fd8f2` (plan: generate
  issues for the test-loop speed proposals) introduced the string, `e8e03201f` (docs(toolchain): run the
  coverage gate in parallel through pytest-cov) put it in the section 7 coverage command, and `b3966d3ed`
  added the cycle-scope command that copies it. The benchmark group arrived separately and later: `4494e1e59`
  (test(mdq): add the benchmark harness and register its marker) touched only `pyproject.toml` (the marker
  declaration) and the module — 256 added lines and no `rules/` change. That commit is the root cause: the
  group entered the suite with a marker and no documented run mode, so every later filter edit inherited it by
  omission. `Churn (30d)` and `Bus Factor` come from `uv run python tools/fill_affected_areas.py` on this
  Plan; `rules/toolchain.md` is the highest-churn target at 21 commits in 30 days, which is why Phase 1
  re-verifies its line citations at implementation time.
- Operational dependency inspection. `pytest-benchmark 5.2.3` and `pytest-randomly 4.1.0` are installed in the
  project venv; `pyproject.toml:60` declares the dependency and it stays declared either way. `.gitignore:252`
  lists `.benchmarks/`, so `--benchmark-save` artifacts stay uncommitted. No service, port, or DB file is
  touched: the benchmark module builds its corpora in temporary databases, and no `scripts/` path is in the
  change set. `pip-audit`: N/A — this Plan adds no dependency and upgrades none. `ss`-style host checks: N/A —
  nothing this Plan changes is a running service.
- Persisted schema check: N/A — no DDL, schema version, or migration is touched.
- Decision analysis for the owner-confirmation item (`UNK-01`), with the recommended option adopted. Option
  (a), chosen: exclude the group and add an on-demand step. Option (b): keep it inside the filtered run and
  write that decision next to the `repo_scan` note. Evidence for (a): the marker declaration says the tests run
  outside xdist; the module docstring and the `PytestBenchmarkWarning` show the filtered mode measures nothing;
  the two HEAD runs bound the cost precisely because only the marker expression differs (`313.36 s` with the
  group, `226.61 s` without, 45 tests, 8 of the 40 duration rows, 71.72 s); `docs/22_mcp/mcp_04_04_mdq.md`
  records the performance criterion as unmeasured. Evidence for (b): the group passes in both modes, so its
  inclusion costs nothing but time, and if the owner treats the 45 green tests as characterization pins of the
  MDQ operations independent of the report, the marker pair on the module is the statement of that intent. Cost
  of (a) that (b) avoids: the measuring run costs 352.79 s serially, more than the filtered run's saving, so
  the step must be documented as on-demand (when a threshold decision is being made), never as a per-cycle
  gate. Consequence for the rule text: the benchmark note states both numbers, so a future reader can see why
  the group is excluded and why the step is not a gate.
- Placement inside `rules/toolchain.md`. The exclusion goes in the two existing commands (`:98`, `:139`). The
  benchmark step goes in the same optional command block as the boundary, characterization, and contract runs,
  with an inline comment naming the mode and the cost. The note goes after the `repo_scan` note at `:120`, in
  the same shape: what the marker labels, who deselects it, and who runs it anyway. The CI-parity sentence at
  `:152-153` keeps its meaning and gains the words that make it explicit for this group.
- Constant-and-citation coupling rule. The three constants move in the same commit as the rule text, per the
  Issue's Constraint. `tools/run_tests_isolated.py` cites `rules/toolchain.md:138` twice (`:4`, `:108`) — a
  citation that already lands on the code fence above the section 7 command and that this Plan's inserted
  lines would shift further. Both become section citations so the drift cannot recur; `select_cycle_tests.py`
  already cites the section (`:24`, `:62`) and needs no citation change.
- Test-alignment rule. `tests/tools/test_run_tests_isolated.py` pins the constant twice: `MARKER` is read from
  the module at `:29`, and the name loop at `:254-259` asserts the three marker names appear in the single
  `-m` argument. Adding `not benchmark` to that list is what turns the pin from "the shape is right" into "the
  exclusion is right". `tests/tools/test_select_cycle_tests.py` pins only the value (`_FILTER` at `:23`,
  asserted at `:149`), so it needs no edit, and `tests/tools/test_run_validation_gates.py`'s CI-parity tests
  (`:1117-1153`) assert the removal of the `-m` pair generically, so they pass unchanged and are the evidence
  for `AC-5`.

## Implementation steps
1. **Phase 1: Baseline and decision capture**
   - [ ] Re-verify every line citation in this Plan against the then-current HEAD (`git rev-parse --short
     HEAD`), starting with ``rules/toolchain.md`` (`:98`, `:139`, the `repo_scan` note, the CI-parity sentence),
     because that file is the highest-churn target in this Plan (all target rows; REQ-007).
   - [ ] Re-record the two filtered-run baselines and the selection counts against that HEAD, so the before
     numbers are measured on the same tree the change lands on (REQ-007; `rules/toolchain.md`).
   - [ ] Confirm the recorded decision (`UNK-01` recommended option: exclude and add the step) is still the one
     the owner accepts before editing any filter string (REQ-001; `rules/toolchain.md`).
2. **Phase 2: Canonical rule text**
   - [ ] Append `and not benchmark` to the section 6 optional full-suite command and the section 7 coverage
     command (REQ-001; `rules/toolchain.md`).
   - [ ] Add the benchmark note after the `repo_scan` note, naming the marker, who deselects it, that CI and
     `--full --ci-parity` still collect the group, and that those rows measure nothing (REQ-005;
     `rules/toolchain.md`).
   - [ ] Add the optional benchmark step to the same command block, copying the module docstring's invocation
     without `-n`, with its measured wall time and the outside-repository output rule in the inline comment
     (REQ-005; `rules/toolchain.md`).
3. **Phase 3: Coverage environment and gate machinery**
   - [ ] Append `and not benchmark` to the `cov` environment command (REQ-002; `tox.ini`).
   - [ ] Append `and not benchmark` to `TOOLCHAIN_MARKER` and extend the `adapt_ci_parity` docstring so it
     names `benchmark` among the deselected markers (REQ-003; `tools/_validation_gate_toolchain.py`).
   - [ ] Append `and not benchmark` to `MARKER_EXPRESSION` (REQ-003; `tools/run_tests_isolated.py`).
   - [ ] Replace the two numeric rule-file citations in `tools/run_tests_isolated.py`'s docstrings with the
     section name, so the lines this Plan inserts cannot make them stale (REQ-006; `tools/run_tests_isolated.py`).
   - [ ] Append `and not benchmark` to `MARKER_FILTER` (REQ-003; `tools/select_cycle_tests.py`).
   - [ ] Run the tests of the three constant-holding tools (`tests/tools/test_run_tests_isolated.py`,
     `tests/tools/test_select_cycle_tests.py`, `tests/tools/test_run_validation_gates.py`) and fix any
     constant-pinned expectation before continuing (REQ-003; `tests/tools/test_run_tests_isolated.py`).
4. **Phase 4: Skill quotes**
   - [ ] Update the testmon selection command and the Step 10 completion bullet (REQ-004;
     `skills/python-test-and-fix/workflow.md`).
   - [ ] Update the cycle-scope selection quote (REQ-004; `skills/python-test-and-fix/workflow-edge.md`).
   - [ ] Update the "wider suite" command that cites the rule section (REQ-004;
     `skills/python-implementation/workflow.md`).
   - [ ] Update the "wider suite" command in the debugging workflow (REQ-004;
     `skills/python-debug-root-cause/workflow.md`).
   - [ ] Update the post-sync full-suite command (REQ-004; `skills/git-commit-and-sync/workflow.md`).
   - [ ] Update the cycle-scope section quote (REQ-004; `skills/code-implementation/workflow-edge.md`).
   - [ ] Confirm the pre-change filter string has no remaining occurrence outside `plans/`,
     `implementations/`, and `issues/`, and that `rules/toolchain.md`, `tox.ini`, `tools/`, and `skills/`
     together hold the ten changed sites (REQ-004; `skills/code-implementation/workflow-edge.md`).
5. **Phase 5: Test alignment and verification**
   - [ ] Add `not benchmark` to the marker-name list in the isolated-runner selection test (REQ-006;
     `tests/tools/test_run_tests_isolated.py`).
   - [ ] Run the benchmark step once as written in the rule, capture the output to a file outside the
     repository, and confirm no row reports `not measured` (REQ-005; `rules/toolchain.md`).
   - [ ] Run the old and new filtered commands once each in the same session and record both summary lines,
     wall times, and collected counts (REQ-007; `rules/toolchain.md`).
   - [ ] Confirm the untouched-file guard (`REQ-008`; `rules/toolchain.md`): `.github/workflows/ci.yml`,
     `pyproject.toml`, and the benchmark module are absent from the diff, and the four short-form targeted
     commands in the skill files that use them stay byte-identical.
   - [ ] Run `uv run python tools/run_validation_gates.py --full` and confirm no failure — the 17
     `tests/deploy/` failures recorded in Unknowns pass at HEAD `3ed3f89d0` (UNK-04 resolved by
     `876b3a668`) (all Requirements; `rules/toolchain.md`).
   - [ ] Check deployment impact: `deploy.sh`, `scripts/`, and `config/` are untouched by this Plan, so nothing
     is rsynced and no service restart is needed; the `tests/deploy/` suite passes at HEAD `3ed3f89d0`, so
     those files are not this Plan's concern either (all Requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/toolchain.md` | Canonical filter text: selection counts before and after, plus the new note and step | `uv run pytest tests/ -m benchmark --collect-only -q`; `uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan" --collect-only -q`; the same with `and not benchmark` | `45/20785 (20740 deselected)` unchanged; `20624/20785 (161 deselected)` becomes `20579/20785 (206 deselected)` | re-recorded at HEAD `3ed3f89d0`: `45/20785 (20740 deselected)`; `20624/20785 (161 deselected)`; `20579/20785 (206 deselected)` (plan-time HEAD `69fb93ecf`: `45/20762 (20717 deselected)`; `20601/20762 (161 deselected)`; `20556/20762 (206 deselected)`) |
| `rules/toolchain.md` | Measuring mode of the new step | `uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p no:randomly` redirected to a file outside the repository | every reported row carries percentile values, no row reports `not measured` | `45 passed, 1 warning in 352.79s`, all rows measured (`/tmp/opencode/bench_head.txt`) |
| `rules/toolchain.md`, `tools/` | Cost of the documented run, kept versus excluded | `uv run pytest tests/ -n logical -m "<filter>" --durations=40` for both filter strings in one session | the excluded run is faster and reports 45 fewer passing tests | kept: `17 failed, 20583 passed, 1 skipped, 52 warnings in 313.36s`, 8 benchmark duration rows summing 71.72 s; excluded: `17 failed, 20538 passed, 1 skipped, 52 warnings in 226.61s`, 0 benchmark rows |
| `tox.ini` | Coverage environment selection | `uv run tox -e cov -- tests/mcp_servers/mdq -q`, with the fallback `uv run pytest tests/mcp_servers/mdq -n logical --cov=scripts --cov-report= -m "<new filter>"` | the `cov` run selects the mdq set without the benchmark group | `uv run tox -e cov` fails at HEAD with `error: No interpreter found for Python 3.13` (UNK-04); the module alone under xdist is `45 passed, 5 warnings in 109.51s` |
| `tools/_validation_gate_toolchain.py`, `tools/run_tests_isolated.py`, `tools/select_cycle_tests.py` | Constant pins and gate selection | `uv run pytest tests/tools/test_run_tests_isolated.py tests/tools/test_select_cycle_tests.py tests/tools/test_run_validation_gates.py -q` | 192 or more tests pass with `not benchmark` asserted; CI-parity tests still show the whole `-m` pair removed | 192 passed in 24.09 s |
| `skills/` six files | Quote drift and skill gates | `rg -c -F 'and not benchmark' skills/`; `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py` | seven quotes updated across six files; both gates report no finding | six files with seven occurrences of the pre-change string |
| whole suite | Full gate mode once at the end of the Plan's diff | `uv run python tools/run_validation_gates.py --full` | no failure (UNK-04 resolved by `876b3a668`; the 17 `tests/deploy/` failures pass at HEAD `3ed3f89d0`); `--cov` and `diff-cover` skipped (no `scripts/` change) | HEAD filtered run at plan time: `17 failed, 20583 passed, 1 skipped, 52 warnings in 313.36s` (HEAD `69fb93ecf`); `uv run python tools/check_test_taxonomy.py` → no findings |

## Risks
- **Risk**: the wall-time saving is measured on a loaded host (the Issue's earlier figures spread from 239.53 s
  to 414.55 s for the same command), so a single before-and-after pair could overstate the saving. →
  **Mitigation**: `AC-2` makes the exact selection delta (45 tests) the primary criterion and treats the wall
  time as recorded evidence rather than a claim; both runs are taken in the same session and Phase 1 re-measures
  them at implementation time.
- **Risk**: the filter string exists at 13 sites; a partially applied change would leave `rules/toolchain.md`
  and the gate machinery disagreeing, which is the stale-claim failure mode this repository's rules name. →
  **Mitigation**: `AC-1` is written as a negative search — no remaining occurrence of the pre-change string
  outside `plans/`, `implementations/`, and `issues/` — and Phase 3 runs the constant-pinning tests before Phase
  4 starts.
- **Risk**: excluding the group hides it. A maintainer could stop running the benchmark at all, and the
  performance criterion in `docs/22_mcp/mcp_04_04_mdq.md` stays unmeasured. → **Mitigation**: the new note and
  step are required by `REQ-005` with the measured 352.79 s cost written next to them, so the on-demand run is
  documented with its price rather than left implicit (`UNK-01` alternative (b) is the recorded fallback).
- **Risk**: `rules/toolchain.md` is the highest-churn file in this Plan (21 commits in 30 days) and the
  repo_scan marker normalization Plan edits the same section, so citations in this Plan can shift before the
  change lands. → **Mitigation**: Phase 1 re-verifies every citation at the then-current HEAD; the overlap is
  judged compatible in Assumptions, and if both Plans collide on the same note the implementation stops and
  reports before editing.
- **Risk**: `tox -e cov` was red at the plan-time HEAD for the environment reason in
  `UNK-04`, so its result could not confirm the filter change. → **Mitigation (resolved)**: `876b3a668`
  fixed the environment; `uv run tox -e cov` completes at HEAD `3ed3f89d0` (`cov: OK`), so the `tox`
  evidence is now direct, and the change summary still records which command produced the evidence.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Baseline and decision capture | Completed | 20261225 | 20261225 | Baseline re-recorded at `a39a7fd9e`; UNK-01 recommended option confirmed by review |
| 2 | Phase 2: Canonical rule text | Completed | 20261225 | 20261225 |  |
| 3 | Phase 3: Coverage environment and gate machinery | Completed | 20261225 | 20261225 |  |
| 4 | Phase 4: Skill quotes | Completed | 20261225 | 20261225 |  |
| 5 | Phase 5: Test alignment and verification | Completed | 20261225 | 20261225 | 192 tool tests pass; AC-2 count 20538/20799 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-175643_01_rules_toolchain.md.md | 1,2,4,5 | Procedure | Completed | — | — |
| implementations/20261224-175643_02_tox.ini.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261224-175643_03_tools__validation_gate_toolchain.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-175643_04_tools_run_tests_isolated.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-175643_05_tools_select_cycle_tests.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-175643_06_skills_python-test-and-fix_workflow.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-175643_07_skills_python-test-and-fix_workflow-edge.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-175643_08_skills_python-implementation_workflow.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-175643_09_skills_python-debug-root-cause_workflow.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-175643_10_skills_git-commit-and-sync_workflow.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261224-175643_11_skills_code-implementation_workflow-edge.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111434_taudit003_benchmark-group-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-143410
- **Evidence revision**: 3ed3f89d0aee41b82a7b53eb352a4586a6543635
- **Related target files**: `rules/toolchain.md`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `tools/run_tests_isolated.py`, `tools/select_cycle_tests.py`, `skills/python-test-and-fix/workflow.md`, `skills/python-test-and-fix/workflow-edge.md`, `skills/python-implementation/workflow.md`, `skills/python-debug-root-cause/workflow.md`, `skills/git-commit-and-sync/workflow.md`, `skills/code-implementation/workflow-edge.md`, `tests/tools/test_run_tests_isolated.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (second bullet); Problem; Acceptance Criteria (first, second bullets) | `rules/toolchain.md` | 1, 2, 5 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-005 | Required Changes (third bullet); Unresolved Questions (both) | `rules/toolchain.md` | 1, 2, 5 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-007 | Constraints (first bullet); Acceptance Criteria (second bullet) | `rules/toolchain.md` | 1, 2, 5 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-002 | Required Changes (second bullet); Target Files or Areas (`tox.ini`) | `tox.ini` | 3 | AC-1 | uv run tox -e cov -- tests/mcp_servers/mdq -q (fallback direct pytest run, UNK-04) | Explicit in issue |
| REQ-003 | Required Changes (second bullet); Constraints (third bullet) | `tools/_validation_gate_toolchain.py` | 3 | AC-1, AC-5 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Required Changes (second bullet); Constraints (third bullet) | `tools/run_tests_isolated.py` | 3 | AC-1, AC-7 | `tests/tools/test_run_tests_isolated.py` | Explicit in issue |
| REQ-006 | Required Changes (fourth bullet); Testing Expectations (fifth bullet) | `tools/run_tests_isolated.py` | 3 | AC-1, AC-7 | `tests/tools/test_run_tests_isolated.py` | Explicit in issue |
| REQ-003 | Required Changes (second bullet); Constraints (third bullet) | `tools/select_cycle_tests.py` | 3 | AC-1, AC-2 | `tests/tools/test_select_cycle_tests.py` | Explicit in issue |
| REQ-004 | Required Changes (second bullet); Documentation Impact | `skills/python-test-and-fix/workflow.md` | 4 | AC-6 | rg -c -F 'and not benchmark' skills/ | Explicit in issue |
| REQ-004 | Required Changes (second bullet); Documentation Impact | `skills/python-test-and-fix/workflow-edge.md` | 4 | AC-6 | rg -c -F 'and not benchmark' skills/ | Explicit in issue |
| REQ-004 | Required Changes (second bullet); Documentation Impact | `skills/python-implementation/workflow.md` | 4 | AC-6 | rg -c -F 'and not benchmark' skills/ | Explicit in issue |
| REQ-004 | Required Changes (second bullet); Documentation Impact | `skills/python-debug-root-cause/workflow.md` | 4 | AC-6 | rg -c -F 'and not benchmark' skills/ | Explicit in issue |
| REQ-004 | Required Changes (second bullet); Documentation Impact | `skills/git-commit-and-sync/workflow.md` | 4 | AC-6 | rg -c -F 'and not benchmark' skills/ | Explicit in issue |
| REQ-004 | Required Changes (second bullet); Documentation Impact | `skills/code-implementation/workflow-edge.md` | 4 | AC-6 | rg -c -F 'and not benchmark' skills/ | Explicit in issue |
| REQ-006 | Required Changes (fourth bullet); Testing Expectations (fifth bullet) | `tests/tools/test_run_tests_isolated.py` | 3, 5 | AC-7 | `tests/tools/test_run_tests_isolated.py` | Explicit in issue |
| REQ-008 | Out of Scope; Target Files or Areas (last bullet) | N/A: verification only, no file row | 5 | AC-5 | git diff shows .github/workflows/ci.yml, pyproject.toml, tests/mcp_servers/mdq/test_mdq_benchmark.py absent | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-175643 -->
