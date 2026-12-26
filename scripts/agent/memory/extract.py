#!/usr/bin/env python3
"""scripts/agent/memory/extract.py

Rule-based extraction of canonical episodic events from conversation history.

Event types are decided from evidence in the message text: an event is emitted only from
text that states it, so an unknown root cause is never inferred. A message yields at most
one event: the first type by priority that it states, holding only the sentences that
state it.

Role and turn structure:
  - user and assistant messages are the only event sources; tool output is not one
  - an assistant message is read as a turn answer only when a user message precedes it

Guards:
  - Skip conversations shorter than MIN_TURNS
  - Skip content that is only a fenced code block, a log-shaped block, or tool output
  - Read only what the author states (statement_filter): no quoted text, question,
    negation, or proposal
  - Cap extraction at MAX_EVENTS_PER_SESSION events per call
  - Redact secrets and personal data through snippet_filter before building an event
"""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass

from shared.json_utils import now_iso
from shared.memory_defaults import (
    MEMORY_MAX_EVENTS_PER_SESSION,
    MEMORY_MAX_SUMMARY_CHARS,
)

from agent.memory.enums import EventType, ResolutionState
from agent.memory.models import CONTENT_MAX_CHARS, EpisodicEvent, HistoryMessage
from agent.memory.snippet_filter import ROLE_TOKENS, filter_pii, truncate_snippet
from agent.memory.statement_filter import (
    UNKNOWN_CAUSE,
    asserting_sentences,
    authored_text,
)

logger = logging.getLogger(__name__)

# Minimum assistant message character count to consider for extraction
MIN_CONTENT_CHARS = 80

# Minimum user message character count to consider for extraction
MIN_USER_CONTENT_CHARS = 60

# Minimum number of non-system turns for extraction to run
MIN_TURNS = 2

# Maximum events extracted per session (configurable through the policy field)
MAX_EVENTS_PER_SESSION = MEMORY_MAX_EVENTS_PER_SESSION

# Importance scoring divisor for length-based bonus
IMPORTANCE_LENGTH_DIVISOR = 2000.0

# Base importance for an event decided from evidence, inside the canonical 0.0-1.0 range
IMPORTANCE_BASE = 0.4

# Roles that can carry an event. Anything else is tool output and is never stored.
EVENT_ROLES = ("assistant", "user")

# Evidence groups for the canonical event types. The existing word-boundary rule is kept for
# English terms. Japanese terms are matched in the same alternation without a boundary, because
# Japanese has no internal word boundary and `\b` only matches at the edge of a Japanese run;
# the entry decision is character-count based, so no language branch is added beyond this.
_EVIDENCE_GROUPS: dict[EventType, re.Pattern[str]] = {
    EventType.FAILURE: re.compile(
        r"\b(error|failed|exception|traceback|bug|crash|timeout|retry|regression"
        r"|deadlock|memory.leak)\b|(?:エラー|失敗|例外|不具合|バグ|クラッシュ|タイムアウト)",
        re.IGNORECASE,
    ),
    EventType.RESOLUTION: re.compile(
        r"\b(fixed|resolved|workaround|mitigation|root.cause|repaired|patched)\b"
        r"|(?:修正|解決|復旧|原因)",
        re.IGNORECASE,
    ),
    EventType.REVIEW_FINDING: re.compile(
        r"\b(review|finding|nit|typo|risk|inconsistent|looks wrong|should be)\b"
        r"|(?:レビュー|指摘|問題点|誤り|懸念)",
        re.IGNORECASE,
    ),
    EventType.INVESTIGATION_RESULT: re.compile(
        r"\b(investigated|investigation|checked|confirmed|verified|inspected|repro|evidence)\b"
        r"|(?:調査|確認|判明|検証)",
        re.IGNORECASE,
    ),
    EventType.WORK_RESULT: re.compile(
        r"\b(implemented|added|changed|created|updated|completed|delivered|refactored)\b"
        r"|(?:実装|追加|変更|作成|完了)",
        re.IGNORECASE,
    ),
    EventType.DECISION_HISTORY: re.compile(
        r"\b(rationale|trade.off|chose|opted|decided|decision|tradeoff)\b"
        r"|(?:決定|選択|判断|方針|理由)",
        re.IGNORECASE,
    ),
}

# The type a message is stored as is the first of these that it states.
_TYPE_PRIORITY = (
    EventType.RESOLUTION,
    EventType.FAILURE,
    EventType.DECISION_HISTORY,
    EventType.REVIEW_FINDING,
    EventType.INVESTIGATION_RESULT,
    EventType.WORK_RESULT,
)

