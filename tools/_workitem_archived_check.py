"""tools/_workitem_archived_check.py - The archived-status rules of the structure checker.

Two properties of the archives, checked by `tools/check_workitem_structure.py --archived-status`:
no archived procedure keeps an unfinished (`Pending`, `In Progress`, `Blocked`) Execution Status
row, and no archived procedure or plan holds a Status value outside the vocabulary. The archives
predate the rules, so the paths that already violated them are listed in
`tools/check_archived_status_baseline.txt` and `tools/check_status_value_baseline.txt` and are not
reported. Each finder takes the repository `root` and the baseline paths explicitly (the checker
passes its `ROOT_DIR` and baseline constants).
"""

from __future__ import annotations

from pathlib import Path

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

    ``only`` limits both scans to the named repository-relative paths.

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
    value_directories = value_dirs
    if value_directories is None and done_dir is not None:
        value_directories = (done_dir,)
    findings.extend(
        find_archived_status_value_findings(
            root, value_baseline_path, value_directories, value_baseline, only
        )
    )
    return findings
