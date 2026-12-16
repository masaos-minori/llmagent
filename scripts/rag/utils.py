#!/usr/bin/env python3
"""scripts/rag/utils.py

Shared utilities for the RAG ingestion pipeline
(Crawler, ChunkSplitter, RagIngester, agent_rag).
"""

import logging
import math
import re
import struct
import unicodedata
from urllib.parse import urlparse

from shared.vector_validation import VectorFault, first_element_violation

from rag.models_result import SanitizeResult

MIN_TEXT_LENGTH_FOR_DETECTION = 100

# Structured log field keys for RAG lifecycle tracing
LOG_KEY_URL = "url"
LOG_KEY_DOC_ID = "doc_id"
LOG_KEY_CHUNK_ID = "chunk_id"
LOG_KEY_SOURCE_TYPE = "source_type"
LOG_KEY_STAGE_NAME = "stage_name"

# Library module — no FileHandler; caller controls log routing
logger = logging.getLogger(__name__)

# Patterns known to be used in prompt injection attacks. Each entry pairs the
# category name reported in the sanitize_document_full audit trail with the
# pattern; the names match the categories listed in
# docs/21_rag/rag_03_05_query_pipeline-augment-stages.md.
_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "ignore instructions",
        re.compile(
            r"(?i)(ignore\s+(?:(?:all|previous)\s+)*instructions?)", re.MULTILINE
        ),
    ),
    ("system prefix", re.compile(r"(?i)(system\s*:\s*)", re.MULTILINE)),
    ("system override", re.compile(r"(?i)\[SYSTEM\s*OVERRIDE\]", re.MULTILINE)),
    (
        "disregard instructions",
        re.compile(
            r"(?i)(disregard\s+(?:(?:all|prior|previous)\s+)*instructions?)",
            re.MULTILINE,
        ),
    ),
    ("new instructions", re.compile(r"(?i)(new\s+instructions?:)", re.MULTILINE)),
]

# Boundary markers for the RAG context block. Defined once in the lowest layer
# of the rag package so every formatting site imports the same strings.
RAG_BLOCK_START = "[RAG_CONTEXT_START]"
RAG_BLOCK_END = "[RAG_CONTEXT_END]"

# Neutralizes the boundary markers inside untrusted text so crawled content
# cannot close or reopen the block. Case-insensitive, tolerant of whitespace
# inside the brackets; the alternation is derived from the two constants so a
# single definition drives both.
_MARKER_PATTERN = re.compile(
    r"(?i)\[\s*"
    + re.escape(RAG_BLOCK_START[1:-1])
    + r"\s*\]|\[\s*"
    + re.escape(RAG_BLOCK_END[1:-1])
    + r"\s*\]",
    re.MULTILINE,
)

# Audit-trail category name for the boundary marker, reported by
# sanitize_document_full alongside the phrase categories above.
_MARKER_CATEGORY = "boundary marker"


