#!/usr/bin/env python3
"""tools/finalize_procedures.py
Run the procedure acceptance checks for every procedure of a Plan.

For a Plan the tool runs, with each checker's default arguments and unchanged exit
semantics:

- `tools/check_workitem_structure.py --file <procedure>` per procedure;
- `tools/detect_stale_references.py <procedure>` per procedure;
- `tools/check_workitem_traceability.py --plan-coverage <plan>` once;
- `tools/check_workitem_traceability.py --active-only --format json` once, the run of
  the `workitem-traceability` pre-commit hook: only the findings of this Plan's active
  procedures in the categories the hook gates on (`GATING_CATEGORIES`) count, one
  failing row per document; output that cannot be read is one failing row, and it is
  not run with `--include-done`.

Hook audit (hooks that act on `issues/`, `plans/`, `implementations/`):
`workitem-structure` is covered by the per-procedure structure check;
`workitem-traceability` by the run above; `plan-target-overlaps` acts on Plans and is
run by `finalize_plan.py --stage post-freeze`; `archived-procedure-status` acts on
archived documents only; `metadata-field-policy` is warning-only; `docs-consistency`
scans `docs/` only; `gates-hook-parity` excludes these directories.

Every check runs even after a failure. Only failing rows are printed
(`document | tool | exit N | first finding`), followed by the full output of each
failing check. When everything passes, exactly one `OK:` line is printed.

Each `symbol_missing` stale finding is classified:

- `created here`: the document itself defines the name (an assignment or
  annotation in backticks, a `def`/`class`, or a creating verb with a noun such as
  function, constant, or field); suggested action: add `(new)`;
- `not a code symbol`: every occurrence is attribute access, a quoted literal, or
  the value of `key=name`; suggested action: remove the backticks;
- `ambiguous`: anything else; reported with the exact `mark_procedure_new_symbols.py mark
  <doc> --symbols <names>` command for the document, never edited.

The tool is read-only unless `--apply` is given. `--apply` performs only the
unambiguous actions through `tools/_atomic_write.py`, then re-runs the checks for
the changed documents; `--dry-run` prints the diff and writes nothing.

Usage:
    python tools/finalize_procedures.py plans/<plan>.md [--apply] [--dry-run]
        [--include-done] [--root DIR]

Exit codes: 0 every check passes; 1 a check fails or the Plan has no procedures;
2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run
from tools._inprocess_checks import run_checker
from tools._workitem_fields import source_plan
from tools.mark_procedure_new_symbols import mark_names

ROOT_DIR = Path(__file__).resolve().parent.parent

CREATED = "created here"
NOT_SYMBOL = "not a code symbol"
AMBIGUOUS = "ambiguous"
ACTIONS = {
    CREATED: "add (new)",
    NOT_SYMBOL: "remove backticks",
    AMBIGUOUS: "report only",
}

# Mirrors the `gating_categories` literal in `main` of
# tools/check_workitem_traceability.py; a test compares the two.
GATING_CATEGORIES = ("missing-source-file", "target-file-mismatch")

_MISSING_RE = re.compile(r"Symbol '([A-Za-z_][A-Za-z0-9_]*)' not found in source")
_SPAN_RE = re.compile(r"`([^`\n]+)`")
_CREATE_VERB_RE = re.compile(
    r"\b(create|creates|add|adds|define|defines|introduce)", re.I
)
_CREATE_NOUN_RE = re.compile(
    r"\b(function|constant|field|parameter|method|dataclass|class)\b", re.I
)
_IMPL_START_RE = re.compile(r"^## Implementation\s*$", re.MULTILINE)
_IMPL_END_RE = re.compile(r"^## Compatibility considerations", re.MULTILINE)


@dataclass(frozen=True)
class CheckResult:
    tool: str
    target: str
    exit_code: int
    output: str

    @property
    def failed(self) -> bool:
        return self.exit_code != 0

    @property
    def first_line(self) -> str:
        lines = [line for line in self.output.splitlines() if line.strip()]
        return lines[0] if lines else ""


def run_check(root: Path, tool: str, *args: str) -> CheckResult:
    """Run one checker with its default arguments and return its exit code."""
    code, out, err = run_checker(root, tool, *args)
    return CheckResult(tool, args[-1] if args else "", code, (out + err).strip())


def find_procedures(plan: Path, root: Path, include_done: bool) -> list[Path]:
    """Procedures whose `Source plan` has the Plan's base name, in `seq` order."""
    directories = [root / "implementations"]
    if include_done:
        directories.append(root / "implementations" / "done")
    found: list[Path] = []
    for directory in directories:
        for path in sorted(directory.glob("*.md")):
            source = source_plan(path.read_text(encoding="utf-8"))
            if source and Path(source).name == plan.name:
                found.append(path)
    return sorted(found, key=lambda p: p.name)


