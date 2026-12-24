# The benchmark test group is collected by every full run and measures nothing there

## Priority
Medium

## Summary
Exclude the `benchmark` marker group from the documented full-suite filters and run it as its own
step, or state in writing that it is meant to run inside the filtered suite.

## Background
`pyproject.toml:155` declares the marker: `benchmark: measurement tests run outside xdist;
pytest-benchmark disables itself under xdist`. One module uses it:
`tests/mcp_servers/mdq/test_mdq_benchmark.py:40` (`pytestmark =
[pytest.mark.characterization, pytest.mark.benchmark]`), and its docstring (lines 12-17) states the
prescribed run is `uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p
no:randomly` with no `-n`, because under `-n logical` "the plugin disables itself and each call runs
once, so every row reports `not measured`". Counts at HEAD `1ccb5881b`:
`uv run pytest tests/ -m benchmark --collect-only -q` → `45/20718 tests collected (20673 deselected)`;
`rg -n -F 'not repo_scan' rules/toolchain.md tox.ini` → the three documented filters
(`rules/toolchain.md:98`, `rules/toolchain.md:139`, `tox.ini:26`) all end at `not repo_scan` and
name no `benchmark` exclusion; `rg -n 'benchmark' rules/toolchain.md tox.ini` → no match in either
file. The filter string is hard-coded outside the rule documents too:
`rg -c -F 'not integration and not production_paths_allowed and not repo_scan' . --glob '!plans/**'
--glob '!implementations/**' --glob '!issues/**'` → 11 files, 13 occurrences — six `skills/` files,
`rules/toolchain.md` twice, `tox.ini`, `tools/_validation_gate_toolchain.py` (`TOOLCHAIN_MARKER`),
`tools/run_tests_isolated.py` (`MARKER_EXPRESSION`), and `tools/select_cycle_tests.py`
(`MARKER_FILTER`). `rg -c -F 'repo_scan' .github` → no match, so no CI workflow hard-codes the
filter. CI runs the group instead: `.github/workflows/ci.yml:95` runs
`uv run pytest -v -n logical --cov=scripts --cov-report= --junitxml=report.xml tests/` with no marker
filter, and its comment at line 91 states "All tests run, none deselected". Measured cost of the
documented filtered command at this HEAD (`uv run pytest tests/ -n logical -m "not integration and not
production_paths_allowed and not repo_scan" --durations=40`): 414.55 s for
`20556 passed, 1 skipped, 52 warnings`, in which 18 of the 40 reported durations belong to
`test_mdq_benchmark.py` and sum to 168.63 s of call time — the largest single contributor, led by
`test_index[concurrency-32]` at 62.93 s and `test_index[concurrency-8]` at 22.48 s. The same command
with `and not benchmark` added finished in 239.53 s, and a repeat of the filtered run finished in
336.27 s, so the wall-time spread across runs is wide and the two figures bound the saving rather
than state it precisely. Run alone under the same xdist mode the module costs 137.53 s
(`uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -n logical -m "not integration and not
production_paths_allowed and not repo_scan" --durations=45` → `45 passed, 5 warnings in 137.53s`),
preceded by `PytestBenchmarkWarning: Benchmarks are automatically disabled because xdist plugin is
active.`

## Problem
The module exists to publish p50/p95/p99 measurements for the MDQ search, grep, index, refresh, and
rebuild operations. In every documented local run and in the gate suite it runs under xdist, where
the plugin cannot measure, so it costs 168.63 s of reported call time inside the filtered run's
top-40 durations — 137.53 s measured on the module alone — and produces no measurement. Removing the
group from the same command moved the measured wall time from 414.55 s to 239.53 s, although a repeat
run that kept the group finished in 336.27 s, so machine load is a confound and the saving is a range,
not a fixed number. CI runs the same 45 tests unfiltered under `-n logical` and also gets no report,
because a passing test's captured output is not surfaced per worker. No documented command runs the
group in the mode where it works.

## Reason for Change
The cost is paid by every local full run and by `tools/run_validation_gates.py --full`, and the
owner decision the module exists to inform (`REQ-002`/`AC-2` thresholds) cannot be made from the
runs that actually happen.

## Implementation Intent
Add `and not benchmark` to the three documented filter strings, and record the module's own command
as the step that runs the group, where it measures. If the owner instead decides the group belongs
inside the filtered run, write that decision and the reason into `rules/toolchain.md` section 6 next
to the `repo_scan` note, so the omission is deliberate rather than an oversight.

## Target Files or Areas
- `rules/toolchain.md` sections 6 and 7 (the two filter commands, lines 98 and 139)
- `tox.ini` (`cov` environment command, line 26)
- `tools/_validation_gate_toolchain.py` (`TOOLCHAIN_MARKER`), `tools/run_tests_isolated.py`
  (`MARKER_EXPRESSION`), `tools/select_cycle_tests.py` (`MARKER_FILTER`) — each stores the filter
  string as a constant
- `skills/python-test-and-fix/workflow.md`, `skills/python-test-and-fix/workflow-edge.md`,
  `skills/python-implementation/workflow.md`, `skills/python-debug-root-cause/workflow.md`,
  `skills/git-commit-and-sync/workflow.md`, `skills/code-implementation/workflow-edge.md` — each
  quotes the filter string (`skills/` is the canonical tree; `.opencode/skills` is a symlink to it)
