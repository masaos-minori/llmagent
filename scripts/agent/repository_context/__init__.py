"""scripts/agent/repository_context/__init__.py — Repository Context package public API.

Consumers import the package, not its internal modules (Decision D1): the package owns
loading, selection, and framing, so a consumer cannot reach a selection result without the
framing boundary. This file is a re-export surface only; no function is defined here.

The entries join this block as their modules land. The snapshot types are here now; the
candidate-build and atomic-swap entry point, the ranking entry point, the selection entry
point, the framing entry point, and the aggregate-counter accessor are added by their own
rows, because a re-export of a module that does not exist yet breaks the package import.
The two framing boundary markers are re-exported here as well, so a consumer that
classifies an injected block uses this surface rather than the framing module.

Import direction: this module imports only within the package and `shared`; it must not
import `agent.commands` (Decision D1, no cycle).
"""

from __future__ import annotations

from agent.repository_context.framing import BLOCK_END, BLOCK_START, frame
from agent.repository_context.loader import (
    RepositoryContextError,
    build_candidate,
    swap,
)
from agent.repository_context.models import (
    RepositoryContextSnapshot,
    SelectionResult,
    SnapshotSection,
    SnapshotSourceEntry,
)
from agent.repository_context.selector import rank_sections, select

__all__ = [
    "BLOCK_END",
    "BLOCK_START",
    "RepositoryContextError",
    "RepositoryContextSnapshot",
    "SelectionResult",
    "SnapshotSection",
    "SnapshotSourceEntry",
    "build_candidate",
    "frame",
    "rank_sections",
    "select",
    "swap",
]
