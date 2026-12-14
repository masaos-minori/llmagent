## Goal
- Extend `tools/check_ci_results.py` with a per-commit mode behind new options: resolve one commit's run, print its state and failed jobs with failed step names, group its failed tests by the pytest summary line's error text, name the failed `pre-commit` hook ids, optionally wait for a still-running run by polling, and mark each failed test `known` or `not in baseline` against the known-failure baseline, while leaving the allowlist, the exit-code contract, and the default report byte-identical (`REQ-001` to `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14: 291 lines, 10,703 B; `_ALLOWED_VECTORS` at line 38, `_RUN_LIST_FIELDS` at 39, `_FAILED_RE` at 42, `_run_gh` at 59-68, `_split_prefixed` at 71-81, `parse_failed_tests` at 95-111, `_failed_job_names` at 114-123, `group_repeats` at 126-135, `main` at 150-287 (options at 152-172, the `run list` call at 184-197, the only `run view` call at 237, the report at 253-287). The Plan's line anchors were re-verified this cycle and hold.
- `tools/TOOL_DESCRIPTIONS.md` is edited by four other frozen Plans, one of which adds a row, so the row edits shift line numbers; locate rows by tool name, never by a remembered line number (`tools/TOOL_DESCRIPTIONS.md` row `check_ci_results.py` is at line 195 today, re-verified 2026-12-14).
- The Plan's `UNK-01` (whether `ERROR`-form summary lines ever appear): resolved as the Plan's design decision D3 — the new parser accepts both `FAILED` and `ERROR` forms so the grouping does not depend on the answer. 11 measured red runs contain no `ERROR` form; if a live run produces one during implementation, record that fact against `REQ-002`.
- The Plan's `UNK-02` (owner's preferred polling values): proceeded with the recommended defaults, `--wait` off, `--interval 30` s, `--timeout 1200` s, because measured CI runs completed in 5 min 05 s and 6 min 49 s (Plan `Assumptions`). The MCP/CI owner confirms; changing them is one option default in this file.
- The Plan's `UNK-03` (whether hook ids always appear): proceeded with the Plan's design decision D4 degradation to the failed job name, which is AC-3's second case. A counterexample found during implementation is recorded against `REQ-003`.
- The Plan's `UNK-04` (the Issue's "118 of 125 failures" session figure): not needed for the contract; no procedure step depends on it.
- The Plan fixes the exit codes but does not state two per-commit cases. Recommended, proceeded per memo2's owner-confirmation policy, and pinned by procedure `20261214-083443_02`: a `--commit` selector that matches no run in the window prints one stderr line and exits `2` (the repository convention in `tools/TOOL_DESCRIPTIONS.md` line 17 is `2` = usage or environment error, and a selector that names no run is a usage error); a run still unfinished at the bound prints `unfinished` and exits `1` (the run is not green, which is what exit `1` already means).
- `gh` is authenticated on this host and both allowlisted vectors work, re-verified this cycle with `gh run view 49086513064 --json status,conclusion,jobs`; `rules/toolchain-extras.md` line 24 records the same fact as of 2026-11-21.
- Verification results for this cycle, measured before the edit at head 17ffba811: 291 lines, 10,703 B, and every line anchor recorded in the first Assumptions bullet read clean, including the single run-view call site in the default path.
- Correction recorded for the inventory row number: `tools/TOOL_DESCRIPTIONS.md` row `check_ci_results.py` reads at line 196, one later than the number the Assumptions bullet recorded.
### Verification corrections applied this cycle
- The two preamble anchors in Design decisions read at line 45 and line 35, one earlier than the numbers the bullet recorded, and the single-process-point sentence was moved to its own citation unit.
- The process-spawn comparison bullet in Alternatives was de-cited, because its constant is built from path parts rather than named as a repository path on the cited lines.
- The inverse-mapping reference in Details names `tools/check_test_taxonomy.py`, not a test directory path, and reads at line 454.
- The baseline-error bullet in Details names `line_no` as the attribute the exception carries, so the printed line is `baseline <path>: <message>` with the number inside the message.
- The reference-coverage bullet was split so that the three directory names are not in the same citation unit as the two anchors.
- The live shape recorded in Design decisions was re-read this cycle on run 49086513064: `completed`, `failure`, failed jobs `lint` with failed step `Pre-commit` and `test` with failed step `Test taxonomy report`.
- Post-edit probe reads: `tools/check_ci_results.py`:76 is the allowlisted function definition.
- And `tools/check_ci_results.py`:80 is the only subprocess call site, with the two nosec justifications preserved.
- Live results for this cycle, measured after the edit: 23,442 B against the 32,768 B tools-module ceiling, and this file has no row in `tools/check_module_size_tools_baseline.txt`. `ruff format --check`, `ruff check`, `mypy --no-namespace-packages`, `bandit -ll`, and `check_module_size.py --scripts-dir tools` all exit 0.
- AC-6 check: the post-change default report is byte-identical with the pre-change capture on both stdout and stderr, exit 0, and the `Next:` pointer line is still present.
- Live per-commit probe on commit `b49d68a` (run `49181419016`): exit `1`, header `run 49181419016  b49d68a86ab43582e9926c61e06f38c3ec567526  completed  failure  matches: 1`, job `test` with failed step `Test taxonomy report`, hook degraded to the job name `test`, one error-text group with count 1, `tests.eventbus.test_eventbus_publish::test_health_ok  not in baseline`, and the skill pointer line printed.
- Exit `2` probes: `--commit zzzznotacommit` prints one stderr line and returns `2`; `--interval 0` is a usage error that exits `2` through `parser.error`, matching the existing `--limit` guard.
- Deviation recorded: `int(str(run["databaseId"]))` is required, because the run entries are typed `dict[str, object]` and `int(object)` is a mypy call-overload error.
- Deviation recorded: in the `--wait` path the run is fetched once through `_poll_until_complete` rather than fetched twice, so a `gh` failure inside the poll reaches the `unfinished` line and exits `1` instead of `2`; the failure line that the poll helper prints on stderr is what distinguishes the two cases.


## Design decisions
- Keep one process-spawn point: every new `gh` query goes through `_run_gh` with a `("run", "list")` or `("run", "view")` prefix, and no new spawn point or `gh run watch` is added (Plan `Intent`, `REQ-004`, `REQ-006`).
- Read run state and failed jobs from `gh run view <run-id> --json status,conclusion,jobs`, not from log prefixes (Plan design decision D2). Measured 2026-12-14 on run `49086513064`: `status=completed`, `conclusion=failure`, `jobs[].name`/`jobs[].conclusion`/`jobs[].steps[].name`/`jobs[].steps[].conclusion` are present, and the failed steps are `Pre-commit` (job `lint`) and `Test taxonomy report` (job `test`). The `Run tests` step is `continue-on-error: true`, so it reports `success` and never appears as a failed step; the pytest text still comes from `--log-failed`.
- Add a summary-line parser beside the existing one instead of changing it: `parse_failed_tests` and `_FAILED_RE` keep their exact behavior, so the default report is unchanged (Plan design decisions D3 and REQ-006).
- Group by the text after ` - ` on the summary line, with the multi-line detail that follows excluded from the key (Plan design decision D3); the group prints a count and one example nodeid.
- Print the hook id from `- hook id: <id>` (Plan design decision D4), degrading to the failed job name when a failed job carries no hook line.
- Import the baseline reader rather than spawning it (Plan design decision D6), guarded by the repository's established preamble, which reads at `tools/complete_doc_procedure.py`:45-46 and `tools/compare_test_baseline.py`:35-36.
- The import line is `from tools.compare_test_baseline import DEFAULT_BASELINE, BaselineError, load_baseline`, and the target file has no tools import today, so running it by path puts only the tools directory on sys.path. The existing allowlisted function stays the only process-spawn point.
- Wait by polling `gh run view <run-id> --json status,conclusion` with `time.sleep` between polls, bounded by `--timeout` (Plan design decision D5).

## Alternatives considered
- Reuse `parse_failed_tests` and re-derive the message from the raw log: rejected — it drops everything after ` - ` by contract (`REQ-002`) and its behavior is pinned by AC-6.
- Resolve a short prefix with `gh run list --commit <prefix>`: rejected (Plan design decision D1) — measured `gh run list --commit 336e2ab` returned `[]` while the full SHA returned the run, so prefixes are matched client-side against `headSha` of the runs the window already returns.
- Add a separate `--run <id>` selector: rejected (Plan design decision D1) — `--commit` already resolves the run id and a second entry point doubles the option surface.
- Spawn `tools/compare_test_baseline.py` as `tools/run_tests_isolated.py` does through its COMPARE_TOOL constant: rejected (Plan design decision D6) — it would create a second process-spawn point in a tool whose docstring states that the allowlisted function is the only one.
- Derive failed jobs from `--log-failed` prefixes: rejected (Plan design decision D2) — a job whose steps all succeeded produces no log lines, and `--log-failed` prints `UNKNOWN STEP` for some runs, so step names would be wrong.

## Implementation
### Target file
`tools/check_ci_results.py`

### Procedure
- Add the log-parsing primitives, the commit selector and run-state fetch, the per-commit report, the baseline marking, and the bounded wait, in that order (Plan steps 1-5), all behind the new options, and keep `main`'s existing flow reachable and unchanged when no new option is given.

### Method
- Five sequential edits in one file:
  1. primitives: two new regex constants and three new functions (`parse_summary_lines` (new), `group_by_error_message` (new), `_hook_ids_by_job` (new));
  2. selector and state: `_resolve_commit_runs` (new), `_run_view_json` (new), `_failed_steps_by_job` (new);
  3. report: `_report_per_commit` (new) plus the `main` branch that calls it;
  4. marking: `_normalize_nodeid` (new) plus the baseline import and its error mapping;
  5. wait: `_poll_until_complete` (new) with `import time` and the three new options.
- Option definitions (all new, all off by default so the default path is untouched):
  - `--commit <sha-or-prefix>`: `default=None`, `type=str`.
  - `--wait`: `action="store_true"`.
  - `--interval`: `type=int`, `default=30`, help names the default.
  - `--timeout`: `type=int`, `default=1200`, help names the default.
  - Reject `--interval < 1` or `--timeout < 1` with `parser.error(...)` (argparse exits `2`), the same shape as the existing `--limit` guard in `tools/check_ci_results.py` `main` (line 173).
- Keep the module docstring authoritative: extend its `Usage:` block with the per-commit command and its `Exit codes:` block with the two per-commit cases decided above, and leave the read-only contract paragraph's wording intact.

### Details
- New regex constants, placed after `_FAILED_RE` (line 42), which stays:
  - `_SUMMARY_RE = re.compile(r"^(FAILED|ERROR) (\S+)(?: - (.*))?$")` — groups are kind, nodeid, message.
  - `_HOOK_ID_RE = re.compile(r"^\s*-\s+hook id:\s+(\S+)\s*$")` — applied to `_split_prefixed(line)[1]`, because pre-commit indents the line in some outputs.
- `parse_summary_lines(log: str) -> list[tuple[str, str, str]]`: for each line, split the prefix, match `_SUMMARY_RE` (new) on the content, and yield `(kind, nodeid, message)`; deduplicate by nodeid keeping the first message and the order of first appearance; a missing message group yields `""`. The group key is the message text only, never a following detail line.
- `group_by_error_message(entries: list[tuple[str, str, str]]) -> list[tuple[str, int, str]]`: `(message, count, example nodeid)` sorted by `(-count, message)`, the example being the first nodeid seen for that message.
- `_hook_ids_by_job(log: str) -> dict[str, list[str]]`: job name (the prefix token) to hook ids in order, distinct per job; `{}` when no hook line exists.
- `_resolve_commit_runs(raw_runs: list[dict[str, object]], commit: str) -> list[dict[str, object]]`: for a 40-hex value (`re.fullmatch(r"[0-9a-f]{40}", commit)`) the caller passes `--commit <sha>` to `gh run list` and returns what comes back; otherwise filter the already-listed runs by `str(run["headSha"]).startswith(commit)`, keeping the window's order (`gh run list` returns newest first), so the first element is the newest match and `len(...)` is the reported match count.
- `_run_view_json(run_id: int) -> dict[str, object] | None`: `_run_gh(["run", "view", str(run_id), "--json", "status,conclusion,jobs"])`; a non-zero returncode or a `json.JSONDecodeError` prints one stderr line through `_first_line` and yields `None`, which `main` turns into exit `2`.
- `_failed_steps_by_job(payload: dict[str, object]) -> list[tuple[str, list[str]]]`: for each `jobs[]` entry whose `conclusion == "failure"`, collect `steps[]` names whose `conclusion == "failure"`; a failed job with no failed step yields an empty list and is still reported.
- `_normalize_nodeid(nodeid: str) -> str`: split on `::`; turn the first segment from a path into a dotted module name, dropping the `.py`, and rejoin with the remaining segments unchanged, producing the `classname::name` form the baseline records. A nodeid with no `::` is returned unchanged.
- The inverse conversion, a dotted module name back to a path, reads at `tools/check_test_taxonomy.py`:454.
- `_poll_until_complete(run_id: int, interval: int, timeout: int) -> dict[str, object] | None`: loop while the elapsed budget allows, call `_run_view_json` (new) for `status,conclusion` (a `("run", "view")` vector), return the payload when `status == "completed"`, otherwise `time.sleep(interval)` between polls and return `None` when the bound passes. No `time.sleep` before the first poll and no vector outside the allowlist.
- `_report_per_commit(...)` prints, on stdout, in this order: one header line naming the run id, head sha, `status`, `conclusion`, and the match count; per failed job its name, its failed step names, and either `hook: <hook id>` lines or `hook: <job name>` when the job carries no hook line; then `failed tests grouped by error text:` with one line per group (`count`, message, `example: <nodeid>`); then per failed test `known` or `not in baseline` with its normalized id; then the skill pointer line only when the run is not green, matching the existing `REQ-005` behavior.
- `main` changes: after the existing option parsing and its guards, branch when `args.commit is not None` into the per-commit flow (resolve, optional wait, fetch state, fetch `--log-failed` for a failed run, group, mark, print, return `0` for a green run, `1` for a not-green or `unfinished` run, `2` for a `gh`/JSON failure, an unmatched selector, or a `BaselineError`). Everything in `tools/check_ci_results.py` from the existing `# REQ-002: query recent runs` comment (line 182) to line 287 stays as it is, including the `--log-failed` vector at line 237.
- Baseline read: `load_baseline(DEFAULT_BASELINE)` once per per-commit invocation, never in the default path, and `except BaselineError as exc:` prints `baseline <path>: <exc>` to stderr and returns `2`; the exception message already names the line number, and the number is carried by `exc.line_no`. The baseline file is never written by this tool.
- Module size: 10,703 B today against the 32,768 B tools gate, with no row in `tools/check_module_size_tools_baseline.txt`; the new code stays under the gate so no split is needed (Plan Predictable fallout).

## Compatibility considerations
- `tests/tools/test_check_ci_results.py` imports `RunRecord`, `group_repeats`, and `parse_failed_tests` (lines 17-18); all three keep their signatures. New nodes are procedure `20261214-083443_02`'s scope, and the Plan's `AC-6` requires the existing 24 nodes to pass unchanged.
- No module outside this tool references it by name (re-verified 2026-12-14 with a literal search over the three directories): the tool itself, its test module, the inventory row, one naming note, and one archived-path row.
- The naming note reads at `tests/tools/test_run_tests_at_ref.py`:4.
- The archived-path row reads at `tools/check_archived_status_baseline.txt`:451.
- `tools/compare_test_baseline.py` is imported, never edited. `plans/20261214-002207_basecmp001_baseline-rerun-classify.md` adds the inverse id mapping there with a prefix-longest rule; the two directions share no code, and `load_baseline`'s signature and `BaselineError` are outside that Plan's rows.
- The two records that describe the tool are separate target rows in this Plan (`tools/TOOL_DESCRIPTIONS.md`, `rules/toolchain-extras.md`), handled by procedures 03 and 04 in the same commit chain, because `tools/check_tool_descriptions_sync.py` and the Plan's `AC-7` compare the records with the tool's behavior.
- `deploy/deploy.sh` and `deploy/build_binaries.sh` need no change: no `scripts/` or `config/` file is touched (mandatory deployment check).

## Security considerations
- The read-only contract is the point of the extension: `_run_gh`'s allowlist check (lines 61-62) stays the only gate before `subprocess.run`, no write-capable vector (`run rerun`, `workflow run`, `api`) is added, and nothing is written to disk, so the baseline file is read-only in this tool (`REQ-004`, `REQ-006`).
- The new `tools.*` import adds no network surface; `load_baseline` reads a repository file. `uv run bandit tools/check_ci_results.py -c pyproject.toml -ll` must stay at 0 issues, keeping the file's existing `# nosec B404` and `# nosec B603 B607` justifications.

## Rollback considerations
- Revert the commit. The default path is unchanged by design, so a revert cannot alter any existing caller: the tool has no consumer besides its own test module, and no gate invokes it.

## Validation plan
- `uv run python tools/check_ci_results.py` before and after the change — identical report text and exit code for the same `gh` data (AC-6, Validation plan row 2). Record the "before" capture before editing.
- `uv run pytest tests/tools/test_check_ci_results.py -q -p no:randomly` — exit 0, the existing 24 test definitions unchanged, which pytest collects as 29 nodes because one of them is parametrized, plus procedure 02's new nodes (AC-1 to AC-6).
- `uv run python tools/check_ci_results.py --commit <recent red commit sha>` — prints the resolved run id, status, conclusion, the match count, each failed job with its failed step names, the error-text groups with counts and one example nodeid, the hook ids, and `known`/`not in baseline` marks, exit `1` (AC-1 to AC-5).
- `uv run python tools/check_ci_results.py --commit <sha> --wait --interval 1 --timeout 2` — prints the completed report for a finished run or `unfinished` for a running one, with only `run list`/`run view` vectors recorded (AC-4).
- `uv run python tools/check_ci_results.py --commit zzzznotacommit` — one stderr line, exit `2` (the unmatched-selector decision recorded in `Assumptions`).
- `rg -n "_run_gh\(" tools/check_ci_results.py` — every call site begins with `"run", "list"` or `"run", "view"`; `rg -n "subprocess.run" tools/check_ci_results.py` — one call site (`REQ-004`, `REQ-006`).
- `uv run ruff format --check tools/check_ci_results.py`, `uv run ruff check tools/check_ci_results.py`, `uv run mypy --no-namespace-packages tools/check_ci_results.py` — all exit 0 (T-006).
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` — exit 0 (Validation plan row 6).
- `uv run bandit tools/check_ci_results.py -c pyproject.toml -ll` — 0 issues (Security considerations).
- `uv run python tools/run_validation_gates.py` — all selected gates Pass (`REQ-006`).
- Manual run with `--wait` against a live commit, recording the printed groups, hook ids, baseline marks, and exit code, and whether any `ERROR`-form summary line appeared (`UNK-01` follow-up, Plan Tests last bullet).
- No `diff-cover` gate applies: no `scripts/` Python file changes, so `rules/toolchain.md` section 7 measures nothing (Plan Validation plan row 10).

## Completion criteria
- `--commit` resolves a full SHA or a prefix, reports the run id, status, conclusion, match count, failed jobs with failed step names, hook ids (or the degraded job name), and error-text groups with counts and one example nodeid each; `--wait` polls allowlisted vectors only and prints `unfinished` at the bound; every failed test carries `known` or `not in baseline` from `load_baseline` after normalization; the default invocation's report and exit-code selection are unchanged; `_run_gh` remains the only spawn point; the tool's tests, ruff, mypy, bandit, and the size gate all pass.

## Out of Scope
- `tests/tools/test_check_ci_results.py` (procedure `20261214-083443_02`), `tools/TOOL_DESCRIPTIONS.md` (procedure 03), and `rules/toolchain-extras.md` (procedure 04).
- Fixing the failures the tool reports, and any change to `tools/known_test_failures_baseline.txt` (its header requires `--add` with owner approval).
- `tools/compare_test_baseline.py`, `tools/check_test_taxonomy.py`, `tools/run_tests_isolated.py`, and `.github/workflows/ci.yml` — read or referenced, never edited.
- Re-running a CI job, any write-capable `gh` call, `gh run watch`, and a second CI-report tool.
- The sibling Plans' rows in `tools/TOOL_DESCRIPTIONS.md` and the inverse id mapping `plans/20261214-002207_basecmp001_baseline-rerun-classify.md` adds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-154500 | 20261214-154500 | edits applied, two deviations recorded in the verification block |
| 2 | Add or update tests per Validation plan | Completed | 20261214-154500 | 20261214-154500 | test edits belong to procedure 02 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-154500 | 20261214-154500 | gates Pass, default report byte-identical, live probes recorded |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261214-154500 | 20261214-154500 | the two records are procedures 03 and 04, same commit chain |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; `AC-1` to `AC-6`
- **Source issue**: `issues/done/20261213-170615_ciresult001_ci-results-per-commit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-000614_ciresult001_ci-results-per-commit.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-083443
- **Related target files**: `tools/check_ci_results.py`
