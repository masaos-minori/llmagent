#!/usr/bin/env python3
"""tools/write_audit_hand_decisions.py

Record the per-file conversion decisions that `apply_audit_hand_decisions.py` re-applies.

The decision source is the difference between the rule output snapshot and the file as it now
stands: a hand edit made directly in the test file is lost when the loop restores the file from the
pre-conversion backup, so the edit has to be recorded as a decision. Changed line blocks are recorded
in file order, each as one `(old, new)` pair; a pair that is not unique in the snapshot is skipped
with a report, because a non-unique decision would be applied to the wrong place, and the pairs
recorded for a file must reproduce that file when they are applied to the snapshot.

The snapshot directory holds the rule output for each hand file; it is refreshed by the loop's rules
pass before the hand edits are made.

Usage:
    python tools/write_audit_hand_decisions.py [snapshot_dir] [decisions_json] [relative_paths...]

Without paths every recorded file is updated. Existing decisions for a file are replaced by the
current difference, so re-recording after a rule change does not stack stale decisions.

Exit codes: 0 when every difference recorded, 1 when any difference was not recordable.
"""

from __future__ import annotations

import argparse
import collections.abc
import difflib
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SNAPSHOT = "/tmp/opencode/rule_output"
DEFAULT_DECISIONS = "/tmp/opencode/hand_decisions.json"


def _blank_line_only(old_block: list[str], new_block: list[str]) -> bool:
    """Whether a changed block adds nothing but blank lines."""
    kept_old = [line for line in old_block if line.strip()]
    kept_new = [line for line in new_block if line.strip()]
    return bool(kept_new) != bool(kept_old) and kept_old == kept_new


def _unique_block(
    old_lines: list[str],
    new_lines: list[str],
    i1: int,
    i2: int,
    j1: int,
    j2: int,
    low_limit: int,
    high_limit: int,
) -> dict[str, str]:
    """Grow a changed block with the lines around it until it identifies one location.

    A short change such as one assertion can occur in more than one test; the decision tool applies
    a pair only when it matches exactly once, so the pair has to carry enough context to name the
    test it belongs to. Both sides grow by the same span so the context lines survive the replacement.

    Growth stops at the neighbouring changed blocks: a pair that reaches past its own change would
    overwrite the target of another pair, and that pair would then match nowhere.
    """
    old_text = "".join(old_lines)
    for span in range(0, min(i1 - low_limit, high_limit - i2) + 1):
        low, high = i1 - span, i2 + span
        candidate = "".join(old_lines[low:high])
        if candidate and old_text.count(candidate) == 1:
            return {"old": candidate, "new": "".join(new_lines[j1 - span : j2 + span])}
    return {"old": "".join(old_lines[i1:i2]), "new": "".join(new_lines[j1:j2])}


_UNIT = re.compile(
    r"^(?P<indent>[ \t]*)((?:async )?def [A-Za-z0-9_]+\(|class [A-Za-z0-9_]+:)"
)


def _block_end(lines: list[str], start: int, indent: str) -> int:
    """Where the unit that begins at start ends: the next sibling unit or a shallower line."""
    end = start + 1
    while end < len(lines):
        line = lines[end]
        if not line.strip():
            end += 1
            continue
        if len(line) - len(line.lstrip()) < len(indent):
            break
        if len(line) - len(line.lstrip()) == len(indent) and _UNIT.match(line):
            break
        end += 1
    return end


def _enclosing(lines: list[str], index: int) -> tuple[int, int] | None:
    """The outermost def or class block that contains a changed line.

    Both sides of a pair must name the same unit, so the unit is the outermost header around the
    change. A change inside a method resolves to the method or to its class, never to an inner def
    the change removes: an inner unit can be gone on the fixed side, and then the new side names a
    different block and the pair writes the wrong test. A change inside no def or class resolves to
    None.
    """
    chosen: tuple[int, int] | None = None
    chosen_indent = ""
    for position in range(index, -1, -1):
        match = _UNIT.match(lines[position])
        if not match:
            continue
        indent = match.group("indent")
        block = (position, _block_end(lines, position, indent))
        if chosen is None or len(indent) < len(chosen_indent):
            chosen = block
            chosen_indent = indent
    return chosen


def _indent(line: str) -> int:
    """A line's indentation depth."""
    return len(line) - len(line.lstrip())


def _insertion_is_inside(lines: list[str], index: int, inserted: str) -> bool:
    """Whether a pure insertion lands inside a def or class body rather than at that level.

    A module-level insertion that follows a unit is a sibling of it, not a member, even though the
    unit's block end covers the blank lines between them: the pair for that unit would then name the
    unit without the block it was meant to add. The inserted block's own depth decides which, so a new
    method counts as inside its class and a new top-level def as outside the def it follows.
    """
    unit = _enclosing(lines, index)
    if unit is None:
        return False
    first = next((line for line in inserted.splitlines() if line.strip()), "")
    match = _UNIT.match(lines[unit[0]])
    return _indent(first) > len(match.group("indent")) if match else False


def _anchor_pair(
    lines: list[str], index: int, text: str, inserted: str
) -> dict[str, str] | None:
    """The pair that names the location a pure insertion belongs to.

    A pure insertion changes nothing in the snapshot, so a pair built from it has nothing to find.
    The pair is recorded against one line instead. Difflib reports an insertion before the line it
    precedes, so the pair is that line with the inserted block before it, which keeps the placement
    the file has, including the isort order of an import block. When that line is not unique, the
    line the insertion follows is tried with the block after it. Both have to occur once, otherwise
    the pair names several locations.
    """
    for position, prepend in ((index, True), (index - 1, False)):
        if not 0 <= position < len(lines):
            continue
        line = lines[position]
        if not line.strip() or text.count(line) != 1:
            continue
        return {"old": line, "new": (inserted + line) if prepend else (line + inserted)}
    return None