def cosine_sim(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two float vectors; returns 0.0 when either has zero magnitude."""
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(y * y for y in b))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)


def sanitize_document(text: str) -> str:
    """Remove known prompt injection patterns and boundary markers; return sanitized text."""
    # Contract: returns clean text unchanged — no error on clean text.
    for _, pattern in _INJECTION_PATTERNS:
        text = pattern.sub("[REMOVED]", text)
    # Neutralize any boundary marker left in untrusted content so it cannot
    # close or reopen the RAG context block. Runs after phrase substitution.
    text = _MARKER_PATTERN.sub("[REMOVED]", text)
    return text


def sanitize_field(value: str) -> str:
    """Sanitize a single-line field (a chunk title or url).

    Collapses control characters and Unicode line/paragraph separators to
    single spaces, then applies :func:`sanitize_document`, then strips. Used
    for header fields so a title cannot start a new line that mimics a header
    or a boundary marker. Content keeps its line structure and never uses this.
    """
    collapsed = re.sub(r"[\s\u0000-\u001f\u007f\u2028\u2029]+", " ", value)
    return sanitize_document(collapsed).strip()


def sanitize_document_full(text: str) -> SanitizeResult:
    """Remove injection patterns and boundary markers; return SanitizeResult with audit trail.

    The trail records the named detection category for each match and the number of
    occurrences; it never records the matched text.
    """
    detected: list[str] = []
    counts: dict[str, int] = {}
    for category, pattern in _INJECTION_PATTERNS:
        occurrences = len(pattern.findall(text))
        if occurrences:
            detected.append(category)
            counts[category] = occurrences
            text = pattern.sub("[REMOVED]", text)
    marker_occurrences = len(_MARKER_PATTERN.findall(text))
    if marker_occurrences:
        detected.append(_MARKER_CATEGORY)
        counts[_MARKER_CATEGORY] = marker_occurrences
        text = _MARKER_PATTERN.sub("[REMOVED]", text)
    return SanitizeResult(
        text=text,
        was_sanitized=bool(detected),
        patterns_detected=detected,
        counts=counts,
    )


def format_chunk_content(
    content: str, *, max_chars: int | None = None, single_line: bool = False
) -> str:
    """Render chunk content for a prompt site: sanitize, then truncate, then flatten.

    The order is the contract (REQ-003): ``sanitize_document`` runs first, so a
    later ``max_chars`` cut can never leave a raw ``[RAG_CONTEXT_START]`` or
    ``[RAG_CONTEXT_END]`` fragment of a neutralized marker. Truncation applies
    only when *max_chars* is not ``None``; newline flattening applies only when
    *single_line* is true.
    """
    text = sanitize_document(content)
    if max_chars is not None:
        text = text[:max_chars]
    if single_line:
        text = text.replace("\n", " ")
    return text


def chunk_label(title: str, url: str) -> tuple[str, str]:
    """Return the title-or-url label and the sanitized url for a chunk header.

    Both arguments go through :func:`sanitize_field`; the label is the
    sanitized title when non-empty, otherwise the sanitized url (REQ-004).
    The url is returned separately because the header shape uses it a second
    time after the ``|`` separator.
    """
    sanitized_title = sanitize_field(title)
    sanitized_url = sanitize_field(url)
    return (sanitized_title or sanitized_url, sanitized_url)


def normalize_unicode(text: str) -> str:
    """Normalize full-width alphanumerics and variant characters via NFKC.

    NFKC converts, for example, full-width digits/Latin letters to their
    ASCII equivalents and decomposes compatibility characters.  This keeps
    RAG index tokens consistent regardless of input encoding style.

    Raises TypeError if *text* is not a str.
    """
    if not isinstance(text, str):
        raise TypeError(f"normalize_unicode expects str, got {type(text).__name__}")
    return unicodedata.normalize("NFKC", text)


def floats_to_blob(values: list[float]) -> bytes:
    """Convert a list of floats to a little-endian float32 BLOB for sqlite-vec.

    The sqlite-vec MATCH operator requires embeddings stored as
    little-endian 32-bit floats packed contiguously in a BLOB.

    Raises TypeError  if *values* is not a list.
    Raises ValueError if *values* is empty, contains non-numeric elements,
                      contains non-finite values (NaN, inf, -inf), or contains
                      values outside the float32 range. Booleans are not numeric here.
    Raises struct.error if a residual packing failure occurs after validation.
    """
    _validate_float_list(values)
    try:
        return struct.pack(f"<{len(values)}f", *values)
    except struct.error as exc:
        logger.error("Failed to pack %d floats into BLOB: %s", len(values), exc)
        raise


def validate_url(url: str) -> bool:
    """Return True if the URL has a valid http/https scheme and a non-empty netloc."""
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


# ------------------------------------------------------------------
# Private helpers
# ------------------------------------------------------------------


def _validate_float_list(values: list[float]) -> None:
    """Guard: ensure *values* is a non-empty list of finite numeric elements.

    Booleans, strings and null are rejected; the element rules are the shared
    embedding contract in `shared.vector_validation`. No length rule applies here.
    """
    if not isinstance(values, list):
        raise TypeError(
            f"floats_to_blob expects list[float], got {type(values).__name__}",
        )
    if not values:
        raise ValueError("floats_to_blob received an empty list.")
    violation = first_element_violation(values)
    if violation is None:
        return
    i = violation.index
    if violation.fault is VectorFault.NOT_NUMERIC:
        raise ValueError(
            f"floats_to_blob: element {i} must be numeric, got {violation.type_name}",
        )
    if violation.fault is VectorFault.NON_FINITE:
        raise ValueError(
            f"floats_to_blob: element {i} is not finite ({violation.value_repr})",
        )
    raise ValueError(
        f"floats_to_blob: element {i} is out of float32 range ({violation.value_repr})",
    )
