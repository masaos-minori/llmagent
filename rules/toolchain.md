# rules/toolchain.md — Shared Validation Sequence

## Impact-radius check (before broad behavior changes)

Before changing the default behavior, required arguments, or return contract of a
symbol referenced widely across the codebase (a shared validator, a config
dataclass, a widely-imported helper), measure its blast radius first — do not let a
full test run be the first place the scale of the change shows up:

```bash
rg -l '\bSymbolName\b' tests/ | wc -l   # files that could be affected
rg -c '\bSymbolName\b' tests/           # per-file reference counts
```

Motivated by: a single commit made `ProductionConfigValidator`'s validation
unconditionally strict. The change was correct in isolation, but its blast radius
was never measured before landing, and it broke ~231 tests across 12 files — a
scale that was only discovered after the fact, via a full-suite run.

- Run the `rg` count above (or equivalent) before changing a broadly-referenced
  symbol's behavior in a way existing callers/tests may rely on.
- If the count is large (rule of thumb: more than ~10 files, or more than ~20
  references), record the blast radius — in the Plan's `## Risks` section for a
  `plan`-driven change, or the commit message for a same-session refactor — so the
  follow-up work is budgeted as part of the same unit of work rather than
  discovered mid-implementation.
- This is a measurement step, not a blocker: a large blast radius does not mean
  "don't do it," only "know it before you start."

## Standard validation sequence

Run in this order after each implementation step. As one command, the full sequence runs via `uv run python tools/run_validation_gates.py`: it discovers the changed files, selects the gates each change needs, and runs them in this documented order (fast mode by default; `--full` adds the complete run). Gates run concurrently unless one rewrites files or uses every CPU (`--jobs N` limits this; `--jobs 1` runs them one by one). In full mode the test suite runs once, with the section 7 marker filter and `--cov`, and the `diff-cover` gate reuses that coverage data; when no `scripts/` Python file changed, it runs without `--cov` and `diff-cover` is skipped (`--coverage always` keeps both). Use it as the single entry point for a diff, or follow the steps below for a per-step run. Every tool-backed `.pre-commit-config.yaml` hook must have a gate mapping in `tools/run_validation_gates.py` or a reviewed allowlist entry there, enforced by `uv run python tools/run_validation_gates.py drift` (also a pre-commit hook). For a changed `issues/`, `plans/`, or `implementations/` document, this run includes `check_workitem_structure.py --file`, so repeating that check after it with no edit in between adds nothing; the check before reading a work item and the check right after writing one, before any gate run, stay as their workflows prescribe.

### 1. Format and lint (ruff)

```bash
uv run ruff format scripts/
uv run ruff check scripts/ --fix
uv run ruff check scripts/       # confirm clean
```

The fast-mode local gate (added by lintgate001) runs the same two checks on the changed
Python files under `scripts/`, `tests/`, or `tools/` only, before a commit:

```bash
uv run ruff format --check <changed files/>
uv run ruff check <changed files/>
```

It is selected automatically by `uv run python tools/run_validation_gates.py` when a
Python file under `scripts/`, `tests/`, or `tools/` is in the diff (fast mode, the default
`git-commit-and-sync` Phase 4 path). The `<changed files/>` position is filled only with
changed paths that match the gate's patterns, so a non-Python changed path never reaches
it; the gate never scans the whole repository. A finding fails locally before push,
mirroring the required CI `lint` job (`ruff format --check scripts/` + `ruff check
scripts/`).

### 2. Type check

```bash
uv run mypy --no-namespace-packages scripts/ tests/eventbus tools   # primary (same invocation as CI and pre-commit)
uv run pyright scripts/          # alternate (cross-validate)
```

Always pass `--no-namespace-packages`: CI (`.github/workflows/ci.yml`) and the pre-commit mypy hook (which adds `--no-incremental`) run mypy that way over `scripts/`, `tests/eventbus`, and `tools/`; with `tools` included the combined run reports no `Source file found twice`. Without it, mypy resolves `scripts/` modules under two names and can abort with `Source file found twice`, and its verdict on `# type: ignore` comments (`warn_unused_ignores`) differs, so a clean result without the flag does not show that CI passes.

The hook's extra `--no-incremental` flag is a cache-validity measure, not a CI-parity one, and the hook is the only execution path in this repository that carries it: CI (`.github/workflows/ci.yml`), the `mypy` gate (`tools/_validation_gate_toolchain.py`), and the command above all run mypy incrementally. The flag was added by commit `56f41cc4f3b4c02934dd07c59984bb56e94d1155` (2026-07-17, "ci: run mypy pre-commit hook via project venv without incremental cache"), whose message states the behavior and not the reason.

