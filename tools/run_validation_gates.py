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

Fast mode runs only the matched routing gates; full mode adds every toolchain gate
(full ``pytest`` + ``diff-cover``). Fast mode is a subset of full mode.

Result classification uses the canonical vocabulary from ``rules/ai-execution.md`` item 11;
a skipped or unavailable gate is ``Not available``, never ``Pass``.

Sub commands: default runs the selected gates (``--base`` sets the git ref, default
``master``; ``--full`` selects full mode). ``drift`` verifies every rules/tool-gates.md checker and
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
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import REPO_ROOT, run_git
from tools._validation_gate_defs import (
    _TOOL_PY_RE,
    CHANGED_FILES_SENTINEL,  # noqa: F401 — re-exported for tests/tools/test_run_validation_gates.py
    EACH_CHANGED_FILE_SENTINEL,
    MODE_FAST,
    MODE_FULL,
    ROUTING_GATES,
    SOURCE_ROUTING,
    SOURCE_TOOLCHAIN,  # noqa: F401 — re-exported for tests/tools/test_run_validation_gates.py
    Gate,
    _checker_id_from_command,
    expand_each_file,
)
from tools._validation_gate_report import render_summary
from tools._validation_gate_toolchain import (
    TOOLCHAIN_GATES,  # noqa: F401 — re-exported for tests/tools/test_run_validation_gates.py
)

if TYPE_CHECKING:
    from subprocess import CompletedProcess

# Canonical Pass/Fail/Partial/Not available/Blocked vocabulary (rules/ai-execution.md item 11).
VOCAB = ("Pass", "Fail", "Partial", "Not available", "Blocked")


_ROUTING_HEADING = "### When to run which tool"
# The hook config the drift check compares against the gate mapping.
_PRECOMMIT_CONFIG = ".pre-commit-config.yaml"
# A `python -m tools.<name>` module token; rewritten to `tools/<name>.py` for id derivation.
_TOOL_MODULE_RE = re.compile(r"^tools\.([A-Za-z0-9_]+)$")

# Tool-backed pre-commit hooks with no gate mapping: (hook id, reason). Drift rejects a
# blank reason or a hook id absent from the config, so this cannot go stale unnoticed.
COMMIT_ONLY_HOOKS: tuple[tuple[str, str], ...] = (
    (
        "check-compat-shims",
        "the hook runs --check-removed-names --check-doc-symbols, while the manual "
        "check_compat_shims gate runs the checker with defaults and has no path patterns",
    ),
)
# The orchestrator has its own row in that table, but it cannot be a gate of itself, so
# the drift check ignores that row.
_SELF_CHECKER_ID = Path(__file__).stem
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
    """
    _validate_ref(base)
    staged = _git_diff_name_only(["--staged", "--diff-filter=AMRC", base])
    unstaged = _git_diff_name_only(["--diff-filter=AMRC"])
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

    Fast mode selects the routing gates whose patterns match a changed path; full mode adds
    every toolchain gate on top. Routing gates with no patterns are never auto-selected.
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
        elif mode == MODE_FULL:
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
    never ``Pass``. ``runner`` is injectable for tests.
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
            matched = [p for p in changed_files if _matches([p], gate.patterns)]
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


def _checker_id_from_cell(run_cell: str) -> str:
    """Derive the same id from a raw ``rules/tool-gates.md`` "Run" cell (strips markdown escaping)."""
    cleaned = run_cell.replace(chr(92), "").replace("`", "").strip()
    return _checker_id_from_command(tuple(cleaned.split()))


def _split_md_row(row: str) -> list[str]:
    """Split a markdown table row into cells.

    Splits on ``|`` only outside a backtick code span and when not escaped (``\\|``), which
    collapses escaped pipes to a literal ``|`` so id derivation sees the real argument
    (e.g. ``--format json|csv``). A naive ``str.split("|")`` would fragment the "Trigger"
    column's code spans and truncate the "Run" cell.
    """
    cells: list[str] = []
    buf: list[str] = []
    in_code = False
    i = 0
    n = len(row)
    while i < n:
        ch = row[i]
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
            i += 1
        elif ch == "\\" and i + 1 < n and row[i + 1] == "|":
            buf.append("|")
            i += 2
        elif ch == "|" and not in_code:
            cells.append("".join(buf))
            buf = []
            i += 1
        else:
            buf.append(ch)
            i += 1
    cells.append("".join(buf))
    return cells


def _parse_routing_run_cells(text: str) -> list[str]:
    """Return the "Run" cell of each data row in rules/tool-gates.md's "When to run which tool" table."""
    lines = text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if line.strip() == _ROUTING_HEADING),
        None,
    )
    if start is None:
        raise RuntimeError(
            f"{_ROUTING_HEADING!r} heading not found in rules/tool-gates.md; cannot run drift check"
        )
    run_idx: int | None = None
    in_table = False
    cells: list[str] = []
    results: list[str] = []
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table:
                break
            continue
        cells = [cell.strip() for cell in _split_md_row(stripped.strip("|"))]
        if not in_table:
            if "Run" in cells:
                run_idx = cells.index("Run")
                in_table = True
            continue
        if all(re.fullmatch(r"-+", cell) for cell in cells):
            continue  # separator row
        if run_idx is None or len(cells) <= run_idx:
            continue
        results.append(cells[run_idx])
    return results


