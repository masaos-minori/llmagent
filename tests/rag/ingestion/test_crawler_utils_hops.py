"""Tests for the shared hop vocabulary used by the crawler's two redirect loops.

Pins three behaviors of `scripts/rag/ingestion/crawler_utils.py` (crawlrev010):
defrag parity between the robots loop and the page loop, the shared hop cap, and
the origin comparison at a non-default port.

The defrag parity pin is the observable difference between the two loops: the
shared resolver drops the fragment while the page loop keeps its own trailing-slash
strip. Resolution goes through the `stub_dns` fixture and every request is mocked
by `respx`, so no real network or DNS call happens.
"""

import ipaddress
import logging
from typing import Any, cast

import httpx
import pytest
import respx
from httpx import Response
from rag.ingestion.crawler_utils import (
    MAX_REDIRECT_HOPS,
    REDIRECT_STATUSES,
    origin_of,
    resolve_redirect_target,
    same_host,
    same_origin,
)
from rag.ingestion.http_fetcher import Fetched, FetchFailed, HttpFetcher
from rag.ingestion.robots import RobotsCache

# Public test address for the stub resolver; pins observe the pinned address,
# not the host name, the same way test_robots.py does.
PUBLIC_IP = str(ipaddress.ip_address("93.184.216.34"))


def _fetcher() -> HttpFetcher:
    """Build a fetcher with the documented config values so the hop loop runs alone."""
    return HttpFetcher(
        fetch_retry=1,
        fetch_timeout=15,
        rag_db_path="",
        allowed_private_hosts=(),
        max_body_bytes=2097152,
        skip_external=True,
    )


def _html_response(text: str = "<html><body>ok</body></html>") -> Response:
    """A 200 the content-type gate accepts, so the loop ends on the response."""
    return Response(200, text=text, headers={"Content-Type": "text/html"})


class TestResolveRedirectTarget:
    def test_relative_location_against_current_url(self):
        """A relative Location resolves against the request URL."""
        assert (
            resolve_redirect_target("http://example.com/a/", "/b")
            == "http://example.com/b"
        )

    def test_absolute_location_keeps_the_authority(self):
        """An absolute Location is returned as the name the policy point judges."""
        assert (
            resolve_redirect_target("http://example.com/a", "http://other.test/b")
            == "http://other.test/b"
        )

    def test_fragment_is_dropped(self):
        """The fragment is not carried into the next hop (the defrag part of REQ-001)."""
        assert (
            resolve_redirect_target("http://example.com/a", "/b#frag")
            == "http://example.com/b"
        )

    def test_trailing_slash_is_not_stripped(self):
        """The resolver keeps the slash, so the robots prefix-rule match is unchanged."""
        assert (
            resolve_redirect_target("http://example.com/a", "/b/")
            == "http://example.com/b/"
        )

    def test_status_set_membership(self):
        """The shared set is the five codes; a 304 is not a hop."""
        assert REDIRECT_STATUSES == frozenset({301, 302, 303, 307, 308})
        assert 302 in REDIRECT_STATUSES
        assert 304 not in REDIRECT_STATUSES


class TestOriginComparisonAtPort:
    def test_same_host_ignores_the_port(self):
        """A non-default port does not make the hop a different host (REQ-003)."""
        assert same_host("http://example.com:8080/a", "http://example.com/b") is True

    def test_same_origin_at_port_with_equal_schemes(self):
        """Scheme equality plus same_host: the port is not compared."""
        assert same_origin("http://example.com:8080/a", "http://example.com/b") is True

    def test_origin_of_keeps_the_port(self):
        """The origin spelling keeps the netloc, so a cache key can carry a port (REQ-006)."""
        assert origin_of("http://example.com:8080/a") == "http://example.com:8080"


