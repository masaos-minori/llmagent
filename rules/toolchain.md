# rules/toolchain.md — Shared Validation Sequence

## Impact-radius check (before broad behavior changes)

Before changing the behavior or signature of a widely referenced symbol, apply
`rules/toolchain-extras.md` "Impact-radius check".

## Standard validation sequence

Run in this order after each implementation step; when one run holds two or more procedures of one Plan, the full suite and `diff-cover` run once at its end (`skills/code-implementation/workflow-edge.md`, "Batch mode (plan batch)"). As one command, the full sequence runs via `uv run python tools/run_validation_gates.py`: it discovers the changed files, selects the gates each change needs, and runs them in this documented order (fast mode by default, which includes the section 5 scan when a Python file under `scripts/` changed; `--full` adds the complete run). Gates run concurrently unless one rewrites files or uses every CPU (`--jobs N` limits this; `--jobs 1` runs them one by one). In full mode the test suite runs once, with the section 7 marker filter and `--cov`, and the `diff-cover` gate reuses that coverage data; when no `scripts/` Python file changed, it runs without `--cov` and `diff-cover` is skipped (`--coverage always` keeps both). Use it as the single entry point for a diff, or follow the steps below for a per-step run. Every tool-backed `.pre-commit-config.yaml` hook must have a gate mapping in `tools/run_validation_gates.py` or a reviewed allowlist entry there, enforced by `uv run python tools/run_validation_gates.py drift` (also a pre-commit hook). For a changed `issues/`, `plans/`, or `implementations/` document, this run includes `check_workitem_structure.py --file`, so repeating that check after it with no edit in between adds nothing; the check before reading a work item and the check right after writing one, before any gate run, stay as their workflows prescribe.

### 1. Format and lint (ruff)

```bash
uv run ruff format scripts/
uv run ruff check scripts/ --fix
uv run ruff check scripts/       # confirm clean
```

`run_validation_gates.py` runs `ruff format --check` and `ruff check` on the changed Python files under
`scripts/`, `tests/`, and `tools/` before a commit, mirroring the required CI `lint` job.

### 2. Type check

```bash
uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/shared tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context tests/agent/_startup_check_harness.py tests/agent/_state_manager_stubs.py tests/agent/test_agent_factory.py tests/agent/test_agent_session.py tests/agent/test_audit_log_format.py tests/agent/test_capacity_monitor.py tests/agent/test_config_dataclasses.py tests/agent/test_context.py tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_diagnostic_store.py tests/agent/test_diagnostic_store_security.py tests/agent/test_failure_handling_policy_cross_cutting.py tests/agent/test_history_compression_consistency.py tests/agent/test_history_manager.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_command_validator.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_http_lifecycle_integration.py tests/agent/test_http_lifecycle_launch_spec.py tests/agent/test_http_lifecycle_process_terminator.py tests/agent/test_lifecycle.py tests/agent/test_llm_client.py tests/agent/test_llm_turn_runner.py tests/agent/test_memory_position.py tests/agent/test_message_schema.py tests/agent/test_orchestrator.py tests/agent/test_prompt_source.py tests/agent/test_rag_get_cfg.py tests/agent/test_regression_history_compress_reload.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_repl.py tests/agent/test_repl_input_controller.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_repository_gateway.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_security_audit_config_isolation.py tests/agent/test_session_memory_boundary.py tests/agent/test_session_message_repo.py tests/agent/test_session_persister.py tests/agent/test_session_restore.py tests/agent/test_session_store_repo.py tests/agent/test_session_title_preservation.py tests/agent/test_shutdown_budget.py tests/agent/test_signal_handler.py   # primary (same invocation as CI and pre-commit)
uv run pyright scripts/          # alternate (cross-validate)
```

Always pass `--no-namespace-packages`: CI and the pre-commit mypy hook run mypy that way over the paths in `files` of `pyproject.toml` (`scripts/`, `tools/`, `tests/eventbus`, `tests/deploy`, `tests/docs`, `tests/audit_store`, `tests/tools`, `tests/db`, `tests/integration`, `tests/mcp_servers`, `tests/shared`, `tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, `tests/agent/repository_context`, `tests/agent/_startup_check_harness.py`, `tests/agent/_state_manager_stubs.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_audit_log_format.py`, `tests/agent/test_capacity_monitor.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_context.py`, `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, `tests/agent/test_diagnostic_store.py`, `tests/agent/test_diagnostic_store_security.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_history_manager.py`, `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_command_validator.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle_launch_spec.py`, `tests/agent/test_http_lifecycle_process_terminator.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_llm_client.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_memory_position.py`, `tests/agent/test_message_schema.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_prompt_source.py`, `tests/agent/test_rag_get_cfg.py`, `tests/agent/test_regression_history_compress_reload.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/agent/test_repl.py`, `tests/agent/test_repl_input_controller.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_repository_gateway.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_security_audit_config_isolation.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_session_title_preservation.py`, `tests/agent/test_shutdown_budget.py`, `tests/agent/test_signal_handler.py`, `tests/rag` and `tests/conftest.py`). Without it mypy can abort with `Source file found twice`, and its `warn_unused_ignores` verdicts differ, so a clean result does not show that CI passes.

