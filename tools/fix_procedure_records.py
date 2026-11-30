#!/usr/bin/env python3
"""tools/fix_procedure_records.py - Correct a procedure's marker record against the module it names.

Reads the `- Records record: ` line each Phase 4 procedure documents, verifies it against the module
source, and writes the verified `add_import` value back into the record. A value the module
contradicts, a placeholder left unfilled, and a value that is not JSON (Python's `False`) are all
replaced by the value the source gives, because the record is a claim about the module and the module
is the source.

Each correction is recorded as a bullet in the procedure's `## Assumptions` section, so the document
carries the state it was corrected to and the reason. The bullets it writes are the facts readable
from the source:

- `add_import` and the import line it came from.
- A `pytestmark` the module already assigns: the same kind means the row is executed by the marker
  already present at current HEAD; a different kind means the marker cannot be written through
  `tools/apply_test_taxonomy_markers.py`, which refuses a module that already assigns `pytestmark`,
  so it has to be written as the list form.
- A citation the module already carries against the citation step the procedure documents. A step the
  module contradicts is reported, since the row then writes the marker only, and a `contract` module
  with no accepted citation and no citation step is reported for the same reason: which source to cite
  is a judgement the tool does not make, so neither step is rewritten here.

It writes nothing else: prose that claims the module lacks something the source shows is not rewritten
here, and a test line a record names is reported when it is no longer a test definition rather than
renumbered. Run `tools/build_taxonomy_records.py --verify` afterwards to confirm every record still
describes its module.

Usage:
    python tools/fix_procedure_records.py [--dry-run] <procedure.md> [<procedure.md> ...]

Exit codes: 0 every procedure verified with no finding; 1 any procedure had a finding; 2 usage or
input error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import TypedDict

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.check_test_taxonomy as taxonomy

RECORD_RE = re.compile(r"^- Records record: `(?P<record>[^`]*)`", re.MULTILINE)
RECORD_PATH_RE = re.compile(r'"path": "([^"]+)"')
RECORD_MARK_RE = re.compile(r'"pytestmark": "([^"]+)"')
RECORD_ADD_RE = re.compile(r'"add_import": (?P<value>[^,}]*)')
RECORD_TESTS_RE = re.compile(r'"tests": \[(?P<tests>[^\]]*)\]')
CITATION_STEP_RE = re.compile(
    r"^(?:- )?\d+\.\s+Add the `REQ-\d+` citation clause.*$", re.MULTILINE
)
CITATION_LINE_RE = re.compile(
    r"(REQ-\d+|issues/(?:done/)?[\w.-]+\.md|docs/10_adr/adr_02_[\w.-]+\.md)"
)
ASSUMPTIONS_RE = re.compile(r"^## Assumptions\n\n(?P<body>(?:- .*\n)*)", re.MULTILINE)
DATE = "2026-11-30"


class ModuleState(TypedDict):
    """The module source as the record's checks read it."""

    path: Path
    text: str
    import_line: int | None
    mark_line: int | None
    mark_kind: str
    test_lines: frozenset[int]


def citation_line(text: str, registry_paths: frozenset[str]) -> tuple[int, str] | None:
    """The first line carrying an accepted citation, as `check_test_taxonomy.py` reads one."""
    for number, line in enumerate(text.splitlines(), start=1):
        match = CITATION_LINE_RE.search(line)
        if match:
            return number, match.group(1)
        for source in registry_paths:
            if source and source in line:
                return number, f"registry path `{source}`"
    return None


