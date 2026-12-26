#!/usr/bin/env python3
"""tools/run_validation_gates.py — Run the validation gates a change needs.

Given a base ref, discover the changed files (staged plus unstaged), map them to the
validation gates each change needs, run those gates in the documented order, and print
one ``Pass``/``Fail``/``Partial``/``Not available``/``Blocked`` summary.

The gates come from two embedded sources:

- ``rules/toolchain.md`` "Standard validation sequence" — the linear order for full mode;
  the embedded commands mirror it verbatim, so that file stays the canonical command list.
- ``rules/tool-gates.md`` "When to run which tool" — path-keyed conditional checkers used by fast
  mode to select only what the changed files trigger.

Fast mode runs the matched routing gates, plus a toolchain gate that declares fast mode and
matching patterns (``bandit``, for Python files under ``scripts/``); full mode adds every
toolchain gate (full ``pytest`` + ``diff-cover``). Fast mode is a subset of full mode.

Result classification uses the canonical vocabulary from ``rules/ai-execution.md`` item 11;
a skipped or unavailable gate is ``Not available``, never ``Pass``. A sentinel gate whose
matched changed paths were all archived or deleted has no file left to pass to its checker,
so it is reported ``Not available`` instead of running with no arguments.

Sub commands: default runs the selected gates (``--base`` sets the git ref, default
``master``; ``--full`` selects full mode, and ``--ci-parity`` runs the ``pytest`` gate the way CI
does, without the marker filter, which requires ``--full``). ``drift`` verifies every
rules/tool-gates.md checker and
every tool-backed pre-commit hook has a mapping (or reviewed ``COMMIT_ONLY_HOOKS``) entry,
exiting non-zero on any drift (REQ-006, hook parity).

Commands with a runtime placeholder (an argv token with ``<``, ``[``, ``]``, or ``...``)
are ``Not available`` at run time yet keep their mapping entry so drift still passes. All
external commands run as subprocess lists (no shell) so this tool cannot disagree with the
real checkers.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import REPO_ROOT, run_git
from tools._validation_gate_coverage import (
    COVERAGE_AUTO,
    COVERAGE_CHOICES,
    SKIPPED_NOTE,
    adapt_coverage,
)
from tools._validation_gate_defs import (
    MODE_FAST,
    MODE_FULL,
    ROUTING_GATES,
    SOURCE_ROUTING,
    SOURCE_TOOLCHAIN,  # noqa: F401 — re-exported for tests/tools/test_run_validation_gates.py
    Gate,
)
from tools._validation_gate_drift import (  # noqa: F401 — re-exported for tests/tools/test_run_validation_gates.py
    _PRECOMMIT_CONFIG,
    COMMIT_ONLY_HOOKS,
    _checker_id_from_cell,
    _parse_routing_run_cells,
    _split_md_row,
    drift_report,
    parse_precommit_hooks,
)
from tools._validation_gate_ids import (  # noqa: F401 — re-exported for tests/tools/test_run_validation_gates.py
    CHANGED_FILES_SENTINEL,
    EACH_CHANGED_FILE_SENTINEL,
    _checker_id_from_command,
    expand_each_file,
)
from tools._validation_gate_report import render_summary
from tools._validation_gate_toolchain import (
    TOOLCHAIN_GATES,  # noqa: F401 — re-exported for tests/tools/test_run_validation_gates.py
    adapt_ci_parity,
)

if TYPE_CHECKING:
    from subprocess import CompletedProcess

# Canonical Pass/Fail/Partial/Not available/Blocked vocabulary (rules/ai-execution.md item 11).
VOCAB = ("Pass", "Fail", "Partial", "Not available", "Blocked")


# A git ref handed to `git diff`: reject anything but alphanumerics, . _ / - so it cannot
# be read as a git option.
_REF_RE = re.compile(r"^[A-Za-z0-9._/-]+$")


@dataclass(frozen=True)
class GateResult:
    """Outcome of running one gate, using the canonical vocabulary."""

    name: str
    status: str
    command: str
    detail: str = ""
    reason: str = ""


Runner = Callable[[list[str], dict[str, str] | None], "CompletedProcess"]


def _validate_ref(base: str) -> None:
    """Reject a base ref that is not a safe git revision before it reaches subprocess."""
    if not _REF_RE.match(base):
        raise ValueError(
            f"invalid git ref '{base}': only letters, digits, '.', '_', '/', '-' allowed"
        )


def _git_diff_name_only(extra_args: list[str]) -> list[str]:
    """Return repo-relative paths from `git diff --name-only <extra_args>`."""
    proc = run_git("diff", "--name-only", *extra_args)
    if proc.returncode != 0:
        raise RuntimeError(
            f"git diff failed (exit {proc.returncode}): {proc.stderr.strip()}"
        )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _changed_files(base: str) -> list[str]:
    """Discover changed repo-relative paths: staged plus unstaged, relative to ``base``.

    Staged changes are diffed against ``base``; unstaged (working-tree vs index) changes
    are diffed against the index. The union is de-duplicated preserving first-seen order.
    Deleted paths are included; a listed path may therefore no longer exist.
    """
    _validate_ref(base)
    staged = _git_diff_name_only(["--staged", "--diff-filter=AMRCD", base])
    unstaged = _git_diff_name_only(["--diff-filter=AMRCD"])
    seen: set[str] = set()
    ordered: list[str] = []
    for path in (*staged, *unstaged):
        if path and path not in seen:
            seen.add(path)
            ordered.append(path)
    return ordered


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Translate a glob (supporting ``**``) into an anchored regex.

    ``*`` matches within a path segment; ``**`` spans directories; ``?`` matches one
    non-slash character.
    """
    out: list[str] = []
    i = 0
    n = len(pattern)
    while i < n:
        char = pattern[i]
        if char == "*":
            if i + 1 < n and pattern[i + 1] == "*":
                out.append(".*")
                i += 2
                if i < n and pattern[i] == "/":
                    out.append("/")
                    i += 1
                continue
            out.append("[^/]*")
            i += 1
            continue
        if char == "?":
            out.append("[^/]")
            i += 1
            continue
        out.append(re.escape(char))
        i += 1
    return re.compile("^" + "".join(out) + "$")


