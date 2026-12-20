## Goal
- Make `tools/check_ci_results.py` answer the question asked after every push: for one commit, print its CI run state, the failed jobs and steps, the failed tests grouped by error text with counts, the failed `pre-commit` hook ids, and which failures the known-failure baseline already knows, in one read-only command.

## Priority
Medium

## Scope
- **In-Scope**: a commit selector in `tools/check_ci_results.py` (SHA or short prefix) that reports one run's state, failed jobs with failed steps, failed tests grouped by the summary line's error text, and failed hook ids; a bounded polling wait option; baseline marking of each failed test through the existing baseline reader; the new unit tests; the tool's inventory row and its operational-notes section.
- **Out-of-Scope**: re-running a CI job, any write-capable `gh` call, and changes to `.github/workflows/ci.yml`; fixing the failures the tool reports and changing the baseline file; the sibling tools in this batch (the baseline compare tool and the two plan-tool issues); a second CI-report tool.
- **Dependencies**: N/A: none. The Step 1 claim that no open Issue or in-flight Plan names the tool no longer holds as written: three sibling Plans in this batch (`plans/20261214-002207_basecmp001_baseline-rerun-classify.md`, `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md`, `plans/20261214-012117_ciparity001_ci-parity-full-run.md`) name `tools/check_ci_results.py` in their `tools/TOOL_DESCRIPTIONS.md` overlap assumptions, and `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` overlaps the same inventory file. None of them holds a row for this tool or changes its behavior, so the naming is a shared-file overlap, not an ordering dependency (`tools/compute_plan_dependency_order.py`: Ready, no gate).

## Background
- `tools/check_ci_results.py` groups tests that failed in two or more examined runs (its module docstring `:1-24`). Its only process-spawn point `_run_gh` accepts vectors whose first two elements are `("run", "list")` or `("run", "view")` and raises `ValueError` otherwise (`:38`, `:59-68`). It fetches failed logs with `gh run view <id> --log-failed` (`:237`), and `parse_failed_tests` keeps only `FAILED <nodeid>` while dropping everything after ` - ` (`:42`, `:95-111`). `main` builds only `--limit`, `--workflow`, `--branch`, and `--before` (`:152-172`): no commit selector, no wait option, no hook-name report (checked in Step 2).
- The Issue's cited evidence holds at HEAD `d1e25aa34`: the allowlist line, the `--log-failed` call, and the dropped message are where the Issue says they are; the Issue's `tools/check_ci_results.py:95-99` is the docstring of `parse_failed_tests`, whose body runs to `:111` (checked in Step 2).
- The tool has no consumers besides its own test module: `rg -l -F "check_ci_results"` over `scripts/`, `tools/`, `tests/` returns `tools/check_ci_results.py`, `tests/tools/test_check_ci_results.py` (imports `RunRecord`, `group_repeats`, `parse_failed_tests`, `:17-18`), the inventory row `tools/TOOL_DESCRIPTIONS.md:195`, the operational notes `rules/toolchain-extras.md:28-32`, an unrelated naming reference in `tests/tools/test_run_tests_at_ref.py:4`, and `tools/check_archived_status_baseline.txt:451` (an archived-procedure path list, not a call site) (checked in Step 3).
- The baseline reader the Issue names exists: `tools/compare_test_baseline.py` owns `load_baseline` (`:112-130`), `DEFAULT_BASELINE` (`:40`), and the baseline format (`tools/known_test_failures_baseline.txt:1-7`). At HEAD that file holds 7 comment lines and zero entries, so every failure is currently "not in the baseline" (checked in Step 3).
- Real CI evidence, measured with the allowlisted vectors at HEAD `d1e25aa34` on 2026-12-14: run `49086513064` `--log-failed` yields 48,289 lines with job prefixes `lint` (1,511 lines) and `test` (46,778), 5 `FAILED` summary lines with 5 distinct error texts, and the hook failure printed as `ruff format....Failed` followed by `- hook id: ruff-format`. Runs `49102443253` and `49094756668` contain only `test` prefixes (their `lint` job succeeded, confirmed job-by-job with `gh run view <id> --json jobs`), each with 1 `FAILED` line. Across the 11 red runs sampled (`49073472646`, `49074222312`, `49074687889`, `49076095831`, `49078914366`, `49079647562`, `49082642650`, `49085325860`, `49086513064`, `49094756668`, `49102443253`) the summary block holds 1-10 `FAILED` lines and no `ERROR` form (checked in Step 3).
- The two id shapes differ. The baseline records `classname::name` (removed rows in `git log -p -- tools/known_test_failures_baseline.txt`, for example `tests.tools.test_legacy_memory_surface_inventory::test_memory_route_match_the_enumeration`), while the CI log gives the pytest nodeid `tests/tools/test_legacy_memory_surface_inventory.py::test_memory_route_match_the_enumeration` for the same test (run `49086513064`). `tools/check_test_taxonomy.py:454` already converts in the opposite direction (`classname.replace(".", "/") + ".py"`) (checked in Step 3).
- CI verdict semantics matter to the report: in `.github/workflows/ci.yml` the `Run tests` step is `continue-on-error: true` and the `Test taxonomy report` step (`uv run python tools/check_test_taxonomy.py --junit-xml report.xml`) is the step that decides the `test` job's exit code; the `lint` job runs `uv run pre-commit run --all-files` as its `Pre-commit` step (checked in Step 3).
- `gh` is authenticated and both allowlisted vectors work on this host, re-verified this cycle with `gh run list` and `gh run view` against the runs above; `rules/toolchain-extras.md:23-25` records the same fact as of 2026-11-21 (checked in Step 3).

