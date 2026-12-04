"""scripts/agent/commands/memory_status.py — Memory layer status display logic."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent.config_dataclasses import AgentConfig
    from agent.memory.models import ConsistencyReport
    from agent.memory.services import MemoryServices


@dataclass
class MemoryStatus:
    """Structured representation of memory layer status for display."""

    mode: str = ""
    memory_layer_enabled: bool = False
    embedding_enabled: bool = False
    local_only: bool = False
    circuit_open: bool = False
    circuit_detail: str = ""
    consecutive_failures: int = 0
    fts_fallback_count: int = 0
    pinned_count: int = 0
    memory_max_pinned: int = 0
    last_retrieval_mode: str = ""
    total_entries: int = 0
    semantic_entries: int = 0
    episodic_entries: int = 0
    embed_skip_count: int = 0
    by_source: dict[str, int] = field(default_factory=dict)
    # Aggregate rows the operator view names (REQ-009). Counts and configured numbers
    # only: no entry content, entry ID or path (REQ-010).
    retention_days: int = 0
    consistency_mismatches: int = 0
    # None means the run has no counter to read at HEAD, not that the count is zero.
    extraction_count: int | None = None
    prune_count: int | None = None


def _consistency_mismatches(report: ConsistencyReport) -> int:
    """Number of aggregate counts that disagree with the `memories` row count."""
    return sum(1 for value in (report.fts, report.vec) if value != report.memories)


def _untracked_or_count(value: int | None) -> str:
    """Render a counter that has no source at HEAD without inventing a number."""
    return "not tracked" if value is None else str(value)


def build_status_table(status: MemoryStatus) -> list[list[str]]:
    """Build a table of rows for display."""
    circuit_display = "closed"
    if status.circuit_open:
        circuit_display = f"OPEN  [circuit breaker active{status.circuit_detail}]"

    mode_display = status.last_retrieval_mode
    if status.last_retrieval_mode == "fts_only":
        mode_display = "fts_only  [DEGRADED — embedding unavailable]"

    rows: list[list[str]] = []

    # Compute mode label based on field combinations
    if not status.memory_layer_enabled:
        mode_label = "Memory layer disabled"
    elif status.circuit_open:
        mode_label = "Degraded mode (circuit open, FTS fallback)"
    elif status.embedding_enabled:
        mode_label = "Hybrid mode (semantic + FTS)"
    else:
        mode_label = "Memory enabled, embedding disabled (FTS-only)"

    rows.append(["Mode", mode_label])
    rows.append(
        ["Memory layer", "enabled" if status.memory_layer_enabled else "disabled"]
    )
    rows.append(["Embedding enabled", "Yes" if status.embedding_enabled else "No"])
    rows.append(["Local-only", "enabled" if status.local_only else "disabled"])
    rows.append(["Circuit", circuit_display])
    rows.append(["Consecutive failures", str(status.consecutive_failures)])
    rows.append(["FTS fallback count", str(status.fts_fallback_count)])
    rows.append(["Pinned", f"{status.pinned_count} / {status.memory_max_pinned}"])
    rows.append(["Last retrieval mode", mode_display])
    rows.append(["Entries (total)", str(status.total_entries)])
    rows.append(["  semantic", str(status.semantic_entries)])
    rows.append(["  episodic", str(status.episodic_entries)])
    rows.append(["Embed skip count", str(status.embed_skip_count)])
    for src, cnt in status.by_source.items():
        rows.append([f"  source:{src}", str(cnt)])
    rows.append(["Extraction count", _untracked_or_count(status.extraction_count)])
    rows.append(["Prune count", _untracked_or_count(status.prune_count)])
    rows.append(["Retention (days)", str(status.retention_days)])
    rows.append(["Consistency mismatches", str(status.consistency_mismatches)])
    return rows


def build_memory_status(
    mem: MemoryServices | None, cfg: AgentConfig
) -> MemoryStatus | None:
    """Build a MemoryStatus from a MemoryServices instance."""
    if mem is None:
        return None

    # The pinned figure reads through the store accessor, so it comes from the same source
    # the pin limit is evaluated against (REQ-005).
    pinned_count = mem.store.pinned_count()
    max_pinned = cfg.memory.memory_max_pinned
    # The aggregate rows are read through the store accessor and the typed configuration,
    # so the display path still opens no connection of its own.
    mismatches = _consistency_mismatches(mem.store.check_consistency())
    retention_days = cfg.memory.memory_retention_days

    embed_client = mem.retriever.embed_client
    if embed_client is None:
        stats = mem.get_stats()
        return MemoryStatus(
            mode=mem.get_activation_mode(),
            memory_layer_enabled=True,
            embedding_enabled=False,
            local_only=False,
            circuit_open=False,
            circuit_detail="",
            consecutive_failures=0,
            fts_fallback_count=mem.retriever.fts_fallback_count,
            last_retrieval_mode=mem.retriever.last_retrieval_mode,
            total_entries=stats["total"],
            semantic_entries=stats["semantic"],
            episodic_entries=stats["episodic"],
            embed_skip_count=0,
            by_source=stats.get("by_source", {}),
            pinned_count=pinned_count,
            memory_max_pinned=max_pinned,
            retention_days=retention_days,
            consistency_mismatches=mismatches,
        )

    status_info = embed_client.get_status()
    circuit_detail = ""
    if status_info.circuit_open and status_info.resets_in_sec is not None:
        circuit_detail = f" (resets in {status_info.resets_in_sec:.0f}s)"

    retrieval_mode = mem.retriever.last_retrieval_mode
    stats = mem.get_stats()

    return MemoryStatus(
        mode=mem.get_activation_mode(),
        memory_layer_enabled=True,
        embedding_enabled=status_info.enabled,
        local_only=status_info.local_only,
        circuit_open=status_info.circuit_open,
        circuit_detail=circuit_detail,
        consecutive_failures=status_info.fail_count,
        fts_fallback_count=mem.retriever.fts_fallback_count,
        last_retrieval_mode=retrieval_mode,
        total_entries=stats["total"],
        semantic_entries=stats["semantic"],
        episodic_entries=stats["episodic"],
        embed_skip_count=stats["embed_skip"],
        by_source=stats["by_source"],
        pinned_count=pinned_count,
        memory_max_pinned=max_pinned,
        retention_days=retention_days,
        consistency_mismatches=mismatches,
    )
