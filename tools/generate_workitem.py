#!/usr/bin/env python3
"""tools/generate_workitem.py — Scaffold issue/plan/implementation-procedure/
unknowns/risks files.

Generates a correctly-named, correctly-structured skeleton file for one of the
five work-item document kinds (`issues/*.md`, `plans/*.md`,
`implementations/*.md`, `issues/{timestamp}_unknowns.md`,
`issues/{timestamp}_risks.md`) by extracting the canonical fenced skeleton from
the corresponding template file (`templates/issue.md`, `templates/plan.md`,
`templates/implementation-procedure.md`, `templates/unknowns-issue.md`,
`templates/risks-issue.md`) verbatim and writing it to a computed output path.
The skeleton holds placeholder text, except that a procedure's Traceability lines that the
source Plan and the arguments determine are filled (`fill_traceability`). This tool never
invents substantive field content, and never modifies the template files it reads from.

Refuses to overwrite an existing file: if the computed output path already
exists in the target directory or its `done/` counterpart, the tool exits
non-zero without writing (no auto-increment, no overwrite) — per
`skills/issue-to-plan/workflow.md` Step 6, a collision on `unknowns`/`risks`
output is the caller's signal to retry with the next zero-padded sequence
(`{timestamp}_01_unknowns.md`, ...), not a tool failure.

Timestamp sharing (`--kind implementation-procedure` only): per
`skills/plan-to-implementation-procedure/workflow.md` Step 3, every document
generated for one Plan's `Implementation Target Files` table must share a
single timestamp across the whole pass, so filenames sort into the Plan's row
order. This tool has no `--timestamp` flag; instead, the first invocation for
a given `--source-plan` records an HTML-comment marker
(`<!-- tools/generate_workitem.py implementation-procedure-pass timestamp:
{timestamp} -->`) appended to that Plan file, and every subsequent invocation
against the same Plan reads that marker back and reuses its timestamp instead
of generating a new one. This is the one write this tool makes to a file it
does not itself create — the Plan's own content above the marker is never
touched — and it makes the shared timestamp durable across separate tool
invocations, including a resumed session.

Usage:
    python tools/generate_workitem.py --kind issue --id nc020 --title "Fix the thing"
    python tools/generate_workitem.py --kind plan \\
        --source-issue issues/20260901-100000_nc020_fix-the-thing.md
    python tools/generate_workitem.py --kind implementation-procedure \\
        --source-plan plans/20260901-105731_fix-the-thing.md \\
        --target-file-path tools/generate_workitem.py --seq 01
    python tools/generate_workitem.py --kind implementation-procedure \\
        --source-plan plans/20260901-105731_fix-the-thing.md \\
        --target-file-path tools/manage_workitem_stage.py --seq 02
    python tools/generate_workitem.py --kind implementation-procedure \\
        --source-plan plans/20260901-105731_fix-the-thing.md --all-rows
    python tools/generate_workitem.py --kind unknowns
    python tools/generate_workitem.py --kind risks --seq 01
    python tools/generate_workitem.py --kind plan --estimate-tokens \\
        --source-issue issues/20260901-100000_nc020_fix-the-thing.md

Companion test files (`--companion`, implementation-procedure only, with a single
`--target-file-path`): repeat `--companion tests/...` once per test file that the row's
document covers as a companion (`templates/implementation-procedure.md` Notes, "Companion
test files"). The scaffold then names the target under `### Target file`, lists the target
first and every companion in `Related target files`, and adds a `### Companion test files`
block with a `Procedure:` and `Validation:` placeholder per companion. A companion must lie
under `tests/` and differ from the target and from the other companions, or the tool exits
non-zero before writing. Without `--companion` the scaffold is the template skeleton with
only the derivable Traceability lines filled. `--companion` is rejected with `--all-rows`, which never groups rows.

Batch mode (`--all-rows`, implementation-procedure only): generates one
placeholder skeleton per row of the source Plan's own `## Implementation
Target Files` table (per `templates/plan.md`), in row order, with `--seq`
assigned from each row's 1-indexed position — replacing one call per row
with a single invocation. Unlike single-file mode's reject-only collision
handling, a row whose output path already exists is skipped (reported, not
an error) so a batch can be safely re-run after a partial prior pass;
processing continues with the remaining rows.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run
from tools._workitem_fields import field_value, release_units
from tools._workitem_markdown import TARGET_FILES_HEADING, target_rows
from tools._workitem_pass_timestamp import next_free_timestamp
from tools._workitem_plan_scaffold import existing_plan_for_issue, prefill_plan
from tools._workitem_slug_rules import normalize_issue_slug
from tools.append_plan_work_items import parse_phase_citations

REPO_ROOT = Path(__file__).resolve().parent.parent

TEMPLATE_ISSUE = REPO_ROOT / "templates" / "issue.md"
TEMPLATE_PLAN = REPO_ROOT / "templates" / "plan.md"
TEMPLATE_IMPLEMENTATION_PROCEDURE = (
    REPO_ROOT / "templates" / "implementation-procedure.md"
)
TEMPLATE_UNKNOWNS_ISSUE = REPO_ROOT / "templates" / "unknowns-issue.md"
TEMPLATE_RISKS_ISSUE = REPO_ROOT / "templates" / "risks-issue.md"

ISSUES_DIR = REPO_ROOT / "issues"
PLANS_DIR = REPO_ROOT / "plans"
IMPLEMENTATIONS_DIR = REPO_ROOT / "implementations"

_FENCE_OPEN_RE = re.compile(r"^```markdown\s*$")
_FENCE_CLOSE_RE = re.compile(r"^```\s*$")
_NON_PATH_SLUG_RE = re.compile(r"[^A-Za-z0-9_.-]")
_REQUIREMENT_ID_RE = re.compile(r"REQ-\d+")
_TIMESTAMP_PREFIX_RE = re.compile(r"^\d{8}-\d{6}_")
_ISSUE_STEM_RE = re.compile(r"^\d{8}-\d{6}_(?P<id>[a-z0-9]+)_(?P<slug>.+)$")
_ISSUE_ID_RE = re.compile(r"(?=[a-z0-9]*[a-z])[a-z0-9]+")
_PLAN_SLUG_RE = re.compile(r"[a-z0-9_-]+")
_PASS_TIMESTAMP_MARKER_RE = re.compile(
    r"^<!-- tools/generate_workitem\.py implementation-procedure-pass "
    r"timestamp: (\d{8}-\d{6}) -->$"
)
_PASS_TIMESTAMP_MARKER_TEMPLATE = (  # nosec B105 -- HTML comment marker text, not a password/token
    "<!-- tools/generate_workitem.py implementation-procedure-pass "
    "timestamp: {timestamp} -->\n"
)

# Rough character-to-token ratio for the lightweight `--estimate-tokens` pre-flight.
# Not a tokenizer: ~4 characters per token is the common approximation for mixed
# English/Japanese text. Used only to warn before a single oversized write.
_CHARS_PER_TOKEN = 4
DEFAULT_MAX_OUTPUT_TOKENS = 16000


class GenerationError(Exception):
    """Raised when a validation check fails before any file would be written."""


def _require(condition: bool, message: str) -> None:
    """Raise GenerationError(message) unless *condition* is true."""
    if not condition:
        raise GenerationError(message)


def extract_fenced_skeleton(template_path: Path) -> str:
    """Return the text strictly between the first ` ```markdown ` fence and its
    matching closing ` ``` ` marker in *template_path* (fence markers excluded).
    """
    try:
        lines = template_path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise GenerationError(
            f"cannot read template file {template_path}: {exc}"
        ) from exc

    start_index: int | None = None
    for index, line in enumerate(lines):
        if _FENCE_OPEN_RE.match(line):
            start_index = index
            break
    if start_index is None:
        raise GenerationError(f"no ```markdown fence found in {template_path}")

    for index in range(start_index + 1, len(lines)):
        if _FENCE_CLOSE_RE.match(lines[index]):
            return "\n".join(lines[start_index + 1 : index]) + "\n"

    raise GenerationError(f"no closing ``` fence found in {template_path}")


def estimate_tokens(text: str) -> int:
    """Return a rough token estimate for *text* (~4 chars/token).

    Used by `--estimate-tokens` as a low-cost pre-flight. This is a lower bound
    on the final document: the skeleton holds only placeholder structure, so the
    filled document always contains more tokens than this reports.
    """
    return len(text) // _CHARS_PER_TOKEN


def slugify_title(title: str) -> str:
    """Return the Issue filename slug for *title*: `[a-z0-9]` words joined by `-`.

    Lowercased, at most four words, per `skills/issue-creator/SKILL.md`; raises
    GenerationError when the title normalizes to an empty slug.
    """
    slug = normalize_issue_slug(title)
    _require(
        bool(slug),
        f"title {title!r} normalizes to an empty slug: write the title in ASCII so the "
        "filename slug matches [a-z0-9]+(?:[_-][a-z0-9]+){0,3} "
        "(see skills/issue-creator/SKILL.md)",
    )
    return slug


def slugify_target_file_path(target_file_path: str) -> str:
    """Replace `/` and any non-alphanumeric/`_`/`-`/`.` character with `_`."""
    return _NON_PATH_SLUG_RE.sub("_", target_file_path.replace("/", "_"))


def issue_output_path(timestamp: str, issue_id: str, title: str) -> Path:
    """`issues/{timestamp}_{id}_{slug}.md` per `skills/issue-creator/SKILL.md`."""
    return ISSUES_DIR / f"{timestamp}_{issue_id}_{slugify_title(title)}.md"


def slug_from_issue_filename(issue_filename: str) -> str:
    """Return the `{slug}` of an Issue file named `{timestamp}_{id}_{slug}.md`.

    `{id}` never contains `_` (see `skills/issue-creator/SKILL.md`), so the slug is
    everything after the second `_`. A file without that shape (e.g. the
    `{timestamp}_unknowns.md` follow-up files) falls back to everything after the
    leading timestamp. Raises GenerationError when no slug in `[a-z0-9_-]+` results.
    """
    stem = issue_filename.removesuffix(".md")
    match = _ISSUE_STEM_RE.match(stem)
    if match:
        slug = match.group("slug")
    else:
        fallback = _TIMESTAMP_PREFIX_RE.match(stem)
        slug = stem[fallback.end() :] if fallback else stem
    _require(
        bool(_PLAN_SLUG_RE.fullmatch(slug)),
        f"cannot derive a plan slug in [a-z0-9_-]+ from issue filename: {issue_filename}",
    )
    return slug


def plan_name_from_issue_filename(issue_filename: str) -> str:
    """Return the `{id}_{slug}` part of a plan filename for *issue_filename*.

    A plan follows the Issue naming convention `{timestamp}_{id}_{slug}.md`: `{id}` and
    `{slug}` are copied from the Issue filename and only the timestamp is new. A file
    without a real `{id}` (the `{timestamp}_unknowns.md` follow-up files, or a
    zero-padded sequence such as `01` that has no letter) yields the slug alone.
    """
    slug = slug_from_issue_filename(issue_filename)
    match = _ISSUE_STEM_RE.match(issue_filename.removesuffix(".md"))
    if match and _ISSUE_ID_RE.fullmatch(match.group("id")):
        return f"{match.group('id')}_{slug}"
    return slug


def plan_output_path(timestamp: str, name: str, seq: str | None = None) -> Path:
    """`plans/{timestamp}_{id}_{slug}.md` (*name* is `{id}_{slug}`), or
    `plans/{timestamp}_{seq}_{id}_{slug}.md` when a zero-padded sequence is supplied,
    per `templates/plan.md` and `skills/issue-to-plan/workflow.md` Step 5.
    """
    if seq:
        return PLANS_DIR / f"{timestamp}_{seq}_{name}.md"
    return PLANS_DIR / f"{timestamp}_{name}.md"


def implementation_procedure_output_path(
    timestamp: str, seq: str, target_file_path: str
) -> Path:
    """`implementations/{timestamp}_{seq}_{target_file_slug}.md` per
    `skills/plan-to-implementation-procedure/workflow.md` Workflow position.
    """
    target_file_slug = slugify_target_file_path(target_file_path)
    return IMPLEMENTATIONS_DIR / f"{timestamp}_{seq}_{target_file_slug}.md"


def unknowns_output_path(timestamp: str, seq: str | None) -> Path:
    """`issues/{timestamp}_unknowns.md`, or `issues/{timestamp}_{seq}_unknowns.md`
    when a zero-padded sequence is supplied, per
    `skills/issue-to-plan/workflow.md` Step 6.
    """
    if seq:
        return ISSUES_DIR / f"{timestamp}_{seq}_unknowns.md"
    return ISSUES_DIR / f"{timestamp}_unknowns.md"


def risks_output_path(timestamp: str, seq: str | None) -> Path:
    """`issues/{timestamp}_risks.md`, or `issues/{timestamp}_{seq}_risks.md`
    when a zero-padded sequence is supplied, per
    `skills/issue-to-plan/workflow.md` Step 6.
    """
    if seq:
        return ISSUES_DIR / f"{timestamp}_{seq}_risks.md"
    return ISSUES_DIR / f"{timestamp}_risks.md"


def check_collision(output_path: Path) -> Path | None:
    """Return the colliding path (*output_path* or its `done/` counterpart) if
    one already exists, else None.
    """
    if output_path.exists():
        return output_path
    done_path = output_path.parent / "done" / output_path.name
    if done_path.exists():
        return done_path
    return None


def _resolve_repo_path(path_str: str) -> Path:
    """Resolve *path_str* against REPO_ROOT unless it is already absolute."""
    path = Path(path_str)
    return path if path.is_absolute() else REPO_ROOT / path


def find_or_record_pass_timestamp(
    plan_path: Path, generated_timestamp: str, dry_run: bool = False
) -> str:
    """Return the timestamp this Plan's implementation-procedure generation
    pass shares across every `Implementation Target Files` row.

    If *plan_path* already carries a `_PASS_TIMESTAMP_MARKER_RE` marker
    (written by an earlier invocation against the same Plan), return that
    recorded timestamp unchanged — *generated_timestamp* is discarded. This
    keeps every row's filename timestamp identical across separate tool
    invocations, including ones in a resumed session, without requiring the
    caller to track or pass the timestamp itself.

    If no marker exists yet, append one recording *generated_timestamp* to
    the end of *plan_path* and return *generated_timestamp*. This is the only
    write this function makes: the Plan's existing content is never rewritten
    or reordered, only appended to.
    """
    content = plan_path.read_text(encoding="utf-8")
    for line in content.splitlines():
        match = _PASS_TIMESTAMP_MARKER_RE.match(line.strip())
        if match:
            return match.group(1)
    generated_timestamp = next_free_timestamp(
        generated_timestamp, plan_path, PLANS_DIR, IMPLEMENTATIONS_DIR
    )
    marker = _PASS_TIMESTAMP_MARKER_TEMPLATE.format(timestamp=generated_timestamp)
    if not dry_run:
        atomic_write_text(plan_path, content.rstrip("\n") + "\n\n" + marker)
    return generated_timestamp


def extract_target_file_rows(plan_content: str) -> list[str]:
    """Return the `File Path` column values from *plan_content*'s own
    `## Implementation Target Files` table, in row order, per `templates/plan.md`.

    The shared parser reads the first table of that section and unwraps backticked
    paths; placeholder rows are skipped.
    """
    return [row.path for row in target_rows(plan_content)]


COMPANION_HEADING = "### Companion test files"


def companion_block(companions: list[str]) -> str:
    """The `### Companion test files` block for *companions*: a one-line reminder
    about the `(new)` marker, then per path a bullet with `Procedure:` and
    `Validation:` placeholder lines (format per `templates/implementation-procedure.md`).
    """
    lines = [
        COMPANION_HEADING,
        "{Add (new) after a path below that does not exist yet; delete this line.}",
    ]
    for path in companions:
        lines.append(f"- `{path}`")
        lines.append("  - Procedure: {one line}")
        lines.append("  - Validation: {one line}")
    return "\n".join(lines) + "\n"


def apply_companions(skeleton: str, target: str, companions: list[str]) -> str:
    """Complete *skeleton* for a document with companion test files.

    Writes the backticked *target* under `### Target file`, replaces the
    `{target_file_path}` placeholder with the comma-separated list (target first, then
    each companion), and inserts the companion block after `### Details`. Raises
    GenerationError when an anchor is missing from *skeleton*.
    """
    for anchor in ("### Target file\n", "{target_file_path}", "### Details\n"):
        _require(anchor in skeleton, f"skeleton has no {anchor.strip()!r} anchor")
    listed = ", ".join(f"`{path}`" for path in [target, *companions])
    completed = skeleton.replace(
        "### Target file\n", f"### Target file\n`{target}`\n", 1
    )
    completed = completed.replace("{target_file_path}", listed, 1)
    return completed.replace(
        "### Details\n", "### Details\n\n" + companion_block(companions), 1
    )


def fill_traceability(
    skeleton: str,
    plan_path: Path,
    plan_content: str,
    target: str,
    companions: list[str],
    timestamp: str,
) -> str:
    """Fill the Traceability lines of *skeleton* that the Plan and arguments determine.

    A value that cannot be derived keeps its placeholder.
    """
    plan = plan_path.resolve()
    root = REPO_ROOT.resolve()
    plan_ref = plan.relative_to(root) if plan.is_relative_to(root) else plan
    values = {
        "Source plan": plan_ref.as_posix(),
        "Generated at": timestamp,
        "Related target files": ", ".join(f"`{p}`" for p in [target, *companions]),
    }
    requirement_ids = dict.fromkeys(
        requirement_id
        for row in target_rows(plan_content)
        if row.path == target
        for requirement_id in _REQUIREMENT_ID_RE.findall(row.requirement)
    )
    if requirement_ids:
        values["Requirement ID"] = ", ".join(requirement_ids)
    issue = field_value(plan_content, "Source issue")
    if issue and "{" not in issue:
        values["Source issue"] = issue
    for label, value in values.items():
        line = f"- **{label}**: {value}"
        skeleton = re.sub(
            rf"^- \*\*{re.escape(label)}\*\*:.*$",
            line.replace("\\", "\\\\"),
            skeleton,
            flags=re.MULTILINE,
        )
    return skeleton


def _validate_companions(target: str, companions: list[str]) -> None:
    """Reject a companion outside `tests/` or repeating the target or another companion."""
    for index, path in enumerate(companions):
        _require(path.startswith("tests/"), f"--companion must be under tests/: {path}")
        _require(path != target, f"--companion must differ from the target: {path}")
        _require(
            path not in companions[:index], f"--companion given more than once: {path}"
        )


def _emit_skeleton(output_path: Path, skeleton: str, dry_run: bool) -> None:
    """Write a new skeleton atomically, or preview it as a diff against empty."""
    relative = output_path.relative_to(REPO_ROOT)
    if dry_run:
        print(f"Would create {relative}")
        print_dry_run(output_path, "", skeleton)
        return
    atomic_write_text(output_path, skeleton)
    print(f"Created {relative}")


_DEFAULT_RELEASE_UNIT_RE = re.compile(r"^(\*\*Release unit\*\*:) N/A.*$", re.MULTILINE)


def fill_release_unit(document: str, plan_content: str, target_file_path: str) -> str:
    """Name the release unit whose phases cite the target, when exactly one does.

    Several matching units are reported and the default line stays; so does it for a
    Plan without units.
    """
    units = release_units(plan_content)
    if not units:
        return document
    phases = set(parse_phase_citations(plan_content).get(target_file_path, []))
    names = [name for name, unit in units.items() if phases & set(unit)]
    if len(names) > 1:
        print(
            f"warning: {target_file_path} is in several release units, name one: "
            f"{', '.join(names)}",
            file=sys.stderr,
        )
    if len(names) != 1:
        return document
    return _DEFAULT_RELEASE_UNIT_RE.sub(lambda m: f"{m.group(1)} {names[0]}", document)


def generate_all_rows(args: argparse.Namespace, timestamp: str) -> int:
    """Batch mode for `--kind implementation-procedure --all-rows`: generate
    one skeleton per row of the source Plan's `Implementation Target Files`
    table. Returns the process exit code.
    """
    source_plan_path = _resolve_repo_path(args.source_plan)
    if not source_plan_path.exists():
        print(
            f"error: --source-plan path does not exist: {args.source_plan}",
            file=sys.stderr,
        )
        return 1

    plan_content = source_plan_path.read_text(encoding="utf-8")
    rows = extract_target_file_rows(plan_content)
    if not rows:
        print(
            f"error: no rows found in {source_plan_path.relative_to(REPO_ROOT)}'s "
            f"{TARGET_FILES_HEADING} table",
            file=sys.stderr,
        )
        return 1

    pass_timestamp = find_or_record_pass_timestamp(
        source_plan_path, timestamp, args.dry_run
    )
    created = 0
    skipped = 0
    for index, target_file_path in enumerate(rows, start=1):
        seq = f"{index:02d}"
        try:
            skeleton = extract_fenced_skeleton(TEMPLATE_IMPLEMENTATION_PROCEDURE)
        except GenerationError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        output_path = implementation_procedure_output_path(
            pass_timestamp, seq, target_file_path
        )
        skeleton = fill_traceability(
            skeleton,
            source_plan_path,
            plan_content,
            target_file_path,
            [],
            pass_timestamp,
        )
        skeleton = fill_release_unit(skeleton, plan_content, target_file_path)
        collision = check_collision(output_path)
        if collision is not None:
            print(f"SKIP (exists): {collision.relative_to(REPO_ROOT)}")
            skipped += 1
            continue
        _emit_skeleton(output_path, skeleton, args.dry_run)
        created += 1

    print(f"Total created: {created}, skipped (already exist): {skipped}")
    return 0


def render_issue(args: argparse.Namespace, timestamp: str) -> tuple[str, Path]:
    _require(bool(args.id and args.title), "--kind issue requires --id and --title")
    skeleton = extract_fenced_skeleton(TEMPLATE_ISSUE)
    output_path = issue_output_path(timestamp, args.id, args.title)
    return skeleton, output_path


def render_plan(args: argparse.Namespace, timestamp: str) -> tuple[str, Path]:
    _require(bool(args.source_issue), "--kind plan requires --source-issue")
    source_issue_path = _resolve_repo_path(args.source_issue)
    _require(
        source_issue_path.exists(),
        f"--source-issue path does not exist: {args.source_issue}",
    )
    existing = existing_plan_for_issue(PLANS_DIR, source_issue_path)
    _require(existing is None, f"a Plan for this Issue already exists: {existing}")
    skeleton = prefill_plan(
        extract_fenced_skeleton(TEMPLATE_PLAN),
        source_issue_path.read_text(encoding="utf-8"),
        f"issues/{source_issue_path.name}",
    )
    name = plan_name_from_issue_filename(source_issue_path.name)
    return skeleton, plan_output_path(timestamp, name, args.seq)


def render_implementation_procedure(
    args: argparse.Namespace, timestamp: str
) -> tuple[str, Path]:
    _require(
        bool(args.source_plan and args.target_file_path and args.seq),
        "--kind implementation-procedure requires --source-plan, "
        "--target-file-path, and --seq (or --all-rows in place of "
        "--target-file-path/--seq)",
    )
    source_plan_path = _resolve_repo_path(args.source_plan)
    _require(
        source_plan_path.exists(),
        f"--source-plan path does not exist: {args.source_plan}",
    )
    companions: list[str] = args.companion or []
    _validate_companions(args.target_file_path, companions)
    pass_timestamp = find_or_record_pass_timestamp(
        source_plan_path, timestamp, args.dry_run
    )
    skeleton = extract_fenced_skeleton(TEMPLATE_IMPLEMENTATION_PROCEDURE)
    if companions:
        skeleton = apply_companions(skeleton, args.target_file_path, companions)
    plan_content = source_plan_path.read_text(encoding="utf-8")
    skeleton = fill_traceability(
        skeleton,
        source_plan_path,
        plan_content,
        args.target_file_path,
        companions,
        pass_timestamp,
    )
    skeleton = fill_release_unit(skeleton, plan_content, args.target_file_path)
    output_path = implementation_procedure_output_path(
        pass_timestamp, args.seq, args.target_file_path
    )
    return skeleton, output_path


def render_unknowns(args: argparse.Namespace, timestamp: str) -> tuple[str, Path]:
    skeleton = extract_fenced_skeleton(TEMPLATE_UNKNOWNS_ISSUE)
    return skeleton, unknowns_output_path(timestamp, args.seq)


def render_risks(args: argparse.Namespace, timestamp: str) -> tuple[str, Path]:
    skeleton = extract_fenced_skeleton(TEMPLATE_RISKS_ISSUE)
    return skeleton, risks_output_path(timestamp, args.seq)


_RENDERERS: dict[str, Callable[[argparse.Namespace, str], tuple[str, Path]]] = {
    "issue": render_issue,
    "plan": render_plan,
    "implementation-procedure": render_implementation_procedure,
    "unknowns": render_unknowns,
    "risks": render_risks,
}


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a correctly-named, correctly-structured skeleton file for "
            "an issue, plan, implementation-procedure, unknowns-follow-up, or "
            "risks-follow-up work item. Placeholder text only — never invents "
            "substantive field content. Refuses to overwrite an existing file "
            "(reject-only; no auto-increment)."
        )
    )
    parser.add_argument(
        "--kind",
        required=True,
        choices=["issue", "plan", "implementation-procedure", "unknowns", "risks"],
        help="Work-item kind to generate.",
    )
    parser.add_argument("--id", help="Issue mode: short identifier, e.g. 'nc020'.")
    parser.add_argument("--title", help="Issue mode: issue title.")
    parser.add_argument(
        "--source-issue",
        help=(
            "Plan mode: path to the Issue file being planned. The plan filename's "
            "slug is the Issue filename's slug (`{timestamp}_{id}_{slug}.md`)."
        ),
    )
    parser.add_argument(
        "--source-plan",
        help=(
            "Implementation-procedure mode: path to the source plan file. "
            "The tool appends a timestamp marker comment to this file (or "
            "reads one back from a prior invocation) so repeated calls "
            "against the same plan share one timestamp; see this module's "
            "docstring, Timestamp sharing."
        ),
    )
    parser.add_argument(
        "--target-file-path",
        help="Implementation-procedure mode: repository-relative target file path.",
    )
    parser.add_argument(
        "--seq",
        help=(
            "Implementation-procedure mode: the row's 1-indexed, zero-padded "
            "position within the plan's Implementation Target Files table "
            "(e.g. '01'). Not derived by this tool — supply it directly. "
            "Plan/unknowns/risks mode: optional zero-padded sequence (e.g. '01') "
            "to retry after a collision, per skills/issue-to-plan/workflow.md "
            "Step 5/Step 6 — omit for the first attempt."
        ),
    )
    parser.add_argument(
        "--all-rows",
        action="store_true",
        help=(
            "Implementation-procedure mode: generate one skeleton per row of "
            "--source-plan's own Implementation Target Files table instead of "
            "a single row named by --target-file-path/--seq. See this "
            "module's docstring, Batch mode."
        ),
    )
    parser.add_argument(
        "--companion",
        action="append",
        metavar="TEST_PATH",
        help=(
            "Implementation-procedure mode, with --target-file-path: a test file "
            "under tests/ that this row's document covers as a companion; repeat "
            "for each one. See this module's docstring, Companion test files."
        ),
    )
    parser.add_argument(
        "--estimate-tokens",
        action="store_true",
        help=(
            "Pre-flight: print a rough token estimate of the skeleton and exit "
            "without writing. The count is a lower bound (skeleton only); use it "
            "to decide whether to fill the document in chunks. See "
            "rules/ai-execution.md 'Generation Output Limits'."
        ),
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_MAX_OUTPUT_TOKENS,
        metavar="MAX",
        help=(
            "Output-token limit for --estimate-tokens (default "
            f"{DEFAULT_MAX_OUTPUT_TOKENS}). The model caps output tokens per "
            "single response; a single oversized call truncates or aborts."
        ),
    )
    add_dry_run_argument(parser)
    return parser


def _report_estimate(skeleton: str, kind: str, limit: int) -> int:
    """Print a token estimate for *skeleton* against *limit*, then exit.

    Pre-flight helper for `--estimate-tokens`: never writes a file. The count is
    a lower bound (skeleton only), so even an "OK" verdict still warrants chunked
    filling for large documents. Returns the process exit code.
    """
    if limit <= 0:
        print(
            f"error: --limit must be a positive integer, got {limit}",
            file=sys.stderr,
        )
        return 1
    estimated = estimate_tokens(skeleton)
    print(f"kind: {kind}")
    print(f"estimated tokens (skeleton, lower bound): {estimated}")
    print(f"output token limit: {limit}")
    if estimated >= limit:
        print(
            f"WARN: skeleton alone ({estimated}) meets/exceeds the {limit}-token "
            "limit; fill the document in chunks.",
        )
    elif estimated >= int(limit * 0.5):
        print(
            f"NOTE: skeleton is {estimated}/{limit} tokens; leave headroom for "
            "filled content and fill in chunks.",
        )
    else:
        print(
            "OK: skeleton is well under the limit; still fill large documents "
            "in chunks.",
        )
    print("see rules/ai-execution.md 'Generation Output Limits'")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    if args.companion and (args.kind != "implementation-procedure" or args.all_rows):
        print(
            "error: --companion applies only to --kind implementation-procedure "
            "with --target-file-path, not --all-rows",
            file=sys.stderr,
        )
        return 1

    if args.kind == "implementation-procedure" and args.all_rows:
        try:
            _require(bool(args.source_plan), "--all-rows requires --source-plan")
            _require(
                not (args.target_file_path or args.seq),
                "--all-rows is mutually exclusive with --target-file-path/--seq",
            )
        except GenerationError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return generate_all_rows(args, timestamp)

    try:
        skeleton, output_path = _RENDERERS[args.kind](args, timestamp)
        _require(
            output_path.parent.exists(),
            f"target directory does not exist: {output_path.parent}",
        )
        collision = check_collision(output_path)
        _require(collision is None, f"output path already exists: {collision}")
    except GenerationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.estimate_tokens:
        return _report_estimate(skeleton, args.kind, args.limit)

    _emit_skeleton(output_path, skeleton, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
