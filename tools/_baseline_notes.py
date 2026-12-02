"""tools/_baseline_notes.py - Keep the comment lines of a baseline file when it is rewritten.

A baseline file is `#` comments, blank lines, and one entry per line. A tool that rewrites
it (`--update-baseline`) must change the entries only; the comments record why the file
exists and why an entry was re-recorded, so they stay.

The rule, shared by `check_module_size.py` and `check_docstrings.py`:

- the notes (comments and blank lines) before the first entry are the header and always stay;
- the notes between two entries belong to the entry that follows them, so they are dropped
  with that entry and an entry added by the rewrite has none;
- the notes after the last entry (the trailer) stay;
- a line that is neither a note nor an entry (`key_of` returns `None`) is dropped, as the
  tool's own loader drops it.

Dependency direction: imports nothing from the other tools.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

KeyOf = Callable[[str], str | None]


def split_notes(
    text: str, key_of: KeyOf
) -> tuple[list[str], dict[str, list[str]], list[str]]:
    """Split a baseline into its header, the notes of each entry, and its trailer.

    `key_of` receives a stripped non-note line and returns the entry key, or `None` for a
    malformed line.
    """
    header: list[str] = []
    notes: dict[str, list[str]] = {}
    pending: list[str] = []
    seen_entry = False
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            pending.append(raw)
            continue
        key = key_of(stripped)
        if key is None:
            continue
        if seen_entry:
            notes[key] = pending
        else:
            header = pending
            seen_entry = True
        pending = []
    return header, notes, pending


def write_with_notes(
    path: Path, entries: Sequence[tuple[str, str]], key_of: KeyOf
) -> None:
    """Write `entries` (key, rendered line) in the given order, keeping `path`'s notes."""
    header: list[str] = []
    notes: dict[str, list[str]] = {}
    trailer: list[str] = []
    if path.is_file():
        header, notes, trailer = split_notes(path.read_text(encoding="utf-8"), key_of)
    lines = list(header)
    for key, line in entries:
        lines.extend(notes.get(key, []))
        lines.append(line)
    lines.extend(trailer)
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
