#!/usr/bin/env python3
"""tools/fix_hand_conversions.py

Repair the hand-rewritten test files in the hand directory so they parse.

The hand directory holds the files the conversion rules cannot decide; the loop restores a listed
file from the pre-conversion backup, applies the rules, and then re-applies the recorded decision, so
a hand file has to be the rule output plus the hand fix. A hand file that does not parse cannot be a
decision source: the decisions pass reports it as "recorded pairs do not reproduce the file" and the
pytest pass reports a collection error.

The repair covers the shapes the hand writing produced by hand:

- A reader assignment that opens the list twice, `x = [[dataclasses.asdict(e) for e in fx.events]`,
  which lost its closing bracket: the assignment is the reader call's result, so one bracket is the
  extra one.
- A test signature whose parameter list is closed before the fixture parameter, which left the
  annotation outside the parentheses.
- The import names a hand-written fixture body needs but the file never imported, which the rule
  pass adds on a converted file: without it the fixture raises `NameError` at setup.
- A hand file that lost lines relative to the recorded decision: `--restore` writes it back from the
  whole-file decision, which is the hand state as recorded.

`--restore` writes each hand file from its recorded whole-file decision, then repairs it. Use it when a
hand file no longer matches the decision recorded from it, which happens when a hand edit is applied to
a file that had already been regenerated from the rules: the decision is the record of what the hand
file said, so restoring from it recovers the lost lines. Only a file with exactly one whole-file
decision is restored; a file with block decisions is reported.
- A helper that takes the fixture as a parameter but still reads the events through the file's fixture
  name, which resolves to the fixture definition object at runtime, not its value.
- A module-level decorator or def that directly follows a statement, which ruff reports as E301/E302:
  a hand-written helper or fixture body ends at column zero, so the next block needs the blank line.

Usage:
    uv run python -m tools.fix_hand_conversions [hand_dir] [relative_paths...]
    uv run python -m tools.fix_hand_conversions [hand_dir] [relative_paths...] --from-rules
    uv run python -m tools.fix_hand_conversions [hand_dir] [relative_paths...] --rerules

Relative paths are the repo paths (`tests/mcp_servers/...`); the hand directory holds them without
the `tests/` prefix. Without paths every `.py` file in the directory is repaired.

`--from-rules` writes the hand file from the current rules' output on the pre-conversion backup
instead of repairing the file that is there. A hand file recorded before a rule change can carry the
output of the older rules, so a rule change makes that file the difference between two rule versions,
not the difference between the rules and a hand decision. Regenerating from the current rules keeps a
hand decision to the shape the rules cannot make.

`--rerules` runs the current rules on the hand file as it stands, which keeps the hand writing the
rules cannot produce while bringing in a shape the rules gained since the file was written. Use it when
a rule change makes a recorded decision stop matching: the decision then holds only the hand fix, and a
file with no hand fix stops being a hand file.

Exit codes: 0 when every file parses after the repair, 1 when any file still does not.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import json
import re
import sys
from pathlib import Path

from tools._audit_capture_rules import _NAME
from tools._mcp_capture_rules import _ensure_mcp_imports, _import_block
from tools.normalize_audit_capture_tests import _insert_imports, rewrite

DEFAULT_HAND_DIR = "/tmp/opencode/mcp_current"
DEFAULT_BACKUP = "/tmp/opencode/mcp_backup_clean"
DEFAULT_DECISIONS = "/tmp/opencode/hand_decisions.json"

# `x = [[dataclasses.asdict(e) for e in fx.events]` is the reader assignment with one extra bracket:
# the dropped bracket may also be the `?` a hand write left at the end instead of `]`.
READER_ASSIGNMENT = re.compile(
    r"^(?P<head>[ \t]*(?:\w+ =|return))[ \t]*\[\[(?P<view>dataclasses\.asdict\(\w\) for \w in \w+\.events)\]?\??$"
)
# A signature that puts the fixture annotation after the closing parenthesis.
BROKEN_SIGNATURE = re.compile(
    r"^(?P<head>[ \t]*def test_[^\\(]*\\)(?P<param> ?\w+: AuditClientFixture)(?P<tail>.*)$"
)


# A hand-written helper that takes the fixture as a parameter cannot read the events through the
# module-level fixture name: that name is the fixture definition, not its value. The parameter is.
HELPER_PARAM_READ = re.compile(
    rf"^def (?P<helper>{_NAME})\((?P<params>[^)]*)\)(?P<ret> -> [^\n]*)?:\n"
    rf"(?P<body>(?:[ \t].*\n|\n)*)",
    re.M,
)
# The blank line a hand file puts between a decorator and its def is ruff E302 shape, so the
# pattern that collects fixture names has to allow it or the fixture set comes back empty.
FIXTURE_DEF = re.compile(r"^@pytest\.fixture[^\n]*\n(?:\n)?def (?P<name>\w+)\(", re.M)


def _first_param(params: str) -> str:
    """The parameter a helper reads the events through, which is the first one it takes."""
    return params.split(",")[0].split(":")[0].strip()


def _helper_param_reads(text: str) -> str:
    """Read a helper's events through the parameter it receives instead of the fixture name.

    The whole block is the unit, not the signature line: a hand-written helper takes the fixture as
    its parameter and then reads `fixture.events` in its body, which resolves to the fixture
    definition object at runtime.
    """
    fixtures = {m.group("name") for m in FIXTURE_DEF.finditer(text)}

    def sub(match: re.Match[str]) -> str:
        if match.group("helper") in fixtures:
            return match.group(0)
        param = _first_param(match.group("params"))
        if not param:
            return match.group(0)
        body = match.group("body")
        for name in fixtures:
            body = body.replace(f"{name}.events", f"{param}.events")
        return f"def {match.group('helper')}({match.group('params')}){match.group('ret')}:\n{body}"

    return HELPER_PARAM_READ.sub(sub, text)


def _blank_before_decorator(text: str) -> str:
    """Separate a module-level decorator or def from the line before it (ruff E301, E302).

    A decorator and the def it decorates are one block, so the blank line belongs before the
    decorator only; putting one between them is what makes a hand file read as two statements.
    """
    out: list[str] = []
    for line in text.splitlines(keepends=True):
        if (
            (line.startswith("@") or line.startswith("def "))
            and out
            and out[-1].strip()
            and not out[-1].startswith("@")
        ):
            out.append("\n")
        out.append(line)
    return "".join(out)


def _dedupe_imports(text: str) -> str:
    """Drop the duplicate import lines the import pass produced on a hand file already carrying them."""
    out: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines(keepends=True):
        if line.startswith(("import ", "from ")) and line in seen:
            continue
        seen.add(line)
        out.append(line)
    return "".join(out)


# No consumer keeps a private audit-failure counter: the shared one in `mcp_servers.audit` is the
# value the health response reports (INV-04), so a test that read or set a service attribute has to
# read the shared counter and patch the module state instead.
COUNTER_READ = re.compile(rf"\b({_NAME})\.audit_failure_count(?=[ \t]*(?:==|!=))")
COUNTER_SET = re.compile(rf"^(\s+)(?!self\.)({_NAME})\.audit_failure_count = (\d+)$")
COUNTER_PATCH = re.compile(rf"monkeypatch\.setattr\({_NAME}, \"_audit_failure_count\"")


def _shared_counter(text: str) -> str:
    """Point the counter reads and patches at the shared module counter."""
    text = COUNTER_PATCH.sub(
        'monkeypatch.setattr(audit_module, "_audit_failure_count"', text
    )
    text = COUNTER_SET.sub(
        lambda match: (
            f"{match.group(1)}monkeypatch.setattr("
            f'audit_module, "_audit_failure_count", {match.group(3)})'
        ),
        text,
    )
    return COUNTER_READ.sub("audit_failure_count()", text)


def _ensure_counter_imports(text: str) -> str:
    """Add the counter names the shared-counter rule introduced."""
    start, end = _import_block(text)
    lines = text.splitlines(keepends=True)
    block = "".join(lines[start:end])
    tokens = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", block))
    if "audit_failure_count()" in text and "audit_failure_count" not in tokens:
        block += "from mcp_servers.audit import audit_failure_count\n"
    if re.search(r"\baudit_module\.", text) and "audit_module" not in tokens:
        block += "from mcp_servers import audit as audit_module\n"
    return "".join(lines[:start]) + block + "".join(lines[end:])


def _move_param_inside(text: str) -> str:
    """Put a fixture parameter back inside its signature's parentheses."""
    out: list[str] = []
    for line in text.splitlines(keepends=True):
        match = BROKEN_SIGNATURE.match(line)
        if not match:
            out.append(line)
            continue
        out.append(
            f"{match.group('head').rstrip()}"
            f"{match.group('param').strip()}{match.group('tail')}\n"
        )
    return "".join(out)