Scope extension: the mypy gate is extended to test code in steps, one clean directory or file at a time, never with a `type: ignore` added only to pass (decision recommended in the Plan testmypy001, adopted 2026-12-25). A single run over all of `tests/` stops on duplicate `conftest` modules, so each directory is measured and added on its own (`uv run mypy --no-namespace-packages <dir>`). Backlog measured on 2026-12-26, in errors: `tests/agent` 198 across the remaining `runtime`, `context`, `db`, `chat` sub-packages and the remaining top-level files. Take them in ascending order; a directory is done when it reports no error and joins the four places that name the command: `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `files`, and `tools/_validation_gate_toolchain.py`.

Run mypy as written. The pre-commit hook also passes `--no-incremental`; do not change that entry until `NC-022` (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`) is decided.

`pyright` is a cross-check, not a gate: see `skills/python-lint-typecheck/workflow.md` Step 6.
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
uv run bandit -r scripts/ -ll      # CI gate: medium severity and above
uv run bandit -r scripts/         # include low severity (informational)
uv run bandit -r scripts/ -l -ii            # high severity only
uv run bandit scripts/<file>.py             # single-file scan
```

Address high/medium severity findings before proceeding.

### 6. Tests (pytest)

Per step (targeted, then the cycle scope decision):

```bash
uv run pytest tests/<package>/test_<affected_module>.py -q    # targeted (tests mirror scripts/; see skills/python-test-and-fix/workflow.md Test structure)
uv run python tools/select_cycle_tests.py            # cycle scope decision: delegates the chosen pytest run (--base, --max-age-hours, --dry-run)
```

Once per run unit (full suite with its coverage check):

```bash
uv run python tools/run_validation_gates.py --full --only pytest,diff-cover
```

Optional (the first is the wider suite without coverage; the others are for one kind of test):

```bash
uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan and not benchmark"  # full suite (parallel); see the repo_scan note below
uv run pytest tests/mcp_servers/mdq/test_mdq_rag_boundary.py -q     # boundary enforcement (MDQ/RAG cross-DB and agent-layer direct access)
uv run pytest -m characterization tests/ -q          # characterization suite only (see the taxonomy note below)
uv run pytest -m contract tests/ -q                  # contract suite only (see the taxonomy note below)
uv run pytest tests/mcp_servers/mdq/test_mdq_benchmark.py -m benchmark -p no:randomly  # benchmark group, measuring mode (no -n): 45 passed, 1 warning in 300.33 s; capture output to a file outside the repository
uv run python tools/check_test_taxonomy.py           # test-taxonomy gate: marker, citation, baseline
```

Run the full suite with its output redirected to a file outside the repository (`mktemp -d`) and read only
the summary line and the `FAIL`/`ERROR` lines.

`tools/select_cycle_tests.py` is a cycle-time decision, not a validation gate. Its runs use the section 7
marker filter; a selected run that collects nothing is never a pass. Its rules are in the `Cycle scope`
section of `skills/code-implementation/workflow-edge.md`.

In CI a characterization failure is report-only; a contract failure blocks (governance approval,
2026-11-27). Each module with a characterization failure is raised as a workflow warning annotation.

Full-suite and coverage runs use `-n logical`. Serial execution (no `-n`, or `-n 0`) is the mode for
flaky-test investigation and mutation runs.

A full run that can exceed the caller's foreground timeout is started in the background from the start: a run killed at the timeout is repeated in full. Wait for its completion notification, or use a condition-based wait where the client has one; do not poll with a fixed `sleep`.

The `repo_scan` marker labels collected tests that read the live repository: a def that enumerates a repository directory with `glob`, `rglob`, or `iterdir` against a live root derived from `Path(__file__)`, `Path.cwd()`, or a bare relative path (directly or through a helper or a checker), or a def that calls a `tools/` checker or checker component with no fixture-supplied root, so the checker's own repository root is used, and asserts that the live repository produces no findings or matches a recorded baseline. It does not label a def whose only repository dependency is one named repository file read as input data (a template, a registry file), nor a def whose inputs a fixture builds (`tmp_path`, `monkeypatch.chdir` onto a built tree). The decorator sits on a collected test def, on the test class, or in `pytestmark`; a decorator on a helper, fixture, or private function is a defect. No module is exempt: `tests/tools/test_check_skill_size.py`'s live check follows the same rule, and `check_skill_size` also runs as a gate in the local validation sequence, so local coverage of that checker does not depend on the marker. Local full-suite runs deselect the marked set (about 41 s of scan cost, measured when this boundary was written: 307.42 s filtered versus 348.44 s unfiltered; the marked selection alone ran in 43.26 s), and CI runs every test. Run `-m repo_scan` when the change touches a checker whose tests carry the marker (`tools/check_compat_shims.py`, `tools/check_adr_structure.py`, `tools/check_skills_references.py`, `tools/check_workitem_structure.py`, each run as a pre-commit hook; the list is illustrative, and the marked set is the source of truth, not this list) or its tests, or when the user asks.

The `benchmark` marker labels the measurement tests of `tests/mcp_servers/mdq/test_mdq_benchmark.py`, which run outside xdist: local full-suite and coverage runs deselect the group, and CI and `--full --ci-parity` still collect it, but those runs measure nothing because the plugin disables itself under xdist (every row reports `not measured`). The group is excluded because it costs about 68 s of every filtered run while reporting nothing (measured when this note was written: 332.08 s with the group versus 264.33 s without, wall time), and the one mode that measures — the optional benchmark step in the section 6 command block — costs 300.33 s serially, so it is a deliberate step for threshold decisions, not a per-cycle gate.

The `integration` marker (defined in `pyproject.toml`) labels the subprocess-spawning `tests/integration/` modules that local filtered runs deselect. Three modules carry it as of the 2026-12-25 marker-consistency review, after re-measuring their real subprocess use: `test_agent_integration.py`, `test_mcp_transport_crash.py`, `test_production_security_regression.py`. The nine modules that remain unmarked there are deliberate in-process cross-layer pins — no `subprocess`, `Popen`, or `multiprocessing` use — so `-m "not integration"` keeps running them locally: `test_agent_mcp_integration.py`, `test_ingestion_e2e.py`, `test_orchestrator_integration.py`, `test_rag_llm_integration.py`, `test_rag_repository_vec0.py`, `test_rag_turn_integration.py`, `test_robustness_chaos.py`, `test_session_recovery.py`, `test_session_sqlite.py`.

#### Which test tool to use

| Need | Tool |
|---|---|
| Test scope of one implementation cycle | `tools/select_cycle_tests.py` |
| Full suite with its coverage check, once per run unit | `tools/run_validation_gates.py --full --only pytest,diff-cover` |
| Classify the failures of a run against the known-failure baseline | `tools/compare_test_baseline.py <junit>` (`--rerun-alone`, `--at-ref` print the verdicts) |
| Run the selection with private writable state roots, so a test cannot touch `/opt/llm` state | `tools/run_tests_isolated.py` |
| Run named tests at another ref (a baseline check) | `tools/compare_test_baseline.py --at-ref`; `tools/run_tests_at_ref.py <ref> <node ids>` for tests outside a run |
| Per-test duration of a scoped serial run | `uv run pytest <dirs> -n 0 --durations=10` — one or more tests/ directories or an explicit file set per run; never the whole suite serially (measured ~50 s for tests/deploy plus tests/eventbus/test_eventbus_subscribe_transition.py, 70 tests) |
Per-test times in a parallel run's JUnit XML include worker contention; do not use them to select slow tests — use the serial row above.

### 7. Diff-scoped coverage (diff-cover)

The suite run here is the once-per-unit run of section 6, not a second one; these are its separate commands.

```bash
uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan and not benchmark"
uv run coverage xml
  uv run diff-cover coverage.xml --compare-branch=master --fail-under=90
