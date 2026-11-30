"""tools/_workitem_trace.py - Lineage of a work item: issue -> plan -> procedure.

Used by `tools/view_workitem.py trace`. Given every work item (open and `done/`) and one
target, it finds the target's ancestors (its Plan and that Plan's issue) and its
descendants (the Plans filed from an issue, the procedures written for a Plan).

- Links are matched by file name, not by path: a work item moves to `done/` when it is
  archived while the `Source issue` / `Source plan` text keeps the old path, and file names
  start with a unique timestamp.
- A procedure's parent is its `Source plan` when that names a known Plan, else its
  `Source issue` when that names a known issue.
- A parent field that is empty or names nothing known is reported in `unresolved`, so the
  caller shows "unknown" instead of guessing from the file name.

Dependency direction: a leaf module; it imports nothing from `tools`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Protocol


class WorkItem(Protocol):
    """The (read-only) fields of a work item this module reads."""

    @property
    def path(self) -> str: ...
    @property
    def kind(self) -> str: ...
    @property
    def source_issue(self) -> str: ...
    @property
    def source_plan(self) -> str: ...


type Tree[T] = list[tuple[T, Tree[T]]]


@dataclass
class Lineage[T: WorkItem]:
    """Ancestors (root first), descendants as a tree, and parent links that did not resolve."""

    target: T
    ancestors: list[T] = field(default_factory=list)
    tree: Tree[T] = field(default_factory=list)
    unresolved: str = ""


def _name(path: str) -> str:
    return PurePosixPath(path).name


def find_item[T: WorkItem](items: Sequence[T], path: str) -> T | None:
    """The work item whose file name equals the name of `path` (open or `done/`)."""
    wanted = _name(path)
    return next((item for item in items if _name(item.path) == wanted), None)


def _parent_name(item: WorkItem, by_name: Mapping[str, WorkItem]) -> str | None:
    """The file name of the parent that `item` names and that exists, or `None`."""
    candidates = {
        "implementation-procedure": (item.source_plan, item.source_issue),
        "plan": (item.source_issue,),
    }.get(item.kind, ())
    for value in candidates:
        name = _name(value) if value else ""
        if name in by_name and by_name[name].path != item.path:
            return name
    return None


def build_lineage[T: WorkItem](items: Sequence[T], target: T) -> Lineage[T]:
    """The lineage of `target` among `items`."""
    by_name = {_name(item.path): item for item in items}
    children: dict[str, list[T]] = {}
    for item in items:
        parent = _parent_name(item, by_name)
        if parent is not None:
            children.setdefault(parent, []).append(item)

    ancestors: list[T] = []
    seen = {target.path}
    current = target
    while (name := _parent_name(current, by_name)) is not None:
        above = by_name[name]
        if above.path in seen:
            break
        seen.add(above.path)
        ancestors.append(above)
        current = above
    ancestors.reverse()

    def descend(item: T, visited: frozenset[str]) -> Tree[T]:
        kids = [
            kid
            for kid in sorted(children.get(_name(item.path), []), key=lambda k: k.path)
            if kid.path not in visited
        ]
        return [(kid, descend(kid, visited | {kid.path})) for kid in kids]

    root = ancestors[0] if ancestors else target
    unresolved = ""
    if root.kind != "issue":
        values = (root.source_plan, root.source_issue)[root.kind == "plan" :]
        unresolved = " / ".join(value for value in values if value) or "empty"
    return Lineage(
        target=target,
        ancestors=ancestors,
        tree=descend(target, frozenset({target.path})),
        unresolved=unresolved,
    )