def _matches(changed: Iterable[str], patterns: tuple[str, ...]) -> bool:
    """True when any changed path matches any of ``patterns``."""
    compiled = [_glob_to_regex(p) for p in patterns]
    return any(rx.match(path) for path in changed for rx in compiled)


def _merge_env(env: tuple[tuple[str, str], ...]) -> dict[str, str] | None:
    """Return an environment dict with ``env`` layered over the inherited one.

    Returns ``None`` (subprocess inherits the current environment) when there is nothing to
    layer, so a plain gate never runs with an emptied environment.
    """
    if not env:
        return None
    new_env = dict(os.environ)
    new_env.update(dict(env))
    return new_env


def _expand_changed_files(
    command: tuple[str, ...], matched: list[str]
) -> tuple[str, ...]:
    """Replace the __CHANGED_FILES__ token in ``command`` with ``matched`` changed files.

    Returns ``command`` unchanged when it carries no sentinel, so gates without the token
    are unaffected. The token expands to every matched changed file, keeping ruff scoped
    to the changed ``scripts/`` Python files.
    """
    if CHANGED_FILES_SENTINEL not in command:
        return command
    out: list[str] = []
    for tok in command:
        if tok == CHANGED_FILES_SENTINEL:
            out.extend(matched)
        else:
            out.append(tok)
    return tuple(out)


def select_gates(changed: Iterable[str], mode: str) -> list[Gate]:
    """Return the gates to run for ``changed`` paths in ``mode``, in documented order.

    Fast mode selects the routing gates whose patterns match a changed path, and a toolchain
    gate that declares fast mode and a matching pattern; full mode adds every toolchain gate
    on top. Routing gates with no patterns are never auto-selected.
    """
    changed_list = list(changed)
    selected: list[Gate] = []
    for gate in _ALL_GATES:
        if gate.source == SOURCE_ROUTING:
            if not gate.patterns:
                continue
            if gate.mode == MODE_FULL and mode != MODE_FULL:
                continue  # slow gate: full mode only (reason recorded on the gate)
            if not _matches(changed_list, gate.patterns):
                continue
            if mode in (MODE_FAST, MODE_FULL):
                selected.append(gate)
        elif mode == MODE_FULL or (
            gate.mode == MODE_FAST and _matches(changed_list, gate.patterns)
        ):
            selected.append(gate)
    return selected


def classify(returncode: int | None, *, unavailable: bool) -> str:
    """Map a gate's execution outcome onto the canonical vocabulary.

    An unavailable gate (missing local tool, or a command needing a runtime argument) is
    ``Not available`` and is never collapsed into ``Pass``.
    """
    if unavailable or returncode is None:
        return "Not available"
    if returncode == 0:
        return "Pass"
    return "Fail"


def _subprocess_runner(argv: list[str], env: dict[str, str] | None) -> CompletedProcess:
    """Default runner: execute ``argv`` with no shell and an optional environment layer."""
    return subprocess.run(argv, capture_output=True, text=True, check=False, env=env)


_UV_RUN_PYTHON = ("uv", "run", "python")


