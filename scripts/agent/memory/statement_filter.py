#!/usr/bin/env python3
"""scripts/agent/memory/statement_filter.py — Decide whether a message states something.

A keyword alone does not create an event. It does not support one when its sentence is a
question or a request, when the keyword is negated next to it, or when the sentence is a
proposal or an intention. Fenced blocks and quoted lines are not the author's statements.
"""

from __future__ import annotations

import re

# A fenced block, including one that is never closed, and a quoted line.
_FENCE = re.compile(r"^[ \t]*```.*?(?:^[ \t]*```[^\n]*$|\Z)", re.MULTILINE | re.DOTALL)
_QUOTED_LINE = re.compile(r"^[ \t]*>[^\n]*$", re.MULTILINE)

# An ASCII terminator ends a sentence only before white space, so `file.py` stays whole.
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|(?<=[。！？])|\n")

_QUESTION = re.compile(r"(?:[?？]|(?:か|かな|でしょうか|ください)[。．.]?)\s*$")

_PROPOSAL = re.compile(
    r"\blet['’]?s\b|\bwe (?:could|should|might|will)\b(?!\s+not)"
    r"|\bI (?:suggest|will|might)\b(?!\s+not)|\bmaybe\b|\bconsider\b"
    r"|(?:ましょう|ませんか|予定(?:です)?|つもり(?:です)?|を提案(?:します)?"
    r"|(?:た方|たほう)がいい(?:です)?|べき(?:です)?)[。．.]?\s*$",
    re.IGNORECASE,
)

# The negator must sit next to the keyword: only these words may stand between, so
# "could not fix the error" still states an error.
_NEGATED_BEFORE = re.compile(
    r"(?:\b(?:no|not|never|without)|n['’]t)\s+"
    r"(?:(?:a|an|any|the|more|longer|single|new|actually|be|been|get)\s+){0,2}$",
    re.IGNORECASE,
)
_NOT_BUT = re.compile(r"\bnot\s+only\b|\bnot\b[^.]*\bbut\b", re.IGNORECASE)
_NEGATED_AFTER = re.compile(
    r"^\s*(?:は|が|も)?(?:一切)?"
    r"(?:ありません|ない|なし|無い|出ません|出ない|出なかった|起きません|起きない|起きなかった"
    r"|発生しません|発生しない|発生しなかった|発生していません|発生していない|しません|しない|しなかった"
    r"|していません|していない|されません|されなかった|できていません|できていない)"
)


def authored_text(text: str) -> str:
    """Return *text* without fenced blocks and quoted lines."""
    return _QUOTED_LINE.sub("", _FENCE.sub("", text)).strip()


def _negated(sentence: str, start: int, end: int) -> bool:
    if _NEGATED_AFTER.match(sentence[end:]):
        return True
    before = sentence[:start]
    return bool(_NEGATED_BEFORE.search(before)) and not _NOT_BUT.search(sentence)


def asserts(text: str, keywords: re.Pattern[str], *, proposal_counts: bool) -> bool:
    """Return True when a sentence of *text* states one of *keywords*.

    ``proposal_counts`` keeps proposal sentences, for event types whose content is a
    proposal by nature.
    """
    for sentence in _SENTENCE_END.split(text):
        if _QUESTION.search(sentence):
            continue
        if not proposal_counts and _PROPOSAL.search(sentence):
            continue
        if any(
            not _negated(sentence, m.start(), m.end())
            for m in keywords.finditer(sentence)
        ):
            return True
    return False
