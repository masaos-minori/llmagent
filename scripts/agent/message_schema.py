"""scripts/agent/message_schema.py — Schema validation for conversation history messages.

Prevents LLM from manipulating ephemeral message filtering by injecting/removing
keys like ``_ephemeral`` or ``_memory_injected``.

Ephemeral key injection is restricted to trusted sources only (command handlers).

Ephemeral keys are enforced at append time by ``validate_message()`` through
``TRUSTED_SOURCES``, and at persistence time by the repository's source-independent
filter. ``is_trusted_source()`` and ``get_allowed_ephemeral_keys()`` are kept as the
public read API of ``TRUSTED_SOURCES`` (an intentional contract owned by this module,
pinned by the security suite) and are not on either enforcement path.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

# ── Trusted sources authorized to inject ephemeral keys ──────────────────────

TRUSTED_SOURCES: dict[str, set[str]] = {
    "cmd_handler": {"_ephemeral"},
    "memory_injection": {"_memory_injected"},
    "loop_guard": {"_ephemeral"},
}

# All ephemeral keys authorized for at least one trusted source, derived from
# TRUSTED_SOURCES so this set cannot drift out of sync with it.
_ALL_EPHEMERAL_KEYS: frozenset[str] = frozenset().union(*TRUSTED_SOURCES.values())

# ── Allowed keys per message role ────────────────────────────────────────────

ROLE_KEY_WHITELIST: dict[str, set[str]] = {
    "system": {"role", "content", "importance", "pinned"},
    "user": {"role", "content", "importance", "pinned"},
    "assistant": {"role", "content", "tool_calls", "importance", "pinned"},
    "tool": {"role", "content", "tool_call_id", "name", "importance", "pinned"},
}


@dataclass(frozen=True)
class ValidationResult:
    """Result of message schema validation."""

    success: bool
    reason: str = ""


def validate_message(msg: dict) -> ValidationResult:
    """Validate *msg* against the strict schema.

    Required fields: ``role``, ``content``.
    Optional fields must be in the allowed whitelist for that role.
    Ephemeral keys are only allowed when the message carries a trusted ``source`` field.
    """
    if "role" not in msg:
        return ValidationResult(False, "Missing 'role' field")
    if "content" not in msg:
        return ValidationResult(False, "Missing 'content' field")

    role = msg["role"]
    if role not in ROLE_KEY_WHITELIST:
        return ValidationResult(False, f"Unknown role: {role}")

    allowed_keys = ROLE_KEY_WHITELIST[role]
    extra_keys = set(msg.keys()) - allowed_keys
    if extra_keys:
        # Check if extra keys are ephemeral keys injected by an untrusted source
        ephemeral_keys = extra_keys & _ALL_EPHEMERAL_KEYS
        if ephemeral_keys:
            source = msg.get("source", "")
            if source not in TRUSTED_SOURCES:
                return ValidationResult(
                    False,
                    f"Ephemeral keys not allowed for source '{source}': {ephemeral_keys}",
                )
            allowed_ephemeral = TRUSTED_SOURCES[source]
            unauthorized = ephemeral_keys - allowed_ephemeral
            if unauthorized:
                return ValidationResult(
                    False,
                    f"Unauthorized ephemeral keys for source '{source}': {unauthorized}",
                )
        else:
            return ValidationResult(False, f"Unexpected keys: {extra_keys}")

    return ValidationResult(True)


def is_ephemeral_message(msg: Mapping[str, Any]) -> bool:
    """True when *msg* carries any ephemeral key of ``TRUSTED_SOURCES``.

    Key presence decides, not the key's value: a message with a falsy flag is
    ephemeral too, so persistence, turn cleanup, and undo treat it alike.
    """
    return not _ALL_EPHEMERAL_KEYS.isdisjoint(msg)


def is_trusted_source(source_id: str) -> bool:
    """Check if *source_id* is authorized to inject ephemeral keys."""
    return source_id in TRUSTED_SOURCES


def get_allowed_ephemeral_keys(source_id: str) -> set[str]:
    """Get ephemeral keys allowed for a trusted source."""
    if source_id in TRUSTED_SOURCES:
        return TRUSTED_SOURCES[source_id]
    return set()


def unexpected_message_keys(msg: dict) -> set[str]:
    """Return the keys of *msg* outside the role's allowed keys and the authorized ephemeral keys.

    Uses ROLE_KEY_WHITELIST for the role (falling back to {'role', 'content'} for an
    unknown role) plus the ephemeral keys authorized in TRUSTED_SOURCES, so the result
    never duplicates a key list and stays in sync with validate_message.
    """
    allowed = set(ROLE_KEY_WHITELIST.get(msg.get("role") or "", {"role", "content"}))
    allowed.update(_ALL_EPHEMERAL_KEYS)
    return set(msg.keys()) - allowed
