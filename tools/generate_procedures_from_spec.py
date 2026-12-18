#!/usr/bin/env python3
"""tools/generate_procedures_from_spec.py
Write the implementation procedures of one Plan from a single Markdown spec.

Spec format: each block starts with `<!-- procedure: {seq} {target_file_path} -->` and
holds one procedure document in the shape of `templates/implementation-procedure.md`
up to the next delimiter. The tool validates the whole spec against the Plan's
`Implementation Target Files` rows before any write:

- a block's `seq` (1-indexed, zero-padded) and path must equal a row of the Plan;
- no `seq` appears twice, and no text precedes the first delimiter or is empty;
- every output path (and its `done/` counterpart) must be free;
- the document holds exactly one line of each Traceability bullet it rewrites.

A spec may open, before its first procedure delimiter, with `<!-- shared: {Section} -->`
and `<!-- default: {Section} -->` blocks (text up to the next delimiter), each at most once
per section, with non-empty text. A shared text (sections `Assumptions`, `Design decisions`,
`Out of Scope`) is appended once at the end of that section of every block, unless the
section already holds the identical text; a block without the section is refused. A default
text (sections `Alternatives considered`, `Compatibility considerations`, `Security
considerations`, `Rollback considerations`) is inserted as a new `## {Section}` at the
template position of every block that lacks that heading; a block with its own heading keeps
its text. Both are expanded before the whole-spec validation, a delimiter after the first
procedure block or a section outside the allowed set is refused, and a spec without them
generates exactly as before. A block that still lacks a required section is reported by the
structure checker after the write, as today.

Then it writes `<root>/implementations/{timestamp}_{seq}_{slug}.md` with the Plan's pass
timestamp (`tools/generate_workitem.py find_or_record_pass_timestamp`), rewriting only
the `Source plan`, `Source issue`, `Generated at`, and `Related target files` bullets;
the body stays verbatim, except for the `**Release unit**` line: when the Plan declares
release units, the units whose phases cite the block's target are the allowed ones. One
allowed unit fills an `N/A` value, several require the block to name one, and a name
outside the allowed set (or a name for a row outside every unit) is refused before any
write; a Plan without units leaves the document unchanged. `Related target files` is the block's target followed by each
path of its `### Companion test files` section, in section order, so a document with
companions passes `tools/check_workitem_traceability.py`; a block without that section
keeps the single target path. Plan rows without a block (companion test rows have no
document) are listed as a note; completeness is left to `tools/finalize_procedures.py`.
After the writes `check_workitem_structure.py` and `detect_stale_references.py` run over
the created files and their output is printed. `--dry-run` prints the paths and writes
nothing, including the Plan's timestamp marker.

Usage:
    python tools/generate_procedures_from_spec.py SPEC --plan plans/<plan>.md
        [--root DIR] [--dry-run]

Exit codes: 0 success; 1 a checker reported findings; 2 usage, validation, collision,
or write error.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.generate_workitem as gw
from tools._atomic_write import add_dry_run_argument, atomic_write_text
from tools._inprocess_checks import run_checker
from tools._workitem_fields import release_unit, source_issue
from tools.append_plan_work_items import parse_phase_citations, parse_release_units
from tools.check_workitem_traceability import extract_companion_files

ROOT_DIR = Path(__file__).resolve().parent.parent

_DELIMITER_RE = re.compile(r"^<!-- procedure: (\d+) (\S+) -->\s*$")
_LEADING_RE = re.compile(r"^<!-- (shared|default): (.+?) -->\s*$")
SHARED_SECTIONS = ("Assumptions", "Design decisions", "Out of Scope")
DEFAULT_SECTIONS = (
    "Alternatives considered",
    "Compatibility considerations",
    "Security considerations",
    "Rollback considerations",
)
# The `## ` headings of the fenced block of templates/implementation-procedure.md, in order;
# a test compares this tuple with the headings the structure checker reads from the template.
SECTION_ORDER = (
    "Goal",
    "Scope",
    "Assumptions",
    "Design decisions",
    "Alternatives considered",
    "Implementation",
    "Compatibility considerations",
    "Security considerations",
    "Rollback considerations",
    "Validation plan",
    "Completion criteria",
    "Out of Scope",
    "Execution Status",
    "Traceability",
)
_CHECKERS = ("check_workitem_structure.py", "detect_stale_references.py")


@dataclass(frozen=True)
class Block:
    seq: str
    path: str
    body: str


def parse_spec(text: str) -> list[Block]:
    """Split *text* into blocks; text before the first delimiter or an empty body fails."""
    blocks: list[tuple[str, str, list[str]]] = []
    for line in text.splitlines():
        match = _DELIMITER_RE.match(line)
        if match:
            blocks.append((match.group(1), match.group(2), []))
        elif blocks:
            blocks[-1][2].append(line)
        elif line.strip():
            raise gw.GenerationError("text before the first procedure delimiter")
    if not blocks:
        raise gw.GenerationError("the spec holds no procedure block")
    result = []
    for seq, path, lines in blocks:
        body = "\n".join(lines).strip("\n")
        if not body.strip():
            raise gw.GenerationError(f"block {seq} {path} has an empty body")
        result.append(Block(f"{int(seq):02d}", path, body + "\n"))
    return result


@dataclass(frozen=True)
class Spec:
    """The parsed spec: its procedure blocks and the leading shared and default texts."""

    blocks: list[Block]
    shared: dict[str, str]
    defaults: dict[str, str]


_ALLOWED = {"shared": SHARED_SECTIONS, "default": DEFAULT_SECTIONS}


def _leading_chunks(head: list[str]) -> list[tuple[str, str, str]]:
    """`(kind, section, text)` of each leading block; other non-blank text is refused."""
    chunks: list[tuple[str, str, list[str]]] = []
    for line in head:
        match = _LEADING_RE.match(line)
        if match:
            chunks.append((match.group(1), match.group(2), []))
        elif chunks:
            chunks[-1][2].append(line)
        elif line.strip():
            raise gw.GenerationError("text before the first procedure delimiter")
    return [(kind, name, "\n".join(lines).strip("\n")) for kind, name, lines in chunks]


def _check_chunk(kind: str, name: str, text: str, seen: set[tuple[str, str]]) -> None:
    allowed = _ALLOWED[kind]
    if name not in allowed:
        raise gw.GenerationError(
            f"{kind} section '{name}' is not allowed; use one of {', '.join(allowed)}"
        )
    if (kind, name) in seen:
        raise gw.GenerationError(f"{kind} section '{name}' appears twice")
    if not text.strip():
        raise gw.GenerationError(f"{kind} section '{name}' has no text")
    seen.add((kind, name))


def parse_spec_parts(text: str) -> Spec:
    """Split *text* into leading shared and default texts and the procedure blocks.

    The text from the first procedure delimiter on goes to `parse_spec` unchanged, so a spec
    without leading blocks parses exactly as before.
    """
    lines = text.splitlines()
    first = next((i for i, line in enumerate(lines) if _DELIMITER_RE.match(line)), None)
    if first is None:
        if any(_LEADING_RE.match(line) for line in lines):
            raise gw.GenerationError("the spec holds no procedure block")
        return Spec(parse_spec(text), {}, {})
    for line in lines[first:]:
        found = _LEADING_RE.match(line)
        if found:
            raise gw.GenerationError(
                f"'{found.group(1)}: {found.group(2)}' must come before the first "
                "procedure block"
            )
    shared: dict[str, str] = {}
    defaults: dict[str, str] = {}
    seen: set[tuple[str, str]] = set()
    for kind, name, chunk in _leading_chunks(lines[:first]):
        _check_chunk(kind, name, chunk, seen)
        (shared if kind == "shared" else defaults)[name] = chunk
    return Spec(parse_spec("\n".join(lines[first:])), shared, defaults)


def _section_span(lines: list[str], name: str) -> tuple[int, int] | None:
    """`[start, end)` of the `## {name}` section, or `None` when the heading is absent."""
    heading = f"## {name}"
    start = next((i for i, line in enumerate(lines) if line.rstrip() == heading), None)
    if start is None:
        return None
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    return start, end


def _add_shared(block: Block, lines: list[str], name: str, text: str) -> list[str]:
    """Append *text* once at the end of the `## {name}` section of *lines*."""
    span = _section_span(lines, name)
    if span is None:
        raise gw.GenerationError(
            f"block {block.seq} {block.path} has no '## {name}' section for the shared text"
        )
    start, end = span
    if text.strip() in "\n".join(lines[start + 1 : end]):
        return lines
    stop = end
    while stop > start + 1 and not lines[stop - 1].strip():
        stop -= 1
    tail = [""] if end < len(lines) else []
    return lines[:stop] + ["", *text.split("\n"), *tail] + lines[end:]


def _add_default(lines: list[str], name: str, text: str) -> list[str]:
    """Insert `## {name}` and *text* at the template position unless the heading exists."""
    if _section_span(lines, name) is not None:
        return lines
    later = SECTION_ORDER[SECTION_ORDER.index(name) + 1 :]
    index = next(
        (
            i
            for i, line in enumerate(lines)
            if line.startswith("## ") and line[3:].strip() in later
        ),
        None,
    )
    section = [f"## {name}", *text.split("\n"), ""]
    if index is None:
        while lines and not lines[-1].strip():
            lines = lines[:-1]
        return [*lines, "", *section[:-1]]
    return lines[:index] + section + lines[index:]


def expand_blocks(
    blocks: list[Block], shared: dict[str, str], defaults: dict[str, str]
) -> list[Block]:
    """New blocks with the shared texts appended and the missing default sections added."""
    expanded: list[Block] = []
    for block in blocks:
        lines = block.body.rstrip("\n").split("\n")
        for name in SHARED_SECTIONS:
            if name in shared:
                lines = _add_shared(block, lines, name, shared[name])
        for name in SECTION_ORDER:
            if name in defaults:
                lines = _add_default(lines, name, defaults[name])
        expanded.append(Block(block.seq, block.path, "\n".join(lines) + "\n"))
    return expanded


def load_blocks(text: str) -> list[Block]:
    """Parse the spec and expand its shared and default texts into every block."""
    spec = parse_spec_parts(text)
    return expand_blocks(spec.blocks, spec.shared, spec.defaults)


def validate_blocks(blocks: list[Block], rows: list[str]) -> list[str]:
    """Check each block against the Plan rows; return the paths of rows without a block."""
    seen: set[str] = set()
    for block in blocks:
        if block.seq in seen:
            raise gw.GenerationError(f"duplicate seq {block.seq}")
        seen.add(block.seq)
        index = int(block.seq)
        if not 1 <= index <= len(rows):
            raise gw.GenerationError(
                f"unknown seq {block.seq}: the Plan has {len(rows)} rows"
            )
        if rows[index - 1] != block.path:
            raise gw.GenerationError(
                f"seq {block.seq} is {rows[index - 1]} in the Plan, not {block.path}"
            )
    return [path for i, path in enumerate(rows, 1) if f"{i:02d}" not in seen]


def render_document(
    block: Block,
    plan_path: str,
    issue: str,
    timestamp: str,
    release: str | None = None,
) -> str:
    """Rewrite the four Traceability bullets; the rest of the body is unchanged.

    `Related target files` lists the block's target and then each path of its
    `### Companion test files` section, in section order.
    """
    companions = extract_companion_files(block.body)
    related = ", ".join(f"`{path}`" for path in [block.path, *companions])
    values = {
        "Source plan": plan_path,
        "Source issue": issue,
        "Generated at": timestamp,
        "Related target files": related,
    }
    text = _with_release_unit(block, release)
    for label, value in values.items():
        pattern = re.compile(rf"^- \*\*{re.escape(label)}\*\*:.*$", re.MULTILINE)
        if len(pattern.findall(text)) != 1:
            raise gw.GenerationError(
                f"block {block.seq} must hold exactly one '- **{label}**:' line"
            )
        line = f"- **{label}**: {value}"
        text = pattern.sub(lambda _m: line, text)
    return text


_RELEASE_LINE_RE = re.compile(r"^\*\*Release unit\*\*:.*$", re.MULTILINE)


def _with_release_unit(block: Block, release: str | None) -> str:
    """The block body with its `**Release unit**` line set to *release* (if any)."""
    if release is None:
        return block.body
    if len(_RELEASE_LINE_RE.findall(block.body)) != 1:
        raise gw.GenerationError(
            f"block {block.seq} must hold exactly one '**Release unit**:' line "
            f"to write unit {release}"
        )
    return _RELEASE_LINE_RE.sub(lambda _m: f"**Release unit**: {release}", block.body)


def _release_context(
    plan_text: str,
) -> tuple[dict[str, list[int]], dict[str, list[int]]]:
    """The Plan's units and phase citations; citations are read only with units."""
    units = parse_release_units(plan_text)
    if not units:
        return {}, {}
    try:
        return units, parse_phase_citations(plan_text)
    except SystemExit as exc:
        raise gw.GenerationError(str(exc)) from exc