class TestDefragParity:
    @pytest.mark.asyncio
    async def test_robots_hop_resolves_the_defragged_target(self, stub_dns, caplog):
        """The robots loop resolves the hop through the shared resolver, not join-only.

        The pin reads the `robots hop` line the loop logs for the target it judged:
        the recorded request URL cannot show the difference, because httpx drops the
        fragment when it builds the request, so the wire request is identical either
        way. Against the pre-change join-only loop this pin fails, because the logged
        target carries `#frag`; it passes after procedure 03.
        """
        caplog.set_level(logging.INFO)
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        cache = RobotsCache("test-agent")

        with respx.mock:
            respx.route(method="GET", path="/robots.txt").mock(
                side_effect=lambda request: Response(
                    302, headers={"Location": "/a/#frag"}
                )
            )
            hop = respx.route(method="GET", path="/a/").mock(
                return_value=Response(200, text="User-agent: *\nDisallow: /private/")
            )
            async with httpx.AsyncClient(follow_redirects=False) as client:
                await cache.ensure_host("http://example.com", client)

            assert hop.called
            # The wire request for a fragment-free target is unchanged.
            assert [str(call.request.url) for call in respx.calls] == [
                f"http://{PUBLIC_IP}/robots.txt",
                f"http://{PUBLIC_IP}/a/",
            ]
        hop_lines = [
            record.message
            for record in caplog.records
            if "robots hop" in record.message
        ]
        assert hop_lines == [
            "robots hop: http://example.com/robots.txt -> http://example.com/a/"
        ]

    @pytest.mark.asyncio
    async def test_page_loop_strips_the_slash_after_defrag(self, stub_dns):
        """The page loop keeps its own strip, so its hop string ends without a slash."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        fetcher = _fetcher()

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                side_effect=lambda request: Response(
                    302, headers={"Location": "/a/#frag"}
                )
            )
            hop = respx.route(method="GET", path="/a").mock(
                return_value=_html_response()
            )
            async with httpx.AsyncClient(follow_redirects=False) as client:
                result = await fetcher.fetch_html(
                    "http://example.com/start",
                    client,
                    origin="http://example.com",
                )

            assert hop.called
            assert isinstance(result, Fetched)
            assert result.final_url == "http://example.com/a"
            assert [str(call.request.url) for call in respx.calls] == [
                f"http://{PUBLIC_IP}/start",
                f"http://{PUBLIC_IP}/a",
            ]


class TestHopCapParity:
    @pytest.mark.asyncio
    async def test_page_loop_stops_at_the_shared_cap(self, stub_dns):
        """A chain longer than the cap returns FetchFailed after exactly the cap requests."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        fetcher = _fetcher()

        def redirect(request: httpx.Request) -> Response:
            hop_number = cast("Any", redirect).count
            cast("Any", redirect).count += 1
            return Response(302, headers={"Location": f"/hop{hop_number}"})

        setattr(redirect, "count", 0)
        with respx.mock:
            route = respx.route(method="GET").mock(side_effect=redirect)
            async with httpx.AsyncClient(follow_redirects=False) as client:
                result = await fetcher.fetch_html(
                    "http://example.com/start",
                    client,
                    origin="http://example.com",
                )

            assert isinstance(result, FetchFailed)
            assert route.call_count == MAX_REDIRECT_HOPS

    @pytest.mark.asyncio
    async def test_robots_loop_stops_at_the_shared_cap(self, stub_dns):
        """The robots loop issues the same number of hops and stores disallow-all."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        cache = RobotsCache("test-agent")

        def redirect(request: httpx.Request) -> Response:
            hop_number = cast("Any", redirect).count
            cast("Any", redirect).count += 1
            return Response(302, headers={"Location": f"/hop{hop_number}"})

        setattr(redirect, "count", 0)
        with respx.mock:
            route = respx.route(method="GET").mock(side_effect=redirect)
            async with httpx.AsyncClient(follow_redirects=False) as client:
                await cache.ensure_host("http://example.com", client)

            assert route.call_count == MAX_REDIRECT_HOPS
            assert cache.is_allowed("http://example.com/anything") is False
