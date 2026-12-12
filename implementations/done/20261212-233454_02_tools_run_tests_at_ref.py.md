## Goal

Add the ad hoc CLI `tools/run_tests_at_ref.py` (new): run named test node IDs in a temporary
`git worktree` created from a ref, link the venv, always remove the worktree, and map the exit
code to the tool convention (Plan REQ-001..REQ-006: ref-only tree, linked venv, fixed argv,
cleanup on every path, exit mapping, no working-tree write).

## Scope
**Release unit**: red tests first

## Assumptions

- UNK-01 recommended option adopted: link the venv from `REPO_ROOT/.venv` by default with a
  `--venv PATH` override, and exit `2` when the link target does not exist.
- UNK-02 recommended option adopted: print pytest's raw exit code and map it to 0/1/2
  (0 pass, pytest 1 findings, any other pytest code usage/environment error 2).
- Worktree metadata under `.git/worktrees/` is an accepted state change (Plan Assumptions).
- `--force` is applied only to a path the tool created inside its own temporary root.
- Plan overlap candidates `plans/20261212-190041_kdsync001_known-deviation-sync-scope.md`,
  `plans/20261212-192638_ovlap001_show-overlap-row-details.md`, and
  `plans/20261212-211633_testhost001_host-independent-tests.md` are compatible: each edits a
  different catalog row, and testhost001 names this Plan as processed first and will re-read
  `tools/TOOL_DESCRIPTIONS.md` before editing it.
- The catalog row and weak-verb entry that this tool's existence requires are owned by sibling
  procedures `20261212-233454_03` and `20261212-233454_04`; run them in `seq` order so the
  `tool-descriptions-sync` hook sees the tool and its row in the same commit.

## Design decisions

- Reuse `tools/_tool_common.py` (`REPO_ROOT`, `run_git`, and the exit constants) for all git
  calls; the tool owns only the worktree lifecycle and the exit mapping.
- `main(argv: list[str] | None = None) -> int` per `tools/TOOL_DESCRIPTIONS.md:17`; positional
  `ref` plus one or more `node_id`s; options `--venv PATH` (default `REPO_ROOT/.venv`) and
  `--worktree-dir PATH`. The default worktree path is a fresh `tempfile.mkdtemp` directory used
  directly as the worktree (measured: `git worktree add --detach` accepts an existing empty
  directory), so the registration name is unique across concurrent runs. `--worktree-dir` is a
  scratch directory the tool is told to own: outside `REPO_ROOT`, absent or empty, otherwise exit
  2, so `worktree remove --force` can only ever touch a directory the tool created or was given.
- Testability: a module-level `runner` hook (default the direct `subprocess.run` call) and pure
  helpers `resolve_ref` (new), `build_pytest_argv` (new), and `venv_python_path` (new) so the companion tests can
  inject a fake runner and assert argv and lifecycle without a real subprocess, following the
  injected-fake-runner convention of `tests/tools/test_check_ci_results.py:4`.

## Alternatives considered

- `uv run --frozen pytest` inside the worktree: rejected — with no `.venv` it recreates one
  (measured 276 packages, network access), violating REQ-002 (Plan Background).
- Running a detached worktree via `git stash`-made scratch copies: rejected — the archived
  incident `issues/done/20261211-104222_gitrename001_detect-split-archival-renames.md` shows
  `git stash` can damage working-tree state.

## Implementation
### Target file
`tools/run_tests_at_ref.py` (new)

### Procedure

1. Module header and imports: stdlib only (`argparse`, `subprocess`, `sys`, `tempfile`,
   `shutil`, `pathlib`) plus the guarded bootstrap and
   `from tools._tool_common import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, REPO_ROOT, run_git`, the
   form used at `tools/check_plan_citations.py:26-29`.
2. `resolve_ref` (new): `run_git("rev-parse", "--verify", ref, cwd=REPO_ROOT)`; a non-zero result is
   a usage/environment error (`return 2`).
3. Worktree lifecycle: create the tool-owned root (`tempfile.mkdtemp`, or `--worktree-dir` when
   given and admissible); `run_git("worktree", "add", "--detach", str(root), resolved_ref,
   cwd=REPO_ROOT)`; failure exits `2`.
4. Venv link: exit `2` when the `--venv` target does not exist; symlink it at
   `<worktree>/.venv` (a symlink, never a copy), and run the linked interpreter
   `<worktree>/.venv/bin/python -m pytest -p no:randomly <node ids>` with `cwd` the worktree, so
   no install or sync command runs (REQ-002).
