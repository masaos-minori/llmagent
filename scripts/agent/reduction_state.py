"""scripts/agent/reduction_state.py — Reduction state of a session.

Reduction state of a session (ADR-021): what has been removed from the LLM payload
while the stored conversation stays complete.

The state is data derived from the record and is stored in it as ``system`` rows: the
conversation-summary row, and a state row holding the covered row count and the ids of
the tool results replaced with a placeholder. The latest row of each kind wins, so no
schema change is needed. A reduction is monotonic within a session: items are only ever
added to the state.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass

import orjson
from shared.json_utils import dumps
from shared.types import LLMMessage

logger = logging.getLogger(__name__)

CONVERSATION_SUMMARY_PREFIX = "[Conversation summary]"
REDUCTION_STATE_PREFIX = "[Reduction state]"

# Identifiable content of tool rows synthesized at load time for tool calls that were
# never answered. Such a row is not stored, so it does not count as a stored row.
INTERRUPTED_TOOL_CALL_MARKER = (
    "[interrupted] tool call did not complete before session termination"
)


def is_conversation_summary(message: LLMMessage) -> bool:
    """Return True when *message* is a canonical conversation-summary row."""
    return message.get("role") == "system" and str(
        message.get("content") or ""
    ).startswith(CONVERSATION_SUMMARY_PREFIX)


def is_reduction_state_row(message: LLMMessage) -> bool:
    """Return True when *message* is a stored reduction-state row."""
    return message.get("role") == "system" and str(
        message.get("content") or ""
    ).startswith(REDUCTION_STATE_PREFIX)


def is_conversation_row(message: LLMMessage) -> bool:
    """Return True for a user, assistant, or tool message."""
    return message.get("role") != "system"


@dataclass(frozen=True)
class ReductionState:
    """What the payload omits from the conversation held in memory.

    ``covered_rows`` counts the leading conversation rows of the in-memory history that
    the summary stands for. ``hidden_rows`` counts stored rows that precede the
    in-memory history (``/clear`` keeps them in the database), so that the persisted
    count stays valid when the session is loaded again.
    """

    covered_rows: int = 0
    summary: str = ""
    placeholder_ids: frozenset[str] = frozenset()
    hidden_rows: int = 0

    def summary_message(self) -> LLMMessage | None:
        """Return the summary as the payload message, or None."""
        if not self.summary:
            return None
        return {"role": "system", "content": self.summary}


def summary_content(text: str) -> str:
    """Return the content of the summary row for the summary *text*."""
    return f"{CONVERSATION_SUMMARY_PREFIX}\n{text}"


def encode_state_row(state: ReductionState) -> LLMMessage:
    """Return the state row for *state*, with counts relative to the stored session."""
    body = dumps(
        {
            "covered_rows": state.hidden_rows + state.covered_rows,
            "placeholder_ids": sorted(state.placeholder_ids),
        }
    )
    return {"role": "system", "content": f"{REDUCTION_STATE_PREFIX}\n{body}"}


def rows_to_persist(before: ReductionState, after: ReductionState) -> list[LLMMessage]:
    """Return the rows to append so that the stored state becomes *after*."""
    if after == before:
        return []
    rows: list[LLMMessage] = []
    summary = after.summary_message()
    if after.summary != before.summary and summary is not None:
        rows.append(summary)
    rows.append(encode_state_row(after))
    return rows


def decode_state(rows: Sequence[LLMMessage]) -> ReductionState:
    """Rebuild the state from the stored rows of a session.

    A summary row without a state row was written by a release that deleted the
    originals, so nothing that remains is covered by it.
    """
    summary = ""
    body = ""
    for row in rows:
        if is_conversation_summary(row):
            summary = str(row.get("content"))
        elif is_reduction_state_row(row):
            body = str(row.get("content"))[len(REDUCTION_STATE_PREFIX) :]
    if not body:
        return ReductionState(summary=summary)
    try:
        data = orjson.loads(body)
        covered = int(data["covered_rows"])
        placeholders = frozenset(str(i) for i in data["placeholder_ids"])
    except (orjson.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        logger.warning("Unreadable reduction state row ignored: %s", type(exc).__name__)
        return ReductionState(summary=summary)
    return ReductionState(
        covered_rows=max(covered, 0), summary=summary, placeholder_ids=placeholders
    )


def covered_length(rows: Sequence[LLMMessage], covered_rows: int) -> int:
    """Return how many of the conversation *rows* the covered count spans.

    Rows synthesized at load time are not stored, so they do not consume the count;
    those that follow the last covered row are spanned with it.
    """
    stored = 0
    for index, row in enumerate(rows):
        synthesized = row.get("content") == INTERRUPTED_TOOL_CALL_MARKER
        if stored >= covered_rows and not synthesized:
            return index
        if not synthesized:
            stored += 1
    return len(rows)


def stored_row_count(rows: Sequence[LLMMessage]) -> int:
    """Count the conversation *rows* that are stored in the database."""
    return sum(1 for r in rows if r.get("content") != INTERRUPTED_TOOL_CALL_MARKER)
