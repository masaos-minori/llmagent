# rules/toolchain-extras.md — Additional Checks

Moved from `rules/toolchain.md`; read it only when one of these checks is needed.

## Additional static analysis

```bash
uv run radon cc scripts/ -s -n C                   # cyclomatic complexity — grade C or worse
uv run python tools/check_module_size.py --top 5   # scripts/ module byte-size gate (32768 B, baseline-gated, also pre-commit + CI)
uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt   # tools/ scope, separate baseline
uv run vulture scripts/ --min-confidence 80        # dead code detection
uv run semgrep --config=p/python scripts/          # semantic pattern enforcement
uv run pip-audit                                   # dependency vulnerability scan
```

## Syntax check

```bash
uv run python -m compileall -q scripts/
```

## Scheduled CI Result Check — Operational Notes

Status as of 2026-11-21: `gh` is authenticated on this machine (`gh auth status`). Activation
of the recurring task was pending owner approval on 2026-10-25 (issue 20261023-173506 plan
phase 3) and has not been re-verified since.

- Command: `uv run python tools/check_ci_results.py` (defaults: `--limit 10`, `--workflow`,
  `--branch`, and `--before` unset). Exit `0` = all examined runs green and no repeated
  failure; `1` = a failed run or a test failing in two or more examined runs; `2` = any `gh`
  read failure (missing binary, unauthenticated, query error, timeout). In per-commit mode the
  same codes mean `0` = the resolved run is green, `1` = it is not green or is still unfinished
  at the `--timeout` bound, `2` = additionally an unmatched `--commit` selector or a malformed
  known-failure baseline. The tool is read-only: every `gh` call goes through a fixed read-only
  allowlist. See the `check_ci_results.py` entry in `tools/TOOL_DESCRIPTIONS.md`.
- Per-commit mode: `uv run python tools/check_ci_results.py --commit <sha-or-prefix>` prints one
  run's state, its failed jobs with failed step names, failed tests grouped by error text with
  counts, failed `pre-commit` hook ids, and `known`/`not in baseline` marks against
  `tools/known_test_failures_baseline.txt`. `--wait` polls a still-running run until `--timeout`
  (default 1200 s) at `--interval` (default 30 s); a run still running at the bound is reported
  as `unfinished` and exits `1`. An unmatched selector exits `2`.
- Proposed schedule: a daily 09:00 JST run as a user-approved session recurring task.
  Activation is an owner action, not a tool behavior.
- Owner: the repository owner. Scheduling activation, `gh` re-authentication, and any future
  delivery-channel choice are owner actions.
- Delivery channel: stdout in the session only. No notification or push channel exists.
- Manual follow-up: on exit `1` with reported failures, the operator invokes the
  `python-test-and-fix` workflow (`skills/python-test-and-fix/SKILL.md`) against the reported
  test identifiers. The tool never performs the follow-up itself.
- Disable method: remove the session recurring task. If a schedule is ever added as a GitHub
  Actions workflow instead, disable that workflow.
