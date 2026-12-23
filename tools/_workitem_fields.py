"""tools/_workitem_fields.py - Readers and the writer of the metadata fields of work items.

A Plan or a procedure carries a few single-line fields: `**Freeze status**:` in a Plan's
`Implementation Target Files` section, and the Traceability bullets `**Source issue**:`,
`**Source plan**:`, `**Related target files**:`, and a procedure's `**Release unit**:`. Several
tools read them; this module is the one place that says what a field line looks like and how
its value is cleaned, so a format change is made once.

- A field line is an optional indent, an optional `-` or `*` bullet, a bold label, a colon, and
  the value (`field_value` returns it trimmed, as written).
- `is_na` and `clean_path` normalize a value: `N/A` marks "none" (a backtick may precede it), and
  a path value is its first token without the surrounding backticks and trailing punctuation.
- The readers return `None` for an absent field and for `N/A`: `source_plan`, `source_issue`,
  `release_unit`; `related_target_files` returns the raw list text.
- `freeze_status` reads the `**Freeze status**:` line (at the line start, no bullet);
  `replace_freeze_status` is its writer.
- `release_units` reads a Plan's `### Release units` declaration into `{unit: phases}`.

Dependency direction: a leaf module; it imports nothing from `tools`.
"""

from __future__ import annotations

import re

_FREEZE_LINE_RE = re.compile(r"^(\*\*Freeze status\*\*:\s*)(\S+)", re.MULTILINE)
_UNIT_RE = re.compile(
    r"\*\*Unit\*\*: (?P<name>[^|]+?)\s*\|\s*\*\*Phases\*\*: (?P<phases>[\d,\s]+)"
)


def field_value(text: str, label: str) -> str | None:
    """The trimmed value of the first `**label**:` field line, or `None` when it is absent."""
    pattern = rf"^[ \t]*(?:[-*][ \t]+)?\*\*{re.escape(label)}\*\*:[ \t]*(.*?)[ \t]*$"
    match = re.search(pattern, text, re.MULTILINE)
    return match.group(1) if match else None


def is_na(value: str) -> bool:
    """True when a value says `N/A` (a template writes it inside backticks: `` `N/A: ...` ``)."""
    return value.strip().lstrip("`").lower().startswith("n/a")


def clean_path(value: str) -> str:
    """The path a field value names: its first token, without a matching backtick pair,
    an escaped backtick pair, or trailing sentence punctuation."""
    cleaned = value.strip().replace("\\`", "`")
    close = cleaned.find("`", 1) if cleaned.startswith("`") else -1
    if close > 0:
        inner = cleaned[1:close].split(None, 1)
        return inner[0].rstrip(".,;") if inner else ""
    token = cleaned.split(None, 1)[0] if cleaned else cleaned
    return token.rstrip(".,;")


def _path_field(text: str, label: str) -> str | None:
    value = field_value(text, label)
    if value is None or is_na(value):
        return None
    return clean_path(value) or None


def source_plan(text: str) -> str | None:
    """The Traceability `Source plan` path, or `None` when absent or `N/A`."""
    return _path_field(text, "Source plan")


def source_issue(text: str) -> str | None:
    """The Traceability `Source issue` path, or `None` when absent or `N/A`."""
    return _path_field(text, "Source issue")


def related_target_files(text: str) -> str | None:
    """The raw `Related target files` value (a comma-separated list), or `None` when absent."""
    return field_value(text, "Related target files")


def release_unit(text: str) -> str | None:
    """The unit a procedure's `**Release unit**` line names, or `None` for `N/A` or absent."""
    value = field_value(text, "Release unit")
    if value is None:
        return None
    name = value.replace("`", "").strip()
    return None if not name or is_na(name) else name


def freeze_status(text: str) -> str | None:
    """The first token after `**Freeze status**:`, or `None` when the line is absent."""
    match = _FREEZE_LINE_RE.search(text)
    return match.group(2) if match else None


def replace_freeze_status(line: str, status: str) -> str | None:
    """`line` with its freeze status replaced, or `None` when `line` is not a freeze line."""
    match = _FREEZE_LINE_RE.match(line)
    if match is None:
        return None
    return f"{match.group(1)}{status}{line[match.end() :]}"


def release_units(plan_text: str) -> dict[str, list[int]]:
    """Map each unit a Plan declares under `### Release units` to its phase numbers.

    A reader: it takes the entries that match `**Unit**: {name} | **Phases**: {N, N}` and ends at
    the next heading. The strict grammar check (reason, step numbers) belongs to
    `check_workitem_structure.py`.
    """
    units: dict[str, list[int]] = {}
    started = False
    for line in plan_text.splitlines():
        if line.startswith("### Release units"):
            started = True
            continue
        if started and line.startswith("#"):
            break
        match = _UNIT_RE.search(line) if started else None
        if match:
            units[match.group("name").strip()] = [
                int(p) for p in re.findall(r"\d+", match.group("phases"))
            ]
    return units
