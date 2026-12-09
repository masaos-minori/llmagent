"""tools/fix_procedure_line_citations.py

Apply `tools/check_procedure_line_citations.py` findings to a procedure document.

For every backtick-quoted `path:N` or `path:N-M` citation in the document, following the
`skills/code-implementation/workflow-edge.md` "Line-level citation rule":
- a line carries one line-level identifier attribution. When it quotes more than one identifier the
  citation is switched to the symbol-only form `skills/DESIGN.md` "No source-code line numbers" prefers;
- a single identifier that occurs in the cited file is re-cited as the tight range that contains it,
  within `--window` lines. When it does not occur there, the line is citing another file or a planned
  addition, so the citation cannot be verified and is also switched to symbol-only form;
- a cited file that does not exist is reported for prose verification, never rewritten.

Exit codes: 0 no changes needed, 1 changes applied or items reported, 2 usage or environment error.

Usage:
    python tools/fix_procedure_line_citations.py <procedure_path> [--apply] [--window 12]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

CITED_RE = re.compile(
    r"`([A-Za-z0-9_./\-]+(?:\.(?:py|md|toml|yaml|txt))?):(\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*)`"
)
IDENT_RE = re.compile(r"`([^`\s]+)`")


def fix_document(
    doc_path: Path, apply: bool, window: int
) -> tuple[list[str], list[str]]:
    changes: list[str] = []
    reported: list[str] = []
    lines = doc_path.read_text(encoding="utf-8").splitlines()
    rewritten = list(lines)

    for doc_line, line in enumerate(lines, start=1):
        citations = list(CITED_RE.finditer(line))
        if not citations:
            continue
        identifiers = [name for name in IDENT_RE.findall(line) if ":" not in name]
        for match in citations:
            path = match.group(1)
            file_path = ROOT_DIR / path
            if not file_path.is_file():
                reported.append(f"missing_file: {path} (doc line {doc_line})")
                continue
            source_lines = file_path.read_text(encoding="utf-8").splitlines()
            old_citation = match.group(0)
            symbol_only = f"`{path}`"
            attributed = [name for name in identifiers if name != path]
            if len(attributed) > 1:
                new_citation = symbol_only
            elif not attributed:
                new_citation = old_citation
            else:
                # A symbol citation is written `name()`; the source defines it as `def name(`.
                needle = (
                    attributed[0][:-2]
                    if attributed[0].endswith("()")
                    else attributed[0]
                )
                positions = [
                    index
                    for index, source_line in enumerate(source_lines, start=1)
                    if needle in source_line
                ]
                if not positions:
                    new_citation = symbol_only
                elif max(positions) - min(positions) > window:
                    new_citation = symbol_only
                else:
                    new_start, new_end = min(positions), max(positions)
                    new_citation = (
                        f"`{path}:{new_start}`"
                        if new_start == new_end
                        else f"`{path}:{new_start}-{new_end}`"
                    )
            if new_citation == old_citation:
                continue
            changes.append(f"{old_citation} -> {new_citation} (doc line {doc_line})")
            if apply:
                rewritten[doc_line - 1] = line.replace(old_citation, new_citation)
                line = rewritten[doc_line - 1]

    if apply and changes:
        doc_path.write_text("\n".join(rewritten) + "\n", encoding="utf-8")
    return changes, reported


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Re-cite drifted procedure line citations."
    )
    parser.add_argument("procedure", help="Procedure document path")
    parser.add_argument(
        "--apply", action="store_true", help="Write the corrections to the document"
    )
    parser.add_argument(
        "--window", type=int, default=12, help="Maximum spread for a re-cited range"
    )
    args = parser.parse_args(argv)

    doc_path = Path(args.procedure)
    if not doc_path.is_file():
        print(f"environment_error: {doc_path} is not a file", file=sys.stderr)
        return 2

    changes, reported = fix_document(doc_path, args.apply, args.window)
    if not changes and not reported:
        print("No citation corrections needed.")
        return 0
    for change in changes:
        print(f"{('applied' if args.apply else 'would change')}: {change}")
    for item in reported:
        print(item)
    return 1


if __name__ == "__main__":
    sys.exit(main())
