#!/usr/bin/env python3
"""scripts/rag/ingestion/http_fetcher.py

HttpFetcher: owns HTTP fetching concern (retry, conditional headers, redirect hops).
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from http import HTTPStatus
from typing import TYPE_CHECKING
from urllib.parse import urlparse

import httpx

from rag.ingestion.crawler_utils import (
    MAX_REDIRECT_HOPS,
    REDIRECT_STATUSES,
    pinned_url,
    redirect_allowed,
    resolve_and_classify,
    resolve_redirect_target,
    same_host,
)

if TYPE_CHECKING:
    from db.helper import SQLiteHelper

    from rag.ingestion.robots import RobotsCache

logger = logging.getLogger(__name__)

# Content types accepted before any parse call (ragrem008, AC-3); anything
# else, including binaries, is refused before the HTML parser runs.
_ACCEPTED_CONTENT_TYPES: frozenset[str] = frozenset(
    {"text/html", "application/xhtml+xml"}
)


@dataclass(frozen=True)
class Fetched:
    html: str
    etag: str | None
    last_modified: str | None
    final_url: str


@dataclass(frozen=True)
class NotModified:
    pass


@dataclass(frozen=True)
class FetchFailed:
    pass


FetchResult = Fetched | NotModified | FetchFailed


async def read_body_within_limit(
    response: httpx.Response, max_bytes: int
) -> bytes | None:
    """Return the body bytes of a streamed response when within ``max_bytes``, else None.

    The guarantee is enforced at download time: an over-cap ``Content-Length``
    closes the response before any body read; a lying or unparseable header cannot
    be trusted, so the streamed running total decides, aborting and closing as soon
    as it passes the bound. The response is closed on every over-limit exit. A read
    error propagates to the caller, which closes the response. The assembled bytes
    are returned because a streamed response never exposes them through
    ``response.content``.
    """
    raw = response.headers.get("Content-Length")
    if raw is not None:
        try:
            if int(raw) > max_bytes:
                await response.aclose()
                return None
        except ValueError:
            pass
    total = 0
    chunks: list[bytes] = []
    async for chunk in response.aiter_bytes():
        total += len(chunk)
        if total > max_bytes:
            await response.aclose()
            return None
        chunks.append(chunk)
    return b"".join(chunks)


class HttpFetcher:
    """Owns HTTP fetching: retrying fetch, conditional-header lookup, and redirect hops."""

    def __init__(
        self,
        *,
        fetch_retry: int,
        fetch_timeout: float,
        rag_db_path: str,
        allowed_private_hosts: Iterable[str],
        max_body_bytes: int,
        skip_external: bool,
    ) -> None:
        self._fetch_retry: int = int(fetch_retry)
        self._fetch_timeout: float = float(fetch_timeout)
        self._rag_db_path: str = str(rag_db_path)
        # Network policy inputs (ragrem008): the explicit allowlist and the body
        # bound. Both are required keys per the config row; the documented default
        # for the bound is applied at the parse point in
        # scripts/rag/ingestion/crawler.py, so a caller that omits either value
        # fails here at construction (fail-closed).
        self._allowlist: tuple[str, ...] = tuple(allowed_private_hosts)
        self._max_body_bytes: int = int(max_body_bytes)
        # crawlrev001: the flag gates redirect hops as well as links. It arrives as
        # an argument from the single parse point, the same source LinkDiscovery
        # uses; the documented default is applied at the parse point.
        self._skip_external: bool = bool(skip_external)

    async def fetch_html(
        self,
        url: str,
        client: httpx.AsyncClient,
        extra_headers: dict[str, str] | None = None,
        origin: str | None = None,
        robots_cache: RobotsCache | None = None,
        conditional_lookup: Callable[[str], dict[str, str] | None] | None = None,
    ) -> FetchResult:
        """Fetch HTML and follow redirects hop by hop until a non-redirect response or a refusal.

        ``origin`` is the crawl start URL (``scheme://netloc``). The initial URL
        and every hop, same-host hops included, pass through the policy point
        (:func:`resolve_and_classify`) before a request is made, and the request
        is made to the judged address with the original host preserved as the
        ``Host`` header and as the TLS server name. A response is accepted only
        when its content type is one of :data:`_ACCEPTED_CONTENT_TYPES` and its
        body is within ``max_body_bytes``; the content-type gate runs on headers
        only, and the body bound is enforced at download time — the streamed
        read aborts as soon as the running total passes the bound and an
        over-cap ``Content-Length`` closes the response before any body read.
        Responses that are not accepted are closed without reading their body.
        Returns ``Fetched`` (with the final accepted URL) on a 200,
        ``NotModified`` on a 304, and ``FetchFailed`` on retry exhaustion, a
        missing Location header, a refused hop, a refused destination address, a
        refused content type, an oversized body, or a chain longer than
        :data:`MAX_REDIRECT_HOPS`.
        """
        req_headers = dict(extra_headers or {})
        hop_headers = req_headers
        judged: dict[str, str] = {}
        origin_host = urlparse(origin).hostname if origin else None
        current_url = url
        for _hop in range(MAX_REDIRECT_HOPS):
            parsed = urlparse(current_url)
            host = parsed.hostname
            if host is None:
                logger.error(
                    "refused destination: %s (non-public destination)", current_url
                )
                return FetchFailed()
            address = await self._pinned_address(host, judged, origin_host)
            if address is None:
                logger.error(
                    "refused destination: %s (non-public destination)", current_url
                )
                return FetchFailed()
            response = await self._request_with_retry(
                pinned_url(parsed, address),
                self._request_headers(hop_headers, parsed.netloc),
                client,
                extensions={"sni_hostname": host},
            )
            if response is None:
                return FetchFailed()
            if (
                response.status_code == HTTPStatus.NOT_MODIFIED
                or response.status_code not in REDIRECT_STATUSES
            ):
                return await self._final_result(response, current_url)
            target = await self._allowed_redirect(
                response, current_url, origin, robots_cache, judged, client
            )
            if target is None:
                return FetchFailed()
            current_url = target
            if conditional_lookup is not None:
                hop_headers = conditional_lookup(current_url) or {}
        logger.error(
            "redirect chain exceeds %d hops, refusing: %s",
            MAX_REDIRECT_HOPS,
            url,
        )
        return FetchFailed()

    async def _pinned_address(
        self, host: str, judged: dict[str, str], origin_host: str | None
    ) -> str | None:
        """Return the address to connect to for `host`, judging each host only once."""
        address = judged.get(host)
        if address is None:
            address = await resolve_and_classify(
                host,
                self._allowlist,
                judged.get(origin_host) if origin_host else None,
            )
            if address is not None:
                judged[host] = address
        return address

    async def _final_result(
        self, response: httpx.Response, current_url: str
    ) -> FetchResult:
        """Convert the response that ends the redirect chain into a fetch result."""
        if response.status_code == HTTPStatus.NOT_MODIFIED:
            await response.aclose()
            logger.info(
                "%s Not Modified: %s",
                HTTPStatus.NOT_MODIFIED,
                current_url,
            )
            return NotModified()
        if not self._content_type_ok(response):
            await response.aclose()
            logger.error(
                "refused content type: %s (%s)",
                current_url,
                response.headers.get("Content-Type") or "missing",
            )
            return FetchFailed()
        try:
            body = await read_body_within_limit(response, self._max_body_bytes)
        except httpx.HTTPError as e:
            logger.error("failed to read body: %s (%s)", current_url, e)
            return FetchFailed()
        finally:
            await response.aclose()
        if body is None:
            logger.error(
                "refused body size: %s (max_body_bytes %d)",
                current_url,
                self._max_body_bytes,
            )
            return FetchFailed()
        return self._build_fetched(response, current_url, body)

    async def _allowed_redirect(
        self,
        response: httpx.Response,
        current_url: str,
        origin: str | None,
        robots_cache: RobotsCache | None,
        judged: dict[str, str],
        client: httpx.AsyncClient,
    ) -> str | None:
        """Close the redirect response and return its target, or None when refused."""
        target = self._redirect_target(response, current_url)
        if target is None:
            await response.aclose()
            return None
        if target == current_url:
            await response.aclose()
            logger.error("refused redirect hop: %s (self-redirect refused)", target)
            return None
        allowed, reason = await self._hop_policy(
            origin, target, robots_cache, judged, client
        )
        await response.aclose()
        if not allowed:
            logger.error("refused redirect hop: %s (%s)", target, reason)
            return None
        return target

    async def _request_with_retry(
        self,
        url: str,
        req_headers: dict[str, str],
        client: httpx.AsyncClient,
        extensions: dict[str, str] | None = None,
    ) -> httpx.Response | None:
        """Request ``url`` with back-off retries; return the response or None after retry exhaustion.

        ``extensions`` carries the TLS server name (``sni_hostname``) read by
        httpcore, so the connection to the judged literal address keeps the
        original host as the TLS server name. The retry and status handling is
        unchanged. The response is sent with ``stream=True`` so the caller's
        bounded read controls how much of the body is downloaded; an error
        response is closed before the next attempt and before raising.
        """
        for i in range(self._fetch_retry):
            try:
                request = client.build_request(
                    "GET", url, headers=req_headers, extensions=extensions
                )
                response = await client.send(request, stream=True)
                # Only 4xx/5xx responses are real fetch errors worth retrying.
                # ``is_error`` is False for 2xx, 304, and redirects, so those
                # pass through to their upstream handling instead of raising.
                if response.is_error:
                    await response.aclose()
                    response.raise_for_status()
                return response
            except httpx.HTTPError as e:
                logger.warning(
                    "fetch failed (%s/%s) %s: %s",
                    i + 1,
                    self._fetch_retry,
                    url,
                    e,
                )
                if i < self._fetch_retry - 1:
                    await asyncio.sleep(min(2**i, 10))
        logger.warning("fetch failed after %s retries: %s", self._fetch_retry, url)
        return None

    async def _hop_policy(
        self,
        origin: str | None,
        url: str,
        robots_cache: RobotsCache | None = None,
        judged: dict[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> tuple[bool, str]:
        """Return ``(allowed, reason)`` for following a redirect hop to ``url``.

        While ``skip_external`` is on, the origin rule (:func:`redirect_allowed`)
        governs every hop, not only the same-host hop: a hop to a host other
        than the crawl start host is refused with ``cross-origin hop refused``,
        and a same-host scheme downgrade with ``same-host downgrade refused``.
        With the flag off, the address policy alone decides the hop, as before
        (crawlrev001, Option A). The address check runs for same-host hops too
        (ragrem008). When ``judged`` is supplied, the judged address is recorded
        there so the request is pinned to the address that was judged (single
        resolution per hop, the rebinding guard). A configured robots cache
        answers for a cross-origin hop only after the hop host's parser is
        loaded, so ``robots denied`` comes from a loaded parser rather than an
        empty cache.
        """
        origin_host = urlparse(origin).hostname if origin else None
        url_host = urlparse(url).hostname
        if url_host is None:
            return False, "non-public destination"
        if self._skip_external and origin and origin_host is not None:
            if not same_host(url, origin):
                return False, "cross-origin hop refused"
            if not redirect_allowed(origin, url):
                return False, "same-host downgrade refused"
        address = await self._judge_hop_address(url_host, origin_host, judged)
        if address is None:
            return False, "non-public destination"
        if robots_cache is not None:
            if client is not None and (origin is None or not same_host(url, origin)):
                await self._load_hop_parser(robots_cache, url, client)
            if not robots_cache.is_allowed(url):
                return False, "robots denied"
        return True, ""

    async def _judge_hop_address(
        self,
        url_host: str,
        origin_host: str | None,
        judged: dict[str, str] | None,
    ) -> str | None:
        """Resolve the hop host once, reusing the judged cache when it holds it.

        Mechanical helper for the decision point (it decides nothing); records
        the judged address in ``judged`` so the request is pinned to it.
        """
        address = judged.get(url_host) if judged is not None else None
        if address is None:
            address = await resolve_and_classify(
                url_host,
                self._allowlist,
                judged.get(origin_host) if judged is not None and origin_host else None,
            )
            if judged is not None and address is not None:
                judged[url_host] = address
        return address

    async def _load_hop_parser(
        self,
        robots_cache: RobotsCache,
        url: str,
        client: httpx.AsyncClient,
    ) -> None:
        """Load the hop host's robots parser before the gate is consulted.

        Mechanical helper for the decision point (it decides nothing);
        idempotent per host through ``ensure_host``, so the flag-off path costs
        at most one robots.txt request per distinct hop host.
        """
        parsed = urlparse(url)
        await robots_cache.ensure_host(f"{parsed.scheme}://{parsed.netloc}", client)

    @staticmethod
    def _request_headers(req_headers: dict[str, str], netloc: str) -> dict[str, str]:
        """Return the request headers with the original host preserved as ``Host``.

        The request sends the conditional headers it was given plus this ``Host``; the base
        identity headers come from the client the orchestrator builds and are merged by
        httpx, so no identity value is written here.
        """
        return {**req_headers, "Host": netloc}

    @staticmethod
    def _content_type_ok(response: httpx.Response) -> bool:
        """Return True when the response content type is an accepted HTML type."""
        ctype = str(response.headers.get("Content-Type") or "").split(";", 1)[0]
        return ctype.strip().lower() in _ACCEPTED_CONTENT_TYPES

    @staticmethod
    def _redirect_target(response: httpx.Response, current_url: str) -> str | None:
        """Resolve the redirect Location against ``current_url`` — None when absent."""
        location: str | None = response.headers.get("Location")
        if not location:
            return None
        return resolve_redirect_target(current_url, location).rstrip("/")

    @staticmethod
    def _build_fetched(
        response: httpx.Response, final_url: str, body: bytes
    ) -> Fetched:
        """Build a ``Fetched`` outcome from a non-redirect response, carrying its final URL.

        The text is decoded from the bounded body exactly as ``response.text``
        would for a loaded body: the content-type charset when it names one,
        otherwise UTF-8, with replacement characters.
        """
        html = body.decode(response.encoding or "utf-8", errors="replace")
        etag = response.headers.get("ETag") or response.headers.get("etag")
        last_modified = response.headers.get("Last-Modified") or response.headers.get(
            "last-modified"
        )
        return Fetched(html, etag, last_modified, final_url)

    def get_conditional_headers(
        self,
        url: str,
        db: SQLiteHelper,
    ) -> dict[str, str]:
        """Return If-None-Match/If-Modified-Since headers from the cached document.

        db: the caller's already-open SQLiteHelper connection (opened with
        row_factory=True). This method owns only the lookup: it does not open,
        close, or re-configure a connection, so the connection decision lives at
        the call site. The lookup follows the URL the fetch resolved to, so a hop
        is looked up under its final URL; no alias of the pre-redirect URL is
        stored or consulted.
        """
        query = "SELECT etag, last_modified FROM documents WHERE url = ?"
        try:
            rows = db.fetchall(query, (url,))
        except (
            sqlite3.OperationalError,
            sqlite3.DatabaseError,
            ValueError,
        ) as e:
            logger.debug("DB lookup for conditional headers failed (%s): %s", url, e)
            return {}
        if not rows:
            return {}
        row = rows[0]
        hdrs: dict[str, str] = {}
        if row["etag"]:
            hdrs["If-None-Match"] = row["etag"]
        if row["last_modified"]:
            hdrs["If-Modified-Since"] = row["last_modified"]
        return hdrs
