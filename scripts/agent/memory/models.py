"""scripts/agent/memory/models.py

Frozen dataclass DTOs for the persistent memory layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from agent.memory.enums import EventType, ResolutionState

# Length rules the canonical DTO enforces. The same values are the extraction rule
# (`extract.py` `_make_summary`: 120 chars) and the persisted content limit (500 chars);
# they are restated here because the canonical path must not import from the legacy
# `types.py`.
SUMMARY_MAX_CHARS = 120
CONTENT_MAX_CHARS = 500


def _coerce_str_enum(value: object, enum_cls: type[StrEnum]) -> StrEnum:
    """Coerce a string or enum value to enum_cls; raise ValueError otherwise."""
    if isinstance(value, enum_cls):
        return value
    if not isinstance(value, str):
        raise ValueError(f"Expected {enum_cls.__name__}, got {type(value).__name__}")
    try:
        return enum_cls(value)
    except ValueError:
        raise ValueError(
            f"{enum_cls.__name__} must be one of {[m.value for m in enum_cls]}; got {value!r}"
        ) from None


def _truncate(value: str, max_chars: int) -> str:
    """Return value shortened to max_chars, the same rule the extraction path uses."""
    if len(value) <= max_chars:
        return value
    return value[:max_chars].rstrip() + "\u2026"


@dataclass(frozen=True)
class EpisodicEvent:
    """One canonical Episodic event row as a frozen DTO.

    Field names follow the canonical `episodic_events` column set. Enums are coerced from
    a string or an enum, so a persisted row value and an extracted value resolve to the same
    contract, and summary and content are normalized to the module's length rules.
    """

    event_id: str
    event_type: EventType
    content: str
    resolution_state: ResolutionState = ResolutionState.UNRESOLVED
    repository: str = ""
    branch: str = ""
    session_id: int | None = None
    turn_id: str | None = None
    tool_call_id: str | None = None
    summary: str = ""
    entities: list[str] = field(default_factory=list)
    recurrence: int = 1
    importance: float = 0.5
    event_time: str = ""
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        """Coerce enum fields, normalize the length rules, and validate importance."""
        object.__setattr__(
            self, "event_type", _coerce_str_enum(self.event_type, EventType)
        )
        object.__setattr__(
            self,
            "resolution_state",
            _coerce_str_enum(self.resolution_state, ResolutionState),
        )
        object.__setattr__(self, "content", _truncate(self.content, CONTENT_MAX_CHARS))
        object.__setattr__(self, "summary", _truncate(self.summary, SUMMARY_MAX_CHARS))
        if not (0.0 <= self.importance <= 1.0):
            raise ValueError(f"importance must be in [0.0, 1.0], got {self.importance}")


@dataclass(frozen=True)
class EpisodicHit:
    """One ranked canonical retrieval result: the event DTO and its score."""

    event: EpisodicEvent
    score: float  # higher is better; the shape the retrieval and injection rows read


@dataclass(frozen=True)
class HistoryMessage:
    """Memory-local representation of one conversation message."""

    role: str
    content: str


@dataclass(frozen=True)
class JsonlRecord:
    """One deserialized record from the JSONL memory store."""

    memory_id: str
    memory_type: str
    source_type: str
    session_id: int | None
    turn_id: str | None
    project: str
    repo: str
    branch: str
    content: str
    summary: str
    tags: list[str]
    importance: float
    pinned: bool
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class ConsistencyReport:
    """Row counts across memories / memories_fts / memories_vec tables."""

    memories: int
    fts: int
    vec: int


@dataclass(frozen=True)
class MemoryMaintenanceResult:
    """Outcome of one Memory maintenance run through a `MemoryStore` accessor.

    `count` is the number the postcondition measured from the committed state, never the
    number of statements the run attempted; `verified` records whether that measurement
    confirmed the intended state. An interrupted run rolls back, so it reports
    `interrupted=True` with no count and is never verified.
    """

    operation: str
    count: int = 0
    verified: bool = False
    interrupted: bool = False
    # A run the transaction itself refused (the pin limit) changed nothing.
    refused: bool = False
    ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class MemoryImportResult:
    """Outcome of one JSONL replay: the archive counts and the verified post-import state."""

    jsonl_count: int
    inserted: int = 0
    skipped: int = 0
    verified: bool = False
    interrupted: bool = False


@dataclass(frozen=True)
class MemorySnippet:
    """One memory snippet ready for LLM context injection."""

    text: str  # formatted string (includes prefix like "[Semantic memory]")
    source: str = ""  # "semantic" or "episodic"
    score: float = 0.0