- `tests/mcp_servers/mdq/test_mdq_benchmark.py` (only if the group must also leave the CI matrix)

## Required Changes
- Decide: exclude the group from the documented filters, or document its inclusion.
- If excluded: append `and not benchmark` to the filter in `rules/toolchain.md:98`,
  `rules/toolchain.md:139`, `tox.ini:26`, the three `tools/` marker constants, and the six `skills/`
  files that quote the same string verbatim.
- Add the separate benchmark step to `rules/toolchain.md` section 6's optional commands, using the
  module's documented invocation without `-n`.
- Keep `tests/tools/test_run_tests_isolated.py`'s expectations aligned with the constant it pins.

## Constraints
- Recorded baseline commands are literal: `plans/done/` documents and any baseline file that stores
  the filter string reproduce a run by copying it. Changing the string does not change recorded
  history; state that in the change summary rather than rewriting recorded commands.
- CI parity: `tools/run_validation_gates.py --full --ci-parity` removes the filter
  (`rules/toolchain.md` section 7), so the group still runs there; the decision must say whether CI
  continues to collect 45 tests that measure nothing.
- The filter string is gate machinery, not only prose: `tools/run_tests_isolated.py` is the
  documented isolation mechanism and `tools/_validation_gate_toolchain.py` feeds
  `tools/run_validation_gates.py`, so the three constants must change in the same commit as the rule
  text, and the change must stay compatible with the gate's own selection.
- `pytest-benchmark>=4.0` is a declared dependency (`pyproject.toml:60`) and stays installed either
  way.
- The filter change must not deselect `characterization` or `contract` pins: the module carries both
  markers, so `tools/check_test_taxonomy.py`'s marker rules still see its defs in the taxonomy
  runs it governs.

## Acceptance Criteria
- `rg -n -F 'not benchmark' rules/toolchain.md tox.ini tools/` reports the three documented filters
  and the three `tools/` constants, or the report says explicitly why the group is kept inside them.
- `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not
  repo_scan and not benchmark"` finishes faster than the two wall times measured for the same command
  with the group included at this HEAD (414.55 s and 336.27 s), and the new wall time and pass count
  are recorded.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p no:randomly` reports
  measured rows (no `not measured`), and its output is captured to a file outside the repository.
- Each of the six `skills/` files that quote the filter string quotes the changed string, and the
  three `tools/` constants match `rules/toolchain.md` exactly.

## Testing Expectations
- Selection: `uv run pytest tests/ -m benchmark --collect-only -q` and the filtered run's collected
  count, recorded before and after.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"`, plus the benchmark step on its own.
- `uv run tox -e cov -- tests/mcp_servers/mdq -q` to confirm the `cov` environment still selects the
  intended set.
- `uv run pytest tests/tools/test_run_tests_isolated.py tests/tools/test_select_cycle_tests.py -q` if
  the marker constants change, to confirm the tools that store them still select what they claim.
- No `scripts/` change, so `--cov` and `diff-cover` are unaffected.

## Documentation Impact
`rules/toolchain.md` section 6 gains (or explicitly omits) the benchmark step and its measured cost.
The six `skills/` files that quote the filter string must be updated in the same change so quoted
commands do not drift from the canonical one. No `docs/*.md` change is required by
`docs/00_index.md`'s task-scope mapping.

## Out of Scope
- Choosing or writing the `embed_workers`-style threshold values the benchmark informs.
- Changing what the benchmark measures or how long each measurement runs.
- Adding the group to, or removing it from, the CI matrix, beyond what the filter decision implies.
- The `repo_scan` marker boundary question (see issues/20261224-111432_taudit001_repo-scan-marker-normalization.md).

## Dependencies
Sequenced with issues/20261224-111432_taudit001_repo-scan-marker-normalization.md: both issues edit `rules/toolchain.md` section 6 and `tox.ini`.
No functional dependency.

## Unresolved Questions
- Should CI keep collecting the 45 tests that measure nothing under xdist, or run them serially in a
  dedicated job?
- Should the measurement output be recorded anywhere durable (a file under `docs/`, a run artifact,
  or nothing at all), given a captured stdout from a passing test is not surfaced?

## AI Implementation Instruction
Edit every occurrence of the filter string found by `rg -n -F 'not repo_scan'` outside
`plans/` and `implementations/`; skip recorded history in `plans/` and `implementations/`. Measure
the wall time before and after in the same mode and report both numbers. Do not add the benchmark to
any gate without the owner's decision.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111434
- **Related target files**: `rules/toolchain.md`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `tools/run_tests_isolated.py`, `tools/select_cycle_tests.py`, `skills/python-test-and-fix/workflow.md`, `skills/python-test-and-fix/workflow-edge.md`, `skills/python-implementation/workflow.md`, `skills/python-debug-root-cause/workflow.md`, `skills/git-commit-and-sync/workflow.md`, `skills/code-implementation/workflow-edge.md`, `tests/tools/test_run_tests_isolated.py`, `tests/tools/test_select_cycle_tests.py`, `tests/mcp_servers/mdq/test_mdq_benchmark.py`