def _block_release_unit(
    block: Block, units: dict[str, list[int]], cited: dict[str, list[int]]
) -> str | None:
    """The unit name to write into the block, or `None` when the line stays."""
    if not units:
        return None
    phases = cited.get(block.path, [])
    allowed = [name for name, unit in units.items() if set(phases) & set(unit)]
    named = release_unit(block.body)
    where = f"block {block.seq} {block.path}"
    if named is not None:
        if named not in units:
            raise gw.GenerationError(f"{where} names unit {named}, not declared")
        if named not in allowed:
            raise gw.GenerationError(
                f"{where} names unit {named} (Phases {units[named]}), "
                f"but the Plan cites the row in {phases}"
            )
        return None
    if len(allowed) > 1:
        raise gw.GenerationError(
            f"{where} is cited in the phases of several units: name one of "
            f"{', '.join(allowed)}"
        )
    return allowed[0] if allowed else None


def _release_values(plan_text: str, blocks: list[Block]) -> list[str | None]:
    """One unit name (or `None`) per block; a contradicting block is refused here."""
    units, cited = _release_context(plan_text)
    return [_block_release_unit(b, units, cited) for b in blocks]


def _output_paths(blocks: list[Block], root: Path, timestamp: str) -> list[Path]:
    return [
        root
        / "implementations"
        / gw.implementation_procedure_output_path(timestamp, b.seq, b.path).name
        for b in blocks
    ]


