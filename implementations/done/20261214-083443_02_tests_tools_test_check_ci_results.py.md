## Goal

- Extend `tests/tools/test_check_ci_results.py` with the per-commit test nodes the Plan's `Tests` section lists: summary-line parsing and grouping, prefix resolution and nodeid normalization, hook-id collection, baseline `known`/`not in baseline` marking through a patched baseline path, bounded polling with a patched `time.sleep`, and the per-commit exit-code cases, while leaving all 24 existing test nodes and their names unchanged (`AC-6`, `T-001` to `T-007`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 before the edit: 14,322 B; the helper constants and helpers read at `tests/tools/test_check_ci_results.py`:20 (`_LOG_TS`), `tests/tools/test_check_ci_results.py`:28 (`_run_json`), `tests/tools/test_check_ci_results.py`:46 (`_log`), `tests/tools/test_check_ci_results.py`:59 (`FakeGh`), `tests/tools/test_check_ci_results.py`:94 (`_install`), and `tests/tools/test_check_ci_results.py`:98 (`_recorded_args`). The class anchors read at line 112 (`TestParsing`), line 158 (`TestGrouping`), line 195 (`TestAllowlist`), line 245 (`TestExitCodes`), and line 370 (`TestBeforeFilter`). The Plan's class anchors were re-verified this cycle and hold.
- `FakeGh` today answers `("run", "list")` with `list_stdout` and any `("run", "view")` vector with the `logs` dict keyed by `int(args[2])` (the `--log-failed` shape). The new tool code also calls `run view <id> --json status,conclusion,jobs`, which would reach the same branch and return a non-JSON body; the extension described in Method adds a JSON view payload branch. The `raise AssertionError` fallthrough at the end of `__call__` stays, which is what makes `T-006`'s allowlist assertion work.
- The unmatched-selector exit (`2`) and the bounded-wait exit (`1`) are the procedure `20261214-083443_01` `Assumptions` decisions pinned here, because the Plan fixes only the `0/1/2` contract, not these two cases.
- The Plan's `UNK-01` is covered without depending on the answer: `test_summary_grouping_includes_the_error_form` (new) proves the parser accepts `ERROR` lines regardless of whether a live run ever emits them.

## Design decisions
- New tests reuse the existing helpers (`_run_json`, `_log`, `_completed`, `FakeGh`, `_install`) and the module's no-network design: nothing here calls `gh` or the network (`rules/coding.md` Test rule: always mock the network).
- `FakeGh` gains a `views: dict[int, dict[str, object]]` constructor parameter; a `("run", "view")` vector whose args contain `--json` returns `json.dumps(views[run_id])`, and the existing `logs` branch keeps serving `--log-failed`. This keeps one stand-in for the single spawn point.
- Baseline marking is tested through `monkeypatch.setattr(ccr, "DEFAULT_BASELINE", <tmp_path file>)` so the test writes a scratch baseline and never touches `tools/known_test_failures_baseline.txt` — the real baseline is read-only in this tool.
- Bounded waiting is tested by patching `ccr.time.sleep` with a recording stub and setting `--interval 1 --timeout 2` against a fake that keeps reporting `status: in_progress`: the run ends `unfinished` at the bound and the recorded poll vectors are all `run list`/`run view`.

## Alternatives considered
- Patch `tools.compare_test_baseline.DEFAULT_BASELINE` instead of `ccr.DEFAULT_BASELINE`: rejected — the tool module binds the name into its own namespace (`from tools.compare_test_baseline import ...`), so patching the source module would not change what the tool reads.
- Drive the wait test with real `time.sleep`: rejected — it makes the suite slow and clock-dependent.
- Rename or re-home existing test nodes to make room: rejected (`AC-6`) — the existing 24 node names and their assertions are the pinned contract.

## Implementation
### Target file
`tests/tools/test_check_ci_results.py`

### Procedure
- Extend `FakeGh` with the JSON view branch, then add the new test classes after `TestBeforeFilter`; do not modify any existing class or node.