def _hook_checker_id(entry: str) -> tuple[str | None, str | None]:
    """Derive ``(checker_id, error)`` from a pre-commit hook ``entry`` string.

    ``python -m tools.<name>`` tokens are rewritten to ``tools/<name>.py`` so the id uses
    the same rule as ``Gate.checker_id``. Returns ``(None, None)`` when the entry is not
    tool-backed and ``(None, message)`` when a token looks tool-backed but matches neither.
    """
    tokens: list[str] = []
    for tok in entry.split():
        module = _TOOL_MODULE_RE.match(tok)
        tokens.append(f"tools/{module.group(1)}.py" if module else tok)
    if not any(_TOOL_PY_RE.search(tok) for tok in tokens):
        if any(tok.startswith(("tools.", "tools/")) for tok in tokens):
            return None, f"unparseable tool-backed hook entry: {entry!r}"
        return None, None
    return _checker_id_from_command(tuple(tokens)), None


def parse_precommit_hooks(config_text: str) -> tuple[dict[str, str], list[str]]:
    """Parse a pre-commit config into ``({hook id: checker id}, errors)``.

    Only tool-backed hooks are returned. Hooks without an ``entry`` (remote repos such as
    ruff) and non-tool entries are skipped, as are hooks whose base tool is this
    orchestrator (the drift hook cannot be a gate of itself).
    """
    try:
        data = yaml.safe_load(config_text)
    except yaml.YAMLError as exc:
        return {}, [f"{_PRECOMMIT_CONFIG} is not valid YAML: {exc}"]
    if not isinstance(data, dict) or not isinstance(data.get("repos"), list):
        return {}, [f"{_PRECOMMIT_CONFIG} has no 'repos' list"]
    hooks: dict[str, str] = {}
    errors: list[str] = []
    for repo in data["repos"]:
        repo_hooks = repo.get("hooks") if isinstance(repo, dict) else None
        if not isinstance(repo_hooks, list):
            errors.append(f"{_PRECOMMIT_CONFIG}: a repo entry has no 'hooks' list")
            continue
        for hook in repo_hooks:
            hook_id = hook.get("id") if isinstance(hook, dict) else None
            if not isinstance(hook_id, str):
                errors.append(f"{_PRECOMMIT_CONFIG}: a hook has no string 'id'")
                continue
            entry = hook.get("entry")
            if not isinstance(entry, str):
                continue
            checker_id, error = _hook_checker_id(entry)
            if error is not None:
                errors.append(f"hook {hook_id}: {error}")
            elif checker_id is not None and (
                checker_id.split(":", 1)[0] != _SELF_CHECKER_ID
            ):
                hooks[hook_id] = checker_id
    return hooks, errors


def drift_report(
    routing_text: str, precommit_text: str | None = None
) -> tuple[int, list[str]]:
    """Compare rules/tool-gates.md's checkers, and optionally the hooks, against this tool's mapping.

    Returns ``(error_count, messages)``. Every rules/tool-gates.md checker must have a mapping entry
    and every mapping entry must come from rules/tool-gates.md; either drift is an error. The row
    naming this orchestrator itself is excluded. With ``precommit_text``, every tool-backed
    hook needs a mapping or ``COMMIT_ONLY_HOOKS`` entry, each with a reason and a live hook.
    """
    expected = {
        _checker_id_from_cell(cell) for cell in _parse_routing_run_cells(routing_text)
    } - {_SELF_CHECKER_ID}
    actual = {gate.checker_id for gate in ROUTING_GATES}
    errors: list[str] = [
        f"rules/tool-gates.md checker has no mapping entry: {missing}"
        for missing in sorted(expected - actual)
    ]
    errors += [
        f"mapping entry is not a rules/tool-gates.md checker: {extra}"
        for extra in sorted(actual - expected)
    ]
    if precommit_text is not None:
        hooks, hook_errors = parse_precommit_hooks(precommit_text)
        errors += hook_errors
        allowed = {hook_id for hook_id, _ in COMMIT_ONLY_HOOKS}
        errors += [
            f"pre-commit hook has no gate mapping or allowlist entry: "
            f"{hook_id} ({checker_id})"
            for hook_id, checker_id in sorted(hooks.items())
            if checker_id not in actual and hook_id not in allowed
        ]
        errors += [
            f"COMMIT_ONLY_HOOKS entry has no reason: {hook_id}"
            for hook_id, reason in COMMIT_ONLY_HOOKS
            if not reason.strip()
        ]
        if not hook_errors:
            errors += [
                f"COMMIT_ONLY_HOOKS entry names no tool-backed hook in "
                f"{_PRECOMMIT_CONFIG}: {hook_id}"
                for hook_id in sorted(allowed - set(hooks))
            ]
    return len(errors), errors


def _run_gates(
    base: str,
    mode: str,
    jobs: int | None = None,
    verbose: bool = False,
    failures_only: bool = False,
) -> int:
    changed = _changed_files(base)
    gates = select_gates(changed, mode)
    results = run_gates(gates, jobs=jobs, changed_files=changed)
    render_summary(results, changed, mode, base, verbose, failures_only)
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
        "argument (the default summary hides them and prints one count line).",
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


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.action == "drift":
        return _run_drift()
    return _run_gates(
        args.base,
        "full" if args.full else MODE_FAST,
        args.jobs,
        args.verbose,
        args.failures_only,
    )


_ALL_GATES: tuple[Gate, ...] = (*ROUTING_GATES, *TOOLCHAIN_GATES)


if __name__ == "__main__":
    sys.exit(main())