def _resolve_argv(cmd: tuple[str, ...]) -> list[str]:
    """Return the argv to execute for one gate command.

    ``uv run python ...`` becomes the running interpreter when that is the project's
    ``.venv`` (the runner itself was started through ``uv run``, so the environment is
    already synced); this skips about 70 ms of ``uv`` start-up per gate. The displayed
    command stays the documented one.
    """
    if (
        cmd[:3] == _UV_RUN_PYTHON
        and Path(sys.prefix).resolve() == (REPO_ROOT / ".venv").resolve()
    ):
        return [sys.executable, *cmd[3:]]
    return list(cmd)


def run_gate(
    gate: Gate, *, runner: Runner | None = None, changed_files: list[str] | None = None
) -> GateResult:
    """Run one gate and classify its result.

    Runs each of the gate's commands in order, stopping at the first non-zero exit (a
    ``Fail``). A missing local tool (e.g. ``ast-grep``/``diff-cover``) is ``Not available``,
    never ``Pass``. ``runner`` is injectable for tests. Sentinel and per-file expansion
    receive only the matched changed paths that exist in the working tree; when none exists
    the gate is not run and is ``Not available``.
    """
    effective_runner: Runner = runner or _subprocess_runner
    if gate.requires_context:
        return GateResult(
            gate.name,
            "Not available",
            gate.display_command,
            "needs a runtime argument (placeholder in command)",
            "runtime-argument",
        )
    env = _merge_env(gate.env)
    try:
        commands = gate.command
        per_file = any(EACH_CHANGED_FILE_SENTINEL in cmd for cmd in gate.command)
        if changed_files is not None and (
            per_file or any(CHANGED_FILES_SENTINEL in cmd for cmd in gate.command)
        ):
            matched = [
                p
                for p in changed_files
                if _matches([p], gate.patterns) and Path(p).exists()
            ]
            if not matched:
                # The gate was selected by a changed path that no longer exists (an archived
                # rename or a deleted document). Running it would pass no file to a checker
                # that needs one, so it is reported as unavailable rather than run.
                return GateResult(
                    gate.name,
                    "Not available",
                    gate.display_command,
                    "no matched changed path exists in the working tree",
                    "no-matched-files",
                )
            commands = tuple(
                each
                for cmd in gate.command
                for each in expand_each_file(
                    _expand_changed_files(cmd, matched), matched
                )
            )
        for cmd in commands:
            proc = effective_runner(_resolve_argv(cmd), env)
            if proc.returncode != 0:
                detail = f"exit code {proc.returncode}"
                return GateResult(
                    gate.name,
                    "Fail",
                    gate.display_command,
                    f"{detail}: {cmd[-1]}" if per_file else detail,
                )
    except FileNotFoundError as exc:
        return GateResult(
            gate.name,
            "Not available",
            gate.display_command,
            f"command not found: {exc.filename}",
            "missing-tool",
        )
    except OSError as exc:
        return GateResult(
            gate.name,
            "Not available",
            gate.display_command,
            str(exc),
            "os-error",
        )
    return GateResult(gate.name, "Pass", gate.display_command)


def adapt_full_commands(gates: list[Gate], mode: str) -> list[Gate]:
    """In full mode, run each gate's unscoped command where it declares one."""
    if mode == MODE_FAST:
        return gates
    return [
        replace(gate, command=gate.full_command) if gate.full_command else gate
        for gate in gates
    ]


def run_gates(
    gates: Sequence[Gate],
    *,
    jobs: int | None = None,
    runner: Runner | None = None,
    changed_files: list[str] | None = None,
) -> list[GateResult]:
    """Run ``gates`` and return their results in the order given.

    Consecutive non-exclusive gates run concurrently on up to ``jobs`` threads (default:
    the CPU count; 1 runs everything one by one). An exclusive gate runs alone: it starts
    after every earlier gate has finished and ends before the next one starts.
    """
    workers = jobs or os.cpu_count() or 1
    results: list[GateResult] = []
    batch: list[Gate] = []

    def flush() -> None:
        if workers > 1 and len(batch) > 1:
            with ThreadPoolExecutor(max_workers=min(workers, len(batch))) as pool:
                results.extend(
                    pool.map(
                        lambda g: run_gate(
                            g, runner=runner, changed_files=changed_files
                        ),
                        batch,
                    )
                )
        else:
            results.extend(
                run_gate(g, runner=runner, changed_files=changed_files) for g in batch
            )
        batch.clear()

    for gate in gates:
        if gate.exclusive:
            flush()
            results.append(run_gate(gate, runner=runner, changed_files=changed_files))
        else:
            batch.append(gate)
    flush()
    return results