### Method
- `FakeGh.__init__`: add `views: dict[int, dict[str, object]] | None = None` (store `self.views = views or {}`). In `__call__`, before the `logs` branch, handle `(args[0], args[1]) == ("run", "view") and "--json" in args` by returning `_completed(json.dumps(self.views.get(int(args[2]), {})), "", 0)`; the `view_rc` failure branch stays shared.
- New classes and nodes (names fixed here so `check_workitem_new_symbols.py --mark` can pin them):
  - `TestSummaryGrouping` (new) (`T-001`, `T-007`):
    - `test_parse_summary_lines_extracts_nodeid_and_message` (new)
    - `test_parse_summary_lines_dedupes_and_keeps_first_message` (new)
    - `test_parse_summary_lines_includes_the_error_form` (new)
    - `test_parse_summary_lines_excludes_the_detail_block` (new)
    - `test_group_by_error_message_sorts_by_count_then_text` (new)
  - `TestCommitResolution` (new) (`T-002`):
    - `test_resolve_commit_runs_matches_full_sha` (new)
    - `test_resolve_commit_runs_prefix_matches_only_one` (new)
    - `test_resolve_commit_runs_returns_everything_for_ambiguous_prefix` (new)
    - `test_resolve_commit_runs_reports_no_match` (new)
    - `test_normalize_nodeid_matches_nodeid_to_baseline_id` (new)
  - `TestHookIds` (new) (`T-003`):
    - `test_hook_ids_by_job_collects_in_order` (new)
    - `test_hook_ids_by_job_is_empty_without_hook_lines` (new)
  - `TestBaselineMarking` (new) (`T-004`):
    - `test_per_commit_report_marks_known_tests` (new)
    - `test_per_commit_report_marks_new_tests_not_in_baseline` (new)
    - `test_baseline_error_exits_two_and_names_the_line` (new)
  - `TestBoundedWait` (new) (`T-005`, `T-006`):
    - `test_wait_reports_unfinished_at_the_bound` (new)
    - `test_wait_sleeps_only_between_allowlisted_vectors` (new)
  - `TestPerCommitExitCodes` (new) (`T-006`):
    - `test_per_commit_green_run_exits_zero` (new)
    - `test_per_commit_red_run_exits_one_with_grouped_report` (new)
    - `test_per_commit_unmatched_selector_exits_two` (new)
- Baseline-error case: build a tmp baseline containing one invalid line (no tab separator), patch `ccr.DEFAULT_BASELINE` to it, run `ccr.main(["--commit", _SHA])`, and assert exit `2` and that stderr names the line number carried by `BaselineError.line_no`; the exception has no `message` attribute, so the printed line is the exception text itself.

### Details
- Fixtures build `gh run list` entries with the existing `_run_json` helper, and view payloads as plain dicts: `{"status": "completed", "conclusion": "failure", "jobs": [{"name": "lint", "conclusion": "failure", "steps": [{"name": "Pre-commit", "conclusion": "failure"}, {"name": "Install uv", "conclusion": "success"}]}]}` — the shapes measured 2026-12-14 against live run `49086513064`.
- Grouping samples use the Plan's `Assumptions` shapes, e.g. `FAILED tests/agent/test_agent.py::test_builds_request - AssertionError: 1 != 2` (x2) and `FAILED tests/mcp/test_s.py::test_b - ConnectionError: timeout` (x1), asserting two groups, counts `2` and `1`, and one example nodeid each; the dedupe case reuses the Plan's `first message`/`second message` pair.
- Prefix resolution samples use two runs with distinct full `headSha` values: a 7-char prefix unique to one run yields exactly one match; an ambiguous prefix yields both; a 40-hex value with no run yields the empty list.
- Nodeid normalization pair (Plan `Tests`): `("tests/agent/test_agent.py::test_a", "tests.agent.test_agent::test_a")` and the parametrized pair `("tests/agent/test_agent.py::test_b[x]", "tests.agent.test_agent::test_b[x]")`.
- Hook-id log fixture uses `_log("lint", "Pre-commit", ["- hook id: ruff-check", "exit code: 1", "- hook id: mypy", "exit code: 1"])` and asserts `{"lint": ["ruff-check", "mypy"]}`.
- Wait test asserts: recorded `ccr._run_gh`-bypassing sleep stub count equals the poll count bounded by `--interval`/`--timeout`, stdout contains `unfinished`, exit code `1`, and every recorded vector starts with `gh run list` or `gh run view` (`T-006`).

## Compatibility considerations
- All 24 existing nodes, `TestParsing`, `TestGrouping`, `TestAllowlist`, `TestExitCodes`, `TestBeforeFilter`, `FakeGh`'s existing parameters, and the `--before` filter behavior must pass unchanged (`AC-6`); `FakeGh` changes are additive parameters with defaults, so existing call sites keep working.
- The new nodes import only symbols procedure `20261214-083443_01` adds to `tools/check_ci_results.py`; land the two procedures in one commit chain (`finalize_procedures.py` enforces pairing).
- `tests/tools/test_check_ci_results.py` has no row in `tools/test_taxonomy_baseline.txt`, which held 244 lines when it was re-read 2026-12-14: the classified areas are `tests/agent` and `tests/shared`, and a module outside them is checked only when it carries a taxonomy marker, which this module does not. `tools/check_test_taxonomy.py` reported no findings after the new nodes were added, so no baseline row was updated. The count anchor the Plan recorded for this module was not confirmable against any baseline row.