# The keywords of every group: they state an event type, not what it is about.
EVIDENCE_PATTERNS: tuple[re.Pattern[str], ...] = tuple(_EVIDENCE_GROUPS.values())

# A content block that is only fenced code is full code, not an observation.
_CODE_ONLY_PATTERN = re.compile(
    r"^(?:```[^\n]*\n.*?\n```\s*$)+", re.IGNORECASE | re.DOTALL
)

# A line that carries a log timestamp, level marker, or traceback frame is log shape.
# A block counts as a log when it has this many lines, this many of them log-shaped.
_MIN_LOG_LINES = 3
_MIN_LOG_SHAPED_LINES = 2
_LOG_SHAPE_PATTERN = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}[^\n]*"
    r"|\[(?:INFO|WARN|WARNING|ERROR|DEBUG|TRACE)\][^\n]*"
    r"|(?:INFO|WARN|WARNING|ERROR|DEBUG|TRACE):[^\n]*"
    r"|Traceback \(most recent call last\):|File \"[^\"]+\", line \d+)"
)

# Roles that must not be read as turn answers when evaluating turn structure.
_USER_ROLE = "user"
_ASSISTANT_ROLE = "assistant"


@dataclass
class ExtractionPolicy:
    """Configurable thresholds for memory extraction.

    Pass to extract_memories() to override module-level defaults.
    """

    min_content_chars: int = MIN_CONTENT_CHARS
    min_user_content_chars: int = MIN_USER_CONTENT_CHARS
    min_turns: int = MIN_TURNS
    max_events_per_session: int = MAX_EVENTS_PER_SESSION


def _is_excluded_content(content: str) -> bool:
    """Return True when the content is code, a log block, or another excluded class."""
    if _CODE_ONLY_PATTERN.match(content):
        return True
    lines = [line for line in content.splitlines() if line.strip()]
    log_lines = sum(1 for line in lines if _LOG_SHAPE_PATTERN.match(line))
    return len(lines) >= _MIN_LOG_LINES and log_lines >= _MIN_LOG_SHAPED_LINES


def _evidence_sentences(content: str, event_type: EventType) -> list[str]:
    """Return the sentences of *content* that state *event_type*.

    A review finding is proposal-shaped by nature, so proposals count for it only.
    """
    return asserting_sentences(
        content,
        _EVIDENCE_GROUPS[event_type],
        proposal_counts=event_type is EventType.REVIEW_FINDING,
        excluded=UNKNOWN_CAUSE if event_type is EventType.RESOLUTION else None,
    )


def _classify_event_type(content: str) -> list[EventType]:
    """Return the canonical event types the text states, in the order the groups are declared."""
    return [t for t in _EVIDENCE_GROUPS if _evidence_sentences(content, t)]


def _importance_from_content(content: str, event_type: EventType) -> float:
    """Heuristic importance score inside the canonical DTO's 0.0-1.0 range.

    Base score plus the length bonus and the density of the event type's own evidence.
    """
    length_bonus = min(len(content) / IMPORTANCE_LENGTH_DIVISOR, 0.3)
    keyword_bonus = min(len(_EVIDENCE_GROUPS[event_type].findall(content)) * 0.05, 0.2)
    score = IMPORTANCE_BASE + length_bonus + keyword_bonus
    return max(0.0, min(score, 1.0))


def _make_summary(content: str, max_chars: int = MEMORY_MAX_SUMMARY_CHARS) -> str:
    """Return the first sentence or first max_chars characters."""
    first_line = content.split("\n", maxsplit=1)[0].strip()
    if len(first_line) <= max_chars:
        return first_line
    return content[:max_chars].rstrip() + "\u2026"


def _join_sentences(sentences: list[str]) -> str:
    """Join sentences again, with no space after a Japanese terminator."""
    joined = ""
    for sentence in sentences:
        if joined and not joined.endswith(("。", "！", "？")):
            joined += " "
        joined += sentence
    return joined


def _make_event(
    *,
    event_type: EventType,
    content: str,
    importance: float,
    entities: list[str],
    session_id: int | None,
    turn_id: str | None,
    repo: str,
    branch: str,
) -> EpisodicEvent:
    """Build a canonical event with its provenance and the redacted content.

    The three timestamps are stamped once here, so the retention age clock, the recency
    boost, and the `iter_events` ordering see a real canonical value on extracted rows.
    """
    now = now_iso()
    # Only a resolution statement is stored resolved; the extractor never infers that any
    # other type has been concluded.
    state = (
        ResolutionState.RESOLVED
        if event_type is EventType.RESOLUTION
        else ResolutionState.UNRESOLVED
    )
    return EpisodicEvent(
        event_id=str(uuid.uuid4()),
        event_type=event_type,
        content=content,
        repository=repo,
        branch=branch,
        session_id=session_id,
        turn_id=turn_id,
        summary=_make_summary(content),
        entities=entities,
        importance=importance,
        resolution_state=state,
        event_time=now,
        created_at=now,
        updated_at=now,
    )


