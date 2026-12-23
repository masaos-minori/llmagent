#!/usr/bin/env python3
"""scripts/agent/repository_reference.py

Repository reference — per-turn Repository Context: snapshot access, exact token counting, selection,
and framing. `build_repository_reference` returns the framed block to append, or `None`;
it never writes the history, so the caller keeps the append and its failure boundary.

It measures one tokenizer request per candidate section per turn (REQ-001), with the
retained 3.0 s default timeout. An empty `tokenize_url`, an unavailable client, or a
raising tokenizer keeps the stage fail closed with no injection (REQ-004, REQ-006).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING

import httpx
from shared.runtime_paths import resolve_repo_root
from shared.token_counter import TokenizerUnavailableError, get_exact_token_count

from agent.context_budget import REASON_TOKENIZER_FAILURE
from agent.repository_context import (
    RepositoryContextSnapshot,
    SnapshotSection,
    build_candidate,
    frame,
    rank_sections,
    select,
    swap,
)

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)


async def build_repository_reference(ctx: AgentContext, line: str) -> str | None:
    """Return the framed Repository Context reference block for this turn.

    The snapshot is read through the read-only accessor; the first turn builds the
    initial candidate here, which is what keeps Decision D1's no-signature-change rule
    for `AppServices`. Selection and framing are reached only through the package public
    API, so the role decision stays inside the framing module.

    Returns `None` when the section is disabled, when the turn budget is not configured
    (0), or when the selection is empty. The selector's snapshot copy, which carries the
    per-turn counters, is written to `ctx.services_required.repository_context`
    (Decision D3). Exceptions propagate: an unsafe or rejected candidate is contained by
    the caller's failure boundary.
    """
    repo_cfg = ctx.cfg.repository_context
    if not repo_cfg.repository_context_enabled:
        return None
    # The per-turn budget is the configured token limit; 0 is not configured, so the
    # selector is not called and no block is returned.
    budget = ctx.cfg.llm.context_token_limit
    if not budget:
        return None
    snapshot = ctx.repository_context
    if snapshot is None:
        snapshot = swap(None, build_candidate(repo_cfg, resolve_repo_root()))
    lookup = await _exact_count_lookup(ctx, line, snapshot)
    if lookup is None:
        result = select(snapshot, line, budget)
    else:
        result = select(snapshot, line, budget, exact_count=lookup)
    # The per-turn counters live on the copy the selector returns, and the
    # diagnostics rows read that copy through the accessor (Decision D3).
    ctx.services_required.repository_context = result.snapshot
    if not result.selected:
        return None
    return "\n".join(frame(section) for section in result.selected)


async def _exact_count_lookup(
    ctx: AgentContext, query: str, snapshot: RepositoryContextSnapshot
) -> Callable[[str], int] | None:
    """Measure the turn's candidates and return the read-only lookup for the stage.

    None is the fail-closed condition: no `tokenize_url`, no client, or a raising
    tokenizer, so the turn step gives `select()` no callback and the stage names
    itself `exact-count-unavailable` (REQ-001, REQ-004).

    The lookup performs no request and returns only what it measured here; a
    content it did not measure has no count, so the failure boundary keeps
    no injection rather than deciding on an estimate.
    """
    llm_cfg = ctx.cfg.llm
    http = ctx.services_required.http
    if not llm_cfg.tokenize_url or http is None:
        return None
    candidates = rank_sections(snapshot, query)
    try:
        measured = await _measure_candidate_counts(
            candidates, llm_cfg.tokenize_url, http
        )
    except TokenizerUnavailableError as e:
        logger.debug("Repository context exact count unavailable: %s", e)
        return None
    key_by_content = {section.content: section.content_hash for section in candidates}

    def lookup(content: str) -> int:
        return measured[key_by_content[content]]

    return lookup


async def _measure_candidate_counts(
    candidates: list[SnapshotSection],
    tokenize_url: str,
    http: httpx.AsyncClient,
) -> dict[str, int]:
    """Request one exact token count per candidate section (REQ-001).

    Keys are the `content_hash` the loader records, the lookup key. One request
    per candidate, so the cost grows with the configured source list.
    """
    counts: dict[str, int] = {}
    for section in candidates:
        counts[section.content_hash] = await get_exact_token_count(
            section.content,
            tokenize_url,
            http,
            reason=REASON_TOKENIZER_FAILURE,
        )
    return counts