Measured 2026-12-14 at HEAD `17ffba811` with mypy 2.1.0 on the 4-thread `Intel(R) N100` host: the command above took 20.85 s with a fresh `--cache-dir` and 0.43 s against the warm repository cache; the same scan with `--no-incremental` took 20.73 s with a fresh cache dir and 20.87 s against a warm one. All four exited 0 with `Success: no issues found in 732 source files`, so the flag changes cost, not verdict. Keeping it costs about 20.4 s per hook trigger, and `types: [python]` makes every staged `.py` change a trigger.

The reason it stays: mypy 2.1.0 accepts cached metadata when the recorded size and mtime both match, and it computes the source hash only when the mtime differs, so a content change that preserves both is invisible to a warm run; the scanned set holds 24 `# type: ignore` comments in 11 files where `warn_unused_ignores` can flip that verdict, and a change that alters either size or mtime is detected. pre-commit's own staged-files-only path does not reproduce the invisible case: the dependency restores with `git checkout -- .` (`pre_commit/staged_files_only.py` in the dev venv, called at line 81 and followed by git apply at line 86), which rewrites the file and advances its mtime, so the probe through that path reported the change (exit 1, `Unused "type: ignore" comment  [unused-ignore]`, 1.37 s on 2026-12-14), while the same file with its mtime restored read clean from the warm cache.

Whether about 20.4 s per trigger is worth a verdict independent of cache state is the owner's decision, registered as `NC-022` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`. Until that decision is recorded the hook entry (`pass_filenames: false`, `types: [python]`) stays unchanged and the documented command above stays exactly what CI runs.

Fix type errors at the source. See `rules/coding.md`, section "Suppression governance".

### 3. Architecture check (import-linter)

```bash
PYTHONPATH=scripts uv run lint-imports
```

### 4. Constraint verification (ast-grep)

```bash
ast-grep scan --inline-rules 'id: no-bare-except
language: python
severity: error
message: bare except is prohibited
rule:
  pattern: |
    try:
        $$$A
    except:
        $$$B
' scripts/

# no print() in library modules
ast-grep --pattern 'print($$$)' --lang python scripts/

# no json.load() outside config_loader.py (use orjson, see `rules/coding.md` Key library choices)
ast-grep --pattern 'json.load($$$)' --lang python scripts/ | grep -v config_loader.py
```

The bare-except rule exits non-zero on a hit; a bare `--pattern 'except: $$$'` is rejected by
ast-grep as an invalid pattern. The `print()` and `json.load()` commands print their hits, so
review the output. The `import git.exc` guard runs as the `git.exc import guard` pre-commit hook.

### 5. Security scan (bandit)

```bash
uv run bandit -r scripts/ -c pyproject.toml -ll      # CI gate: medium severity and above
uv run bandit -r scripts/ -c pyproject.toml         # include low severity (informational)
uv run bandit -r scripts/ -l -ii            # high severity only
uv run bandit scripts/<file>.py             # single-file scan
```

Address high/medium severity findings before proceeding.

### 6. Tests (pytest)

```bash
uv run pytest tests/<package>/test_<affected_module>.py -v    # targeted (tests mirror scripts/; see skills/python-test-and-fix/workflow.md Test structure)
uv run python tools/select_cycle_tests.py            # cycle scope decision: delegates the chosen pytest run (--base, --max-age-hours, --dry-run)
uv run pytest -n logical -m "not repo_scan" -v       # full suite (parallel); see the repo_scan note below
uv run pytest tests/mcp_servers/mdq/test_mdq_rag_boundary.py -v     # boundary enforcement (MDQ/RAG cross-DB and agent-layer direct access)
uv run pytest -m characterization tests/ -q          # characterization suite only (see the taxonomy note below)
uv run pytest -m contract tests/ -q                  # contract suite only (see the taxonomy note below)
uv run python tools/check_test_taxonomy.py           # test-taxonomy gate: marker, citation, baseline
```

The added command is a cycle-time decision, not a validation gate, so the gate table has no mapping for it. Its
delegated runs share one filter, `-m "not integration and not production_paths_allowed and not repo_scan"`, which
is the filter of the section 7 coverage command and not the `repo_scan`-only line above, because selection counts
depend on the filter the trace database was built with. The tool escalates to that filtered full suite when a
changed path is invisible to the trace database, and a selected run that collects nothing is never a pass, so it
runs the filtered full suite once instead. The freshness rule and the escalation table are in the
`Cycle scope` section of `skills/code-implementation/workflow-edge.md`.

