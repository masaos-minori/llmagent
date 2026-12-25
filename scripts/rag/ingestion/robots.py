#!/usr/bin/env python3
"""scripts/rag/ingestion/robots.py — RobotsCache: owns per-host robots.txt fetching/parsing and can_fetch answers.

Isolated component for the opt-in robots.txt policy (crawl005). Fetches and parses
``robots.txt`` once per host, caches the parsed ``RobotFileParser``, and answers
``can_fetch(user_agent, url)`` queries so external crawling respects Disallow rules.

ragrev014: ``ensure_host`` is the async entry point with an explicit outcome
table (200 parses; 404 and other 4xx except 401/403 allow all; 401/403, 5xx,
network errors, an oversized or malformed body disallow all, fail-closed). ``fetch_host``
delegates to it and keeps its signature.

ragrem008: the robots request goes through the same policy point as the page
fetch (:func:`resolve_and_classify`), so a robots fetch can no longer bypass the
crawler address policy. Redirects are not followed automatically: every hop is
judged by the policy point before it is requested, and a refused hop stores the
fail-closed outcome the table prescribes. The request is sent to the judged
address with the original host kept as the ``Host`` header and as the TLS server
name.
"""

from __future__ import annotations

import logging
from collections.abc import Collection
from http import HTTPStatus
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from rag.ingestion.crawler_utils import (
    MAX_REDIRECT_HOPS,
    REDIRECT_STATUSES,
    pinned_url,
    resolve_and_classify,
    resolve_redirect_target,
)
from rag.ingestion.http_fetcher import read_body_within_limit

logger = logging.getLogger(__name__)

# Download bound of one robots.txt: the 500 KiB minimum RFC 9309 asks a crawler to
# parse. A larger file disallows the host.
ROBOTS_MAX_BYTES = 500 * 1024

# Statuses whose fetch failure must block the whole host.
_DISALLOW_ALL_STATUSES = frozenset({401, 403})
# Same hop bound as the page-fetch path, read from the shared hop vocabulary: a
# refused hop or an over-long chain stores the fail-closed outcome instead of
# being followed.


def _disallow_all_parser() -> RobotFileParser:
    parser = RobotFileParser()
    parser.parse(["User-agent: *", "Disallow: /"])
    return parser