def _try_extract_from_message(
    msg: HistoryMessage,
    *,
    policy: ExtractionPolicy,
    session_id: int | None,
    turn_id: str | None,
    repo: str,
    branch: str,
    max_content_chars: int,
    has_user_turn: bool,
) -> EpisodicEvent | None:
    """Extract the canonical event of one message; return None when unqualified.

    Tool output, code-only content, and log blocks are not stored. The
    assistant message is read as a turn answer only when the neighboring message is a user
    message.
    """
    content = msg.content.strip()
    if msg.role == _ASSISTANT_ROLE:
        if len(content) < policy.min_content_chars or not has_user_turn:
            return None
    elif msg.role == _USER_ROLE:
        if len(content) < policy.min_user_content_chars:
            return None
    else:
        return None
    if _is_excluded_content(content):
        return None
    filtered = filter_pii(authored_text(content))
    for event_type in _TYPE_PRIORITY:
        sentences = _evidence_sentences(filtered.text, event_type)
        if not sentences:
            continue
        stated = _join_sentences(sentences)
        return _make_event(
            event_type=event_type,
            content=truncate_snippet(stated, max_content_chars).text,
            importance=_importance_from_content(filtered.text, event_type),
            entities=[*filtered.kinds, ROLE_TOKENS[msg.role]],
            session_id=session_id,
            turn_id=turn_id,
            repo=repo,
            branch=branch,
        )
    return None


def extract_memories(
    history: list[HistoryMessage],
    session_id: int | None = None,
    turn_id: str | None = None,
    repo: str = "",
    branch: str = "",
    max_content_chars: int = CONTENT_MAX_CHARS,
    policy: ExtractionPolicy | None = None,
) -> list[EpisodicEvent]:
    """Return the events of `extract_indexed_memories` without their message indexes."""
    return [
        event
        for _, event in extract_indexed_memories(
            history,
            session_id=session_id,
            turn_id=turn_id,
            repo=repo,
            branch=branch,
            max_content_chars=max_content_chars,
            policy=policy,
        )
    ]


def extract_indexed_memories(
    history: list[HistoryMessage],
    session_id: int | None = None,
    turn_id: str | None = None,
    repo: str = "",
    branch: str = "",
    max_content_chars: int = CONTENT_MAX_CHARS,
    policy: ExtractionPolicy | None = None,
    *,
    resumed: bool = False,
) -> list[tuple[int, EpisodicEvent]]:
    """Extract canonical episodic events, each with the index of its source message.

    Runs synchronously; called at Stop time before HistoryManager compression.
    Returns an empty list when the conversation is too short or has no substance.
    ``resumed`` marks a suffix of an already processed conversation: it has earlier
    turns, so the minimum turn count does not apply and an assistant message counts as
    a turn answer.
    The most important events are selected up to the per-session limit and returned in
    source order, so a failure is stored before the statement that resolves it.
    Pass a custom ExtractionPolicy to override extraction thresholds, including the
    per-session event limit.
    """
    _policy = policy or ExtractionPolicy()
    non_system = [m for m in history if m.role != "system"]
    if not resumed and len(non_system) < _policy.min_turns:
        logger.debug(
            "extract_memories: skipping — only %s non-system turns",
            len(non_system),
        )
        return []

    candidates: list[tuple[int, EpisodicEvent]] = []
    seen_user_turn = resumed
    for index, msg in enumerate(history):
        if msg.role == _USER_ROLE:
            seen_user_turn = True
        if msg.role not in EVENT_ROLES:
            continue
        event = _try_extract_from_message(
            msg,
            policy=_policy,
            session_id=session_id,
            turn_id=turn_id,
            repo=repo,
            branch=branch,
            max_content_chars=max_content_chars,
            has_user_turn=seen_user_turn,
        )
        if event is not None:
            candidates.append((index, event))

    by_importance = sorted(candidates, key=lambda c: c[1].importance, reverse=True)
    events = sorted(by_importance[: _policy.max_events_per_session], key=lambda c: c[0])

    logger.debug(
        "extract_memories: extracted %s events from %s history messages",
        len(events),
        len(history),
    )
    return events
