"""tools/_procedure_checks.py - The single check table of the procedure check runner.

Owns the three read-only checks a `code-implementation` cycle repeats against a procedure
document, the per-document loop that runs them through `run_checker`, the note for a
`new_target_exists` finding on the document's own target, and the selection of a Plan's
procedure documents. The public command `tools/check_procedures.py` only parses arguments,
prints, and computes the exit code.

Dependency direction (one way): `check_procedures.py` -> this module ->
`_inprocess_checks.run_checker` -> the unchanged checkers' `main(argv)`.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._inprocess_checks import run_checker

REPO_ROOT = Path(__file__).resolve().parent.parent

# (name, checker file under tools/, fixed arguments before the document path)
CHECKS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("structure", "check_workitem_structure.py", ("--file",)),
    ("citations", "check_procedure_line_citations.py", ()),
    ("stale", "detect_stale_references.py", ()),
)
CHECK_NAMES = tuple(name for name, _, _ in CHECKS)

_MARKER = re.compile(r"timestamp: (\d{8}-\d{6}) -->$")
_OWN_TARGET_NOTE = " (this cycle's own created target; pre-execution check passed)"


class SelectionError(Exception):
    """A Plan selector that cannot pick any document."""


@dataclass(frozen=True)
class CheckResult:
    """The outcome of one check on one document."""

    name: str
    code: int
    output: str
    note: str = ""


def own_target_file(doc: Path) -> str | None:
    """Return the path named on the line after the `### Target file` heading."""
    lines = doc.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.strip() == "### Target file" and index + 1 < len(lines):
            quoted = re.search(r"`([^`]+)`", lines[index + 1])
            return quoted.group(1) if quoted else None
    return None


def check_document(
    doc: Path, only: str | None = None, root: Path = REPO_ROOT
) -> list[CheckResult]:
    """Run the selected checks on one document, in table order."""
    results: list[CheckResult] = []
    for name, tool, args in CHECKS:
        if only is not None and name != only:
            continue
        code, out, err = run_checker(root, tool, *args, str(doc))
        output = (out + err).strip()
        note = ""
        if code != 0 and "new_target_exists" in output:
            target = own_target_file(root / doc)
            if target and (root / target).exists():
                note = _OWN_TARGET_NOTE
        results.append(CheckResult(name, code, output, note))
    return results


def select_documents(
    plan: Path, pattern: str | None = None, root: Path = REPO_ROOT
) -> list[Path]:
    """Return a Plan's open procedure documents, sorted by name, relative to `root`.

    The pass timestamp marker of the Plan names them unless `pattern` is given. The Plan
    is only read.
    """
    stamp = None
    for line in (root / plan).read_text(encoding="utf-8").splitlines():
        found = _MARKER.search(line)
        if found:
            stamp = found.group(1)
            break
    if stamp is None and pattern is None:
        raise SelectionError(f"no pass timestamp marker in {plan}; use --pattern")
    names = sorted((root / "implementations").glob(pattern or f"{stamp}_*.md"))
    return [p.relative_to(root) for p in names if "done" not in p.parts]


def format_results(doc: Path, results: list[CheckResult], quiet: bool) -> list[str]:
    """Return the printable lines of one document: `<check>: pass` or `<check>: exit N`."""
    failed = [r for r in results if r.code != 0]
    if quiet and not failed:
        return [f"clean: {doc}"]
    lines = [str(doc)]
    for result in results:
        if result.code == 0:
            if not quiet:
                lines.append(f"{result.name}: pass")
            continue
        lines.append(f"{result.name}: exit {result.code}{result.note}")
        if result.output:
            lines.append(result.output)
    return lines