```

`uv run tox -e cov` runs the first two commands; pytest paths and options go after `--` (without a path it runs `tests/`). The `tests` environment stays a plain serial `uv run pytest`.

CI also fails when total coverage of `scripts/` falls below 95% (`coverage report --fail-under=95`) and keeps
`coverage.xml` and `report.xml` as run artifacts. The floor is on the CI command, not in `pyproject.toml`, so a
partial local coverage run does not fail on it.

Coverage is measured only for changed lines under `scripts/`: with no `scripts/` Python change, `--full`
runs the suite without `--cov` and skips `diff-cover` (`--coverage always` forces it). Do not use
`coverage run -m pytest -n ...`, which does not measure workers. The filter only removes tests, so a pass
here also passes in CI, while a miss here may pass there; `--full --ci-parity` removes the filter, re-including the `benchmark` group, though those rows measure nothing because the plugin disables itself under xdist.

The scripts-only coverage scope is a recorded decision (`pyproject.toml` `[tool.coverage.run] source = ["scripts"]`), not an
oversight: `diff-cover` is a production-code gate, and the repo-root `coverage.xml` holds only `scripts/`-rooted classes (466 of
them, measured 2026-12-25). `tools/` quality is enforced by its own suite under `tests/tools/` and the checker gates
(`check_tool_descriptions_sync.py`, `check_module_size.py`), and untested `tools/` helpers carry a `no test: <reason>` triage row in
`tools/TOOL_DESCRIPTIONS.md`; extending the coverage source would pull 466+ `tools/` files into every CI coverage run for no gate
benefit. Changing this scope requires a Plan decision.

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

The cited ADR tests take several minutes; pre-commit runs its hooks one by one.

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

For the per-domain documentation check, see `rules/toolchain-extras.md` "Documentation consistency".