5. Exit mapping: print pytest's raw exit code; return 0, 1 (pytest 1), or 2 (any other code).
6. Cleanup in `finally`: `run_git("worktree", "remove", "--force", str(path), cwd=REPO_ROOT)`
   (the path is inside the tool's own temporary root), then `run_git("worktree", "prune", ...)`
   only when the removal itself failed, and `shutil.rmtree` the temporary root.

### Method

Create the new module; no existing file is edited here. Keep the `# nosec B404` comment on the
import and the `# nosec B603` comment on the pytest `subprocess.run` call, the pattern used by
`tools/_tool_common.py`: fixed argv, no shell.

### Details

- `-p no:randomly` is required for comparable output because `pytest-randomly` is installed
  (`pyproject.toml:64`).
- Removal without `--force` exits 128 (measured: `.pytest_cache`, `.hypothesis`, `.benchmarks`
  are left inside the worktree), so `--force` is scoped to the tool's own directory (AC-4).
- The companion integration test runs a trivial node at `HEAD` and skips when its own module is
  not yet in `HEAD`, so it is deterministic before the commit lands and runs in CI after
  (`pyproject.toml:150`, `.github/workflows/ci.yml:95`).
- A `--worktree-dir` naming a file, or a path whose parent component is a file, is refused with
  exit 2; the first draft reached an uncaught `NotADirectoryError` there and the guard plus two
  tests were added during the cycle.

### Companion test files
- `tests/tools/test_run_tests_at_ref.py` (new)
  - Procedure: characterization tests with an injected fake runner (no network, no real
    subprocess): `--detach` form and no copy operation, argv contains `-p no:randomly` and
    exactly the given node IDs, the venv is a symlink not a copy, cleanup runs on the success
    path, on a failing run, and on an exception, and the exit mapping returns 0/1/2; plus one
    `@pytest.mark.integration` test running a trivial node at `HEAD` through the tool with the
    ref-existence guard (skip while the module is absent from `HEAD`).
  - Validation: red before the tool exists, green after it; the `integration` marker runs in CI
    and is deselected by the documented local selection (`rules/toolchain.md:136`).

## Compatibility considerations

- `tools/` is inside no import-linter contract and no module imports the new file, so there is
  no import-graph change (Plan Design consumer scan).
- Until sibling procedure `20261212-233454_04` adds the catalog row, `check_tool_descriptions_sync`
  reports the undocumented tool; land the three procedures in one commit in `seq` order.

## Security considerations

- The pytest subprocess uses fixed argv, no shell, with the `# nosec B404`/`# nosec B603`
  justifications matching `tools/_tool_common.py:16`; bandit on the sibling tool is clean, so the
  new file must stay clean.
- `git worktree remove --force` is refused for any path outside the tool's own temporary root.

## Rollback considerations

N/A: revert the single commit; the tool has no callers.

## Validation plan

- `uv run pytest tests/tools/test_run_tests_at_ref.py`: red before the tool, green after it.
- `uv run pytest tests/tools/test_run_tests_at_ref.py -m integration`: skipped locally before the
  commit lands, exit 0 in CI and after the commit.
- Tool sequence (`routing.md` "Adding a new tool"): `uv run ruff format tools/run_tests_at_ref.py`,
  `uv run ruff check tools/run_tests_at_ref.py --fix`, `uv run mypy tools/run_tests_at_ref.py`,
  `uv run bandit tools/run_tests_at_ref.py` — clean, no new finding.
- Smoke run: `uv run python tools/run_tests_at_ref.py HEAD tests/tools/test_check_tool_descriptions_sync.py`
  — worktree created from `HEAD` only, node runs, result and pytest exit code printed, worktree
  removed, exit 0 on this host.
- Mutation checks: remove the `finally` cleanup and confirm the cleanup test fails; remove
  `-p no:randomly` and confirm the argv test fails; revert the file after each check.
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term`, `uv run coverage xml`,
  `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`.

## Completion criteria

- AC-1..AC-5 hold as pinned by the companion tests: ref-only worktree via `--detach`, linked
  venv with no install command, `-p no:randomly` plus exactly the given node IDs, cleanup on the
  success and failing paths with `--force` scoped to the tool's own directory, and the 0/1/2 exit
  mapping.
- The companion module is green, the integration case is collectable under `-m integration`, and
  the smoke run exits 0 with no worktree left behind (`git worktree list` shows no leftover).

## Out of Scope

- Re-running the whole suite at a ref (the Issue's Out of Scope).
- Changing `tools/compare_test_baseline.py`, `tools/known_test_failures_baseline.txt`, CI steps,
  or `rules/tool-gates.md` rows (owned by the Plan's Scope).
- The catalog row and weak-verb entry (owned by sibling procedures 03 and 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the companion test module red-first per Validation plan | Completed | 20261212-235106 | 20261212-235235 | injected fake runner, integration guard companion test module written red-first; tests/tools/test_run_tests_at_ref.py |
| 2 | Implement `tools/run_tests_at_ref.py` per Procedure/Method/Details | Completed | — | 20261212-235235 | reuse `tools/_tool_common.py` |
| 3 | Run the mutation checks and the targeted runs | Completed | 20261213-001633 | 20261213-001633 | revert each mutation after it is caught |
| 4 | Run the tool sequence, coverage, and the validation gates | Completed | — | — | no documentation row matched this procedure's scope row 4 is this Plan's tool-sequence/coverage/gates row, not the template documentation row: ruff/mypy/bandit clean, diff-cover 96%, gates Pass |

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
- **Requirement ID**: `REQ-001` (ref-only worktree), `REQ-002` (linked venv), `REQ-003` (argv),
  `REQ-004` (cleanup), `REQ-005` (exit mapping), `REQ-006` (no working-tree write), `REQ-008`
  (red-first tests and new-tool sequence)
- **Source issue**: `issues/done/20261211-104227_testref001_run-tests-at-ref.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-203059_testref001_run-tests-at-ref.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-233454
- **Related target files**: `tools/run_tests_at_ref.py`, `tests/tools/test_run_tests_at_ref.py`