def _blocks(old_text: str, new_text: str, relative: str = "") -> list[dict[str, str]]:
    """The changed blocks between the snapshot and the fixed file, in file order.

    A change inside a def or class is recorded as the whole unit block: one assertion can appear in
    several tests, so the assertion alone does not identify the test the decision belongs to, while
    the def or class name does. The unit is the outermost one around the change so both sides of the
    pair name the same block, since an inner def the change removes can disappear on the fixed side.
    A change outside any def or class, such as an import, stays the changed block, and one unit
    yields one pair so the pairs stay disjoint when they are applied.
    """
    old_lines = old_text.splitlines(keepends=True)
    new_lines = new_text.splitlines(keepends=True)
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
    opcodes = matcher.get_opcodes()
    entries: list[dict[str, str]] = []
    seen: set[tuple[int, int]] = set()
    for code in opcodes:
        tag, i1, i2, j1, j2 = code
        if tag == "equal":
            continue
        if _blank_line_only(old_lines[i1:i2], new_lines[j1:j2]):
            # Import grouping is the ruff pass's output, not a decision: the loop formats the file
            # before the decisions are applied, so a block that only adds a blank line can never
            # match and would report a false failure.
            continue
        old_block = _enclosing(old_lines, i1)
        inserted = "".join(new_lines[j1:j2])
        # A pure insertion at a unit's own level names no location, so it is recorded as a pair on one
        # line that occurs once: the anchor line with the inserted block placed against it. An insertion
        # inside a unit body needs no anchor, because the unit pair already names the location it belongs
        # to; a pair inside a recorded unit would then be applied twice.
        if i1 == i2 and not _insertion_is_inside(old_lines, i1, inserted):
            entry = _anchor_pair(old_lines, i1, old_text, inserted)
            if entry is None:
                print(
                    f"{relative}: insertion has no unique anchor, skipped",
                    file=sys.stderr,
                )
                continue
            entry["why"] = "insertion at a unique anchor line"
            entries.append(entry)
            continue
        if old_block is None:
            previous, following = _neighbours(opcodes, code, len(old_lines))
            entry = _unique_block(
                old_lines, new_lines, i1, i2, j1, j2, previous, following
            )
            entry["why"] = "changed block, grown to one location"
            if old_text.count(entry["old"]) != 1:
                print(
                    f"{relative}: changed block is not unique even with context, skipped",
                    file=sys.stderr,
                )
            entries.append(entry)
            continue
        if old_block in seen:
            continue
        seen.add(old_block)
        new_block = _enclosing(new_lines, j1) or (j1, j2)
        entries.append(
            {
                "old": "".join(old_lines[old_block[0] : old_block[1]]),
                "new": "".join(new_lines[new_block[0] : new_block[1]]),
                "why": "the def or class block that contains the change",
            }
        )
    return entries


def _neighbours(
    opcodes: collections.abc.Sequence[tuple[str, int, int, int, int]],
    code: tuple,
    length: int,
) -> tuple[int, int]:
    """The changed-block bounds a grown context may not cross."""
    position = opcodes.index(code)
    earlier = [other for other in opcodes[:position] if other[0] != "equal"]
    later = [other for other in opcodes[position + 1 :] if other[0] != "equal"]
    previous = earlier[-1][2] if earlier else 0
    following = later[0][1] if later else length
    return previous, following


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", nargs="?", default=DEFAULT_SNAPSHOT)
    parser.add_argument("decisions", nargs="?", default=DEFAULT_DECISIONS)
    parser.add_argument("--whole-file", action="store_true")
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)

    snapshot = Path(args.snapshot)
    decisions_path = Path(args.decisions)
    decisions = (
        json.loads(decisions_path.read_text(encoding="utf-8"))
        if decisions_path.exists()
        else {}
    )

    failed = 0
    targets = args.paths or sorted(
        str(path.relative_to(snapshot)) for path in snapshot.rglob("*.py")
    )
    for relative in targets:
        source = snapshot / relative
        current = REPO_ROOT / relative
        if not source.is_file() or not current.is_file():
            print(f"{relative}: snapshot or file missing", file=sys.stderr)
            failed += 1
            continue
        old_text, new_text = (
            source.read_text(encoding="utf-8"),
            current.read_text(encoding="utf-8"),
        )
        entries = (
            [{"old": old_text, "new": new_text, "why": "whole-file hand rewrite"}]
            if args.whole_file
            else [
                entry
                for entry in _blocks(old_text, new_text, relative)
                if entry["old"] != entry["new"]
            ]
        )
        if not entries:
            # A file with no remaining difference has no decision; keeping a stale entry would let a
            # recorded block that the rules now produce fail the apply pass.
            decisions.pop(relative, None)
            continue
        rebuilt = old_text
        for entry in entries:
            if rebuilt.count(entry["old"]) != 1:
                print(
                    f"{relative}: changed block is not unique in the snapshot, skipped",
                    file=sys.stderr,
                )
                failed += 1
                continue
            rebuilt = rebuilt.replace(entry["old"], entry["new"])
        if rebuilt != new_text:
            # A pair that overlaps another pair, or a change recorded as an anchor that stands for a
            # different location, reproduces a different file. Recording it would let the loop write
            # the wrong test, so the file is reported instead of recorded.
            print(
                f"{relative}: recorded pairs do not reproduce the file", file=sys.stderr
            )
            failed += 1
            continue
        decisions[relative] = entries

    decisions_path.write_text(
        json.dumps(decisions, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(
        f"recorded {sum(len(v) for v in decisions.values())} decisions in {decisions_path}"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
