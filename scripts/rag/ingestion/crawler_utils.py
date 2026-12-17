#!/usr/bin/env python3
"""scripts/rag/ingestion/crawler_utils.py

Pure-function utilities for WebCrawler: URL helpers, content extraction,
language detection, target URL parsing, and the redirect trust-boundary policy
helpers.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
import socket
import tomllib
from collections.abc import Collection
from pathlib import Path
from urllib.parse import ParseResult, urldefrag, urljoin, urlparse

import trafilatura
from bs4 import BeautifulSoup

from rag.utils import MIN_TEXT_LENGTH_FOR_DETECTION, validate_url

logger = logging.getLogger(__name__)

# Lang constants: the hint validators (parse_targets_file, parse_target_urls) are the
# enforcement point; the guards that read these constants are a backstop for callers
# that bypass config validation.
# Supported language codes for resolved (output) lang values
_SUPPORTED_LANGS: frozenset[str] = frozenset({"en", "ja"})
# Valid hint lang values including "auto" for per-page CJK-ratio detection
_VALID_HINT_LANGS: frozenset[str] = _SUPPORTED_LANGS | {"auto"}
# CJK character ratio threshold above which text is classified as Japanese
_CJK_RATIO_THRESHOLD: float = 0.1

# Expected element count for target_urls entries: [url, lang]
_TARGET_URL_ENTRY_LENGTH = 2

# Hop vocabulary shared by the page loop (http_fetcher) and the robots.txt loop
# (robots), so a redirect policy change is made in one place only.
# Status codes that represent a redirect the hop loop must resolve itself.
REDIRECT_STATUSES: frozenset[int] = frozenset({301, 302, 303, 307, 308})
# Hard bound on redirect hops, shared by both loops; a loop or an over-long
# chain past this returns the failed outcome with a distinct log.
MAX_REDIRECT_HOPS = 8


def _validate_target_url(url: str) -> bool:
    """Return True when url has an accepted scheme (http, https, or file).

    Unlike validate_url() in rag.utils, this function also accepts file://
    URIs used by the --targets-file crawl path.
    """
    from urllib.parse import urlparse

    scheme = urlparse(url).scheme
    return scheme in {"http", "https", "file"}


def parse_targets_file(path: Path) -> list[tuple[str, str]]:
    """Read a TOML targets file and return validated (url, lang) pairs.

    The file must contain a ``target_urls`` key with a list of [url, lang] 2-element
    lists, the same shape as ``target_urls = [[url, lang], ...]`` in
    ``config/crawler.toml``.

    Raises:
        FileNotFoundError: when the file does not exist.
        ValueError: when an entry has an unsupported URL scheme or an invalid
            lang value.
    """
    raw_text = path.read_text(encoding="utf-8")
    data = tomllib.loads(raw_text)
    target_raw: list[list[str]] = data.get("target_urls", [])
    result: list[tuple[str, str]] = []
    for i, entry in enumerate(target_raw):
        if (
            not isinstance(entry, list | tuple)
            or len(entry) != _TARGET_URL_ENTRY_LENGTH
        ):
            raise ValueError(
                f"targets-file entry [{i}] must be a 2-element list [url, lang]"
            )
        url, lang = str(entry[0]), str(entry[1])
        if not _validate_target_url(url):
            raise ValueError(
                f"targets-file entry [{i}]: unsupported URL scheme in {url!r} (must be http, https, or file)"
            )
        if lang not in _VALID_HINT_LANGS:
            raise ValueError(
                f"targets-file entry [{i}]: unsupported lang {lang!r} (must be one of {sorted(_VALID_HINT_LANGS)})"
            )
        result.append((url, lang))
    return result


# Unicode code point ranges for CJK character detection in detect_lang()
_HIRAGANA_KATAKANA_START = "぀"
_HIRAGANA_KATAKANA_END = "ヿ"
_CJK_UNIFIED_START = "一"
_CJK_UNIFIED_END = "鿿"
_CJK_EXT_A_START = "㐀"
_CJK_EXT_A_END = "䶿"


def url_to_slug(url: str) -> str:
    """Convert a URL to a filesystem-safe ASCII slug (max 80 chars).

    Strips scheme, replaces non-alphanumeric chars with hyphens.
    Example: https://ziglang.org/documentation/ -> ziglang.org-documentation
    """
    slug = re.sub(r"^https?://", "", url)
    slug = re.sub(r"[^a-zA-Z0-9._-]", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug.strip("-")[:80]


def normalize_url(url: str) -> str:
    """Normalize a URL by stripping the fragment and trailing slash.

    Canonical for queue entries and persisted URLs. The page loop applies the
    trailing-slash strip to hop targets; the shared resolver
    (:func:`resolve_redirect_target`) does not strip it, because on the robots
    path a slash change alters both the request and the ``robotparser``
    prefix-rule match.
    """
    url, _ = urldefrag(url)
    return url.rstrip("/")


def resolve_redirect_target(current_url: str, location: str) -> str:
    """Resolve a redirect ``location`` against ``current_url`` and drop the fragment.

    No trailing-slash strip: the caller's hop decision must see the target exactly
    as the resolver produced it, so the robots path keeps its prefix-rule match.
    """
    target, _ = urldefrag(urljoin(current_url, location))
    return target


def origin_of(url: str) -> str:
    """Return the origin spelling ``scheme://netloc`` for ``url``.

    Keeps the non-default port, so the robots cache key and the hop anchor stay
    distinct for a host serving a non-default port.
    """
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def same_host(url: str, base: str) -> bool:
    """Return True when ``url`` and ``base`` share the same hostname.

    The single origin comparison used by :func:`same_origin` and the hop decision
    point. Ports are not compared.
    """
    return urlparse(url).hostname == urlparse(base).hostname


def same_origin(url: str, base: str) -> bool:
    """Return True if url and base share the same origin (scheme + hostname).

    The hostname part is :func:`same_host`, so default and non-default ports are
    not compared.
    """
    p1, p2 = urlparse(url), urlparse(base)
    return p1.scheme == p2.scheme and same_host(url, base)


def redirect_allowed(origin: str, target: str) -> bool:
    """Return True when a redirect hop may be followed from the crawl origin.

    Compares the hop ``target`` against the crawl ``origin`` by hostname, so a
    same-host redirect is allowed; a single http-to-https scheme upgrade is
    permitted while a downgrade (https to http) is refused. Default ports are
    normalized away via ``urlparse.hostname``, so ``http://example.com`` and
    ``https://example.com`` compare equal. A different host is refused here; the
    caller then judges the hop's own destination with :func:`resolve_and_classify`.
    """
    p_origin = urlparse(origin)
    p_target = urlparse(target)
    if not same_host(origin, target):
        return False
    o_scheme, t_scheme = p_origin.scheme, p_target.scheme
    if o_scheme != t_scheme:
        return o_scheme == "http" and t_scheme == "https"
    return True


def _ip_is_public(ip: str) -> bool:
    """Return True when a single resolved address is a global (public) address.

    Fails closed: an unparseable address is treated as non-public. An address is
    public only when it is not private, loopback, link-local, reserved,
    multicast, or unspecified.
    """
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return (
        not address.is_private
        and not address.is_loopback
        and not address.is_link_local
        and not address.is_reserved
        and not address.is_multicast
        and not address.is_unspecified
    )


def host_is_allowlisted(host: str, allowlist: Collection[str]) -> bool:
    """Return True when the host is an exact member of the allowlist.

    No normalization: entries are compared exactly as configured, per the Plan's
    explicit allowlist contract.
    """
    return host in allowlist


async def resolve_and_classify(
    host: str,
    allowlist: Collection[str],
    pin: str | None = None,
) -> str | None:
    """Resolve the host once and return the first validated address, or None.

    This is the single policy point the fetcher and robots rows call: it takes
    the allowlist as an explicit parameter (this module has no config access)
    and resolves once with the running event loop's asynchronous resolver, so the
    returned address is the one the caller connects to. When the host is
    allowlisted and a pin is given, every answer must equal the pinned address;
    a mismatch returns None so the caller fails closed. Otherwise every answer
    must pass :func:`_ip_is_public`. A failed lookup or an empty answer set
    returns None.
    """
    try:
        addr_infos = await asyncio.get_event_loop().getaddrinfo(host, None)
    except (socket.gaierror, OSError, RuntimeError) as e:
        logger.debug("resolve %s failed: %s", host, e)
        return None
    if not addr_infos:
        return None
    answers = sorted(
        info[4][0].split("%", 1)[0] if "%" in info[4][0] else info[4][0]
        for info in addr_infos
    )
    if host_is_allowlisted(host, allowlist):
        # The allowlist is a narrowing exception, not a wildcard: when a pin is
        # given, every answer must still equal it (rebinding guard).
        if pin is None or all(answer == pin for answer in answers):
            return answers[0]
        return None
    if all(_ip_is_public(answer) for answer in answers):
        return answers[0]
    return None


def pinned_url(parsed: ParseResult, address: str) -> str:
    """Return the request URL whose netloc is the judged ``address``.

    One shape for the pinned connection, shared by the fetcher and the robots
    rows: IPv6 literals are bracketed and the port is preserved. Formatting
    only — the ``Host`` header and the TLS server name stay with each caller.
    """
    netloc = f"[{address}]" if ":" in address else address
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"
    return str(parsed._replace(netloc=netloc).geturl())


async def host_is_public(host: str) -> bool:
    """Return True when every address ``host`` resolves to is public.

    Resolves once with the running event loop's asynchronous resolver (so it
    never blocks the loop on a synchronous getaddrinfo) and applies
    :func:`_ip_is_public` to each result. A resolution failure or an empty
    result fails closed and returns False. Name resolution here is before the
    request and is not pinned to the connection, so a DNS-rebinding attacker is
    not fully excluded.

    This is a pre-request classification helper: the crawl fetch path judges hosts
    with :func:`resolve_and_classify` and connects to :func:`pinned_url`, so it
    does not call this function.
    """
    try:
        addr_infos = await asyncio.get_event_loop().getaddrinfo(host, None)
    except (socket.gaierror, OSError, RuntimeError) as e:
        logger.debug("resolve %s failed: %s", host, e)
        return False
    # No addresses returned: the host could not be established as public, so
    # fail closed rather than treating an empty result as vacuously public.
    if not addr_infos:
        return False
    for info in addr_infos:
        ip = info[4][0]
        if "%" in ip:
            ip = ip.split("%", 1)[0]
        if not _ip_is_public(ip):
            return False
    return True


def extract_text(soup: BeautifulSoup) -> str:
    """Remove noise tags and extract body text via Trafilatura; fall back to BS4."""
    noise_tags = ["nav", "footer", "aside", "script", "style", "noscript"]
    for tag in soup.find_all(noise_tags):
        tag.decompose()
    text = trafilatura.extract(
        str(soup),
        include_comments=False,
        include_tables=True,
        no_fallback=False,
        target_language=None,
    )
    fallback = soup.get_text(separator="\n", strip=True)
    extracted: str = text or fallback
    return extracted.strip()


def detect_lang(text: str) -> str | None:
    """Detect language by CJK character ratio.

    Returns 'ja' when CJK ratio >= _CJK_RATIO_THRESHOLD, 'en' otherwise.
    Returns None for texts shorter than 100 characters (too short for reliable
    detection).
    """
    if len(text) < MIN_TEXT_LENGTH_FOR_DETECTION:
        return None
    # Count Hiragana, Katakana, and CJK Unified Ideographs (incl. Extension A)
    cjk_count = sum(1 for c in text if _is_cjk_char(c))
    return "ja" if cjk_count / len(text) >= _CJK_RATIO_THRESHOLD else "en"


def resolve_auto_lang(text: str) -> str:
    """Single owner of the 'auto' hint rule: detect by CJK ratio, fall back to 'en'.

    Short text yields 'en' because detect_lang guards on MIN_TEXT_LENGTH_FOR_DETECTION
    and returns None, so this answer moves if that guard moves.
    """
    return detect_lang(text) or "en"


def _is_cjk_char(c: str) -> bool:
    """Check if a character is CJK (Hiragana, Katakana, or CJK Unified Ideograph)."""
    return (
        (_HIRAGANA_KATAKANA_START <= c <= _HIRAGANA_KATAKANA_END)
        or (_CJK_UNIFIED_START <= c <= _CJK_UNIFIED_END)
        or (_CJK_EXT_A_START <= c <= _CJK_EXT_A_END)
    )


def parse_target_urls(target_raw: list[list[str]]) -> list[tuple[str, str]]:
    """Validate and parse the target_urls config list into (url, lang) tuples."""
    result: list[tuple[str, str]] = []
    for entry in target_raw:
        if not isinstance(entry, list | tuple):
            raise ValueError(
                "Each entry in target_urls must be a 2-element list of [url, lang]",
            )
        if len(entry) != _TARGET_URL_ENTRY_LENGTH:
            raise ValueError(
                "Each entry in target_urls must be a 2-element list of [url, lang]",
            )
        url_raw, lang_raw = str(entry[0]), str(entry[1])
        if not isinstance(url_raw, str):
            raise ValueError(
                f"target_urls entry must be [str, str], got [{type(url_raw).__name__}, {type(lang_raw).__name__}]"
            )
        if not isinstance(lang_raw, str):
            raise ValueError(
                f"target_urls entry must be [str, str], got [{type(url_raw).__name__}, {type(lang_raw).__name__}]"
            )
        url, lang = url_raw, lang_raw
        if not validate_url(url):
            raise ValueError(f"Invalid URL in target_urls: {url!r}")
        if lang not in _VALID_HINT_LANGS:
            raise ValueError(
                f"Unsupported lang {lang!r} in target_urls (must be one of {sorted(_VALID_HINT_LANGS)})",
            )
        result.append((url, lang))
    return result