The test-taxonomy gate is read-only: it reads `pytestmark` and test decorators from the AST of every test
module, never by importing one, so a module that raises at import time cannot make the gate fail. The two
`-m` selections are for local iteration on one kind; CI keeps a single pytest run and prints the two suite
sections from that run's JUnit XML through the checker's report mode, so coverage measurement is not
fragmented. A characterization failure is report-only in CI; a contract failure blocks (governance approval,
2026-11-27).

Full-suite runs use `-n logical` (`pytest-xdist`; each worker has its own isolation root). `-n auto` counts physical cores only, so on a hyper-threaded host it starts half as many workers; this suite spends much of its time waiting on timeouts, subprocesses, and I/O, so the extra threads pay off. Measured on a 2-core, 4-thread host: `-n logical` took about 20% less wall time than `-n auto`, and 8 workers was slower than 4. Serial execution (no `-n`, or `-n 0`) stays the mode for flaky-test investigation and mutation runs. Coverage runs are parallel too, through `pytest --cov` (section 7), which measures worker processes; plain `coverage run` does not.

The `repo_scan` marker labels tests that scan the whole repository with a checker (the compatibility-checker scans, the docs-tree regression, and the five tests that run `tools/check_workitem_structure.py` over the archive, `tools/generate_reference_table.py` over the tree, and `tools/check_db_separation.py` over the repository: about 113 s of worker time, growing with the archive). Local full-suite runs deselect them with `-m "not repo_scan"`: the same checkers already run as pre-commit hooks or gates (`check_archived_status`, `generate_reference_table_check`, `check_db_separation`), and CI runs every test, including these. Run them locally (`-m repo_scan`) when the change touches one of those checkers (`tools/check_compat_shims.py`, `tools/_compat_leftover_phrases.py`, `tools/check_docs_quality.py`, `tools/check_workitem_structure.py`, `tools/generate_reference_table.py`, `tools/check_db_separation.py`) or its tests, or when the user asks.

The five slowest tests, measured at HEAD `9072a3dff` on 2026-12-14 on a 4-thread `Intel(R) N100` host by the section 7 coverage command with `--durations=25` added, with the row 1 cancellation change applied: `tests/mcp_servers/mdq/test_mdq_benchmark.py::test_refresh[chunk_length-4000]` 27.10 s, `tests/mcp_servers/mdq/test_mdq_benchmark.py::test_refresh[chunk_count-200]` 26.90 s, `tests/db/test_recovery_drill.py::test_drill_reports_a_schema_mismatch_for_the_other_mode` 26.35 s (setup), `tests/mcp_servers/mdq/test_mdq_benchmark.py::test_index[concurrency-32]` 24.64 s, `tests/mcp_servers/mdq/test_mdq_benchmark.py::test_rebuild[chunk_count-200]` 13.48 s; the cancellation node `tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain` measures 12.24 s in the same run, seventh, no longer among the five slowest.

### 7. Diff-scoped coverage (diff-cover)

```bash
uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"
uv run coverage xml
  uv run diff-cover coverage.xml --compare-branch=master --fail-under=90
```

`uv run tox -e cov` runs the first two commands; pytest paths and options go after `--` (without a path it runs `tests/`). The `tests` environment stays a plain serial `uv run pytest`.

Coverage is measured only for `scripts/`, and `diff-cover` reads only changed lines of it, so a change with no `scripts/` Python file has nothing to measure: `tools/run_validation_gates.py --full` then runs the suite without `--cov` and skips `diff-cover` (measured on one host with 8 logical CPUs: 243 s without and 429 s with `--cov`), and `--coverage always` forces the coverage run. The coverage run is parallel through `pytest-cov`, which measures and combines worker processes. Measured at HEAD `6004242a7` on 2026-12-13 on a 4-thread `Intel(R) N100` host, using the command above with `--durations=25` added: 260.15 s pytest time (268.31 s wall), 4 failed / 19485 passed / 1 skipped, the four failures registered in `tools/known_test_failures_baseline.txt`. That figure is not comparable with the CI timings recorded below, because the recorded command deselects `repo_scan` and CI does not. The same command at `b8f2ccf25` on 2026-12-12 measured 433.60 s with `--durations=25` and 327.90 s without it (22 failed / 19416 passed / 1 skipped in both runs); the 105.7 s difference between those two runs is not attributed to the `--durations=25` reporting flag. An earlier measurement on a 2-core, 4-thread host, which is not this host: 340 s serial, 165 s with `-n logical`, 139 s with `repo_scan` also deselected; the line coverage and the diff-cover result were the same. Do not use `coverage run -m pytest -n ...`: `coverage run` does not measure worker processes. The filter only removes tests, so it can miss coverage but never add it: a pass here also passes in CI, while a miss here may pass in CI (CI runs `uv run pytest -v -n logical --cov=scripts --cov-report= tests/` over all tests, then `coverage xml` and `diff-cover`; measured on a 4-CPU runner: the test job took 3 min 6 s in parallel against 7 min 51 s serial). `tools/run_validation_gates.py --full --ci-parity` is an opt-in run of the command above with the filter removed, so this filter stays the documented default and the run also executes the 149 tests it deselects; the extra cost is host- and day-dependent (297 s filtered against 394 s CI-parity on 2026-12-14 on this host at 19,825 collected, against 322.38 s filtered and 302.83-348.24 s CI-parity on 2026-12-15 on the same host, with no measurement on the CI runner).

