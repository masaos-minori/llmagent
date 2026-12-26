#!/usr/bin/env python3
"""tools/check_workitem_structure.py — Verify work-item documents contain every
required `## ` section from their canonical template.

Read-only checker over `issues/`, `plans/`, and `implementations/` (optionally
including each directory's `done/` subdirectory). For each document, extracts
the `## ` heading set from the matching canonical template's fenced
` ```markdown ` block (`templates/issue.md`, `templates/plan.md`,
`templates/implementation-procedure.md`) and reports any required heading
missing from the document itself. Unknown and Risk companion
documents use their own templates (`tools/_workitem_companion_kinds.py`).

This complements `check_workitem_traceability.py` (which validates the
content of an existing `## Traceability` section) by validating that a
document has every required section in the first place — a document missing
`## Implementation Target Files` or `## Traceability` entirely was previously
only caught by manually reading it end-to-end, as happened once in a live
`plan-to-implementation-procedure` run against a non-conforming Plan.

For a Plan, it also validates the optional release-unit declaration: a
`### Release units` block inside `## Implementation steps` whose entries read
`**Unit**: {name} | **Phases**: {N, N} | **Reason**: {text}` with every field
non-empty and every phase number a top-level numbered step of that section. A Plan
without the block is unaffected. A block that is an `N/A: ...` line is accepted unless its
text says phases land together or in the same commit: phases that cannot be validated alone
are a release unit and must be declared as one.

For an issue, plan, or procedure, it additionally reports document lines kept
verbatim from the canonical templates' scaffolds as `template-leftover`
findings — unfilled scaffold text that survived into a real document. Issues
keep `templates/issue.md` lines (the title line, placeholder bullets, and
instruction lines); plans report whole-value `{...}` Traceability fields,
all-empty table rows, and verbatim bracket-wrapped lines of
`templates/plan.md`; procedures report the first two. The rules live in
`tools/_workitem_leftover_rules.py` and read the templates at run time;
braces in the document's own content are not reported. A non-archived issue
is also checked for `first-line-not-heading`, `generated-at-invalid` (its
Traceability `Generated at` is a timestamp equal to the filename timestamp),
and `filename-slug` (its filename slug must match the shared rule in
`tools/_workitem_slug_rules.py`);
issues under `done/` predate the format and are not checked for them.

Never writes, renames, moves, or deletes anything under `issues/`, `plans/`,
or `implementations/`.

Usage:
    python tools/check_workitem_structure.py
    python tools/check_workitem_structure.py --kind plan
    python tools/check_workitem_structure.py --include-done
    python tools/check_workitem_structure.py --format json
    python tools/check_workitem_structure.py --file plans/20260908-073509_plan.md
    python tools/check_workitem_structure.py --file issues/a.md issues/b.md

`--file` checks the given documents (kind inferred from the top-level directory)
and ignores `--kind`/`--include-done`, so a repository-wide scan's legacy-template
findings never block a check of the documents a workflow step just produced.

`--archived-status [--baseline PATH]` checks a different property: no procedure under
`implementations/done/` keeps an unfinished (`Pending`, `In Progress`, `Blocked`)
Execution Status row, and no archived procedure or plan holds a Status value outside
the vocabulary. A procedure that was not implemented is archived with
`close-implementation --superseded --reason`, which marks its rows `Superseded`. A
Plan under `plans/done/` whose listed procedures are all archived likewise keeps no
unfinished step or work item row. The
archives predate these rules, so the paths that already violated them are listed in
`tools/check_archived_status_baseline.txt` (unfinished rows) and
`tools/check_status_value_baseline.txt` (vocabulary values) and are not reported.

Exit code: 0 when no finding is reported; 1 otherwise.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import orjson

ROOT_DIR = Path(__file__).resolve().parent.parent

if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT_DIR))

from tools._workitem_archived_check import (
    find_archived_status_findings as _archived_status_findings,
)
from tools._workitem_archived_check import (
    find_archived_status_value_findings as _archived_status_value_findings,
)
from tools._workitem_archived_check import (
    load_archived_status_baseline,
)
from tools._workitem_citation_check import find_plan_citation_findings
from tools._workitem_companion_kinds import COMPANION_TEMPLATES, companion_kind
from tools._workitem_leftover_rules import (
    find_issue_header_findings,
    find_issue_leftover_findings,
    find_plan_leftover_findings,
    find_procedure_leftover_findings,
    issue_template_leftover_lines,
    plan_bracket_lines,
)
from tools._workitem_release_unit_check import (
    find_release_unit_findings as _release_unit_findings,
)
from tools._workitem_route import find_route_findings
from tools._workitem_slug_rules import find_filename_slug_findings
from tools._workitem_status_check import find_status_value_findings

ARCHIVED_STATUS_BASELINE = ROOT_DIR / "tools" / "check_archived_status_baseline.txt"
STATUS_VALUE_BASELINE = ROOT_DIR / "tools" / "check_status_value_baseline.txt"

_FENCE_RE = re.compile(r"```markdown\n(.*?)\n```", re.DOTALL)
_HEADING_RE = re.compile(r"(?mi)^## (.+?)\s*$")
# (kind, template path relative to ROOT_DIR, work-item directory relative to ROOT_DIR)
_WORK_ITEM_KINDS: tuple[tuple[str, str, str], ...] = (
    ("issue", "templates/issue.md", "issues"),
    ("plan", "templates/plan.md", "plans"),
    ("implementation", "templates/implementation-procedure.md", "implementations"),
)

_DIR_TO_KIND: dict[str, str] = {
    dir_rel_path: kind for kind, _template_rel_path, dir_rel_path in _WORK_ITEM_KINDS
}


@dataclass
class TemplateSpec:
    """Required `## ` headings for one work-item kind, from its canonical template."""

    kind: str
    required_headings: tuple[str, ...]


def _extract_template_headings(template_path: Path) -> tuple[str, ...]:
    """Return the ordered `## ` heading set from a template's fenced example block.

    Each of the three templates this tool checks defines its canonical output
    structure inside a single ` ```markdown ` fenced block — headings outside
    that fence belong to the template document's own explanatory prose, not
    to the contract this tool enforces.
    """
    text = template_path.read_text(encoding="utf-8")
    fence_match = _FENCE_RE.search(text)
    if fence_match is None:
        return ()
    fenced_body = fence_match.group(1)
    return tuple(dict.fromkeys(_HEADING_RE.findall(fenced_body)))


def load_template_specs() -> dict[str, TemplateSpec]:
    specs: dict[str, TemplateSpec] = {}
    templates = {k: t for k, t, _dir in _WORK_ITEM_KINDS} | COMPANION_TEMPLATES
    for kind, template_rel_path in templates.items():
        headings = _extract_template_headings(ROOT_DIR / template_rel_path)
        specs[kind] = TemplateSpec(kind=kind, required_headings=headings)
    return specs


def discover_documents(kinds: set[str], include_done: bool) -> list[tuple[str, Path]]:
    """Return (kind, path) pairs for every target document to check."""
    documents: list[tuple[str, Path]] = []
    wanted = kinds | ({"issue"} if kinds & COMPANION_TEMPLATES.keys() else set())
    for kind, _template_rel_path, dir_rel_path in _WORK_ITEM_KINDS:
        if kind not in wanted:
            continue
        dir_candidates = [ROOT_DIR / dir_rel_path]
        if include_done:
            dir_candidates.append(ROOT_DIR / dir_rel_path / "done")
        for dir_path in dir_candidates:
            if not dir_path.is_dir():
                continue
            for md_path in sorted(dir_path.glob("*.md")):
                doc_kind = companion_kind(md_path.relative_to(ROOT_DIR)) or kind
                if doc_kind in kinds:
                    documents.append((doc_kind, md_path))
    return documents


def find_missing_sections(doc_path: Path, spec: TemplateSpec) -> list[dict[str, str]]:
    text = doc_path.read_text(encoding="utf-8")
    # Compare case-insensitively. `_HEADING_RE` matches headings regardless of
    # case, but the captured groups retain their original casing, so a plain
    # set-membership test would falsely report a section as missing whenever a
    # document (or a sibling template) uses different casing than the canonical
    # one. Lowercasing both sides keeps detection robust to such casing
    # differences instead of erroring on them.
    doc_headings = {h.lower() for h in _HEADING_RE.findall(text)}
    rel_path = doc_path.relative_to(ROOT_DIR).as_posix()
    return [
        {
            "category": "missing-section",
            "file": rel_path,
            "detail": f"missing required section: ## {required}",
        }
        for required in spec.required_headings
        if required.lower() not in doc_headings
    ]


def find_release_unit_findings(doc_path: Path) -> list[dict[str, str]]:
    """Validate a Plan's optional `### Release units` declaration (REQ-004)."""
    return _release_unit_findings(doc_path, ROOT_DIR)


