"""scripts/agent/repository_context/models.py — Repository Context snapshot data types.

The types shared by the loader, the selector, the framing module, and the diagnostics
paths. Data only: the snapshot owns content and hashes (Decision D3), and this module
validates nothing beyond the shape checks below, reads no file, and selects nothing.
Authority membership is the approved set defined by the validator that enforces it, and
this package does not import the services layer (Decision D1), so an entry reaching here
has already been validated on the candidate path.

Consumers import these types through the package public API (`__init__.py`).
"""

from __future__ import annotations

from dataclasses import dataclass, field


def _require_non_empty(label: str, value: object) -> None:
    """Reject a field that is missing or empty, naming the field and not its value."""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be str, got {type(value).__name__}")
    if not value:
        raise ValueError(f"{label} must not be empty")


def _require_tuple(label: str, value: object) -> None:
    """Reject a collection that is not a tuple, naming the field and not its contents."""
    if not isinstance(value, tuple):
        raise ValueError(f"{label} must be a tuple, got {type(value).__name__}")


def _require_non_negative(label: str, value: int) -> None:
    """Reject a counter below zero, naming the field and not its value."""
    if value < 0:
        raise ValueError(f"{label} must not be negative")


@dataclass(frozen=True)
class SnapshotSourceEntry:
    """One loaded source: identity fields first, then content, then its hash.

    The order is fixed so a consumer validates the entry shape before it reads content.
    """

    path: str
    authority: str
    content: str
    content_hash: str

    def __post_init__(self) -> None:
        """Check the shape the loader guarantees, so a malformed entry cannot reach a turn."""
        _require_non_empty("SnapshotSourceEntry.path", self.path)
        _require_non_empty("SnapshotSourceEntry.authority", self.authority)
        _require_non_empty("SnapshotSourceEntry.content_hash", self.content_hash)


@dataclass(frozen=True)
class SnapshotSection:
    """One selectable section: the source it came from, its heading, content, and hash.

    `heading` is empty for a plain-text paragraph, which has no heading to carry.
    """

    path: str
    heading: str
    authority: str
    content: str
    content_hash: str

    def __post_init__(self) -> None:
        """Check the shape the loader guarantees, so a malformed section cannot reach a turn."""
        _require_non_empty("SnapshotSection.path", self.path)
        _require_non_empty("SnapshotSection.authority", self.authority)
        _require_non_empty("SnapshotSection.content_hash", self.content_hash)


@dataclass(frozen=True)
class RepositoryContextSnapshot:
    """The swapped snapshot: the entries plus the aggregate counters the diagnostics read.

    Both collections are tuples so the immutability rule holds after the swap (Decision
    D3). The counters are the only state the diagnostics paths read; they never see
    content. `source_count` and `aggregate_size` are filled by the candidate build, and
    `candidate_count`, `selected_count`, and `exclusion_reasons` describe one turn's
    selection, so a turn records them on a copy rather than on the active snapshot.
    """

    sources: tuple[SnapshotSourceEntry, ...] = ()
    sections: tuple[SnapshotSection, ...] = ()
    source_count: int = 0
    aggregate_size: int = 0
    candidate_count: int = 0
    selected_count: int = 0
    exclusion_reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Check the container shapes and the counter bounds, not the entries inside them."""
        for label, collection in (
            ("RepositoryContextSnapshot.sources", self.sources),
            ("RepositoryContextSnapshot.sections", self.sections),
            ("RepositoryContextSnapshot.exclusion_reasons", self.exclusion_reasons),
        ):
            _require_tuple(label, collection)
        for label, counter in (
            ("RepositoryContextSnapshot.source_count", self.source_count),
            ("RepositoryContextSnapshot.aggregate_size", self.aggregate_size),
            ("RepositoryContextSnapshot.candidate_count", self.candidate_count),
            ("RepositoryContextSnapshot.selected_count", self.selected_count),
        ):
            _require_non_negative(label, counter)


@dataclass(frozen=True)
class SelectionResult:
    """One turn's selection: selected sections in rank order plus the updated snapshot copy.

    Added during row 11's cycle (deviation from this row's three dataclasses at plan freeze):
    the selector records `candidate_count`, `selected_count`, and `exclusion_reasons` on a
    copy because the active snapshot is immutable after the swap (Decision D3), and consumers
    (rows 12 and 26) need both the rank order and the counters, so the result needs a named
    shape. The copy, not this held snapshot, is what the diagnostics rows read.
    """

    selected: tuple[SnapshotSection, ...] = ()
    snapshot: RepositoryContextSnapshot = field(
        default_factory=RepositoryContextSnapshot
    )

    def __post_init__(self) -> None:
        """Check the containers the consumers read, matching the rule above."""
        _require_tuple("SelectionResult.selected", self.selected)
        if not isinstance(self.snapshot, RepositoryContextSnapshot):
            raise ValueError(
                "SelectionResult.snapshot must be a RepositoryContextSnapshot"
            )
