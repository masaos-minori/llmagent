"""scripts/agent/mode_classification.py — MDQ/RAG mode classification and system prompt injection.

The MDQ keyword vocabulary is the classifier's 11-term set and is shared by
classification and validation, so a classifier-derived MDQ result always satisfies the MDQ
side of the validation. An explicit `mdq` or `rag` config override is deterministic routing
and is not validated; the validation pass keeps only its RAG-side warning for
classifier-derived results. `reference`, `definition`, and `schema` are deliberately not MDQ
terms. Classification operates on query strings only; no I/O, no LLM calls.
"""

from __future__ import annotations

import logging
from enum import StrEnum

from agent.context import AgentContext

logger = logging.getLogger(__name__)


class MdqRagMode(StrEnum):
    """Mode for selecting between MDQ and RAG search strategies."""

    AUTO = "auto"
    MDQ = "mdq"
    RAG = "rag"


_MDQ_KEYWORDS: frozenset[str] = frozenset(
    {
        "heading",
        "headings",
        "outline",
        "hierarchy",
        "section",
        "markdown structure",
        "toc",
        "table of contents",
        ".md",
        "structure",
        "formatting",
    }
)
_RAG_KEYWORDS: frozenset[str] = frozenset(
    {"explain", "summarize", "compare", "general", "overview"}
)


def classify_query(query: str) -> MdqRagMode:
    """Return MDQ if query contains Markdown-structural terms; RAG otherwise."""
    lower = query.lower()
    if any(kw in lower for kw in _MDQ_KEYWORDS):
        return MdqRagMode.MDQ
    return MdqRagMode.RAG


def resolve_mode(query: str, config_mode: str | None) -> MdqRagMode:
    """Config override takes precedence; AUTO falls back to classifier heuristics."""
    if config_mode and config_mode != MdqRagMode.AUTO:
        try:
            return MdqRagMode(config_mode)
        except ValueError:
            pass  # unknown config value — fall through to classifier
    return classify_query(query)


def _validate_classification(query: str, mode: MdqRagMode) -> bool:
    """Heuristic check: verify classification makes sense for the query."""
    query_lower = query.lower()
    if mode == MdqRagMode.MDQ:
        if not any(kw in query_lower for kw in _MDQ_KEYWORDS):
            logger.warning(
                "MDQ classification may be incorrect: no structural keywords found"
            )
            return False
    elif mode == MdqRagMode.RAG:
        if not any(kw in query_lower for kw in _RAG_KEYWORDS):
            logger.warning(
                "RAG classification may be incorrect: no semantic keywords found"
            )
            return False
    return True


def _mode_hint(mode: MdqRagMode) -> str:
    """Return a human-readable hint explaining which tool category to prefer for the given mode."""
    if mode == MdqRagMode.MDQ:
        return "For this query, prefer MDQ tools (search_docs, outline, get_chunk) for Markdown-structural retrieval."
    if mode == MdqRagMode.RAG:
        return "For this query, prefer RAG tools (rag_run_pipeline) for semantic/general retrieval."
    return ""


async def classify_and_inject_mode(query: str, ctx: AgentContext) -> None:
    """Inject MDQ/RAG routing hint into system prompt based on query classification."""
    config_mode = ctx.cfg.mdq_rag_mode
    mode = resolve_mode(query, config_mode)
    overridden = config_mode in (MdqRagMode.MDQ, MdqRagMode.RAG)
    if mode == MdqRagMode.MDQ:
        _mdq_names = (
            {t.name for t in ctx.services_required.runtime_tools.all_tools()}
            if ctx.services_required.runtime_tools is not None
            else set()
        )
        mdq_available = "search_docs" in _mdq_names
        if not mdq_available:
            logger.warning(
                "MDQ mode selected but mdq-mcp tools unavailable; falling back to RAG"
            )
            mode = MdqRagMode.RAG
    hint = _mode_hint(mode)
    if hint:
        if not overridden and not _validate_classification(query, mode):
            logger.info("Classification validation failed; using fallback mode")
            mode = MdqRagMode.RAG
            hint = _mode_hint(mode)
        await ctx.conv.append_message(
            {"role": "system", "content": hint, "_ephemeral": True},
            source="cmd_handler",
        )