## Problem
The tool cannot answer a per-commit question: it has no commit selector, it cannot wait for a run that is still in progress, it discards the error text that groups failures by cause, and it does not name the failed lint hook. Each use therefore falls back to hand-written `gh` and `grep` pipelines, which are slow, easy to get wrong, and not reviewed.

## Reason for Change
Checking CI after a push is a step of every pipeline cycle and its result decides the next action, so the cost repeats. The read-only guarantee of the tool (a fixed allowlist of `gh` vectors) is the reason to extend it rather than add a second tool that spawns `gh`.

## Implementation Intent
Extend the existing tool with a per-commit mode behind new options; do not add a new tool and do not add a second process-spawn point. Keep the read-only allowlist: waiting is polling `gh run view`, not `gh run watch`. Keep the current default report byte-identical. Compare failed tests with `tools/known_test_failures_baseline.txt` through the existing baseline reader, so the output says which failures are known.

## Requirements
- `REQ-001`: `tools/check_ci_results.py` gains a commit selector (`--commit <sha-or-prefix>`) that resolves the commit's run inside the existing `--workflow`/`--branch` window and reports that run's state (status and conclusion) plus each failed job with its failed step names.
- `REQ-002`: the per-commit mode groups the run's failed tests by the error text of the pytest summary line (`FAILED` and `ERROR` forms), printing each group's count and one example nodeid.
- `REQ-003`: the per-commit mode names the failed `pre-commit` hook ids found in the failed-step log (`- hook id: <id>`), and degrades to the failed job name when no hook line is present.
- `REQ-004`: a wait option polls the run with `gh run view` at a fixed interval up to a bound, reports `unfinished` when the bound passes, and never reaches a vector outside the allowlist.
- `REQ-005`: each reported failed test is marked `known` or `not in baseline` against `tools/known_test_failures_baseline.txt`, read through `tools/compare_test_baseline.py`'s `load_baseline`, after normalizing the CI nodeid to the baseline's `classname::name` form.
- `REQ-006`: the allowlist, the `0`/`1`/`2` exit-code contract, and the default invocation and its output stay unchanged; the new behavior lives behind new options.
- `REQ-007`: `tools/TOOL_DESCRIPTIONS.md`'s row and the `rules/toolchain-extras.md` section state the per-commit intent, the new options, and the read-only constraint.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b; the pre-freeze checks
(`tools/finalize_plan.py --apply`) passed, and the overlap report
(`tools/check_plan_target_overlaps.py`: one finding on `tools/TOOL_DESCRIPTIONS.md`, judged
compatible in `Assumptions`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_ci_results.py` | Modify | the only file that spawns `gh` and parses its output; it lacks the commit selector, the error-text grouping, the hook-id report, the wait option, and the baseline marking, and all five must land behind new options so the default path stays unchanged | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 | `:152-172` builds only `--limit`/`--workflow`/`--branch`/`--before`; `:38` and `:59-68` hold the allowlist; `:42` and `:95-111` drop the message after ` - `; `:237` is the only `run view` call site; 10,703 B against the 32768 B tools gate | `tests/tools/test_check_ci_results.py` | Verified |
| `tests/tools/test_check_ci_results.py` | Modify | companion of the tool row: the new grouping, hook-id, baseline-marking, wait-loop, and selector behavior needs tests, and the existing `FakeGh` (`:59-105`) must also answer `run view --json` calls | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 | 395 lines with `TestParsing`, `TestGrouping`, `TestAllowlist`, `TestExitCodes`, `TestBeforeFilter` and the injected-runner convention `tests/tools/test_run_tests_at_ref.py:4` follows; no test covers a commit selector, hook ids, the baseline, or a wait loop | `tests/tools/test_check_ci_results.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | the inventory row describes only the repeat-grouping behavior and must name the per-commit mode and its options | `REQ-007`; AC-7 | `tools/TOOL_DESCRIPTIONS.md:195` is the tool's row; `tools/check_tool_descriptions_sync.py` compares the row set with `tools/*.py` (no row is added or removed here) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |
| `rules/toolchain-extras.md` | Modify | the "Scheduled CI Result Check" section documents only the scheduled defaults and must record the per-commit command, its options, and the read-only constraint | `REQ-007`; AC-7 | `rules/toolchain-extras.md:22-41` holds the section, including the command and exit-code lines at `:28-32`; `tools/check_skill_size.py --headroom` measures 2,398 B against the 20480 B ceiling (18,082 B headroom) | `tests/tools/test_check_skill_size.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/compare_test_baseline.py` | owns `load_baseline` (`:112-130`), `DEFAULT_BASELINE` (`:40`), and the baseline line format the marking compares against; read and imported, never edited | `REQ-005` |
| `tools/known_test_failures_baseline.txt` | the compared baseline and the record of the `classname::name` id form (`:1-7`); zero entries at HEAD; must stay unchanged | `REQ-005` |
| `tools/check_test_taxonomy.py` | `:454` converts a JUnit classname back to a module path, the existing evidence of the two id shapes and their conversion | `REQ-005` |
| `tools/run_tests_isolated.py` | `:7` and `:62-63` show the alternative delegation pattern (spawning `tools/compare_test_baseline.py`), which this Plan rejects because the tool documents `_run_gh` as its only spawn point | `REQ-005`, `REQ-006` |
| `.github/workflows/ci.yml` | the log and step shapes the parsers must match: `Run tests` is `continue-on-error`, `Test taxonomy report` decides the `test` job, `Pre-commit` is a `lint` step | `REQ-001`, `REQ-003` |
| `rules/tool-gates.md` | gate rows 21 and 22 state the tools size gate and its shrink-only baseline; read to keep the new code inside the gate, not edited | `REQ-006` |
| `templates/issue.md` | names the Issue fields this Plan maps, including the two `不明` Unresolved Questions carried to `Unknowns` | `REQ-001`, `REQ-004` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `uv run python tools/check_ci_results.py --commit <sha-or-prefix>` prints the resolved run id, its status and conclusion, and every failed job with its failed step names, for a run that has failures; the resolved run is the newest match for that commit in the `--workflow`/`--branch` window and the number of matches is reported.
- AC-2 (`REQ-002`): the same output groups the failed tests by error text, each group showing its count and one example nodeid, for fixture logs that contain `FAILED` and `ERROR` summary lines.
- AC-3 (`REQ-003`): a fixture log holding `ruff format....Failed` plus `- hook id: ruff-format` reports the hook id `ruff-format`; a fixture log with a failed job and no hook line reports the job name instead.
- AC-4 (`REQ-004`): with the wait option and a patched `gh` runner whose run turns `completed` after N polls, the tool returns the completed report; with a runner that never completes, it prints `unfinished` after the bound, records only allowlisted vectors, and sleeps only between polls.
- AC-5 (`REQ-005`): against a planted baseline file, a failed test whose normalized id is present is marked `known` and one that is not is marked `not in baseline`; with the repository baseline's zero entries every reported failure is `not in baseline`, and `tools/known_test_failures_baseline.txt` is not modified.
- AC-6 (`REQ-006`): `uv run pytest tests/tools/test_check_ci_results.py -q -p no:randomly` passes with its existing nodes unchanged, `uv run python tools/check_ci_results.py` with no new option prints the same report as before the change, and a disallowed vector still raises `ValueError` before any spawn (exit `2` for a `gh` read failure is unchanged).
- AC-7 (`REQ-007`): `tools/TOOL_DESCRIPTIONS.md`'s row and the `rules/toolchain-extras.md` section name the per-commit mode, its options, and the read-only constraint; `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/check_skill_size.py` exit 0.

## Tests
- T-001 (`REQ-001`, `REQ-002`, `REQ-003`): new fixture-log nodes in `tests/tools/test_check_ci_results.py` built with the module's existing `_log` prefix helper: error-text groups with counts and example nodeids, an `ERROR`-form line, a hook-id case, and a no-hook-line degradation case.
- T-002 (`REQ-001`): selector nodes with the injected `FakeGh`: full 40-hex SHA, short prefix match, no match, and several matches for one commit (newest chosen, count reported), including the `gh run view --json` response the fake must now answer.
- T-003 (`REQ-004`): wait-loop nodes with `time.sleep` patched and a fake runner that completes after N polls, one that never completes (prints `unfinished`, poll count bounded by the bound), and one that fails a poll (exit `2`).
- T-004 (`REQ-005`): baseline-marking nodes over a `tmp_path` baseline in the `classname::name` form, asserting a path-form CI nodeid is marked `known` after normalization, an unlisted id is `not in baseline`, and an invalid baseline line is a read failure (exit `2`).
- T-005 (`REQ-006`): the existing 24 nodes pass unchanged, plus one node asserting that a run with no `--commit` produces the pre-change report text and one asserting a disallowed vector raises before `subprocess.run` (the module's existing `TestAllowlist` pattern).
- T-006 (`REQ-006`, `REQ-007`): `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed Python files, `uv run pytest tests/tools/test_check_ci_results.py tests/tools/test_check_tool_descriptions_sync.py -q -p no:randomly`, and `uv run python tools/run_validation_gates.py`.
- One manual run against a recent real commit: `uv run python tools/check_ci_results.py --commit <recent red commit sha>` and the same with `--wait`, recording the printed groups, hook ids, and exit code.

## Documentation Impact
`N/A: no docs/*.md change` drives this Plan. The two records that describe the tool are modification targets in this Plan: the tool's inventory row and the operational-notes section named in `Implementation Target Files` (`REQ-007`).

## Assumptions
- The owner accepts the recommended defaults for the wait option (`--wait` off by default, 30 s interval, 1200 s bound), per this batch's instruction to proceed with the recommended option for owner-confirmation items; measured CI runs at HEAD took 5 min 05 s and 6 min 49 s (`gh run list --json createdAt,updatedAt` for runs `49118067925` and `49123609630`), so the bound is roughly three times the longest measured run.
- The per-commit mode keeps the existing `--workflow` (default `CI`) and `--branch` filters and resolves one run; the repository's other 14 workflows are reported only when the option values name them.
- A short prefix is matched client-side against the recent runs `gh run list` returns, because `gh run list --commit 336e2ab` returned `[]` while `--commit 336e2ab7742c90e8e73ad97a9ea5a932dc2c6854` returned the run.
- The repository baseline stays at zero entries for this change (its header requires `--add` with owner approval), so the marking is exercised by planted `tmp_path` baselines in the tests.
- `tools/TOOL_DESCRIPTIONS.md` is also a target row of four other active Plans in this batch: `plans/20261214-002207_basecmp001_baseline-rerun-classify.md` (the `compare_test_baseline.py` and `run_tests_at_ref.py` rows), `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md` (the `generate_requirement_traceability.py` rows), `plans/20261214-012117_ciparity001_ci-parity-full-run.md` (the `run_validation_gates.py` rows), and `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` (a row it adds for its new scope-decision tool). This Plan edits only the `check_ci_results.py` row, which sits at `:195` today; because a sibling adds a row, its line number can shift, so the row is located by its tool name, not by a line number. No row is edited by two Plans and no option or behavior claim overlaps between them, so the overlap report's finding is judged compatible and the five edits are applied one after the other with `tools/check_tool_descriptions_sync.py` re-run after each.
- The baseline id normalization (`path::...` to `dotted::...`) is enough to match the ids the baseline has historically held; no baseline entry uses a form the normalization cannot produce. `plans/20261214-002207_basecmp001_baseline-rerun-classify.md` builds the opposite mapping (baseline id to nodeid) in `tools/compare_test_baseline.py` with a prefix-longest rule; the two directions do not share code, and this Plan never edits `tools/compare_test_baseline.py`, so a `load_baseline` import is unaffected by that Plan's change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `ERROR`-form pytest summary lines appear in this repository's CI `--log-failed` output at all, as the Issue's Background grouping assumes | None for the design: 11 sampled red runs (1-10 `FAILED` lines each) contain no `ERROR` form, and no reachable older run was sampled because Actions log retention limits the window | Resolved as Design decision `D3`: the new parser accepts both forms so the grouping does not depend on the answer; the implementation records whether a live run produced an `ERROR` form | False |
| UNK-02 | The polling interval and bound the owner prefers (Issue `不明`, proposed 30 s and 20 min) | No repository evidence decides the preference; `gh run list --json createdAt,updatedAt` measures completed CI runs at 5 min 05 s and 6 min 49 s | Resolved as Design decision `D5` with the measured recommendation recorded in `Assumptions`; changing the defaults is an option-value change in one file | False |
| UNK-03 | Whether the pre-commit hook names appear in the failed-job log "in every case", as the Issue's Unresolved Questions asks (`不明`) | The hook-id form is confirmed for a hook failure (run `49086513064`) but not for a `lint` step that fails for another reason: the three sampled runs whose `lint` job failed all failed at `Pre-commit` | Resolved as Design decision `D4` with the documented degradation to the failed job name, which is also AC-3's second case; a counterexample found during implementation is recorded against `REQ-003` | False |
| UNK-04 | Whether the Issue's session figure "118 of 125 failures shared one error message" is still reproducible from any retained Actions log | No run in the reachable window has more than 10 `FAILED` summary lines, and the session record has no repository artifact | Not needed for the contract: the grouping value is demonstrated by the 11 measured logs, whose error texts separate the causes; re-checking is an implementation-phase query, not a Plan input | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_ci_results.py` | Modify | Low (no other module imports it; only its own tests import its functions) | 0 | maintainer | not applicable (not rsynced) |
| `tests/tools/test_check_ci_results.py` | Modify | Low | 0 | maintainer | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low (inventory row text only) | 149 | maintainer | not applicable (not rsynced) |
| `rules/toolchain-extras.md` | Modify | Low (operational notes for one tool) | 2 | maintainer | not applicable (rsynced) |

## Design
- `D1` — Commit selector: a `--commit` option that accepts a 40-hex SHA (resolved with `gh run list --commit <sha>`) or a shorter prefix (resolved client-side against the runs `gh run list` returns in the `--workflow`/`--branch` window). Evidence: `gh run list --commit 336e2ab` returned `[]` while the full SHA returned run `49102443253`. Multiple matches select the newest and report the count, because a rerun creates a second run for the same commit. Rejected: requiring a full SHA only (every pipeline cycle has short SHAs from `git log`); rejected: adding a separate `--run <id>` option (the selector already resolves the id, and a second entry point doubles the option surface the Issue's Out-of-Scope argues against).
- `D2` — Run state and failed jobs come from `gh run view <run-id> --json status,conclusion,jobs` (allowlisted), not from log prefixes: `--log-failed` contains no lines for a job whose steps all succeeded (runs `49102443253` and `49094756668` carried only `test` prefixes), and its step field prints `UNKNOWN STEP` for these runs, so step names must come from the JSON. Alternative rejected: deriving jobs from log prefixes only, which cannot name a failed job that produced no pytest summary line.
- `D3` — Error-text grouping uses a new parser that reads both `FAILED` and `ERROR` summary forms and returns `(kind, nodeid, message)` per line, with the group key being the text after ` - ` on the summary line. `parse_failed_tests` and `_FAILED_RE` keep their current behavior so the default report stays unchanged (`REQ-006`); the multi-line detail that follows a summary line is not part of the group key, which the sampled logs show (`AssertionError: route markers missing:` and four similar single-line keys).
- `D4` — Hook names come from `- hook id: <id>` lines in the failed-step log, reported with the job they appeared under; when a failed job carries no hook line the report degrades to the job name. Evidence: run `49086513064` prints `ruff format....Failed` then `- hook id: ruff-format` under the `lint` prefix. The hook id and the display name differ (`ruff-format` versus `ruff format`), so the id is what the tool prints.
- `D5` — Waiting polls `gh run view <run-id> --json status,conclusion` every `--interval` seconds (default 30) until `--timeout` (default 1200 s), then prints `unfinished`. `gh run watch` is outside the allowlist and is not used. Measured CI runs completed in 5 min 05 s and 6 min 49 s. Rejected: `--wait` without a bound (the tool would hang a pipeline cycle indefinitely).
- `D6` — Baseline marking imports `load_baseline` and `DEFAULT_BASELINE` from `tools/compare_test_baseline.py` (precedent: `tools/complete_doc_procedure.py:54` imports from `tools.manage_workitem_stage`) instead of spawning that tool as `tools/run_tests_isolated.py:62-63` does, because the tool's docstring documents `_run_gh` as its only process-spawn point. The CI nodeid is normalized before comparison: the part before the first `::` is turned from a path into a dotted module name and rejoined with the remaining `::`-separated parts, producing the `classname::name` form the baseline records (`tools/check_test_taxonomy.py:454` is the inverse conversion). An empty baseline is a normal state, not an error.
- `D7` — Exit codes and the default invocation are untouched: the per-commit mode reuses `0` (green), `1` (not green), `2` (`gh` read failure, including an unreadable baseline through `load_baseline`'s `BaselineError`), and argparse already exits `2` on a usage error.
- Consumer scan (`tools/scan_change_consumers.py --seed tools/check_ci_results.py`, Step 3): no module outside `tests/tools/test_check_ci_results.py` imports the tool, so no other row is created; the three symbols that tests import (`RunRecord`, `group_repeats`, `parse_failed_tests`) keep their signatures.
- Predictable fallout check (`skills/issue-to-plan/workflow.md` Step 3): module size — `tools/check_ci_results.py` is 10,703 B against the 32768 B tools gate and holds no row in `tools/check_module_size_tools_baseline.txt`, so no split row; skill size — `rules/toolchain-extras.md` is 2,398 B with 18,082 B headroom (`tools/check_skill_size.py --headroom`) and `tools/TOOL_DESCRIPTIONS.md` is not a covered instruction file, so no edge-file row; pinned counts — `rg -l "TOOL_DESCRIPTIONS" tests/` finds only synthetic fixtures (`tests/tools/test_find_tool.py:42-44`, `tests/tools/test_generate_workitem.py`) and `rg -l "toolchain-extras" tests/ tools/*.py` finds nothing, so no test pins the edited text; tool inventory — no tool is added or removed, so `tools/check_tool_descriptions_sync.py` only needs the edited row to stay parseable; generated blocks — not affected: no generated-reference domain changes (checked in Step 3).
- Path B classification (Step 3): four modification targets, a new runtime-facing option set, and no database change; `workflow-path-b.md`'s four analyses ran (architecture: the file's import list and `.importlinter`, whose contracts cover `scripts/` packages and not `tools/`; dependency graphing: the caller scan above; historical: churn and bus factor in `Affected areas`; operational dependency inspection: not applicable, no port, process, database file, or dependency upgrade is involved, and `pip-audit` was not run for the same reason).

## Implementation steps
1. **Phase 1: log-parsing primitives (row 1)**
   - [ ] Add the summary-line parser that returns `(kind, nodeid, message)` for both `FAILED` and `ERROR` forms behind the existing prefix splitter, leaving `parse_failed_tests` and `_FAILED_RE` behavior intact (`REQ-002`, `REQ-006`; `tools/check_ci_results.py`)
   - [ ] Add the hook-id extractor over the same splitter, returning the ids with the job each appeared under and an empty result when no hook line exists (`REQ-003`; `tools/check_ci_results.py`)
2. **Phase 2: commit selector and run state (row 1)**
   - [ ] Add `--commit`, resolve a 40-hex SHA through `gh run list --commit <sha>` and a shorter prefix through the recent-run list in the `--workflow`/`--branch` window, and report the chosen run id plus the number of matches (`REQ-001`; `tools/check_ci_results.py`)
   - [ ] Fetch the run state and failed jobs with failed step names through `gh run view <run-id> --json status,conclusion,jobs`, mapping a `gh` failure or unparsable JSON to exit `2` (`REQ-001`, `REQ-006`; `tools/check_ci_results.py`)
3. **Phase 3: per-commit report (row 1)**
   - [ ] Print the per-commit report: run state, failed jobs with failed steps, hook ids or the degraded job name, and the failed tests grouped by error text with counts and one example nodeid each (`REQ-001`, `REQ-002`, `REQ-003`; `tools/check_ci_results.py`)
   - [ ] Keep the default invocation's report and exit-code selection unchanged when no new option is given (`REQ-006`; `tools/check_ci_results.py`)
4. **Phase 4: baseline marking (row 1)**
   - [ ] Import `load_baseline` and `DEFAULT_BASELINE` from `tools/compare_test_baseline.py` and mark each grouped failed test `known` or `not in baseline` after normalizing the nodeid to the `classname::name` form, with a `BaselineError` mapping to exit `2` and the repository baseline never written (`REQ-005`; `tools/check_ci_results.py`)
5. **Phase 5: bounded wait (row 1)**
   - [ ] Add `--wait` with `--interval` (default 30 s) and `--timeout` (default 1200 s), polling `gh run view <run-id> --json status,conclusion` and printing `unfinished` when the bound passes, with no vector outside the allowlist (`REQ-004`; `tools/check_ci_results.py`)
   - [ ] Reject a non-positive interval or timeout as an argparse usage error (`REQ-004`, `REQ-006`; `tools/check_ci_results.py`)
6. **Phase 6: tests (row 2)**
   - [ ] Extend `FakeGh` so `run view --json` calls get a recorded response, then add the selector, grouping, hook-id, wait-loop, and baseline-marking nodes, and the unchanged-default-output and allowlist-refusal assertions (`REQ-001` to `REQ-006`; `tests/tools/test_check_ci_results.py`)
7. **Phase 7: records (rows 3-4)**
   - [ ] Refresh the `check_ci_results.py` row in the tool inventory so it names the per-commit mode, its options, and the unchanged allowlist (`REQ-007`; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Add the per-commit command, its options, its exit codes, and the read-only constraint to the "Scheduled CI Result Check" section without restating the section's schedule or owner bullets (`REQ-007`; `rules/toolchain-extras.md`)
8. **Phase 8: verification (no target row)**
   - [ ] Run `uv run pytest tests/tools/test_check_ci_results.py tests/tools/test_check_tool_descriptions_sync.py tests/tools/test_check_skill_size.py -q -p no:randomly`, `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed Python files, and `uv run python tools/run_validation_gates.py` (`REQ-006`, `REQ-007`; `tests/tools/test_check_ci_results.py`, `tools/TOOL_DESCRIPTIONS.md`, `rules/toolchain-extras.md`)
   - [ ] Run the tool manually against a recent real commit with and without `--wait`, and record the printed groups, hook ids, baseline marks, and exit codes (`REQ-001` to `REQ-005`; `tools/check_ci_results.py`)
   - [ ] Check whether `deploy/deploy.sh` or `deploy/build_binaries.sh` needs a change: it does not, because no `scripts/` or `config/` file is touched (mandatory deployment check; `REQ-006`; `rules/skill-runtime.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_ci_results.py` | Unit suite for the tool | `uv run pytest tests/tools/test_check_ci_results.py -q -p no:randomly` | exit 0, the existing 24 nodes unchanged plus the new nodes (AC-1 to AC-6) |
| `tools/check_ci_results.py` | Default-behavior characterization | `uv run python tools/check_ci_results.py` before and after the change | the same report text and exit code for the same `gh` data (AC-6) |
| `tools/check_ci_results.py` | Allowlist contract | the existing `TestAllowlist` nodes plus the new node that reaches `subprocess.run` only with `run list` or `run view` | `ValueError` before any spawn for a disallowed vector (AC-6) |
| `tools/check_ci_results.py` | Manual run against real CI | `uv run python tools/check_ci_results.py --commit <recent red commit sha>` and the same with `--wait` | run state, failed jobs with steps, error-text groups with counts, hook ids, `known`/`not in baseline` marks, exit `1` (AC-1 to AC-5) |
| `tools/check_ci_results.py` | Lint and typing | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed files | all exit 0 (T-006) |
| `tools/check_ci_results.py` | Module size gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | exit 0, the tool stays under the 32768 B gate (Design, Predictable fallout) |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync gate | `uv run python tools/check_tool_descriptions_sync.py` | exit 0 (AC-7) |
| `rules/toolchain-extras.md` | Instruction-file size gate | `uv run python tools/check_skill_size.py --headroom rules/toolchain-extras.md` then `uv run python tools/check_skill_size.py` | exit 0 with positive headroom against 20480 B (AC-7) |
| repository | Gates for the changed files | `uv run python tools/run_validation_gates.py` | all selected gates Pass |
| repository | diff-cover baseline | `uv run python tools/run_validation_gates.py` | `N/A: no scripts/ Python file changes, so `rules/toolchain.md` section 7 measures nothing and the 90 % threshold is unchanged |

## Risks
- **Risk**: the grouping depends on a log shape that GitHub Actions may change (prefix form, `UNKNOWN STEP`, or log retention) → **Mitigation**: job and step names come from `gh run view --json jobs` (`D2`), the parsers keep the existing prefix splitter, and AC-3's degradation case plus the fixture-log tests pin the behavior the tool relies on (`REQ-002`, `REQ-003`).
- **Risk**: the nodeid normalization does not match a baseline id form, so a known failure is reported as new → **Mitigation**: `REQ-005` states the normalization, `D6` names the existing inverse conversion in `tools/check_test_taxonomy.py:454`, and T-004 plants both id shapes in a `tmp_path` baseline (AC-5).
- **Risk**: the repository baseline has zero entries at HEAD, so a marking regression would show no difference against the real file → **Mitigation**: the marking tests plant their own baseline (`REQ-005`; AC-5), and the manual run reports the marks it printed.
- **Risk**: `--wait` turns a read-only reporter into a long-running command that hides a `gh` failure → **Mitigation**: bounded interval and timeout with a printed `unfinished` (`REQ-004`), a poll failure mapped to exit `2` (`REQ-006`), and T-003's poll-failure node (AC-4).
- **Risk**: the new options change the default report or exit codes → **Mitigation**: `REQ-006` requires the default path unchanged, AC-6 compares the default report before and after, and the existing `TestExitCodes` and `TestBeforeFilter` nodes stay in place.
- **Risk**: growth in one file eventually hits the tools size gate → **Mitigation**: 10,703 B against 32768 B at HEAD, the gate run is in the `Validation plan`, and the size gate is a CI `lint` step (`rules/tool-gates.md:22`).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. The phase-to-step mapping follows
`rules/workflow-lifecycle.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: summary-line and hook-id parsers in `tools/check_ci_results.py` (row 1) | In Progress | 20261214-083443 | — | default parser untouched |
| 2 | Phase 2: `--commit` selector and run-state fetch in `tools/check_ci_results.py` (row 1) | In Progress | 20261214-083443 | — | `gh run view <id> --json` |
| 3 | Phase 3: per-commit report in `tools/check_ci_results.py` (row 1) | In Progress | 20261214-083443 | — | default report unchanged |
| 4 | Phase 4: baseline marking in `tools/check_ci_results.py` (row 1) | In Progress | 20261214-083443 | — | imports `load_baseline` |
| 5 | Phase 5: bounded `--wait` polling in `tools/check_ci_results.py` (row 1) | In Progress | 20261214-083443 | — | 30 s interval, 1200 s bound |
| 6 | Phase 6: tests in `tests/tools/test_check_ci_results.py` (row 2) | In Progress | 20261214-083443 | — | companion of row 1 |
| 7 | Phase 7: records in `tools/TOOL_DESCRIPTIONS.md` and `rules/toolchain-extras.md` (rows 3-4) | In Progress | 20261214-083443 | — |  |
| 8 | Phase 8: verification (no target row) | Completed | — | — | no deploy step applies; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-083443_01_tools_check_ci_results.py.md | 1,2,3,4,5,8 | Procedure | Pending | — | — |
| implementations/20261214-083443_02_tests_tools_test_check_ci_results.py.md | 6,8 | Procedure | Pending | — | — |
| implementations/20261214-083443_03_tools_TOOL_DESCRIPTIONS.md.md | 7,8 | Procedure | Pending | — | — |
| implementations/20261214-083443_04_rules_toolchain-extras.md.md | 7,8 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261213-170615_ciresult001_ci-results-per-commit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-000614
- **Evidence revision**: d1e25aa347d17149f56ee1c50f1aa23f9bf31578
- **Related target files**: `tools/check_ci_results.py`, `tests/tools/test_check_ci_results.py`, `tools/TOOL_DESCRIPTIONS.md`, `rules/toolchain-extras.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` row 1 (commit selector); the option list at `tools/check_ci_results.py:152-172`; `gh run list --commit 336e2ab` returned `[]` while the full SHA returned run `49102443253` | `tools/check_ci_results.py` | 2, 3 | AC-1 | T-002, Validation plan rows 1, 2, 4 | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` row 1 and `Problem` (the message is dropped); `tools/check_ci_results.py:42`, `:95-111`; 11 measured red-run logs holding 1-10 `FAILED` lines each | `tools/check_ci_results.py` | 1, 3 | AC-2 | T-001, Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` row 1 (failed hook names) and `Unresolved Questions` row 2; `- hook id: ruff-format` under the `lint` prefix in run `49086513064` | `tools/check_ci_results.py` | 1, 3 | AC-3 | T-001, Validation plan rows 1, 4 | Confirmed by repository evidence |
| REQ-004 | Issue `Required Changes` row 1 (wait by polling) and `Constraints` (no `gh run watch`); measured completed CI run durations of 5 min 05 s and 6 min 49 s | `tools/check_ci_results.py` | 5 | AC-4 | T-003, Validation plan row 4 | Explicit in issue |
| REQ-005 | Issue `Implementation Intent` (compare through the existing baseline reader); `tools/compare_test_baseline.py:112-130`, `:40`; the two id forms measured in Step 3 | `tools/check_ci_results.py` | 4 | AC-5 | T-004, Validation plan row 4 | Confirmed by repository evidence |
| REQ-006 | Issue `Constraints` and `Acceptance Criteria` rows 1-2 (allowlist, exit codes, unchanged default); `tools/check_ci_results.py:38`, `:59-68`; the existing `TestAllowlist` and `TestExitCodes` nodes | `tools/check_ci_results.py` | 1, 2, 3, 5, 8 | AC-6 | T-005, T-006, Validation plan rows 1-3, 5, 6 | Confirmed by repository evidence |
| REQ-001 | Issue `Acceptance Criteria`; `tests/tools/test_check_ci_results.py:59-105` `FakeGh` records `run list` vectors only and no node covers a commit selector | `tests/tools/test_check_ci_results.py` | 6, 8 | AC-1 | T-002, Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | `tests/tools/test_check_ci_results.py:112-156` `TestParsing` asserts identifiers only, with no assertion on the text after ` - ` | `tests/tools/test_check_ci_results.py` | 6, 8 | AC-2 | T-001, Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | `tests/tools/test_check_ci_results.py` holds 24 nodes over parsing, grouping, the allowlist, exit codes, and `--before`; none names a hook id | `tests/tools/test_check_ci_results.py` | 6, 8 | AC-3 | T-001, Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Issue `Required Changes` row 1 (wait); no wait-loop node exists and `time.sleep` is not patched in `tests/tools/test_check_ci_results.py` | `tests/tools/test_check_ci_results.py` | 6, 8 | AC-4 | T-003, Validation plan row 1 | Explicit in issue |
| REQ-005 | Issue `Implementation Intent`; `tools/known_test_failures_baseline.txt` holds zero entries at HEAD and no node in `tests/tools/test_check_ci_results.py` reads a baseline | `tests/tools/test_check_ci_results.py` | 6, 8 | AC-5 | T-004, Validation plan row 1 | Confirmed by repository evidence |
| REQ-006 | Issue `Acceptance Criteria` row 2 (existing nodes unchanged); the module's 24 nodes at `:112-395` and the `TestAllowlist` pattern at `:195-243` | `tests/tools/test_check_ci_results.py` | 6, 8 | AC-6 | T-005, T-006, Validation plan rows 1, 3, 5 | Confirmed by repository evidence |
| REQ-007 | Issue `Documentation Impact`; `tools/TOOL_DESCRIPTIONS.md:195` is the tool's row; `tools/check_tool_descriptions_sync.py` compares the row set with `tools/*.py` | `tools/TOOL_DESCRIPTIONS.md` | 7, 8 | AC-7 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-007 | Issue `Documentation Impact`; `rules/toolchain-extras.md:22-41` holds the section, measured at 2,398 B against the 20,480 B ceiling in Step 3 | `rules/toolchain-extras.md` | 7, 8 | AC-7 | `tests/tools/test_check_skill_size.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-083443 -->
