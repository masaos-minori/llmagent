## Goal

- Add `--junitxml <path>` to `tools/run_tests_at_ref.py` (plan
  `20261214-002207_basecmp001_baseline-rerun-classify` row 2) so the in-worktree pytest run writes a readable
  JUnit XML that `tools/compare_test_baseline.py` can read back for the reference check (`REQ-007`, the option
  that makes the per-test verdict possible), while the positional contract, the venv link, the scratch rules, the
  cleanup, and the exit mapping stay byte-identical without the option (`REQ-006`, default behavior preserved).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`: 145 lines,
  5,702 B; `Runner` `:28-30`, `resolve_ref` `:32`, `build_pytest_argv` `:40-42`, `venv_python_path` `:45`,
  `_subprocess_runner` `:50`, `runner` `:54`, `_scratch_root` `:57-88`, `main` `:89-141`
  (options `:90-109`, exit mapping `:130-134`, `finally` cleanup `:135-141`).
- The Plan pins evidence at `6791522e395f49911626fb98fd74a12a15d8f2bb`, which `git cat-file` cannot resolve, so
  every figure here is a live measurement at the current HEAD, per the Plan's Step 3a note.
- `build_pytest_argv` takes `(python, node_ids)` today; the option must be passed without changing its fixed argv
  when absent, so the tests that pin the recorded argv keep passing.
- The Plan reports `companion test rows: 0` from `tools/check_plan_target_rows.py`, which contradicts
  `skills/plan-to-implementation-procedure/SKILL.md` companion condition (2); this cycle follows the rule, so
  row 4 is covered here as a companion and not as its own document.

## Design decisions
- The option is additive to `build_pytest_argv` and only appends `--junitxml <path>` when a path is given, so the
  recorded argv is unchanged without it (`REQ-006`, `REQ-007`; Plan D2).
- The scratch-path rule is not loosened: the XML must be written outside `REPO_ROOT`, which `_scratch_root`
  already enforces, and the caller (`tools/compare_test_baseline.py`) supplies the path.
- The exit mapping and the `finally` cleanup stay as they are, including the `--force` remove and the prune
  fallback; the option does not change which code maps to `EXIT_ERROR` (Plan D4).

## Alternatives considered
- Writing the XML inside the worktree and letting the caller read it after cleanup — rejected: the worktree is
  removed in `finally`, and the tool's own rule refuses paths inside `REPO_ROOT`.
- Returning the parsed result to the caller instead of writing a file — rejected: the tools share only the CLI
  contract and the JUnit format, not internal objects (Plan D2).

## Implementation
### Target file
`tools/run_tests_at_ref.py`

### Procedure
- Phase 3 of the Plan, the sibling-tool half: the `--junitxml` option, then this document's companion tests.

### Method
- Add `--junitxml` to the parser in `main` `:90-109` with `type=Path, default=None`, and pass it to
  `build_pytest_argv` so the returned argv is the current fixed list plus `--junitxml <path>` only when set.
- Nothing else changes: the venv link, `resolve_ref`, `_scratch_root`, the runner call, the printed exit line, the
  exit mapping, and the `finally` block stay as measured.

### Details
- The tool still runs only the committed tree and never changes what runs; the XML is an output artifact, not an
  input (`REQ-007`).
- The option does not create the directory it writes to; pytest creates the file inside the already-created
  scratch worktree.

### Companion test files
- `tests/tools/test_run_tests_at_ref.py`
  - Procedure: add the T-005 nodes — the option appears in the recorded pytest argv, the default argv is
    unchanged, and cleanup still runs when the stand-in raises or returns a failure code; the existing nodes,
    including the `(0, 0)`, `(1, 1)`, `(5, 2)` parametrization, stay unchanged.
  - Validation: `uv run pytest tests/tools/test_run_tests_at_ref.py -q -p no:randomly` exits 0.

## Compatibility considerations
- The only importer is the module's own test file, at line 17, and no CI or hook step runs it (Plan,
  Affected areas); the caller uses it by spawning the CLI, so the contract is the documented argv and exit mapping
  (`:1-9`, `:130-134`).
- The row for this tool in `tools/TOOL_DESCRIPTIONS.md` must state the new option; that is procedure
  `20261214-175533_05`.
- `rules/tool-gates.md` does not run this tool, so no gate definition changes.

## Security considerations
- No change: the tool already uses list argv without a shell and writes only inside a scratch directory it owns;
  no network, database, or credential access is added.

## Rollback considerations
- Revert the commit; the default invocation is byte-identical, so no consumer behavior changes (`REQ-006`).

## Validation plan
- Unit suite: `uv run pytest tests/tools/test_run_tests_at_ref.py -q -p no:randomly` exits 0; the recorded pytest
  argv contains `--junitxml <path>` with the option and is unchanged without it (AC-7, T-005).
- Cleanup check: `git worktree list` before and after a failing run shows the temporary worktree absent (AC-7).
- Lint and typing on the changed file: `uv run ruff format --check`, `uv run ruff check`,
  `uv run mypy --no-namespace-packages` (T-006).
- Module size gate: 5,702 B against the 32,768 B tools gate, `uv run python tools/check_module_size.py
  --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0.
- Manual check: the known pre-existing failure with `--at-ref HEAD` through the sibling tool, which reads the XML
  this option writes (AC-2, AC-7).

## Completion criteria
- With `--junitxml` the pytest run writes a JUnit XML that `read_junit` parses, and without it the recorded argv is
  byte-identical to the current one (AC-7).
- Cleanup still runs on the failure and exception paths, and the worktree is absent afterward (AC-7).
- The exit codes for 0, 1, and other codes are unchanged (AC-6, AC-7).

## Out of Scope
- Any change to `tools/compare_test_baseline.py`'s delegation (procedure `20261214-175533_01`), the tool-description
  row (`20261214-175533_05`), and the skill sentence (`20261214-175533_06`).
- Changing the scratch rules, the venv link, or the exit mapping.
- `deploy/deploy.sh`: no change needed, it syncs `scripts/`, `registry/`, `tests/`, `docs/` only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `--junitxml` to the parser and to `build_pytest_argv` | Completed | 20261215-010636 | 20261215-010636 | REQ-006, REQ-007; the recorded argv is byte-identical without the option |
| 2 | Companion tests: T-005 in `tests/tools/test_run_tests_at_ref.py` | Completed | 20261215-010636 | 20261215-010636 | the 17 existing nodes are unchanged (append-only diff) |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the cleanup check | Completed | 20261215-010636 | 20261215-010636 | T-005, T-006; 22 passed, ruff/mypy clean. Manual: `git worktree list` before and after a run at `HEAD` with `--junitxml` is unchanged, the XML has one testcase, and the sibling tool read it back |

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
- **Requirement ID**: `REQ-007` (the `--junitxml` option and the unchanged worktree contract),
  `REQ-006` (default behavior preserved), `REQ-002` (reference classification consumes the XML)
- **Source issue**: `issues/20261213-170616_basecmp001_baseline-rerun-classify.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-002207_basecmp001_baseline-rerun-classify.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175533
- **Related target files**: `tools/run_tests_at_ref.py`, `tests/tools/test_run_tests_at_ref.py`