def _run_checks(root: Path, paths: list[Path]) -> int:
    failed = 0
    for path in paths:
        rel = path.relative_to(root).as_posix()
        for tool in _CHECKERS:
            args = ("--file", rel) if tool == _CHECKERS[0] else (rel,)
            code, out, err = run_checker(root, tool, *args)
            print(f"{path.name} | {tool} | exit {code}: {(out + err).strip()}")
            failed += code != 0
    return 1 if failed else 0


def _generate(spec: Path, plan: Path, root: Path, dry_run: bool) -> int:
    plan_text = plan.read_text(encoding="utf-8")
    blocks = load_blocks(spec.read_text(encoding="utf-8"))
    missing = validate_blocks(blocks, gw.extract_target_file_rows(plan_text))
    releases = _release_values(plan_text, blocks)
    issue = source_issue(plan_text)
    if issue is None:
        raise gw.GenerationError(f"{plan} has no usable Source issue")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    timestamp = gw.find_or_record_pass_timestamp(plan, stamp, True)
    paths = _output_paths(blocks, root, timestamp)
    for path in paths:
        existing = gw.check_collision(path)
        if existing is not None:
            raise gw.GenerationError(f"output already exists: {existing}")
    plan_rel = plan.resolve().relative_to(root.resolve()).as_posix()
    documents = [
        render_document(b, plan_rel, issue, timestamp, release)
        for b, release in zip(blocks, releases)
    ]
    for row_path in missing:
        print(f"note: no block for {row_path} (a companion row has no document)")
    if dry_run:
        for path in paths:
            print(f"would create {path}")
        return 0
    gw.find_or_record_pass_timestamp(plan, stamp, False)
    for path, document in zip(paths, documents):
        atomic_write_text(path, document)
        print(f"created: {path}")
    return _run_checks(root, paths)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Write the procedures of a Plan from one spec file."
    )
    parser.add_argument("spec", type=Path, help="Markdown spec of procedure blocks")
    parser.add_argument("--plan", type=Path, required=True, help="plans/<plan>.md")
    parser.add_argument("--root", type=Path, default=ROOT_DIR, help="Repository root")
    add_dry_run_argument(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    for label, path in (("spec", args.spec), ("plan", args.plan)):
        if not path.is_file():
            print(f"error: {label} is not a file: {path}", file=sys.stderr)
            return 2
    try:
        return _generate(args.spec, args.plan, args.root, args.dry_run)
    except (gw.GenerationError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