def module_facts(path: Path) -> ModuleState | None:
    """The module facts a record is checked against, or None when the source cannot be read."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"{path}: cannot read ({exc})", file=sys.stderr)
        return None

    import_line: int | None = None
    mark_line: int | None = None
    mark_kind = ""
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if import_line is None and stripped == "import pytest":
            import_line = number
        if mark_line is None and stripped.startswith("pytestmark = "):
            mark_line = number
            mark_kind = stripped.partition("pytest.mark.")[2]

    return ModuleState(
        path=path,
        text=text,
        import_line=import_line,
        mark_line=mark_line,
        mark_kind=mark_kind,
        test_lines=frozenset(
            number
            for number, line in enumerate(text.splitlines(), start=1)
            if line.strip().startswith(("def test_", "async def test_"))
        ),
    )


def recorded_tests(record: str) -> list[int]:
    """The test lines the record names; a placeholder or a non-number is skipped."""
    match = RECORD_TESTS_RE.search(record)
    if match is None:
        return []
    return [
        int(token)
        for token in match.group("tests").split(",")
        if token.strip().isdigit()
    ]


def findings(
    doc: Path, record: str, state: ModuleState, registry_paths: frozenset[str]
) -> list[str]:
    """What the record claims that the module source contradicts, or what the record left unfilled."""
    path_match = RECORD_PATH_RE.search(record)
    mark = RECORD_MARK_RE.search(record)
    add = RECORD_ADD_RE.search(record)
    if path_match is None or mark is None or add is None:
        return [f"{doc}: record needs path, pytestmark, and add_import"]

    module = state["path"]
    found: list[str] = []

    verified = state["import_line"] is None
    claimed = add.group("value").strip()
    if claimed.lower() != str(verified).lower():
        reason = (
            f"the module imports pytest at line {state['import_line']}"
            if state["import_line"]
            else "the module does not import pytest"
        )
        found.append(
            f"{module}: `add_import` is corrected from `{claimed}` to {str(verified).lower()}, "
            f"because {reason} at current HEAD."
        )

    kind = mark.group(1)
    if state["mark_line"] is not None:
        existing = state["mark_kind"]
        if existing == kind:
            found.append(
                f"{module}: already assigns `pytestmark = pytest.mark.{existing}` at line "
                f"{state['mark_line']}, so this row is executed by the marker present at current HEAD "
                "and its record must not be applied."
            )
        else:
            found.append(
                f"{module}: already assigns `pytestmark = pytest.mark.{existing}` at line "
                f"{state['mark_line']}, so the `{kind}` marker has to be written by hand as the list "
                f"form [pytest.mark.{existing}, pytest.mark.{kind}]; "
                "`apply_test_taxonomy_markers.py` refuses a module that already assigns `pytestmark`."
            )

    for line in sorted(recorded_tests(record)):
        if line not in state["test_lines"]:
            found.append(
                f"{module}: the record names line {line} as a test definition, which line {line} "
                "is not at current HEAD, so the record needs the line it now names."
            )

    if kind == "contract":
        citation = citation_line(state["text"], registry_paths)
        step = CITATION_STEP_RE.search(doc.read_text(encoding="utf-8"))
        if step and citation:
            found.append(
                f"{module}: carries the `{citation[1]}` citation at line {citation[0]}, so the "
                "procedure's citation step is stale and the row writes the marker only."
            )
        elif not step and not citation:
            found.append(
                f"{module}: has no accepted citation and the procedure documents no citation step, "
                "so the clause has to be written."
            )
    return found


def apply_findings(doc: Path, record: str, bullets: list[str], verified: bool) -> None:
    """Rewrite the record's `add_import` value and append the findings to `## Assumptions`."""
    add = RECORD_ADD_RE.search(record)
    text = doc.read_text(encoding="utf-8")
    section = ASSUMPTIONS_RE.search(text)
    if add is None or section is None:
        return
    rebuilt = (
        "- Records record: `"
        + record[: add.start("value")]
        + str(verified).lower()
        + record[add.end("value") :]
        + "`"
    )
    text = text.replace(f"- Records record: `{record}`", rebuilt)
    added = "".join(
        f"- Preflight verification ({DATE}): {bullet}\n" for bullet in bullets
    )
    end = section.end("body")
    doc.write_text(text[:end] + added + text[end:], encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docs", nargs="+", type=Path, help="procedure documents")
    parser.add_argument("--dry-run", action="store_true", help="report without writing")
    args = parser.parse_args(argv)

    registry_paths = taxonomy.load_registry_paths(Path.cwd())
    reported = 0
    for doc in args.docs:
        try:
            text = doc.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"{doc}: cannot read ({exc})", file=sys.stderr)
            reported += 1
            continue

        line = RECORD_RE.search(text)
        if line is None:
            print(f"{doc}: no Records record line", file=sys.stderr)
            reported += 1
            continue
        record = line.group("record")
        path_match = RECORD_PATH_RE.search(record)
        if path_match is None:
            print(f"{doc}: record has no path", file=sys.stderr)
            reported += 1
            continue

        state = module_facts(Path(path_match.group(1)))
        if state is None:
            reported += 1
            continue

        bullets = findings(doc, record, state, registry_paths)
        if not bullets:
            continue
        reported += 1
        for bullet in bullets:
            print(f"{doc}: {bullet}")
        if not args.dry_run:
            apply_findings(doc, record, bullets, state["import_line"] is None)
    return 1 if reported else 0


if __name__ == "__main__":
    raise SystemExit(main())
