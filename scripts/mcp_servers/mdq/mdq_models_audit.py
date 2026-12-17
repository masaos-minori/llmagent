#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/mdq_models_audit.py — Structured audit metadata shapes for the MDQ tools.

The shapes the read and write paths return as the second element of their
text-plus-metadata pair. They carry state as data, so display wording is never the
only place a state exists (REQ-003).

Split out of mcp_servers.mdq.mdq_models on 2026-11-29: that module passed the
size gate then enforced by `tools/check_module_size.py` at the plan's evidence
revision (12071 B) and exceeded it once this
plan's field constraints and property descriptions were added, so the metadata shapes
are their own module. The request models, response models, and domain exceptions stay
in `mdq_models.py` (Plan row 01, `rules/tool-gates.md` `check_module_size.py` row).

Dependency direction: mcp_servers.mdq.mdq_models_audit → none at runtime
"""

from __future__ import annotations

from typing import NotRequired, TypedDict


class ConsistencyMetadata(TypedDict):
    """The consistency state every read path reports, as data rather than wording (REQ-003).

    Declared `NotRequired` because the shape-level constructors in `search.py`,
    `db_grep.py`, and `indexer.py` build the counters without the state: the service is
    the single source that adds it, so every value the service returns carries both
    fields even though the shapes do not require them at their own construction sites
    (owner decision, 2026-11-29; Plan row 04).

    `index_generation` is None until the first completed run in this process: nothing
    persisted carries a generation, so a read after a restart reports the unknown case as
    null rather than an invented value (Plan UNK-05).
    """

    refresh_in_progress: NotRequired[bool]
    index_generation: NotRequired[int | None]


class SearchDocsMetadata(ConsistencyMetadata):
    """Structured audit metadata produced by search_docs(), consumed by mdq_server.py.

    `query_preview` carries the hashed identifier produced by
    `mcp_servers.audit.hash_query_value`; no raw query text, and no prefix of it,
    is reachable from this metadata (AC-5).
    """

    query_preview: str  # hashed identifier; the raw query value is not stored here
    result_count: int  # exact match count before truncation
    shown_count: int  # results actually included in the formatted text
    truncated: bool
    total_count: int  # kept distinct from result_count per requirement wording
    duration_ms: float


class GetChunkMetadata(ConsistencyMetadata):
    """Structured audit metadata produced by get_chunk(), consumed by mdq_server.py.

    The truncation fields record the decision the read made, so a caller does not have
    to read it out of the returned text (REQ-004, AC-4).
    """

    chunk_id: str
    char_count: int
    truncation_char_count: int
    truncated: bool


class OutlineMetadata(ConsistencyMetadata):
    """Structured audit metadata produced by outline(), consumed by mdq_server.py.

    `stale` is the machine-readable consistency state the display wording used to carry
    alone; `stale_warning` stays display text (REQ-003, AC-5). The field is the value
    `classify_stale_state()` reports for the authorized path, and `False` when the file
    is `fresh` (owner decision, 2026-11-29).
    """

    stale: bool


class StatsMetadata(ConsistencyMetadata):
    """Structured audit metadata produced by stats(), consumed by mdq_server.py.

    Only the consistency fields are carried here: the raw `index_state` rows are not
    part of the response, so no counter is invented from them (REQ-003).
    """


class IndexPathsMetadata(ConsistencyMetadata):
    """Structured audit metadata produced by index_paths(), consumed by mdq_server.py.

    The consistency fields carry the same state the read tools do: the counters name
    the run, and the fields state what generation the run is writing.
    """

    input_path_count: int
    indexed_count: int
    skipped_count: int
    failed_count: int
    discovered_file_count: int
    committed_file_count: int
    skipped_file_count: int
    failed_file_count: int
    duration_ms: float


class PlannedOutcomeMetadata(TypedDict):
    """Structured metadata for a preview call: what the run decided, never what it wrote.

    The planned counters name the same unit the executed counters do — discovered files —
    so a reader can compare one against the other for the same input. The shared
    execution-mode fields are not carried here: they come from the dispatcher envelope.
    """

    planned_path_count: int
    planned_discovered_count: int
    planned_add_count: int
    planned_update_count: int
    planned_delete_count: int
    planned_skip_count: int
    planned_warning_count: int
    planned_failed_count: int
    representative_paths: list[str]


class GrepDocsMetadata(ConsistencyMetadata):
    """Structured audit metadata produced by grep_docs(), consumed by mdq_server.py."""

    pattern_preview: str
    path_filter_count: int
    match_count: int
    truncated: bool
    grep_enabled: bool