## Security considerations
- No new surface: the module runs no network, no `gh`, and writes nothing; the scratch baseline lives under pytest's `tmp_path`.

## Rollback considerations
- Revert the commit; the test module has no other consumers.

## Validation plan
- `uv run pytest tests/tools/test_check_ci_results.py -q -p no:randomly` — exit 0, the existing 24 test definitions unchanged, which pytest collects as 29 nodes because one of them is parametrized, plus the 21 new nodes, so 50 nodes total (`AC-1` to `AC-7`).
- `uv run pytest tests/tools/test_check_ci_results.py -q -p randomly` — exit 0 (order independence).
- `uv run python -m pytest tests/tools/test_check_ci_results.py --junitxml=<scratch>` — the new node ids collect.
- Mutation check (Plan `Validation plan` row 10): break one new assertion by flipping a constant in the tool's grouping sort and confirm the matching node fails, then restore.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on this file — exit 0 (`T-001` row requirement).
- `uv run python tools/check_test_taxonomy.py` — baseline drift reported only for the new node count; update per the checker's documented flow.

### Verification corrections applied this cycle
- Anchor correction: the constant block reads at `tests/tools/test_check_ci_results.py`:20, one earlier than the range the Assumptions bullet recorded; the helpers listed in that bullet read clean.
- Path correction: the taxonomy baseline is `tools/test_taxonomy_baseline.txt`, not a `tests/` file, and it has no row for this module, so the recorded count anchor could not be confirmed.
- Attribute correction: `BaselineError` carries `line_no`; the new node asserts the number appears in stderr.
- Node-count correction: the Method lists 21 new nodes, and pytest collected 50 nodes (29 existing + 21 new) rather than the 46 the Validation plan recorded.
- Deviation recorded for the bounded-wait fixture: the patched clock must advance cumulatively (`clock[-1] + interval`), because a stub that adds the interval to a fixed base never reaches the bound and the poll loop never ends. The helper is `_fake_clock` (new, not named in Method), and the tool fetches the run once through `_poll_until_complete` rather than fetching it twice before the first poll.
- Live results for this cycle: `ruff format --check`, `ruff check`, and `mypy --no-namespace-packages` exit 0 on this file; `-p no:randomly`, `-p randomly`, and the junit-xml collection run each report 50 passed; the mutation check on the grouping sort key failed `test_group_by_error_message_sorts_by_count_then_text` and the module passed again after the restore.

## Completion criteria
- The six new classes above exist with the named nodes; the Plan's `T-001` to `T-007` each map to at least one new node; all pre-existing nodes pass unchanged; a red per-commit fixture produces grouped counts, hook ids, and `known`/`not in baseline` marks in the captured stdout; the wait test bounds polls through the patched sleep; exit `2` is asserted for the unmatched selector, the baseline error, and a bad `--interval`/`--timeout`.

## Out of Scope
- `tools/check_ci_results.py` (procedure `20261214-083443_01`), `tools/TOOL_DESCRIPTIONS.md` (procedure 03), and `rules/toolchain-extras.md` (procedure 04).
- `tools/known_test_failures_baseline.txt` and `tools/compare_test_baseline.py`.
- Live `gh` runs (the Plan's manual `--wait` run belongs to procedure 01's Validation plan) and CI workflow changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-154500 | 20261214-154500 | FakeGh JSON view branch plus six new classes with 21 nodes |
| 2 | Add or update tests per Validation plan | Completed | 20261214-154500 | 20261214-154500 | this document is the test edits, 50 nodes pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-154500 | 20261214-154500 | random and non-random runs, junit collect, mutation check, taxonomy clean |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261214-154500 | 20261214-154500 | records are procedures 03 and 04 |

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
- **Requirement ID**: `AC-1` to `AC-7` mapped to `T-001` to `T-007` by the Plan's `Tests` table (`REQ-001` to `REQ-006`)
- **Source issue**: `issues/done/20261213-170615_ciresult001_ci-results-per-commit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-000614_ciresult001_ci-results-per-commit.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-083443
- **Related target files**: `tests/tools/test_check_ci_results.py`
