## Goal

- Add the `--ci-parity` option to `tools/run_validation_gates.py` (Plan
  `plans/20261214-012117_ciparity001_ci-parity-full-run.md` row 2, Phase 2): the option, its full-mode-only
  usage rule, the wiring that passes the flag into the adaptation, and the summary line that names the selection,
  with the default path byte-identical (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 2. Design decisions D4 (usage error through the parser), D5 (the summary names the selection through
  the mode string), D6 (coverage behavior inherited).
- The gate-command rebuild itself is row 1; this file only reads the flag and passes it on.

## Assumptions
- Measured at HEAD `1a78c38db`.
- `build_parser` at `tools/run_validation_gates.py:427`.
- The `--full` option is at `tools/run_validation_gates.py:439-444`.
- `--coverage` is at `tools/run_validation_gates.py:445-452`.
- `main` is at `tools/run_validation_gates.py:482-495`.
- `_run_gates` is at `tools/run_validation_gates.py:381-396`.
- The summary call prints the mode string, and `select_gates` is at `tools/run_validation_gates.py:215` before the
  coverage adaptation.
- `main(None)` does not read the caller's `sys.argv`, per the entry-point convention the tool follows, so the new
  flag arrives as an argparse attribute only.
- The plan's pinned evidence revision cannot be resolved by `git cat-file`; figures are live measurements at the
  current HEAD (Plan, Step 3a finding).

## Design decisions
- `--ci-parity` without `--full` fails through `parser.error` with exit `2`, the same shape as the existing option
  rejections such as `tools/check_evidence_freshness.py:209` (Plan D4).
- The summary names the selection by carrying the CI-parity wording in the mode string already passed to the report
  (`tools/_validation_gate_report.py:25-28`), so no new report parameter exists (Plan D5).
- Coverage stays inherited: `--coverage auto` still drops `--cov` and the diff-cover gate for a no-`scripts/` diff,
  and `--coverage always` keeps both, so this file adds no coverage logic (Plan D6).

## Alternatives considered
- A runtime `print` plus exit 1 for the option combination — rejected: it makes a usage mistake look like a gate
  failure (Plan D4).
- A new parameter on `render_summary` — rejected: it widens the shared report API for one word, and the pinned
  default summary bytes would move (Plan D5).
- Making the option force coverage — rejected: it couples two options the Issue keeps independent (Plan D6).

## Implementation
### Target file
`tools/run_validation_gates.py`

### Procedure
- Phase 2 of the Plan: parser, validation, wiring, summary wording.

### Method
- Add `--ci-parity` as a store-true option in `build_parser`, with a help line naming the CI parity and its
  full-mode-only contract. The parser builder is `tools/run_validation_gates.py:427`.
- In `main` (`tools/run_validation_gates.py:482`), reject the flag when full mode is not selected through
  `parser.error`, which exits 2.
- Pass the flag from `main` at `tools/run_validation_gates.py:482` through the runner helper into the adaptation
  after the selection and the coverage adaptation, and build the mode string that the summary prints under the
  option.
- `_run_gates` is at `tools/run_validation_gates.py:381-396`.

### Details
- The default invocation must produce the same mode string as today, so the pinned summary test keeps its bytes;
  only the option path changes the string.
- The usage message must name `--full`, because that is the contract the option help states.
- Size headroom: 17,376 B against the 24,576 B cap pinned by the tool's own test, so a roughly 25-line option fits
  without touching `tools/check_module_size_tools_baseline.txt` (Plan, Predictable fallout check).
- `run_gate` stays C (17) and `select_gates` B (9) on the radon baseline; the new nodes must not raise them.

## Compatibility considerations
- Consumers: the pre-commit `gates-hook-parity` hook and CI call the tool by name; the flag is opt-in, so both keep
  today's behavior (Plan, consumer scan).
- `tools/_validation_gate_report.py` is a Reference File: its `render_summary` at `:47-50` prints the mode string
  verbatim, so the wording change stays inside this file.
- Documentation impact: `tools/TOOL_DESCRIPTIONS.md` rows `:244` and `:406` describe this tool and are row 5's
  scope; no `docs/*.md` file changes, because `docs/00_index.md` maps the `tools/` task scope to that inventory doc.
- `deploy/deploy.sh` needs no change: it syncs `scripts/`, `registry/`, `tests/`, and `docs/` only, and this Plan
  touches `tools/`, `rules/`, `tests/` (Plan, Phase 5 deployment check).

## Security considerations
- N/A: the tool only runs documented commands; no network, credential, or database access, and `bandit` reports no
  new finding on this file (Plan, Validation quality baseline).

## Rollback considerations
- Revert the commit; the option disappears and the default path returns to the byte-identical selection and summary
  the pinned test asserts (AC-3).

## Validation plan
- Usage-error contract: `uv run python tools/run_validation_gates.py --ci-parity` prints a usage error naming
  `--full` and exits 2 (T-002, AC-2).
- Default-path characterization: the gate selection and the default summary bytes are identical before and after,
  through the pinned nodes (`tests/tools/test_run_validation_gates.py:1235-1252`) and the gate-table nodes (T-003,
  AC-1, AC-3, AC-5).
- Gate coupling: `uv run python tools/run_validation_gates.py drift` exits 0 (T-004, AC-5).
- Manual run recorded in Notes: `uv run python tools/run_validation_gates.py --full --ci-parity` once, with the
  header wording, the pytest command as run, the counts, and the wall time (AC-1, AC-3).
- Gates: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, and the module
  size gate on this file (T-006).

## Completion criteria
- The option parses, rejects its invalid combination with exit 2, and reaches the adaptation (AC-1, AC-2).
- The default summary and selection are byte-identical, and the option's summary names the CI-parity selection
  (AC-3).
- Every gate that names this file passes (AC-5).

## Out of Scope
- The gate rebuild (row 1), the new test nodes (row 3), `rules/toolchain.md` (row 4),
  `tools/TOOL_DESCRIPTIONS.md` (row 5).
- The marker string copies in `tools/run_tests_isolated.py` and the skill files (Plan D2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 2: `--ci-parity` option, `parser.error` rejection, wiring | Completed | 20261215-110211 | 20261215-110211 | REQ-001, REQ-002 option added in build_parser as store_true with help naming the CI parity and its full-mode-only contract; main rejects it without --full through parser.error, measured exit 2, and the usage message names --full; the flag is passed through _run_gates into adapt_ci_parity after select_gates and adapt_coverage. Deviation from the Method: the selection-bearing string is built inside _run_gates as the printed label, not in main, because mode is the key select_gates uses, so main keeps the canonical "full" and only the header carries the option wording; the default invocation prints the same mode string as before |
| 2 | Add or update tests per Validation plan | N/A | 20261215-110211 | — | row 3's module no test node is added in this cycle: the usage, adaptation, and summary nodes (Plan T-001 to T-003) belong to procedure 20261214-191428_03, the next memo3 row; the existing nodes of this module pass unchanged, 117 passed with -p no:randomly |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-110842 | 20261215-110842 | T-004, T-006 ruff format/check, mypy, bandit (3 pre-existing Low findings on unchanged lines, no new finding), check_docstrings, check_tool_descriptions_sync, check_module_size with the tools baseline (file grew from the recorded 17,376 B to 18,192 B against the 24,576 B cap the test pins), check_skill_size not applicable to this file, run_validation_gates drift exits 0, and the fast gates all pass; targeted run 117 passed; radon: run_gate stays C (17) and select_gates B (9), main moved from A to B (6), and the radon gate applies to scripts/ only Manual run recorded at commit a241a177a: `uv run python tools/run_validation_gates.py --full --ci-parity` printed the header `Validation gates - mode: full (ci-parity), base: master, changed files: 1` and the pytest gate as run `uv run pytest tests/ -n logical`, with the coverage note printed after the rows because `--coverage auto` dropped --cov and skipped diff-cover for a no-scripts diff (D6). The first such run reported the pytest gate Fail with exit code 1 but wrote no JUnit XML, so the failing node is not identified. The same command run five times with --junitxml and -p no:randomly was clean: 19845 passed and 10 skipped each, 0 known failures, wall time 307.20 s, 309.46 s, 316.29 s, 348.24 s, so the occurrence is single and no named node of issues/20261215-064740_flaky001_flaky-full-suite-nodes.md has a second occurrence from the CI-parity selection; the occurrence is recorded in that issue as unattributed. Counts against the Background figures: the filtered full run on this host today was 19705 passed, 1 skipped, 322.38 s, and the CI-parity selection adds the 149 deselected tests (19845+10 against 19705+1), so the about 100 s cost recorded in the plan is not reproduced on this host today and row 4 must state the cost as host- and day-dependent |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261215-110923 | — | row 5's rows the procedure records Documentation impact as N/A, no docs/*.md change; the tool description rows and rules/toolchain.md section 7 are Plan rows 4 and 5, procedures 20261214-191428_04 and _05 |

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
- **Requirement ID**: `REQ-001` (the option), `REQ-002` (its full-mode-only contract and the parity selection),
  `REQ-003` (the summary naming the selection), `REQ-005` (the unchanged default path)
- **Source issue**: `issues/20261213-172913_ciparity001_ci-parity-full-run.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-012117_ciparity001_ci-parity-full-run.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191428
- **Related target files**: `tools/run_validation_gates.py`
