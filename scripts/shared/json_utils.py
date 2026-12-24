#!/usr/bin/env python3
"""scripts/shared/json_utils.py

String-producing JSON serialization helpers.

orjson.dumps() returns bytes; this module provides convenience functions
that return str directly, reducing the chance of bytes/string mistakes.

All functions use orjson for speed and deterministic output (sort_keys=True by default).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import orjson

if TYPE_CHECKING:
    from httpx import Response


def dumps(obj: object, option: int | None = orjson.OPT_SORT_KEYS) -> str:
    """Serialize obj to a JSON string.

    Wrapper around orjson.dumps().decode() that returns str directly.
    Uses sort_keys=True by default for deterministic output.

    Args:
        obj: Object to serialize.
        option: orjson option flags (default: OPT_SORT_KEYS).

    Returns:
        JSON string representation of obj.

    Example:
        >>> dumps({"key": "value"})
        '{"key":"value"}'
        >>> dumps([1, 2, 3], option=orjson.OPT_INDENT_2)
        '[\\n  1,\\n  2,\\n  3\\n]'
    """
    return orjson.dumps(obj, option=option).decode()


def format_iso_utc(value: datetime) -> str:
    """Format a timezone-aware datetime as ISO 8601 UTC: YYYY-MM-DDTHH:MM:SSZ.

    This is the single owner of the production timestamp format: every caller that
    needs the ``Z`` form goes through here so the format cannot drift. Fractional
    seconds are truncated, matching the strings stored today.

    Naive datetimes raise ``ValueError`` because an unaware value has no UTC instant
    to format. A non-UTC aware value is converted with ``astimezone(UTC)``.

    Args:
        value: Timezone-aware datetime.

    Returns:
        ISO-8601 UTC string with second precision.

    Raises:
        ValueError: If ``value`` is naive (``tzinfo`` is None).
    """
    if value.tzinfo is None:
        raise ValueError(
            f"format_iso_utc: naive datetime {value!r} (expected a UTC-aware value)"
        )
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def now_iso() -> str:
    """Return current time as ISO 8601 string: YYYY-MM-DDTHH:MM:SSZ.

    Delegates to :func:`format_iso_utc`, which is the single owner of the format,
    so it cannot drift across the codebase.
    """
    return format_iso_utc(datetime.now(UTC))


def now_iso_raw() -> str:
    """Return current time as ISO 8601 string via datetime.isoformat().

    Wrapper around datetime.now(UTC).isoformat() that centralizes the call
    so it cannot drift across the codebase. Produces output like
    '2026-07-13T12:00:00+00:00'.
    """
    return datetime.now(UTC).isoformat()


def parse_iso_utc(value: str) -> datetime:
    """Parse a strict UTC ISO-8601 timestamp into a timezone-aware UTC datetime.

    Accepted forms: ``YYYY-MM-DDTHH:MM:SSZ`` (the production :func:`now_iso`
    format), explicit offsets (``+09:00``-style, converted to UTC), and
    optional fractional seconds.

    Naive strings (no ``Z``/offset), malformed strings, and non-``str`` input
    raise ``ValueError``. This is the only ISO parser the workflow package may
    use: a stored timestamp must never be reinterpreted as a local time.

    Args:
        value: ISO-8601 timestamp string with ``Z`` or an explicit offset.

    Returns:
        Timezone-aware UTC datetime.

    Raises:
        ValueError: If the value is not a str, is naive, or is malformed.
    """
    if not isinstance(value, str):
        raise ValueError(
            f"parse_iso_utc: expected str, got {type(value).__name__}: {value!r}"
        )
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(
            f"parse_iso_utc: malformed timestamp {value!r}: {exc}"
        ) from exc
    if parsed.tzinfo is None:
        raise ValueError(
            f"parse_iso_utc: naive timestamp {value!r} (expected 'Z' or an offset)"
        )
    return parsed.astimezone(UTC)


def serialized_length(obj: object) -> int:
    """Return the byte length of obj when serialized to JSON.

    Wrapper around ``len(orjson.dumps(obj))`` that centralizes the serialization
    so it cannot drift across the codebase.
    """
    return len(orjson.dumps(obj))


def tool_call_serialized_length(tool_call: object) -> int:
    """Return the byte length of a tool call dict when serialized to JSON.

    Delegates to :func:`serialized_length`, which centralizes the
    serialization so it cannot drift across the codebase.
    """
    return serialized_length(tool_call)


def parse_http_json(resp: Response) -> dict[str, Any]:
    """Parse an HTTP response body as JSON and return a dict.

    Wrapper around ``orjson.loads(resp.content)`` that centralizes the
    deserialization so it cannot drift across the codebase.

    Args:
        resp: An object with a ``content`` attribute (e.g. httpx.Response).

    Returns:
        Parsed JSON dict.

    Raises:
        ValueError: If the parsed value is not a dict or the body is invalid JSON.
    """
    try:
        data = orjson.loads(resp.content)
    except orjson.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON dict, got {type(data).__name__}: {data!r}")
    return data


def parse_http_json_value(resp: Response) -> object:
    """Parse an HTTP response body as JSON and return the value of any type.

    Same decoding and error contract as :func:`parse_http_json`, without the
    dict check: use it where the body may be a list (for example an embed
    response), so the caller can decide which shapes it accepts.

    Args:
        resp: An object with a ``content`` attribute (e.g. httpx.Response).

    Returns:
        The decoded JSON value (dict, list, or scalar).

    Raises:
        ValueError: If the body is invalid JSON.
    """
    try:
        return orjson.loads(resp.content)
    except orjson.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc


def extract_llm_content(data: dict[str, Any]) -> str:
    """Extract and validate content text from an OpenAI-compatible chat completion response.

    Validates the nested structure: choices → choices[0] → message → content.

    Empty string content is valid input — the function returns ``""`` (stripped empty
    string), not ``None``. Callers should check for empty content if they consider it
    an error condition.

    Args:
        data: Raw LLM response dict.

    Returns:
        Stripped content string. May be empty if the API returned empty content.

    Raises:
        ValueError: If the response is malformed, missing expected fields, or
            ``content`` is not a string type (e.g., null).
    """
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Missing or empty 'choices' in LLM response")
    first = choices[0]
    if not isinstance(first, dict):
        raise ValueError("choices[0] is not a dict")
    message = first.get("message")
    if not isinstance(message, dict):
        raise ValueError("choices[0].message is not a dict")
    content = message.get("content")
    if not isinstance(content, str):
        raise ValueError(f"content is not a str, got {type(content).__name__}")
    return content.strip()