def find_archived_status_value_findings(
    value_dirs: tuple[Path, ...] | None = None,
    value_baseline: set[str] | None = None,
) -> list[dict[str, str]]:
    """Archived procedures and plans holding an out-of-vocabulary Status value."""
    return _archived_status_value_findings(
        ROOT_DIR, STATUS_VALUE_BASELINE, value_dirs, value_baseline
    )


def find_archived_status_findings(
    baseline: set[str] | None = None,
    done_dir: Path | None = None,
    value_dirs: tuple[Path, ...] | None = None,
    value_baseline: set[str] | None = None,
    only: set[str] | None = None,
) -> list[dict[str, str]]:
    """Archived unfinished rows and out-of-vocabulary Status values (see the module)."""
    return _archived_status_findings(
        ROOT_DIR,
        ARCHIVED_STATUS_BASELINE,
        STATUS_VALUE_BASELINE,
        baseline,
        done_dir,
        value_dirs,
        value_baseline,
        only,
    )


def _repo_relative(path: Path) -> str:
    resolved = (ROOT_DIR / path).resolve()
    if resolved.is_relative_to(ROOT_DIR):
        return resolved.relative_to(ROOT_DIR).as_posix()
    return resolved.as_posix()


def infer_kind(doc_path: Path) -> str | None:
    """Infer a document's work-item kind from its top-level directory.

    Accepts both `<dir>/<file>.md` and `<dir>/done/<file>.md` layouts. Returns
    `None` when the path is not under `issues/`, `plans/`, or
    `implementations/` — the caller reports this as an argument error rather
    than guessing.
    """
    rel_path = doc_path.resolve().relative_to(ROOT_DIR)
    parts = rel_path.parts
    if not parts:
        return None
    return companion_kind(rel_path) or _DIR_TO_KIND.get(parts[0])


