"""tools/_validation_gate_drift.py

The drift check of tools/run_validation_gates.py: compares the checkers named by the
`rules/tool-gates.md` "When to run which tool" Run cells, and the tool-backed pre-commit hooks,
with the gate mapping. Not a CLI; `drift_report` is the entry point, and the orchestrator's
`drift` subcommand reads the two files and calls it.
"""

from __future__ import annotations

import re

import yaml

from tools._validation_gate_defs import ROUTING_GATES
from tools._validation_gate_ids import _TOOL_PY_RE, _checker_id_from_command

# The orchestrator has its own row in that table, but it cannot be a gate of itself, so
# the drift check ignores that row.
_SELF_CHECKER_ID = "run_validation_gates"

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
