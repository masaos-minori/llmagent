"""tools/_workitem_archived_check.py - The archived-status rules of the structure checker.

Two properties of the archives, checked by `tools/check_workitem_structure.py --archived-status`:
no archived procedure keeps an unfinished (`Pending`, `In Progress`, `Blocked`) Execution Status
row, and no archived procedure or plan holds a Status value outside the vocabulary. An archived
Plan whose listed procedures are all archived also holds no unfinished step or work item row
(before that, its `Pending` steps are normal). The archives predate the rules, so the paths that already violated them are listed in
`tools/check_archived_status_baseline.txt` and `tools/check_status_value_baseline.txt` and are not
reported. Each finder takes the repository `root` and the baseline paths explicitly (the checker
passes its `ROOT_DIR` and baseline constants).
"""

from __future__ import annotations

from pathlib import Path

from tools._workitem_items_table import HEADING as WORK_ITEMS_HEADING
from tools._workitem_items_table import item_ids
from tools._workitem_markdown import TableError, parse_table, table_data_range
from tools._workitem_status_check import find_status_value_findings
from tools._workitem_status_table import parse_execution_status_rows

_UNFINISHED_PREFIXES = ("pending", "in progress", "in_progress", "blocked")


def load_archived_status_baseline(path: Path) -> set[str]:
    """Repository-relative paths grandfathered by the archived-status rule."""
    if not path.is_file():
        return set()
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }


def find_archived_status_value_findings(
    root: Path,
    value_baseline_path: Path,
    value_dirs: tuple[Path, ...] | None = None,
    value_baseline: set[str] | None = None,
    only: set[str] | None = None,
) -> list[dict[str, str]]:
    """Archived procedures and plans holding an out-of-vocabulary Status value."""
    directories = (
        value_dirs
        if value_dirs is not None
        else (root / "implementations" / "done", root / "plans" / "done")
    )
    allowed = (
        load_archived_status_baseline(value_baseline_path)
        if value_baseline is None
        else value_baseline
    )
    findings: list[dict[str, str]] = []
    for value_dir in directories:
        if not value_dir.is_dir():
            continue
        for doc in sorted(value_dir.glob("*.md")):
            rel_path = doc.relative_to(root).as_posix()
            if rel_path in allowed or (only is not None and rel_path not in only):
                continue
            findings.extend(
                find_status_value_findings(doc.read_text(encoding="utf-8"), rel_path)
            )
    return findings


def _archived_unfinished_finding(doc: Path, rel_path: str) -> dict[str, str] | None:
    """One archived document's unfinished-row finding, or None when it has none."""
    rows = parse_execution_status_rows(doc.read_text(encoding="utf-8")) or []
    steps = [
        row.get("Step", "?")
        for row in rows
        if row.get("Status", "").strip().lower().startswith(_UNFINISHED_PREFIXES)
    ]
    if not steps:
        return None
    return {
        "category": "archived-status",
        "file": rel_path,
        "detail": (
            f"archived with unfinished Execution Status row(s) (Step "
            f"{', '.join(steps)}); archive a procedure that was not "
            "implemented with `close-implementation --superseded --reason`"
        ),
    }


def _work_item_rows(text: str) -> list[dict[str, str]]:
    """The `Work Items Created` rows, keyed by column name; empty without a table."""
    lines = text.splitlines()
    try:
        first, last = table_data_range(lines, WORK_ITEMS_HEADING)
    except TableError:
        return []
    table = parse_table(lines, first - 2, last)
    if table is None:
        return []
    return [dict(zip(table.header, row.cells, strict=False)) for row in table.rows]


def _is_unfinished(row: dict[str, str]) -> bool:
    return row.get("Status", "").strip().lower().startswith(_UNFINISHED_PREFIXES)


def _plan_unfinished_finding(
    doc: Path, rel_path: str, root: Path, only: set[str] | None
) -> dict[str, str] | None:
    """One archived Plan's finding, or None when it is complete or cannot be judged yet."""
    text = doc.read_text(encoding="utf-8")
    items = _work_item_rows(text)
    names = {
        Path(item).name
        for row in items
        if row.get("Type", "").strip() == "Procedure"
        for item in item_ids(row.get("Item ID", ""))
    }
    listed = {f"implementations/done/{name}" for name in names}
    if only is not None and rel_path not in only and not listed & only:
        return None
    if not listed or not all((root / path).is_file() for path in listed):
        return None
    steps = [
        row.get("Step", "?")
        for row in parse_execution_status_rows(text) or []
        if _is_unfinished(row)
    ]
    open_items = sum(1 for row in items if _is_unfinished(row))
    if not steps and not open_items:
        return None
    return {
        "category": "archived-status",
        "file": rel_path,
        "detail": (
            "every listed procedure is archived but the Plan has unfinished rows "
            f"(Step {', '.join(steps) or 'none'}; work items: {open_items}); complete a "
            "carried-out row with `manage_workitem_stage.py set-step-status plan "
            "{plan} --step N Completed`, set one that will not be carried out to `N/A`"
        ),
    }


def find_archived_status_findings(
    root: Path,
    baseline_path: Path,
    value_baseline_path: Path,
    baseline: set[str] | None = None,
    done_dir: Path | None = None,
    value_dirs: tuple[Path, ...] | None = None,
    value_baseline: set[str] | None = None,
    only: set[str] | None = None,
) -> list[dict[str, str]]:
    """Archived unfinished rows and archived out-of-vocabulary Status values.

    ``only`` limits the scans to the named repository-relative paths; a Plan is also judged when
    one of its listed procedures is named. The Plan scan is skipped when ``done_dir`` is passed.

    The unfinished-row scan covers `implementations/done/` with the
    `check_archived_status_baseline.txt` grandfathering; the value scan covers
    `implementations/done/` and `plans/done/` with the
    `check_status_value_baseline.txt` grandfathering (see
    `find_archived_status_value_findings`).
    """
    directory = done_dir if done_dir is not None else root / "implementations" / "done"
    allowed = (
        load_archived_status_baseline(baseline_path) if baseline is None else baseline
    )
    findings: list[dict[str, str]] = []
    for doc in sorted(directory.glob("*.md")):
        rel_path = doc.relative_to(root).as_posix()
        if rel_path in allowed or (only is not None and rel_path not in only):
            continue
        finding = _archived_unfinished_finding(doc, rel_path)
        if finding is not None:
            findings.append(finding)
    if done_dir is None:
        for doc in sorted((root / "plans" / "done").glob("*.md")):
            rel_path = doc.relative_to(root).as_posix()
            if rel_path in allowed:
                continue
            finding = _plan_unfinished_finding(doc, rel_path, root, only)
            if finding is not None:
                findings.append(finding)
    value_directories = value_dirs
    if value_directories is None and done_dir is not None:
        value_directories = (done_dir,)
    findings.extend(
        find_archived_status_value_findings(
            root, value_baseline_path, value_directories, value_baseline, only
        )
    )
    return findings