class RobotsCache:
    """Fetches and parses robots.txt per host; answers can_fetch queries.

    The three enforcement sites have three load preconditions, stated once here.
    The enqueue site (``LinkDiscovery.should_enqueue_link``) consults without
    loading, so its answer can be allow-by-default. The fetch site
    (``CrawlOrchestrator._process_crawl_url_async``) is the site responsible for
    loading first: it calls ``ensure_host()`` before consulting, so its answer is
    authoritative. The hop site (``HttpFetcher._hop_policy``) loads the hop host's
    parser before consulting when the hop crosses hosts, and consults the parser
    the fetch site already loaded for a same-host hop.
    """

    def __init__(
        self,
        user_agent: str,
        allowlist: Collection[str] | None = None,
    ) -> None:
        self._user_agent = user_agent
        # The policy point takes the allowlist as a parameter; this module has no
        # config access, so the caller supplies it. The default keeps every
        # existing one-argument call site unchanged and stays fail-closed.
        self._allowlist: Collection[str] = allowlist if allowlist is not None else ()
        self._parsers: dict[str, RobotFileParser] = {}

    async def ensure_host(self, origin: str, client: httpx.AsyncClient) -> None:
        """Fetch and cache robots.txt for one host at most once (idempotent).

        Outcome table: 200 parses the body; 404 and any other 4xx
        except 401/403 allow all; 401, 403, 5xx, transport errors, a body
        over :data:`ROBOTS_MAX_BYTES`, and a malformed body (ValueError)
        disallow all (fail-closed). The policy point
        judges the host before each request, so a refused host is never contacted;
        a redirect is followed only when the hop target passes the same policy
        point. No timeout mechanism is added here: the caller-supplied client
        carries the fetch timeout unchanged.
        """
        parsed = urlparse(origin)
        host = parsed.netloc
        if host in self._parsers:
            return
        current = f"{parsed.scheme}://{host}/robots.txt"
        for _hop in range(MAX_REDIRECT_HOPS):
            hop = urlparse(current)
            address = await resolve_and_classify(hop.hostname or "", self._allowlist)
            if address is None:
                logger.warning(
                    "refused destination: %s (non-public destination)", current
                )
                self._parsers[host] = _disallow_all_parser()
                return
            fetched = await self._request(client, pinned_url(hop, address), hop.netloc)
            if fetched is None:
                # The transport-error and oversized rows; _request logged them.
                self._parsers[host] = _disallow_all_parser()
                return
            response, body = fetched
            if response.status_code in REDIRECT_STATUSES:
                target = self._hop_target(current, response)
                if target is None:
                    self._parsers[host] = _disallow_all_parser()
                    return
                current = target
                continue
            self._parsers[host] = self._parser_for_status(current, response, body)
            return
        logger.warning(
            "redirect chain exceeds %d hops, refusing: %s", MAX_REDIRECT_HOPS, current
        )
        self._parsers[host] = _disallow_all_parser()

    async def fetch_host(self, origin: str, client: httpx.AsyncClient) -> None:
        await self.ensure_host(origin, client)

    def is_allowed(self, url: str) -> bool:
        """Answer the policy for ``url``; an unloaded host answers allow-by-default.

        This method never loads a parser itself, so an authoritative answer
        requires a caller that loaded the host first: the fetch site
        ``CrawlOrchestrator._process_crawl_url_async`` does that before consulting.
        """
        host = urlparse(url).netloc
        parser = self._parsers.get(host)
        if parser is None:
            return True
        return parser.can_fetch(self._user_agent, url)

    async def _request(
        self,
        client: httpx.AsyncClient,
        url: str,
        host_header: str,
    ) -> tuple[httpx.Response, bytes] | None:
        """Request the pinned ``url``; return the closed response and its body.

        Returns None on a transport or read error and for a body over
        :data:`ROBOTS_MAX_BYTES`. Only a 200 body is read; every other status is
        decided by the status alone.

        The original host is kept as the ``Host`` header and as the TLS server
        name, so the pinned connection still presents the name it was judged for.
        The request states the agent the cache answers for, so the decision and the
        request cannot disagree: this call controls ``Host`` and ``User-Agent``,
        while the remaining headers come from the caller's client through httpx's
        merge of per-request headers over the client's. Redirects are not followed
        here: the caller re-checks each hop.
        """
        body: bytes | None = b""
        try:
            request = client.build_request(
                "GET",
                url,
                headers={"Host": host_header, "User-Agent": self._user_agent},
                extensions={"sni_hostname": host_header},
            )
            response = await client.send(request, stream=True)
            try:
                if response.status_code == HTTPStatus.OK:
                    body = await read_body_within_limit(response, ROBOTS_MAX_BYTES)
            finally:
                await response.aclose()
        except httpx.HTTPError as exc:
            logger.warning("Failed to fetch %s (%s); disallowing all", url, exc)
            return None
        if body is None:
            logger.warning(
                "Failed to fetch %s (over %d bytes); disallowing all",
                url,
                ROBOTS_MAX_BYTES,
            )
            return None
        return response, body

    def _hop_target(self, url: str, response: httpx.Response) -> str | None:
        """Return the redirect target to request next, or None when the hop is refused.

        The target is returned as the name the policy point will judge on the next
        iteration, so each hop is resolved once, before its request.
        """
        location = response.headers.get("Location")
        if not location:
            logger.warning(
                "Failed to fetch %s (redirect without Location); disallowing all", url
            )
            return None
        target = resolve_redirect_target(url, location)
        logger.info("robots hop: %s -> %s", url, target)
        return target

    def _parser_for_status(
        self, url: str, response: httpx.Response, body: bytes
    ) -> RobotFileParser:
        """Apply the outcome table to a non-redirect response."""
        status = response.status_code
        if status == HTTPStatus.OK:
            parser = RobotFileParser()
            try:
                # The same decoding `response.text` applies to a loaded body.
                text = body.decode(response.encoding or "utf-8", errors="replace")
                parser.parse(text.splitlines())
            except ValueError:
                # ragrem008: an unparseable robots.txt no longer grants permission.
                logger.warning("Failed to parse %s; disallowing all", url)
                return _disallow_all_parser()
            return parser
        if (
            status in _DISALLOW_ALL_STATUSES
            or status >= HTTPStatus.INTERNAL_SERVER_ERROR
        ):
            logger.warning(
                "Failed to fetch %s (status %d); disallowing all", url, status
            )
            return _disallow_all_parser()
        # 404 and other 4xx except 401/403: allow all (unchanged).
        parser = RobotFileParser()
        parser.parse([])
        return parser
