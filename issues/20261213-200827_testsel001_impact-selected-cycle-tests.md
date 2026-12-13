# Run impact-selected tests per implementation cycle, and the full suite at the end of a batch and in CI

## Priority
Medium

## Summary
Each `code-implementation` cycle runs the whole test suite once (about 200 s locally after the coverage and `repo_scan` changes, about 430 s with coverage before them), even when the change touches one leaf module. `pytest-testmon` can narrow a run to the tests a change affects, but its data is stale and it is blind to non-Python inputs, so the documented use is ineffective today. Make the impact selection real and state a policy: a cycle runs the selected tests and the gates, and the full suite runs at the end of a batch and in CI. The outcome is that the test time of a cycle that changes a leaf module drops from minutes to seconds, with a stated fallback to the full suite for the changes the selection cannot see.

## Background
- Evidence (confirmed, repository): `skills/code-implementation/workflow.md:399` tells the executor to determine the targeted scope with `uv run pytest --testmon-forceselect -m "..." tests/`, and `skills/code-implementation/workflow.md:413` requires the full suite exactly once per run unit (a single procedure, or the end of a plan batch or release unit). `skills/python-test-and-fix/workflow.md:298-299` says to iterate with `--testmon-forceselect` and run the full, non-testmon suite once before completing.
- Evidence (confirmed, local measurements of 2026-12-13 on an 8-logical-CPU host): the local full suite without coverage and with the `repo_scan` tests deselected takes about 200 s; with coverage it took 429 s. Six full runs of that kind were made in the 2026-12-13 cycles. CI runs every test in 4 to 7 minutes (`.github/workflows/ci.yml:95`).
- Evidence (confirmed): `.testmondata` was last written on 2026-11-29 (about 17.7 MB). With it, `--testmon-forceselect` selected 19589 of 19732 tests, that is nearly everything, and collection took 31.9 s against 12.2 s without testmon. The file is local state: it is ignored by `.gitignore` (lines 250-252) and not tracked.
- Evidence (confirmed, a fresh database built in a scratch worktree at the pushed `HEAD`, then probed with real code changes there; the main checkout was not touched): no change selects 1 test (the one that had failed in the build run); a module-level statement added to `tools/amend_plan.py` selects 44 tests; to `tools/_workitem_markdown.py` (a shared base) 599; to `scripts/mcp_servers/shell/subprocess_runner.py` 104; a new test in one test file 16; `scripts/shared/config_loader.py` (imported everywhere) all 19589. Selection took 5 to 8 s, and 24 s for the full selection. Building the database took one full run (602 s under CPU contention).
- Evidence (confirmed, same scratch worktree): testmon does not notice a changed non-Python file that tests read: an added line in `templates/plan.md`, and an added key in `config/git_mcp_server.toml`, each selected only the one previously failed test. 92 test files reference `config/*.toml` directly (`rg`), and 2 reference `templates/plan.md`. A comment-only change is also not detected, which is correct.
- The CI is the safety net: it runs every test regardless of this change.

## Problem
- The per-cycle full-suite run is the largest remaining test cost of the flow, and it repeats a run whose result almost always equals the previous cycle's (the failures seen were known or flaky).
- The documented impact selection does not work as written: the data is stale, so it selects nearly everything and slows the collection down.
- Even with fresh data, the selection would silently miss a change to a config file, a template, or other non-Python input that tests read, and (not verified) code that tests run in a subprocess.

## Reason for Change
The test run is where a cycle waits longest, and the flow repeats it. The measured selection is small for the common case (a leaf module or a test file), so the saving is large, while a stated policy and escalation rules keep the cases the selection cannot see on the full-suite path. Nothing makes it urgent beyond the repeated cost.

## Implementation Intent
- One command decides the test scope of a cycle, instead of prose rules in skills (the skill files are at their size baselines): it reports the selected tests from a fresh testmon database, and escalates to a wider scope or to the full suite when the change touches a path that testmon cannot see (`config/`, `templates/`, `schemas/`, `deploy/`, `docs/`, `skills/`, `rules/`, and similar) or when the database is missing or older than a stated bound.
- State the policy in the two places that own it: a cycle runs the selected tests and the gates; the full suite runs at the end of a plan batch or release unit and in CI; a change that the selection escalates runs the wider scope in the cycle.
- Define how the database is refreshed (when and by what command), because a stale database is worse than none.
- Keep CI unchanged.