def parse_missing_symbols(output: str) -> tuple[list[str], list[str]]:
    """Split stale output into symbol names and other mismatch lines."""
    names: list[str] = []
    others: list[str] = []
    for line in output.splitlines():
        match = _MISSING_RE.search(line)
        if match:
            if match.group(1) not in names:
                names.append(match.group(1))
        elif line.lstrip().startswith("- "):
            others.append(line.strip())
    return names, others


def _implementation_scope(text: str) -> str:
    start = _IMPL_START_RE.search(text)
    if start is None:
        return text
    end = _IMPL_END_RE.search(text, start.end())
    return text[start.start() : end.start() if end else len(text)]


def _classify_span(span: str, line: str, name: str) -> str:
    """Return `created`, `not`, or `neutral` for one backticked span holding *name*."""
    word = re.escape(name)
    if re.search(rf"[\w)\]]\.{word}\b", span):
        return "not"
    if re.search(rf"[\"'][^\"']*\b{word}\b[^\"']*[\"']", span):
        return "not"
    if re.search(rf"[\w-]+=\s*{word}\b", span):
        return "not"
    if re.match(rf"\s*{word}\s*(=(?!=)|:)\s*\S", span):
        return "created"
    if re.search(rf"\b(def|class)\s+{word}\b", line):
        return "created"
    has_verb = bool(_CREATE_VERB_RE.search(line))
    plain = span == name or span.startswith(name + "(")
    if has_verb and plain and _CREATE_NOUN_RE.search(line):
        return "created"
    if has_verb and re.match(rf"\s*\w+\(.*\b{word}\b.*\)", span):
        return "created"
    return "neutral"


def classify_symbol(text: str, name: str) -> str:
    """Classify a missing symbol name from the document's Implementation section."""
    word = re.escape(name)
    counts = {"created": 0, "not": 0, "neutral": 0}
    for line in _implementation_scope(text).splitlines():
        for match in _SPAN_RE.finditer(line):
            if re.search(rf"\b{word}\b", match.group(1)):
                counts[_classify_span(match.group(1), line, name)] += 1
    if counts["created"] and not counts["not"]:
        return CREATED
    if counts["not"] and not counts["created"] and not counts["neutral"]:
        return NOT_SYMBOL
    return AMBIGUOUS


def apply_actions(text: str, classes: dict[str, str]) -> str:
    """Apply the unambiguous actions: `(new)` markers and un-backticking."""
    created = [name for name, kind in classes.items() if kind == CREATED]
    if created:
        text, _ = mark_names(text, created)
    for name, kind in classes.items():
        if kind == NOT_SYMBOL:
            text = re.sub(rf"`{re.escape(name)}`( ?\(new\))?", name, text)
    return text


def plan_row_count(plan_text: str) -> int:
    """Number of rows of the Plan's `Implementation Target Files` table."""
    in_section = False
    rows = 0
    skipped = 0
    for line in plan_text.splitlines():
        if line.startswith("## "):
            in_section = line.strip() == "## Implementation Target Files"
            continue
        if in_section and line.startswith("|"):
            skipped += 1
            if skipped > 2 and line.strip("| ").strip():
                rows += 1
    return rows


def _checks_for(root: Path, doc: Path) -> list[CheckResult]:
    rel = doc.relative_to(root).as_posix()
    return [
        run_check(root, "check_workitem_structure.py", "--file", rel),
        run_check(root, "detect_stale_references.py", rel),
    ]


def _print_failures(doc: str, results: list[CheckResult]) -> int:
    failing = [r for r in results if r.failed]
    for result in failing:
        print(f"{doc} | {result.tool} | exit {result.exit_code} | {result.first_line}")
        for line in result.output.splitlines()[1:]:
            print(f"    {line}")
    return len(failing)


