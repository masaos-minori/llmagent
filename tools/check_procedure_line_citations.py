"""tools/check_procedure_line_citations.py

Check the line-number citations in an implementation procedure document against the
current source. `tools/detect_stale_references.py` confirms that a cited construct exists
somewhere; this tool confirms that the cited range still contains it.

For every `path:N` or `path:N-M` citation in the document:
- the file must exist (a target marked `(new)` is skipped),
- the range must be inside the file,
- every backtick-quoted identifier on the citing document line must appear inside the
  cited range; when it appears elsewhere in the file only, the citation is reported as
  `drift` with the line where the identifier actually is.

In non-quiet mode the tool prints each citing document line and the cited range.

Exit codes: 0 no findings, 1 findings, 2 usage or environment error.

Usage:
    python tools/check_procedure_line_citations.py <procedure_path> [--quiet]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

CITATION_RE = re.compile(
    r"([A-Za-z0-9_./\-]+(?:\.(?:py|md|toml|yaml|txt))?):(\d+)(?:-(\d+))?"
)
IDENT_RE = re.compile(r"`([^`\s]+)`")


def check_document(doc_path: Path, quiet: bool) -> list[str]:
    findings: list[str] = []
    text = doc_path.read_text(encoding="utf-8")
    for doc_line, line in enumerate(text.splitlines(), start=1):
        for match in CITATION_RE.finditer(line):
            path = match.group(1)
            start = int(match.group(2))
            end = int(match.group(3) or match.group(2))
            file_path = ROOT_DIR / path
            if not file_path.is_file():
                findings.append(f"missing_file: {path} (doc line {doc_line})")
                continue
            source_lines = file_path.read_text(encoding="utf-8").splitlines()
            if start > len(source_lines) or end > len(source_lines):
                findings.append(
                    f"out_of_range: {path}:{start}-{end} file has {len(source_lines)} lines"
                    f" (doc line {doc_line})"
                )
                continue
            cited = "\n".join(source_lines[start - 1 : end])
            if not quiet:
                print(f"doc line {doc_line}: {line}")
            identifiers = [
                name
                for name in IDENT_RE.findall(line)
                if name != path and ":" not in name
            ]
            if not identifiers:
                continue
            for name in identifiers:
                # A symbol citation is written `name()`; the source defines it as `def name(`.
                needle = name[:-2] if name.endswith("()") else name
                if needle in cited:
                    continue
                actual = [
                    index
                    for index, source_line in enumerate(source_lines, start=1)
                    if needle in source_line
                ]
                if not actual:
                    findings.append(
                        f"not_in_cited_range: {path}:{start}-{end} `{name}` absent"
                        f" (doc line {doc_line})"
                    )
                else:
                    findings.append(
                        f"drift: {path}:{start}-{end} `{name}` found at line {actual[0]}"
                        f" (doc line {doc_line})"
                    )
            if not quiet:
                first = (cited.splitlines() or [""])[0][:120]
                print(f"{path}:{start}-{end} -> {first}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check procedure line citations.")
    parser.add_argument("procedure", help="Procedure document path")
    parser.add_argument("--quiet", action="store_true", help="Print findings only")
    args = parser.parse_args(argv)

    doc_path = Path(args.procedure)
    if not doc_path.is_file():
        print(f"environment_error: {doc_path} is not a file", file=sys.stderr)
        return 2

    findings = check_document(doc_path, args.quiet)
    if not findings:
        print("No citation findings.")
        return 0
    for finding in findings:
        print(finding)
    return 1


if __name__ == "__main__":
    sys.exit(main())