def _is_archived(doc_path: Path) -> bool:
    """True for a `<dir>/done/` document: the archived-status rules judge those."""
    parts = doc_path.resolve().relative_to(ROOT_DIR).parts
    return len(parts) >= 2 and parts[1] == "done"


def _status_value_findings(doc_path: Path) -> list[dict[str, str]]:
    """Active-document Status value rule for a plan or procedure document."""
    rel_path = doc_path.relative_to(ROOT_DIR).as_posix()
    return find_status_value_findings(doc_path.read_text(encoding="utf-8"), rel_path)


def collect_single_file_findings(doc_path: Path) -> list[dict[str, str]]:
    doc_path = doc_path.resolve()
    kind = infer_kind(doc_path)
    if kind is None:
        rel_path = doc_path.relative_to(ROOT_DIR).as_posix()
        return [
            {
                "category": "unknown-kind",
                "file": rel_path,
                "detail": (
                    "path is not under issues/, plans/, or implementations/ "
                    "— cannot infer which template to check against"
                ),
            }
        ]
    spec = load_template_specs()[kind]
    if not spec.required_headings:
        return []
    findings = find_missing_sections(doc_path, spec)
    if kind == "plan":
        findings.extend(find_release_unit_findings(doc_path))
    if kind == "issue":
        findings.extend(find_issue_leftover_findings(doc_path, ROOT_DIR))
        if not _is_archived(doc_path):
            findings.extend(find_issue_header_findings(doc_path, ROOT_DIR))
            findings.extend(find_filename_slug_findings(doc_path, ROOT_DIR))
    if kind in ("plan", "implementation") and not _is_archived(doc_path):
        findings.extend(_status_value_findings(doc_path))
        if kind == "plan":
            findings.extend(find_plan_leftover_findings(doc_path, ROOT_DIR))
            findings.extend(find_plan_citation_findings(doc_path, ROOT_DIR))
            findings.extend(find_route_findings(doc_path, ROOT_DIR))
        else:
            findings.extend(find_procedure_leftover_findings(doc_path, ROOT_DIR))
    return findings