def _classify_document(doc: Path, stale: CheckResult, root: Path) -> dict[str, str]:
    names, _ = parse_missing_symbols(stale.output)
    text = doc.read_text(encoding="utf-8")
    classes = {name: classify_symbol(text, name) for name in names}
    for name, kind in classes.items():
        print(f"{doc.name}: {name} -> {kind}; suggested: {ACTIONS[kind]}")
    ambiguous = [name for name, kind in classes.items() if kind == AMBIGUOUS]
    if ambiguous:
        rel = doc.relative_to(root).as_posix()
        print(
            "uv run python tools/mark_procedure_new_symbols.py mark "
            f"{rel} --symbols {','.join(ambiguous)}"
        )
    return classes


def _apply_document(doc: Path, classes: dict[str, str], dry_run: bool) -> bool:
    """Apply the unambiguous actions; return True when the file was rewritten."""
    old = doc.read_text(encoding="utf-8")
    new = apply_actions(old, classes)
    if new == old:
        return False
    if dry_run:
        print_dry_run(doc, old, new)
        return False
    atomic_write_text(doc, new)
    print(f"{doc.name}: applied; re-running checks")
    return True


_GENERATION_PREFIX_RE = re.compile(r"(\d{8}-\d{6})_")


def _release_unit_results(
    plan: Path, root: Path, procedures: list[Path]
) -> list[CheckResult]:
    """Run the coverage and release-unit dry run once per generation prefix."""
    prefixes = sorted(
        {
            m.group(1)
            for doc in procedures
            if (m := _GENERATION_PREFIX_RE.match(doc.name))
        }
    )
    return [
        run_check(
            root, "append_plan_work_items.py", prefix, plan.as_posix(), "--dry-run"
        )
        for prefix in prefixes
    ]


def _report_traceability(root: Path, procedures: list[Path]) -> int:
    """Run the hook's traceability check; return the number of failing rows printed."""
    tool = "check_workitem_traceability.py"
    result = run_check(root, tool, "--active-only", "--format", "json")
    try:
        findings = json.loads(result.output)
    except ValueError:
        findings = None
    if result.exit_code not in (0, 1) or not isinstance(findings, list):
        unreadable = CheckResult(tool, result.target, 1, result.output)
        return _print_failures(tool, [unreadable])
    failed = 0
    for doc in procedures:
        rel = doc.relative_to(root).as_posix()
        lines = [
            f"{f.get('category')}: {f.get('detail')}"
            for f in findings
            if isinstance(f, dict)
            and f.get("file") == rel
            and f.get("category") in GATING_CATEGORIES
        ]
        if lines:
            row = CheckResult(tool, rel, 1, "\n".join(lines))
            failed += _print_failures(doc.name, [row])
    return failed


def run(plan: Path, root: Path, apply: bool, dry_run: bool, include_done: bool) -> int:
    procedures = find_procedures(plan, root, include_done)
    if not procedures:
        print(f"no procedures found for {plan}")
        return 1
    failures = 0
    for doc in procedures:
        results = _checks_for(root, doc)
        if results[1].failed:
            classes = _classify_document(doc, results[1], root)
            if apply and classes and _apply_document(doc, classes, dry_run):
                results = _checks_for(root, doc)
        failures += _print_failures(doc.name, results)
    if not include_done:
        failures += _print_failures(
            plan.name, _release_unit_results(plan, root, procedures)
        )
        failures += _report_traceability(root, procedures)
    coverage = run_check(
        root, "check_workitem_traceability.py", "--plan-coverage", plan.as_posix()
    )
    failures += _print_failures(plan.name, [coverage])
    if failures:
        return 1
    rows = plan_row_count(plan.read_text(encoding="utf-8"))
    print(
        f"OK: {len(procedures)} procedure(s) checked, {rows} Plan row(s), "
        f"coverage exit {coverage.exit_code}"
    )
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the procedure acceptance checks for a Plan."
    )
    parser.add_argument("plan", type=Path, help="plans/<plan>.md")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply only the unambiguous classification actions (default: read-only)",
    )
    parser.add_argument(
        "--include-done",
        action="store_true",
        help="Also run the per-document checks on implementations/done/",
    )
    parser.add_argument("--root", type=Path, default=ROOT_DIR, help="Repository root")
    add_dry_run_argument(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if not args.plan.is_file():
        print(f"error: not a file: {args.plan}", file=sys.stderr)
        return 2
    return run(args.plan, args.root, args.apply, args.dry_run, args.include_done)


if __name__ == "__main__":
    sys.exit(main())
