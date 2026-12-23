"""tools/_workitem_pass_timestamp.py - Pick a procedure pass timestamp no other Plan holds.

A Plan's marker and the filename prefix of its documents identify one generation pass, so two
Plans generated within one second must not record the same value. A leaf module.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

from tools._workitem_fields import source_plan

_FORMAT = "%Y%m%d-%H%M%S"
_MARKER_RE = re.compile(
    r"^<!-- tools/generate_workitem\.py implementation-procedure-pass "
    r"timestamp: (\d{8}-\d{6}) -->\s*$",
    re.MULTILINE,
)


def _markers_of_other_plans(plan_name: str, plans_dir: Path) -> set[str]:
    taken: set[str] = set()
    for directory in (plans_dir, plans_dir / "done"):
        for plan in directory.glob("*.md"):
            if plan.name != plan_name:
                taken.update(_MARKER_RE.findall(plan.read_text(encoding="utf-8")))
    return taken


def _held_by_document(stamp: str, plan_name: str, impl_dir: Path) -> bool:
    for directory in (impl_dir, impl_dir / "done"):
        for doc in directory.glob(f"{stamp}_*.md"):
            source = source_plan(doc.read_text(encoding="utf-8"))
            if source is None or Path(source).name != plan_name:
                return True
    return False


def next_free_timestamp(
    candidate: str, plan_path: Path, plans_dir: Path, impl_dir: Path
) -> str:
    """Return `candidate`, or the first later second that no other Plan uses."""
    markers = _markers_of_other_plans(plan_path.name, plans_dir)
    stamp = candidate
    while stamp in markers or _held_by_document(stamp, plan_path.name, impl_dir):
        later = datetime.strptime(stamp, _FORMAT) + timedelta(seconds=1)
        stamp = later.strftime(_FORMAT)
    return stamp