def collect_findings(kinds: set[str], include_done: bool) -> list[dict[str, str]]:
    specs = load_template_specs()
    issue_rule = issue_template_leftover_lines(ROOT_DIR / "templates" / "issue.md")
    plan_brackets = plan_bracket_lines(ROOT_DIR / "templates" / "plan.md")
    findings: list[dict[str, str]] = []
    for kind, doc_path in discover_documents(kinds, include_done):
        spec = specs[kind]
        if not spec.required_headings:
            continue
        findings.extend(find_missing_sections(doc_path, spec))
        if kind == "plan":
            findings.extend(find_release_unit_findings(doc_path))
        if kind == "issue":
            findings.extend(
                find_issue_leftover_findings(doc_path, ROOT_DIR, issue_rule)
            )
            if not _is_archived(doc_path):
                findings.extend(find_issue_header_findings(doc_path, ROOT_DIR))
                findings.extend(find_filename_slug_findings(doc_path, ROOT_DIR))
        if kind in ("plan", "implementation") and not _is_archived(doc_path):
            findings.extend(_status_value_findings(doc_path))
            if kind == "plan":
                findings.extend(
                    find_plan_leftover_findings(doc_path, ROOT_DIR, plan_brackets)
                )
                findings.extend(find_plan_citation_findings(doc_path, ROOT_DIR))
                findings.extend(find_route_findings(doc_path, ROOT_DIR))
            else:
                findings.extend(find_procedure_leftover_findings(doc_path, ROOT_DIR))
    return findings


def render_text(findings: list[dict[str, str]]) -> str:
    if not findings:
        return "No findings.\n"
    lines: list[str] = []
    by_file: dict[str, list[dict[str, str]]] = {}
    for finding in findings:
        by_file.setdefault(finding["file"], []).append(finding)
    for file_path, file_findings in by_file.items():
        lines.append(f"{file_path} ({len(file_findings)} finding(s))")
        for finding in file_findings:
            lines.append(f"  {finding['detail']}")
    lines.append(f"\n{len(findings)} finding(s) total.")
    return "\n".join(lines) + "\n"


def render_json(findings: list[dict[str, str]]) -> str:
    return orjson.dumps(
        findings, option=orjson.OPT_INDENT_2 | orjson.OPT_SORT_KEYS
    ).decode()


def render_csv(findings: list[dict[str, str]]) -> str:
    import io

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["category", "file", "detail"])
    writer.writeheader()
    writer.writerows(findings)
    return buffer.getvalue()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only check that issues/, plans/, and implementations/ "
            "documents contain every '## ' section required by their "
            "canonical template (templates/issue.md, templates/plan.md, "
            "templates/implementation-procedure.md). For a Plan it also validates "
            "the optional '### Release units' declaration; for an issue it also "
            "reports lines kept verbatim from the issue template's scaffold and "
            "the 'filename-slug' finding for an active issue whose filename slug "
            "is outside the shared rule."
        )
    )
    parser.add_argument(
        "--file",
        type=Path,
        nargs="+",
        default=None,
        help=(
            "Check exactly these documents instead of scanning a directory; "
            "each kind is inferred from its path. Ignores --kind/--include-done."
        ),
    )
    parser.add_argument(
        "--kind",
        choices=["issue", "plan", "implementation", *COMPANION_TEMPLATES],
        action="append",
        dest="kinds",
        help="Restrict the check to one kind (repeatable; default: all kinds)",
    )
    parser.add_argument(
        "--include-done",
        action="store_true",
        help="Also check each kind's done/ subdirectory (default: skipped, since "
        "documents already archived predate later template revisions)",
    )
    parser.add_argument(
        "--archived-status",
        action="store_true",
        help="Check that no procedure under implementations/done/ has an unfinished "
        "Execution Status row and no archived procedure or plan holds a Status value "
        "outside the vocabulary (paths in the two baseline files are skipped); ignores "
        "the other selection options except --file, which limits it to the named files",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=None,
        help="Baseline file for --archived-status (default: "
        "tools/check_archived_status_baseline.txt)",
    )
    parser.add_argument(
        "--format",
        choices=["json", "csv"],
        default=None,
        help="Machine-readable output format (default: human-readable text)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.archived_status:
        baseline = (
            load_archived_status_baseline(args.baseline)
            if args.baseline is not None
            else None
        )
        only = None if args.file is None else {_repo_relative(p) for p in args.file}
        findings = find_archived_status_findings(baseline, only=only)
    elif args.file is not None:
        findings = [
            finding
            for path in args.file
            for finding in collect_single_file_findings(path)
        ]
    else:
        kinds = set(
            args.kinds or {"issue", "plan", "implementation", *COMPANION_TEMPLATES}
        )
        findings = collect_findings(kinds, args.include_done)

    if args.format == "json":
        print(render_json(findings))
    elif args.format == "csv":
        print(render_csv(findings), end="")
    else:
        print(render_text(findings), end="")

    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