def _run_gates(
    base: str,
    mode: str,
    jobs: int | None = None,
    verbose: bool = False,
    failures_only: bool = False,
    coverage: str = COVERAGE_AUTO,
    ci_parity: bool = False,
    only: tuple[str, ...] = (),
) -> int:
    changed = _changed_files(base)
    deleted_count = sum(1 for path in changed if not Path(path).exists())
    selected = select_gates(changed, mode)
    if only:
        selected = [gate for gate in selected if gate.name in only]
    gates, coverage_skipped = adapt_coverage(selected, changed, coverage)
    gates = adapt_full_commands(adapt_ci_parity(gates, ci_parity), mode)
    results = run_gates(gates, jobs=jobs, changed_files=changed)
    # `mode` stays the canonical selection key; only the printed label carries the option.
    label = f"{mode} (ci-parity)" if ci_parity else mode
    if only:
        label += f" (only: {','.join(only)})"
    # A zero count is rendered as absent: runs without deletions keep today's header bytes.
    render_summary(
        results, changed, label, base, verbose, failures_only, deleted_count or None
    )
    if coverage_skipped:
        print(SKIPPED_NOTE)
    return 1 if any(res.status == "Fail" for res in results) else 0


def _run_drift() -> int:
    texts: dict[str, str] = {}
    for name in ("rules/tool-gates.md", _PRECOMMIT_CONFIG):
        try:
            texts[name] = (REPO_ROOT / name).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"ERROR: cannot read {name}: {exc}", file=sys.stderr)
            return 1
    count, errors = drift_report(texts["rules/tool-gates.md"], texts[_PRECOMMIT_CONFIG])
    if count:
        for message in errors:
            print(message, file=sys.stderr)
        return 1
    print(
        f"OK: {len(ROUTING_GATES)} rules/tool-gates.md checker(s) all mapped; "
        f"pre-commit hooks in parity"
    )
    return 0


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {value}")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run the validation gates a change needs, chosen from the changed files, "
            "and print one Pass/Fail/Partial/Not available/Blocked summary."
        )
    )
    parser.add_argument(
        "--only",
        type=lambda value: tuple(part for part in value.split(",") if part),
        default=(),
        metavar="GATE[,GATE]",
        help="Full mode: run only the named gates (for example `pytest,diff-cover`, "
        "the test run and its coverage check), still adapted by --coverage",
    )
    parser.add_argument(
        "--base",
        default="master",
        help="Git ref to diff against for changed files (default: master)",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Full mode: also run the rules/toolchain.md sequence (full pytest + "
        "diff-cover). Default is fast mode (changed-file gates only).",
    )
    parser.add_argument(
        "--coverage",
        choices=COVERAGE_CHOICES,
        default=COVERAGE_AUTO,
        help="Full mode: with `auto` (default) the pytest gate measures coverage and "
        "diff-cover runs only when a scripts/ Python file changed; `always` keeps both",
    )
    parser.add_argument(
        "--ci-parity",
        action="store_true",
        help="Full mode: run the pytest gate as .github/workflows/ci.yml runs it, without "
        "the -m marker filter, so the integration, production_paths_allowed and repo_scan "
        "tests run locally too (requires --full)",
    )
    parser.add_argument(
        "--jobs",
        type=_positive_int,
        default=None,
        help="Maximum gates run at once (default: CPU count; 1 runs them one by one). "
        "Gates that rewrite files or use every CPU always run alone.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print every gate row, including gates whose command needs a runtime "
        "argument (the default summary hides them and prints one count line), and "
        "every changed path in the header (the default names the first five and "
        "counts the rest).",
    )
    parser.add_argument(
        "--failures-only",
        action="store_true",
        help="Print only the changed-file count, the non-passing rows, and a final "
        "Result line (the exit code is unchanged).",
    )
    subparsers = parser.add_subparsers(dest="action")
    subparsers.add_parser(
        "drift",
        help=(
            "Verify every rules/tool-gates.md 'When to run which tool' checker and every "
            "tool-backed pre-commit hook has a mapping entry (or an allowlist entry)"
        ),
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse and validate the option combination, so the rejection is the parser's, exit 2."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.ci_parity and not args.full:
        parser.error("--ci-parity requires --full")
    if args.only:
        if not args.full:
            parser.error("--only requires --full")
        known = {gate.name for gate in _ALL_GATES}
        unknown = [name for name in args.only if name not in known]
        if unknown:
            parser.error(f"--only names no gate: {', '.join(unknown)}")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.action == "drift":
        return _run_drift()
    return _run_gates(
        args.base,
        "full" if args.full else MODE_FAST,
        args.jobs,
        args.verbose,
        args.failures_only,
        args.coverage,
        args.ci_parity,
        args.only,
    )


_ALL_GATES: tuple[Gate, ...] = (*ROUTING_GATES, *TOOLCHAIN_GATES)


if __name__ == "__main__":
    sys.exit(main())
