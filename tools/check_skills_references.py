#!/usr/bin/env python3
"""check_skills_references.py — Verify file-path references among skills/rules/prompts resolve.

`skills/skills-reorg/workflow.md`'s Context Loader Pattern workflow relies on
skills/*.md, rules/*.md, and prompts/*.md files pointing at a shared
canonical source instead of restating it inline (e.g. `` `rules/ai-execution.md`
Global Safety Restrictions (Base) `` or the formal `` See `rules/coding.md`,
section "Suppression governance". `` form). Nothing currently re-checks that
these references still resolve after a file is renamed, split, or removed —
each `skills/skills-reorg/workflow.md` run has done this by hand (fork-agent inventory)
instead. This script automates the mechanical, exact half of that check: does
the referenced file still exist.

A general heuristic — matching the free-text phrase after a file reference
against the target file's actual headings — was prototyped and dropped: on
this repository's current prose style it flagged ~290 references, essentially
all false positives (most references name a Step/Rule number or a file
itself, not a heading a human would quote verbatim), which would make the
tool noise rather than signal. The narrow rule below stays: it reports a
phrase only when another scanned file owns a heading by that name. Other
heading-level drift is still the `skills/skills-reorg/workflow.md` workflow's own job
to catch by reading the target section (see that file's "Circular reference
check").

Check:
- `dangling-reference` (ERROR): a backtick-quoted `.md` path under `rules/`,
  `skills/`, or `templates/` (or the bare `AGENTS.md`/`routing.md` files) that
  does not exist in the repository.
- `wrong-file-citation` (ERROR): the text after a reference (quoted or unquoted
  heading form, wrapped lines collapsed) names no heading of the cited file but
  names a heading of at least 12 characters of another scanned file (templates
  included), and that phrase is absent from the cited file. `Step N` and
  `Phase N` forms, same-file references, and dangling targets are not checked
  by this rule.

- `card-unknown-tool` (ERROR): a `tools/*.py` path in a `skills/*/quickref.md` card
  that does not exist.
- `card-tool-not-in-workflow` (ERROR): a tool path in a card that no `workflow*.md`
  of the same skill names. A card is a navigation aid, so it may only point to tools its
  workflow files already name.
- `card-too-large` (ERROR): a card larger than 4608 bytes.

Scope mirrors `skills/skills-reorg/workflow.md`'s "Scope" section: `AGENTS.md`,
`routing.md`, `skills/DESIGN.md`, `rules/*.md`, `skills/**/*.md`,
`prompts/*.md`. `templates/*.md` files are valid reference *targets* (per that
Scope note) but are not themselves scanned as source files, since they define
structural format only.

Usage:
    python tools/check_skills_references.py
    python tools/check_skills_references.py --format json
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Collection, Mapping
from pathlib import Path, PurePosixPath

import orjson

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._docs_consistency_lib import Issue, report_and_exit
from tools.check_skills_heading_cycles import resolve_heading, split_sections

REPO_ROOT = Path(__file__).resolve().parent.parent

# Source files scanned for outgoing references — mirrors skills/skills-reorg/workflow.md Scope.
_SOURCE_GLOBS = [
    "AGENTS.md",
    "routing.md",
    "skills/DESIGN.md",
    "rules/*.md",
    "skills/**/*.md",
    "prompts/*.md",
]

# A backtick-quoted reference target: rules/skills/templates paths, or the
# two bare root files. Deliberately excludes docs/*.md and config/*.toml —
# this tool checks the skills/rules/prompts reference graph, not doc-domain
# consistency (already covered by check_docs_consistency.py).
_REF_PATH_RE = re.compile(
    r"`((?:rules|skills|templates)/[A-Za-z0-9_./-]+\.md|AGENTS\.md|routing\.md)`"
)

# `wrong-file-citation`: a shorter heading is too generic to prove a wrong target.
_MIN_HEADING_CHARS = 12
# Characters of text after a reference that name its section.
_TAIL_CHARS = 140
# `Step N` / `Phase N` forms name many files' headings, so they are not checked.
_STEP_TAIL_RE = re.compile(r"[\s,.:;\-—(]*(?:Step|Phase)\s+\d")
# A heading's own `Step N:` / `Phase N.` prefix is not part of its name.
_STEP_PREFIX_RE = re.compile(r"^(?:Step|Phase)\s+\d+[a-z]?[:.]?\s*", re.IGNORECASE)
# The text naming a section ends at a table cell, a blank line, or a new list item.
_TAIL_END_RE = re.compile(r"\||\n\s*\n|\n\s*(?:[-*]|\d+\.)\s")
_TEMPLATE_GLOB = "templates/*.md"

# Quick-reference cards (`skills/*/quickref.md`): a navigation aid that must not name a
# tool that does not exist or that the skill's workflow files never name, nor grow past
# the size at which it stops saving tokens.
_CARD_GLOB = "skills/*/quickref.md"
_CARD_TOOL_RE = re.compile(r"\btools/([A-Za-z0-9_]+\.py)\b")
_CARD_MAX_BYTES = 4608


def _repo_glob(patterns: list[str]) -> list[Path]:
    paths: set[Path] = set()
    for pattern in patterns:
        paths.update(REPO_ROOT.glob(pattern))
    return sorted(p for p in paths if p.is_file())


def _rel(path: Path) -> str:
    return str(path.relative_to(REPO_ROOT))


def find_referenced_paths(lines: list[str]) -> list[tuple[int, str]]:
    """Return (1-indexed line_no, target_path) for every backtick-quoted
    reference-scope path found in *lines*."""
    refs: list[tuple[int, str]] = []
    for i, line in enumerate(lines):
        for match in _REF_PATH_RE.finditer(line):
            refs.append((i + 1, match.group(1)))
    return refs


def check_references(source_files: list[tuple[str, list[str]]]) -> list[Issue]:
    issues: list[Issue] = []
    for source_file, lines in source_files:
        for line_no, target_path in find_referenced_paths(lines):
            if not (REPO_ROOT / target_path).exists():
                issues.append(
                    Issue(
                        file=source_file,
                        line_no=line_no,
                        severity="ERROR",
                        message=(f"dangling-reference: '{target_path}' does not exist"),
                    )
                )
    return issues


def _normalize(text: str) -> str:
    """Lowercase *text*, collapse whitespace, and keep letters, digits, and spaces."""
    collapsed = re.sub(r"\s+", " ", text.lower())
    return re.sub(r"[^a-z0-9 ]", "", collapsed).strip()


def _owning_heading(
    tail: str,
    target: str,
    headings: Mapping[str, list[str]],
    target_text: str,
) -> tuple[str, str] | None:
    """The (heading, path) of another file whose heading *tail* names, if any.

    The heading must be long enough to be specific and absent from the cited
    file's normalized text, so a phrase the cited file really contains is kept.
    """
    for path in sorted(headings):
        if path == target:
            continue
        heading = resolve_heading(headings[path], tail)
        if heading is None:
            continue
        name = _normalize(_STEP_PREFIX_RE.sub("", heading))
        if len(name) >= _MIN_HEADING_CHARS and name not in target_text:
            return heading, path
    return None


def find_wrong_file_citations(
    files: Mapping[str, str], scan: Collection[str]
) -> list[Issue]:
    """Report sections cited against a file that does not own them.

    *files* maps a repository-relative path to its text for every scanned
    source and every template; *scan* names the paths read as sources
    (templates are heading owners only).
    """
    headings = {
        path: [s.heading for s in split_sections(text) if s.heading != "(preamble)"]
        for path, text in files.items()
    }
    normalized = {path: _normalize(text) for path, text in files.items()}
    issues: list[Issue] = []
    for source in sorted(scan):
        for section in split_sections(files[source]):
            body = section.body
            base = section.line_no + (0 if section.heading == "(preamble)" else 1)
            matches = list(_REF_PATH_RE.finditer(body))
            for index, match in enumerate(matches):
                target = match.group(1)
                if target == source or target not in files:
                    continue
                following = matches[index + 1] if index + 1 < len(matches) else None
                end = following.start() if following is not None else len(body)
                raw_tail = _TAIL_END_RE.split(body[match.end() : end], maxsplit=1)[0]
                tail = re.sub(r"\s+", " ", raw_tail)[:_TAIL_CHARS]
                if _STEP_TAIL_RE.match(tail):
                    continue
                # The phrase may name a heading of the cited file, of this file
                # itself, or of the reference that follows it ("Its "X" (`path`)").
                owners = [source, target]
                if following is not None:
                    owners.append(following.group(1))
                if any(
                    resolve_heading(headings.get(path, []), tail) is not None
                    for path in owners
                ):
                    continue
                owner = _owning_heading(tail, target, headings, normalized[target])
                if owner is None:
                    continue
                heading, owner_path = owner
                issues.append(
                    Issue(
                        file=source,
                        line_no=base + body[: match.start()].count("\n"),
                        severity="ERROR",
                        message=(
                            f"wrong-file-citation: '{heading}' is a heading of "
                            f"'{owner_path}', not of '{target}'"
                        ),
                    )
                )
    return issues


def _card_tool_issues(
    card: str, text: str, workflow_text: str, known_tools: Collection[str]
) -> list[Issue]:
    issues: list[Issue] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in _CARD_TOOL_RE.finditer(line):
            name = match.group(1)
            if name not in known_tools:
                message = f"card-unknown-tool: 'tools/{name}' does not exist"
            elif f"tools/{name}" not in workflow_text:
                message = (
                    f"card-tool-not-in-workflow: 'tools/{name}' is named by no "
                    f"workflow*.md of {PurePosixPath(card).parent}"
                )
            else:
                continue
            issues.append(
                Issue(file=card, line_no=line_no, severity="ERROR", message=message)
            )
    return issues


def find_card_issues(
    cards: Mapping[str, str],
    workflows: Mapping[str, str],
    known_tools: Collection[str],
) -> list[Issue]:
    """Return the quick-reference card findings.

    *cards* maps a card path to its text; *workflows* maps a skill directory to the
    joined text of its ``workflow*.md`` files; *known_tools* holds the file names
    under ``tools/``.
    """
    issues: list[Issue] = []
    for card, text in sorted(cards.items()):
        size = len(text.encode("utf-8"))
        if size > _CARD_MAX_BYTES:
            issues.append(
                Issue(
                    file=card,
                    line_no=1,
                    severity="ERROR",
                    message=f"card-too-large: {size} B exceeds {_CARD_MAX_BYTES} B",
                )
            )
        workflow_text = workflows.get(str(PurePosixPath(card).parent), "")
        issues.extend(_card_tool_issues(card, text, workflow_text, known_tools))
    return issues


def collect_issues() -> list[Issue]:
    source_files: list[tuple[str, list[str]]] = []
    texts: dict[str, str] = {}
    for path in _repo_glob(_SOURCE_GLOBS):
        rel = _rel(path)
        text = path.read_text(encoding="utf-8")
        texts[rel] = text
        source_files.append((rel, text.splitlines()))
    scan = set(texts)
    for path in _repo_glob([_TEMPLATE_GLOB]):
        texts.setdefault(_rel(path), path.read_text(encoding="utf-8"))
    cards = {_rel(p): p.read_text(encoding="utf-8") for p in _repo_glob([_CARD_GLOB])}
    workflows = {
        str(PurePosixPath(card).parent): "".join(
            p.read_text(encoding="utf-8")
            for p in sorted(
                (REPO_ROOT / PurePosixPath(card).parent).glob("workflow*.md")
            )
        )
        for card in cards
    }
    known_tools = {p.name for p in (REPO_ROOT / "tools").glob("*.py")}
    return (
        check_references(source_files)
        + find_wrong_file_citations(texts, scan)
        + find_card_issues(cards, workflows, known_tools)
    )


def render_json(issues: list[Issue]) -> str:
    payload = [
        {
            "file": issue.file,
            "line_no": issue.line_no,
            "severity": issue.severity,
            "message": issue.message,
        }
        for issue in sorted(issues, key=lambda i: (i.file, i.line_no))
    ]
    return orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verify every skills/rules/prompts backtick-quoted file reference "
            "resolves to a file that actually exists."
        )
    )
    parser.add_argument(
        "--format",
        choices=["json"],
        default=None,
        help="Machine-readable output format (default: human-readable text)",
    )
    args = parser.parse_args(argv)

    issues = collect_issues()

    if args.format == "json":
        print(render_json(issues))
        return 1 if any(issue.severity == "ERROR" for issue in issues) else 0

    return report_and_exit(issues)


if __name__ == "__main__":
    raise SystemExit(main())