def repair(text: str) -> str:
    """The parsed-clean form of a hand file."""
    lines: list[str] = []
    for line in text.splitlines(keepends=True):
        match = READER_ASSIGNMENT.match(line.rstrip("\n"))
        if match:
            lines.append(f"{match.group('head')} [{match.group('view')}]\n")
            continue
        lines.append(line)
    text = _shared_counter("".join(lines))
    return _dedupe_imports(
        _insert_imports(
            _ensure_counter_imports(
                _ensure_mcp_imports(
                    _blank_before_decorator(
                        _helper_param_reads(_move_param_inside(text))
                    )
                )
            )
        )
    )


def _keep_defs(old: str, new: str) -> str:
    """Apply a whole-file decision, keeping every module-level `def` the decision would drop."""
    before, after = old.splitlines(keepends=True), new.splitlines(keepends=True)
    out: list[str] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
        None, before, after
    ).get_opcodes():
        kept = before[i1:i2] if tag == "delete" else after[j1:j2]
        if tag in {"replace", "delete"}:
            kept = [
                line for line in before[i1:i2] if line.startswith(("def ", "@"))
            ] + after[j1:j2]
        out.extend(kept)
    return "".join(out)


def _hand_relative(relative: str) -> str:
    """The path as the hand directory names it, without the `tests/` prefix."""
    return relative.removeprefix("tests/")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hand_dir", nargs="?", default=DEFAULT_HAND_DIR)
    parser.add_argument("--from-rules", action="store_true")
    parser.add_argument("--rerules", action="store_true")
    parser.add_argument("--restore", action="store_true")
    parser.add_argument("--decisions", default=DEFAULT_DECISIONS)
    parser.add_argument("--backup", default=DEFAULT_BACKUP)
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)

    hand_dir = Path(args.hand_dir)
    backup = Path(args.backup)
    paths = args.paths or [
        str(p.relative_to(hand_dir)) for p in sorted(hand_dir.rglob("*.py"))
    ]

    failed = 0
    if args.restore:
        decisions = json.loads(Path(args.decisions).read_text(encoding="utf-8"))
        for relative in paths:
            entries = decisions.get(relative, [])
            if len(entries) != 1 or entries[0].get("why") != "whole-file hand rewrite":
                print(f"{relative}: no whole-file decision recorded", file=sys.stderr)
                failed += 1
                continue
            # A decision that drops a module-level `def` it was recorded from is not a decision the
            # rules can reproduce: the def line is the shape the rules produce, so the hand writing
            # that lost it is a recording artifact, not intent. Keep it.
            text = repair(_keep_defs(entries[0]["old"], entries[0]["new"]))
            try:
                ast.parse(text)
            except SyntaxError as exc:
                print(
                    f"{relative}: the recorded decision does not parse: {exc}",
                    file=sys.stderr,
                )
                failed += 1
                continue
            source = hand_dir / _hand_relative(relative)
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(text, encoding="utf-8")
            print(f"{relative}: restored from the recorded decision")
        return failed

    if args.rerules:
        for relative in paths:
            source = hand_dir / _hand_relative(relative)
            if not source.is_file():
                print(f"{relative}: hand file missing", file=sys.stderr)
                failed += 1
                continue
            text = source.read_text(encoding="utf-8")
            fixed = repair(rewrite(text, relative))
            if fixed == text:
                continue
            print(
                f"{relative}: {len(fixed.splitlines()) - len(text.splitlines())} lines changed"
            )
            for line in difflib.unified_diff(
                text.splitlines(), fixed.splitlines(), lineterm="", n=0
            ):
                print(line)
            try:
                ast.parse(fixed)
            except SyntaxError as exc:
                print(f"{relative}: still does not parse: {exc}", file=sys.stderr)
                failed += 1
                continue
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(fixed, encoding="utf-8")
        return failed

    for relative in paths:
        source = hand_dir / _hand_relative(relative)
        if args.from_rules:
            entry = backup / relative
            if not entry.is_file():
                print(f"{relative}: backup entry missing", file=sys.stderr)
                failed += 1
                continue
            # The whole pass, not only the MCP shapes: the shared rules are what rename the
            # contract fields the assertion reads, and the pass is run once from the backup, which
            # is the one place a rule is allowed to run on a hand file.
            fixed = rewrite(entry.read_text(encoding="utf-8"), relative)
        else:
            if not source.is_file():
                print(f"{relative}: hand file missing", file=sys.stderr)
                failed += 1
                continue
            fixed = repair(source.read_text(encoding="utf-8"))
        try:
            ast.parse(fixed)
        except SyntaxError as exc:
            print(f"{relative}: still does not parse: {exc}", file=sys.stderr)
            failed += 1
            continue
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(fixed, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
