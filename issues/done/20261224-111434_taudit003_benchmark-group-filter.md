# The benchmark test group is collected by every full run and measures nothing there

## Priority
Medium

## Summary
Exclude the `benchmark` marker group from the documented full-suite filters and run it as its own
step, or state in writing that it is meant to run inside the filtered suite.

## Background
`pyproject.toml:154` declares the marker: `benchmark: measurement tests run outside xdist;
pytest-benchmark disables itself under xdist`. One module uses it:
`tests/mcp_servers/mdq/test_mdq_benchmark.py:40` (`pytestmark =
[pytest.mark.characterization, pytest.mark.benchmark]`), and its docstring (lines 12-17) states the
prescribed run is `uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p
no:randomly` with no `-n`, because under `-n logical` "the plugin disables itself and each call runs
once, so every row reports `not measured`". Counts at HEAD `69fb93ecf`:
`uv run pytest tests/ -m benchmark --collect-only -q` → `45/20762 tests collected (20717 deselected)`;
`uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan"
--collect-only -q` → `20601/20762 tests collected (161 deselected)`, and the same filter with
`and not benchmark` added → `20556/20762 tests collected (206 deselected)`;
`rg -n -F 'not repo_scan' rules/toolchain.md tox.ini` → the three documented filters
(`rules/toolchain.md:98`, `rules/toolchain.md:139`, `tox.ini:26`) all end at `not repo_scan` and
name no `benchmark` exclusion; `rg -n -i benchmark rules/toolchain.md tox.ini` → no match in either
file. The filter string is hard-coded outside the rule documents too:
`rg -c -F 'not integration and not production_paths_allowed and not repo_scan' . --glob '!plans/**'
--glob '!implementations/**' --glob '!issues/**'` → 11 files, 13 occurrences — six `skills/` files,
`rules/toolchain.md` twice, `tox.ini`, `tools/_validation_gate_toolchain.py` (`TOOLCHAIN_MARKER`),
`tools/run_tests_isolated.py` (`MARKER_EXPRESSION`), and `tools/select_cycle_tests.py`
(`MARKER_FILTER`). `rg -c -F 'repo_scan' .github` → no match, so no CI workflow hard-codes the
filter. CI runs the group instead: `.github/workflows/ci.yml:95` runs
`uv run pytest -v -n logical --cov=scripts --cov-report= --junitxml=report.xml tests/` with no marker
filter, and its comment at line 90 states "All tests run, none deselected". Measured cost of the
documented filtered command at this HEAD (`uv run pytest tests/ -n logical -m "not integration and not
production_paths_allowed and not repo_scan" --durations=40`): `17 failed, 20583 passed, 1 skipped, 52
warnings in 313.36s`, in which 8 of the 40 reported durations belong to `test_mdq_benchmark.py` and
sum to 71.72 s of call time — `test_index[concurrency-32]` and its worker-level siblings are the
largest single contributor. The same command with `and not benchmark` added finished in `226.61s` with
`17 failed, 20538 passed, 1 skipped, 52 warnings` and 0 benchmark rows in its durations, so 45 tests
and 86.75 s of wall time separate the two runs taken in the same session. Run alone under the same
xdist mode the module costs 109.51 s (`uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -n
logical -m "not integration and not production_paths_allowed and not repo_scan" --durations=45` →
`45 passed, 5 warnings in 109.51s`), preceded by `PytestBenchmarkWarning: Benchmarks are automatically
disabled because xdist plugin is active.` In its prescribed mode the module costs 352.79 s and does
measure (`uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p no:randomly` →
`45 passed, 1 warning in 352.79s`, `test_index[concurrency-32]` mean 25,333 ms).

## Problem
The module exists to publish p50/p95/p99 measurements for the MDQ search, grep, index, refresh, and
rebuild operations. In every documented local run and in the gate suite it runs under xdist, where
the plugin cannot measure, so it costs 71.72 s of reported call time inside the filtered run's top-40
durations — 109.51 s measured on the module alone — and produces no measurement. Removing the group
from the same command moved the measured wall time from 313.36 s to 226.61 s in one session on this
host, 45 tests and 86.75 s apart; the one mode where the plugin measures costs 352.79 s serially. CI
runs the same 45 tests unfiltered under `-n logical` and also gets no report, because a passing
test's captured output is not surfaced per worker. No documented command runs the group in the mode
where it works. The `17 failed` in both measured runs are the pre-existing `tests/deploy/` failures
caused by `.python-version` naming Python 3.13 while this host resolves only 3.14, not a cost of this
group.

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
- The filter change must not deselect `characterization` or `contract` pins: the module carries
  `characterization` and `benchmark` at `tests/mcp_servers/mdq/test_mdq_benchmark.py:40`, so it holds
  exactly one of the two taxonomy markers `tools/check_test_taxonomy.py` governs (`TAXONOMY_MARKERS` at
  `:77`), and that checker reads markers from the AST (`:180`) rather than from a pytest selection, so
  no filter change reaches it.

## Acceptance Criteria
- `rg -n -F 'not benchmark' rules/toolchain.md tox.ini tools/` reports the three documented filters
  and the three `tools/` constants, or the report says explicitly why the group is kept inside them.
- `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not
  repo_scan and not benchmark"` finishes faster than the wall time measured for the same command with
  the group included at this HEAD (`313.36 s` kept versus `226.61 s` excluded), the new wall time and
  pass count are recorded, and the recorded selection delta is exactly the 45 tests the group
  contributes (`20601/20762` becomes `20556/20762`).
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
  intended set. At this HEAD `uv run tox -e cov` fails on this host with `error: No interpreter found
  for Python 3.13` (`.python-version` was added by `aab8774d2` while the host resolves 3.14), so run
  the equivalent `uv run pytest tests/mcp_servers/mdq -n logical --cov=scripts --cov-report= -m "<filter>"`
  and say which command produced the evidence.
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
