#!/usr/bin/env python3
"""scripts/agent/repository_context/framing.py — The reference-framing boundary.

Neutralizes one selected section and assembles it between fixed boundary markers
(REQ-003, Decision D4). The escape step is a boundary, not a filter applied after
framing: content is neutralized before the boundary text is assembled, so a consumer
cannot skip it. Neutralized text cannot form a role marker, a control character, a fence
that ends the boundary, or either boundary marker.

The output carries no role marker of its own, and this module decides no role; the role
boundary is `scripts/agent/message_schema.py`, which is not imported here. No selection,
no file access, no persistence, and no append call, because the caller row appends the
framed block through the existing `memory_injection` path.

One public entry point, `frame`, so no consumer can call the selector and format the
result itself (plan Risks, instruction-isolation mitigation); the helpers are private.
The two boundary literals are public constants, so a consumer that classifies an injected
block reads them through the package public API rather than this module.
"""

from __future__ import annotations

import re
import unicodedata

from agent.repository_context.models import SnapshotSection

# Fixed boundary literals, stable across consumers and testable as literals. They are
# public because a consumer that classifies an injected block needs them, and the package
# public API is the only way a consumer may reach this module.
BLOCK_START = "[repository-context]"
BLOCK_END = "[/repository-context]"

# Role names that must not survive as a tag or heading marker inside injected content:
# the roles in `ROLE_KEY_WHITELIST` plus `developer` per Decision D4.
_ROLE_NAMES = "system|user|assistant|tool|developer"

# A role tag or ChatML-style control tag becomes [tag]; content can no longer form a
# role marker from it.
_ROLE_TAG_RE = re.compile(rf"<\|?(?:{_ROLE_NAMES})\|?>", re.IGNORECASE)

# Any `<|name|>` special token the chat template tokenizer may read as a turn boundary.
_CONTROL_TOKEN_RE = re.compile(r"<\|([^<>|\n]*)\|>")

# Either boundary marker inside untrusted text, in any case and with optional whitespace
# inside the brackets. Derived from the two literals, so one definition drives both.
_BOUNDARY_RE = re.compile(
    rf"\[\s*(/?)\s*({re.escape(BLOCK_START[1:-1])})\s*\]", re.IGNORECASE
)

# A fence run of three or more backticks or tildes collapses to `~~~`, so a fence inside
# content can never read as the boundary end.
_FENCE_RE = re.compile(r"(?:```+|~~~+)")

# A heading line whose first word is a role name gets its hash run bracketed.
_ROLE_HEADING_RE = re.compile(
    r"^(#{1,6}) (" + _ROLE_NAMES + r")\b", re.MULTILINE | re.IGNORECASE
)


def _neutralize(text: str) -> str:
    """Apply the neutralization convention to one piece of content.

    Order within the step: control characters are dropped, fence runs collapse, role tags
    become brackets, `<|name|>` control tokens become brackets, boundary markers become parentheses, and role-like headings get
    their hash run bracketed. Only newline survives as a control character, and the
    marker step runs after control characters are dropped.
    """
    cleaned = "".join(
        ch for ch in text if ch == "\n" or unicodedata.category(ch) not in ("Cc", "C1")
    )
    cleaned = _FENCE_RE.sub("~~~", cleaned)
    cleaned = _ROLE_TAG_RE.sub(lambda m: f"[{m.group(0)[1:-1].strip('|')}]", cleaned)
    cleaned = _CONTROL_TOKEN_RE.sub(r"[\1]", cleaned)
    if _CONTROL_TOKEN_RE.search(cleaned):
        # Nested tokens left a new one behind: bracket every delimiter, which is one
        # pass whatever the nesting depth.
        cleaned = cleaned.replace("<|", "[").replace("|>", "]")
    cleaned = _BOUNDARY_RE.sub(r"(\1\2)", cleaned)
    cleaned = _ROLE_HEADING_RE.sub(lambda m: f"[{m.group(1)}] {m.group(2)}", cleaned)
    return cleaned


def frame(section: SnapshotSection) -> str:
    """Return the framed reference block for one selected section.

    The header retains path, heading, and authority; all three are neutralized the same
    way content is, and an empty heading (a plain-text paragraph) is left out of the
    header. The block is the only value this package returns to the turn payload.
    """
    content = _neutralize(section.content)
    heading = _neutralize(section.heading)
    path = _neutralize(section.path)
    authority = _neutralize(section.authority)
    if heading:
        header = f"{path} | {heading} | {authority}"
    else:
        header = f"{path} | {authority}"
    return f"{BLOCK_START}\n{header}\n{content}\n{BLOCK_END}"