## Target Files or Areas
- `skills/code-implementation/workflow.md` (Step 4 and the batch-mode text; at its size baseline, so wording moves to `skills/code-implementation/workflow-edge.md` or shrinks)
- `skills/code-implementation/workflow-edge.md`
- `skills/python-test-and-fix/workflow.md` (the existing testmon guidance)
- `rules/toolchain.md` (sections 6 and 7)
- a tool under `tools/` that decides the scope (new, or an option of `tools/run_validation_gates.py`; the owner decides under Unresolved Questions), its test module, and `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Decide and implement the refresh of `.testmondata`, and the rule that detects a missing or too old database and falls back to the full suite, reported in the output.
- Implement the scope decision with the escalation rules for the untracked paths, and test each rule.
- Replace the testmon command and the "full suite once per cycle" statement of the workflow with the policy above, within the skill size baselines.
- Record a measured before and after of the per-cycle test time for at least three representative changes (a leaf tools module, a shared tools module, a `scripts/` module with its tests).

## Constraints
- CI keeps running every test; `.github/workflows/ci.yml` is not changed.
- A cycle must not report success on a selection that is empty because the database is stale; the fallback must run the full suite.
- No test is skipped, xfailed, or deselected by the selection beyond what the existing markers do; a failure found by a wider run is reported, never hidden.
- The skill files stay within their size baselines (`uv run python tools/check_skill_size.py`).

## Acceptance Criteria
- After a database refresh, a change to a leaf tools module runs its selected tests in under 60 s in total, and the command prints the scope it chose and why.
- A change to `config/*.toml` or `templates/*.md` is escalated by a documented rule and is not left at the one-test selection.
- With a missing or stale database the command runs the full suite and says so.
- The workflow text states the per-cycle and end-of-batch policy, and `uv run python tools/check_skill_size.py` passes.
- A recorded before and after for three representative changes shows the per-cycle test time and the escalation behavior.

## Testing Expectations
- Unit tests of the scope decision and the escalation rules with a stand-in for the testmon call and for the database age.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed tool files, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skill_size.py`, and `uv run python tools/run_validation_gates.py`.
- A manual run in a scratch worktree for the measurements, so the main checkout's database is not disturbed.

## Documentation Impact
Update `skills/code-implementation/workflow.md` and `workflow-edge.md` (intent: a per-cycle selected run and the batch-end full run; boundaries: the escalation paths and the stale-database fallback), `rules/toolchain.md` sections 6 and 7, and the tool's row in `tools/TOOL_DESCRIPTIONS.md`. Do not restate implementation detail that the tool owns.

## Out of Scope
- Changing CI, the marker filters, the coverage choice (done separately), or the number of xdist workers.
- Making individual slow tests faster, and the host-specific failures of the firejail tests.
- Replacing testmon with another selection tool.

## Dependencies
N/A: none. The sibling check found no open issue or in-flight plan that names testmon. The open issues `ciparity001` (an opt-in CI-parity full run), `basecmp001` (classifying a new test failure), and `ciresult001` (a per-commit CI result) are compatible with this change and strengthen its safety net, but none blocks it.

## Unresolved Questions
- 不明: whether tests that run server code in a subprocess (for example `tests/mcp_servers/test_config_isolation_import.py` and `tests/agent/test_http_lifecycle_env_allowlist_integration.py`) are tracked by testmon at all; if they are not, a change to the code they import is missed and the scope rule must name them.
- 不明: the right refresh trigger (after each full run, after a sync that brings other sessions' commits, or on demand), and the age bound for a stale database.
- 不明: whether the scope decision belongs in a new tool or as an option of `tools/run_validation_gates.py`.
- 不明: whether a selection from a database built with random test order (`pytest-randomly`) and `xdist` differs from a serial one; the fresh database of the measurements above was built with `xdist` and gave stable results for the probes.

## AI Implementation Instruction
- Measure before and after in a scratch worktree; do not rebuild the main checkout's `.testmondata` as a side effect of a test.
- Keep the escalation rules conservative: when a changed path is not understood, run the full suite.
- Do not change CI or deselect tests; stop and report if a rule would hide a failure.
- Keep the skill edits within the size baselines, moving text to the edge file when needed.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-200827
- **Related target files**: `skills/code-implementation/workflow.md`, `skills/code-implementation/workflow-edge.md`, `skills/python-test-and-fix/workflow.md`, `rules/toolchain.md`, `tools/TOOL_DESCRIPTIONS.md`
