"""tools/_validation_gate_ids.py

Checker-id derivation and the changed-file tokens of the validation gates: the two argv
tokens the orchestrator expands (`__CHANGED_FILES__`, `__EACH_CHANGED_FILE__`), `expand_each_file`,
and `_checker_id_from_command`, the stable per-checker id that the gate table, the
`rules/tool-gates.md` Run cells, and the pre-commit hooks are compared by. Not a CLI;
tools/_validation_gate_defs.py and tools/run_validation_gates.py import these names.
"""

from __future__ import annotations

import re


def _checker_id_from_command(argv: tuple[str, ...]) -> str:
    """Derive a stable per-checker id from a command's argv (see ``Gate.checker_id``)."""
    tokens = list(argv)
    base: str = ""
    base_idx: int = -1
    for i, tok in enumerate(tokens):
        m = _TOOL_PY_RE.search(tok)
        if m:
            base = m.group(1)
            base_idx = i
            break
    if not base:
        return tokens[0] if tokens else ""
    # Runtime marker, not an identity argument: gate/Run-cell/hook ids stay equal.
    markers = (CHANGED_FILES_SENTINEL, EACH_CHANGED_FILE_SENTINEL)
    rest = [tok for tok in tokens[base_idx + 1 :] if tok not in markers]
    # A value flag (--type/--format/...) consumes the following token as its value; skip
    # those values when looking for a positional subcommand so "--type mcp" is not read as
    # the positional "mcp".
    positional: str | None = None
    skip_next = False
    for tok in rest:
        if skip_next:
            skip_next = False
            continue
        if _VALUE_FLAG_RE.match(tok):
            skip_next = True
            continue
        if not tok.startswith("-"):
            positional = tok
            break
    if positional is not None:
        return f"{base}:{positional.replace(chr(92), '')}"
    for i, tok in enumerate(rest):
        if _VALUE_FLAG_RE.match(tok):
            value = rest[i + 1] if i + 1 < len(rest) else ""
            return f"{base}:{tok}:{value.replace(chr(92), '')}"
    bare_flag = next((tok for tok in rest if tok.startswith("--")), None)
    return f"{base}:{bare_flag}" if bare_flag is not None else base


# Placeholder the orchestrator expands to matching changed files at runtime.
CHANGED_FILES_SENTINEL = "__CHANGED_FILES__"

# Placeholder for a checker that takes one path: the orchestrator runs the command once per
# matched changed file with the token replaced by that file.
EACH_CHANGED_FILE_SENTINEL = "__EACH_CHANGED_FILE__"


def expand_each_file(
    command: tuple[str, ...], matched: list[str]
) -> list[tuple[str, ...]]:
    """One command per matched file for a command with the each-file token; else `[command]`."""
    if EACH_CHANGED_FILE_SENTINEL not in command:
        return [command]
    return [
        tuple(path if tok == EACH_CHANGED_FILE_SENTINEL else tok for tok in command)
        for path in matched
    ]


# argv token that names a tools/<name>.py the gate runs. Unanchored so it matches both
# repo-relative paths (``tools/foo.py``) and absolute paths (``/x/tools/foo.py``); git diff
# emits the former, so the old ``.*``-prefixed form never matched and every id collapsed.
_TOOL_PY_RE = re.compile(r"tools/([A-Za-z0-9_]+)\.py")

# Flags whose following value disambiguates two checkers that share a tool basename.
_VALUE_FLAG_RE = re.compile(r"^--(type|format|domain|kind|status)$")