### 8. Pre-commit (final gate)

```bash
uv run pre-commit run --all-files
uv run python tools/generate_reference_table.py --check   # contract manifest and generated block drift, all domains
uv run python .github/run_cited_adr_tests.py              # ADR-cited invariant tests
```

The last two are CI `lint` job steps that the commit-time hooks do not run: a hook sees only the
changed files, and the cited-test hook checks that a test path exists, not that the test passes.
`tests/tools/test_run_validation_gates.py` fails when a CI `lint` command has no gate here and no
reviewed exception.

`uv run python .github/run_cited_adr_tests.py` measured 335.24 s and 336.17 s in two runs at HEAD
`6004242a7` on 2026-12-13 on a 4-thread `Intel(R) N100` host: 137 cited ADR invariant tests, all
passed, exit 0.

Hook costs on the same host and revision: `uv run pre-commit run --all-files` took 66.005 s for the
27 hooks (`b8f2ccf25` on 2026-12-12 took 55.670 s for the same 27). The five slowest hooks, each
measured one hook per run with `uv run pre-commit run <id> --all-files`: `check-compat-shims`
24.97 s, `mypy` 24.56 s, `archived-procedure-status` 3.70 s, `mock-patch-targets` 2.80 s,
`workitem-traceability` 2.77 s. A docs-only staged set ran 7 hooks and skipped 20 in 5.116 s at HEAD
(`uv run pre-commit run --files rules/toolchain.md skills/git-commit-and-sync/workflow.md`) against
5.106 s at `b8f2ccf25`, and `uv run python tools/run_validation_gates.py` took 4.209 s at HEAD
against 2.154 s there. No hook entry declares a parallel-execution option, so pre-commit runs the
hooks sequentially in declared order: at `b8f2ccf25` the 27 isolated per-hook times summed to 55.4 s
against the 55.670 s aggregate, which is the evidence for that sequential execution.

### 9. Diff review

```bash
git diff                  # review every changed line before staging
git add scripts/<file>.py # stage specific files
git diff --staged         # confirm what will be committed
```

Apply `AGENTS.md` Loop Prevention > Attempt Limit (3 attempts) to any step that fails
and is fixed in place before re-running; stop and report `Blocked` rather than
continuing to patch beyond that bound.

## Completion checklist (common to all tasks)

- every step of the Standard validation sequence above passes (sections 1-9; the diff-cover
  threshold is 90% on changed lines, section 7)
- `deploy/deploy.sh` updated per `rules/env.md`, section "Architecture", if a new `config/*.toml` file was introduced
- `config/agent.toml mcp_servers` updated if a new MCP server was added

## Environment setup

- Do not activate the venv directly — run via `uv run python -m ...` (do not hardcode the venv path).

```bash
uv sync --dev --system-certs   # create .venv/ and install all deps (first time)
```

## Additional checks

Static analysis extras (radon, module size, vulture, semgrep, pip-audit, `compileall`) and the
scheduled CI result check: `rules/toolchain-extras.md`.

## Documentation consistency (per domain)

`rules/tool-gates.md` "When to run which tool" lists the documentation checkers and when to run
each one. The domain check is `uv run python tools/check_docs_consistency.py --domain <mcp|agent|rag|deployment|overview|eventbus|shared|db>`
(`--help` lists the `--skip` values, e.g. `portdrift`, `tooldrift`). It also runs the generic checks of
`tools/_docs_consistency_lib.py` (broken links, `scripts/` path and function references, slash-command drift).
Identifier and config-key matching has an accepted limit: see `governance_04` §Accepted Limits.
