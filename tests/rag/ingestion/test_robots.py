"""Tests for the opt-in robots.txt policy (crawl005).

Covers the four runtime surfaces: the new ``RobotsCache`` module, the
``LinkDiscovery`` filter integration, the orchestrator eager per-host fetch, and
the ``crawler.py`` config wiring.

ragrem008: the robots request goes through the shared policy point, so the pins
that make a request stub name resolution and observe the pinned connection. The
malformed-body pin is fail-closed and the hop pins show that redirects are not
followed automatically.
"""

import ipaddress
import logging
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.robotparser import RobotFileParser

import httpx
import pytest
import respx
from bs4 import BeautifulSoup
from httpx import Response
from rag.ingestion.crawler import WebCrawler
from rag.ingestion.crawler_utils import CRAWLER_USER_AGENT, MAX_REDIRECT_HOPS
from rag.ingestion.http_fetcher import Fetched
from rag.ingestion.link_discovery import LinkDiscovery
from rag.ingestion.orchestrator import CrawlOrchestrator
from rag.ingestion.robots import ROBOTS_MAX_BYTES, RobotsCache

# Public test address for the stub resolver; the request is pinned to the judged
# address, so the pins observe this address, not the host name (ragrem008).
PUBLIC_IP = str(ipaddress.ip_address("93.184.216.34"))
LOOPBACK = str(ipaddress.ip_address("127.0.0.1"))
# A second public address for the cross-host hop pin.
SECOND_PUBLIC_IP = str(ipaddress.ip_address("8.8.8.8"))


def _parser_with_disallow() -> RobotFileParser:
    parser = RobotFileParser()
    parser.parse(["User-agent: *", "Disallow: /private/"])
    return parser


def _status_response(status: int, text: str = "") -> Response:
    return Response(status, content=text.encode())


def _client(response: Response | None = None, **send: object) -> MagicMock:
    """A client double: `build_request` records the request, `send` answers it."""
    client = MagicMock()
    client.send = AsyncMock(return_value=response, **send)
    return client


class TestRobotsCache:
    def test_is_allowed_unknown_host_returns_true(self):
        """Unknown host (no cache entry) allows, so a missing cache never blocks."""
        cache = RobotsCache("test-agent")
        assert cache.is_allowed("http://example.com/page") is True

    def test_is_allowed_denies_and_allows_by_rule(self):
        """can_fetch answers allow/deny against the parsed Disallow rule."""
        cache = RobotsCache("test-agent")
        cache._parsers["example.com"] = _parser_with_disallow()
        assert cache.is_allowed("http://example.com/private/x") is False
        assert cache.is_allowed("http://example.com/public") is True

    @pytest.mark.asyncio
    async def test_fetch_host_idempotent_once_per_host(self, stub_dns):
        """A second fetch for an already-fetched host issues no further request."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(200, "User-agent: *\nDisallow: /private/"))
        cache = RobotsCache("test-agent")
        await cache.fetch_host("http://example.com/", client)
        await cache.fetch_host("http://example.com/", client)
        assert client.send.call_count == 1

    @pytest.mark.asyncio
    async def test_fetch_host_404_falls_back_allow_all(self, stub_dns):
        """Non-2xx stores an allow-all parser and raises nothing."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(404))
        cache = RobotsCache("test-agent")
        await cache.fetch_host("http://example.com/", client)
        assert cache.is_allowed("http://example.com/private/x") is True

    @pytest.mark.asyncio
    async def test_fetch_host_401_falls_back_disallow_all(self, stub_dns):
        """401 is fail-closed: every URL on the host is disallowed."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(401))
        cache = RobotsCache("test-agent")
        await cache.fetch_host("http://example.com/", client)
        assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_fetch_host_403_falls_back_disallow_all(self, stub_dns):
        """403 is fail-closed: every URL on the host is disallowed."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(403))
        cache = RobotsCache("test-agent")
        await cache.fetch_host("http://example.com/", client)
        assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_fetch_host_500_falls_back_disallow_all(self, stub_dns):
        """5xx is fail-closed: every URL on the host is disallowed."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(500))
        cache = RobotsCache("test-agent")
        await cache.fetch_host("http://example.com/", client)
        assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_fetch_host_410_falls_back_allow_all(self, stub_dns):
        """4xx other than 401/403 stays allow-all (404 test covers 404)."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(410))
        cache = RobotsCache("test-agent")
        await cache.fetch_host("http://example.com/", client)
        assert cache.is_allowed("http://example.com/private/x") is True

    @pytest.mark.asyncio
    async def test_fetch_host_parse_error_falls_back_disallow_all(self, stub_dns):
        """ragrem008: a malformed robots.txt body (ValueError) is fail-closed."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(200, "User-agent: *"))
        cache = RobotsCache("test-agent")
        with patch.object(RobotFileParser, "parse", autospec=True) as parse:
            # The first call parses the body; the second builds the disallow-all parser.
            parse.side_effect = [ValueError("malformed body"), None]
            await cache.fetch_host("http://example.com/", client)
        assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_ensure_host_200_disallows_only_matching_path(self, stub_dns):
        """A 200 body is parsed normally: only Disallowed paths are denied."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(200, "User-agent: *\nDisallow: /private"))
        cache = RobotsCache("test-agent")
        await cache.ensure_host("http://example.com", client)
        assert cache.is_allowed("http://example.com/private/x") is False
        assert cache.is_allowed("http://example.com/public") is True

    @pytest.mark.asyncio
    async def test_ensure_host_idempotent_once_per_host(self, stub_dns):
        """A second ensure_host for the same host issues no further request."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(200, "User-agent: *"))
        cache = RobotsCache("test-agent")
        await cache.ensure_host("http://example.com", client)
        await cache.ensure_host("http://example.com", client)
        assert client.send.call_count == 1

    @pytest.mark.asyncio
    async def test_robots_request_uses_the_guarded_pinned_connection(self, stub_dns):
        """ragrem008: the robots request goes to the judged address with no automatic redirect.

        Replaces the ``follow_redirects=True`` kwarg pin: the request carries no
        per-request redirect flag, so the client's ``follow_redirects=False``
        governs and each hop is re-checked by the policy point before it is
        followed. The connection is pinned to the judged address while the
        original host is preserved as ``Host`` and as the TLS server name.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(_status_response(200, "User-agent: *"))
        cache = RobotsCache("test-agent")
        await cache.ensure_host("http://example.com", client)

        kwargs = client.build_request.call_args.kwargs
        assert "follow_redirects" not in client.send.call_args.kwargs
        assert (
            client.build_request.call_args.args[1] == f"http://{PUBLIC_IP}/robots.txt"
        )
        assert kwargs["headers"]["Host"] == "example.com"
        assert kwargs["extensions"]["sni_hostname"] == "example.com"

    @pytest.mark.asyncio
    async def test_privately_resolved_host_is_never_requested(self, stub_dns):
        """AC-1: a host the policy refuses is refused before any robots request."""
        stub_dns.dns["example.com"] = [LOOPBACK]
        client = _client(_status_response(200, "User-agent: *"))
        cache = RobotsCache("test-agent")
        await cache.ensure_host("http://example.com", client)
        assert client.send.call_count == 0
        assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_allowlisted_private_host_is_requested(self, stub_dns):
        """AC-4: the configured allowlist is honored by the robots path."""
        private = str(ipaddress.ip_address("10.0.0.5"))
        stub_dns.dns["internal.test"] = [private]
        client = _client(_status_response(200, "User-agent: *\nDisallow: /private/"))
        cache = RobotsCache("test-agent", allowlist={"internal.test"})
        await cache.ensure_host("http://internal.test", client)
        assert client.send.call_count == 1
        assert client.build_request.call_args.args[1] == f"http://{private}/robots.txt"
        assert cache.is_allowed("http://internal.test/private/x") is False

    @pytest.mark.asyncio
    async def test_cross_host_robots_hop_refused_when_target_resolves_private(
        self, stub_dns
    ):
        """AC-2: a robots hop is judged by the policy point before it is followed."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        stub_dns.dns["evil.test"] = [LOOPBACK]
        cache = RobotsCache("test-agent")

        with respx.mock:
            respx.route(method="GET", path="/robots.txt").mock(
                side_effect=lambda request: Response(
                    302, headers={"Location": "http://evil.test/secret"}
                )
            )
            hop = respx.route(method="GET", path="/secret").mock(
                return_value=Response(200, text="User-agent: *\nDisallow: /")
            )
            async with httpx.AsyncClient(follow_redirects=False) as client:
                await cache.ensure_host("http://example.com", client)

            assert not hop.called
            # The refused hop stores the fail-closed outcome for the start host.
            assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_cross_host_robots_hop_followed_when_target_is_public(self, stub_dns):
        """AC-2: an allowed robots hop is followed and its body is the parsed result."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        stub_dns.dns["other.test"] = [SECOND_PUBLIC_IP]
        cache = RobotsCache("test-agent")

        with respx.mock:
            respx.route(method="GET", path="/robots.txt").mock(
                side_effect=lambda request: Response(
                    302, headers={"Location": "http://other.test/body"}
                )
            )
            respx.route(method="GET", path="/body").mock(
                return_value=Response(200, text="User-agent: *\nDisallow: /private/")
            )
            async with httpx.AsyncClient() as client:
                await cache.ensure_host("http://example.com", client)

            # Pins observe the pinned connection, not the host name (ragrem008).
            urls = [str(call.request.url) for call in respx.calls]
            assert urls == [
                f"http://{PUBLIC_IP}/robots.txt",
                f"http://{SECOND_PUBLIC_IP}/body",
            ]

        # The parser is keyed by the start host, so can_fetch answers for it.
        assert cache.is_allowed("http://example.com/private/x") is False

    @pytest.mark.asyncio
    async def test_robots_redirect_without_location_disallows_all(self, stub_dns):
        """A redirect with no Location header cannot be followed: fail closed for the host."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        cache = RobotsCache("test-agent")

        with respx.mock:
            respx.route(method="GET", path="/robots.txt").mock(
                return_value=Response(302, headers={"Location": ""})
            )
            async with httpx.AsyncClient(follow_redirects=False) as client:
                await cache.ensure_host("http://example.com", client)

        assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_robots_redirect_chain_over_the_hop_cap_disallows_all(self, stub_dns):
        """The hop cap is enforced: a chain longer than the cap stores the fail-closed outcome."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        cache = RobotsCache("test-agent")

        with respx.mock:
            route = respx.route(method="GET", path="/robots.txt").mock(
                side_effect=lambda request: Response(
                    302, headers={"Location": "http://example.com/robots.txt"}
                )
            )
            async with httpx.AsyncClient(follow_redirects=False) as client:
                await cache.ensure_host("http://example.com", client)

            assert route.call_count == MAX_REDIRECT_HOPS
            assert cache.is_allowed("http://example.com/anything") is False

    @pytest.mark.asyncio
    async def test_fetch_host_transport_error_falls_back_disallow_all(self, stub_dns):
        """Transport error is fail-closed (renamed and inverted from allow-all)."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        client = _client(side_effect=httpx.ConnectError("boom"))
        cache = RobotsCache("test-agent")
        await cache.fetch_host("http://example.com/", client)
        assert cache.is_allowed("http://example.com/anything") is False


class TestRobotsBodyBound:
    """The robots body is untrusted: it is bounded, and a failed read fails closed."""

    @staticmethod
    async def _ensure(response: Response, stub_dns) -> RobotsCache:
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        cache = RobotsCache("test-agent")
        await cache.ensure_host("http://example.com", _client(response))
        return cache

    @pytest.mark.asyncio
    async def test_oversized_body_disallows_all(self, stub_dns, caplog):
        body = b"#" * (ROBOTS_MAX_BYTES + 1)

        cache = await self._ensure(Response(200, content=body), stub_dns)

        assert cache.is_allowed("http://example.com/anything") is False
        assert "disallowing all" in caplog.text

    @pytest.mark.asyncio
    async def test_body_at_the_bound_is_parsed(self, stub_dns):
        body = b"#" * ROBOTS_MAX_BYTES

        cache = await self._ensure(Response(200, content=body), stub_dns)

        assert cache.is_allowed("http://example.com/anything") is True

    @pytest.mark.asyncio
    async def test_body_read_error_disallows_all(self, stub_dns):
        async def _broken():
            yield b"User-agent: *\n"
            raise httpx.ReadTimeout("slow")

        cache = await self._ensure(Response(200, content=_broken()), stub_dns)

        assert cache.is_allowed("http://example.com/anything") is False


class TestLinkDiscoveryRobots:
    @staticmethod
    def _a_tag(href: str):
        soup = BeautifulSoup(f'<a href="{href}">x</a>', "lxml")
        return soup.find("a")

    def test_disallowed_url_skipped_when_cache_present(self):
        """A URL failing is_allowed is not enqueued."""
        cache = RobotsCache("agent")
        cache._parsers["example.com"] = _parser_with_disallow()
        disc = LinkDiscovery(
            skip_nofollow=False, skip_external=False, max_depth=0, robots_cache=cache
        )
        assert (
            disc.should_enqueue_link(
                self._a_tag("http://example.com/private/x"),
                "http://example.com/",
                "http://example.com/",
            )
            is None
        )

    def test_allowed_url_enqueued_when_cache_present(self):
        """An allowed URL is enqueued with the cache present."""
        cache = RobotsCache("agent")
        cache._parsers["example.com"] = _parser_with_disallow()
        disc = LinkDiscovery(
            skip_nofollow=False, skip_external=False, max_depth=0, robots_cache=cache
        )
        assert (
            disc.should_enqueue_link(
                self._a_tag("http://example.com/public"),
                "http://example.com/",
                "http://example.com/",
            )
            == "http://example.com/public"
        )

    def test_none_cache_preserves_behavior(self):
        """With robots_cache=None the filter behaves as before (no robots check)."""
        disc = LinkDiscovery(
            skip_nofollow=False,
            skip_external=False,
            max_depth=0,
            robots_cache=None,
        )
        assert (
            disc.should_enqueue_link(
                self._a_tag("http://example.com/private/x"),
                "http://example.com/",
                "http://example.com/",
            )
            == "http://example.com/private/x"
        )


class TestOrchestratorEagerFetch:
    def _orchestrator(self, robots_cache, stub_process: bool = True):
        disc = LinkDiscovery(
            skip_nofollow=False,
            skip_external=False,
            max_depth=0,
            robots_cache=robots_cache,
        )
        orch = CrawlOrchestrator(
            http_fetcher=MagicMock(),
            content_extractor=MagicMock(),
            link_discovery=disc,
            robots_cache=robots_cache,
            language_resolver=MagicMock(),
            persister=MagicMock(),
            fetch_timeout=5,
            crawl_delay=0,
            crawl_concurrency=1,
            max_pages=500,
            rag_db_path="",
            sqlite_timeout=30,
            sqlite_busy_timeout_ms=30000,
        )
        if stub_process:
            setattr(orch, "_process_crawl_url_async", AsyncMock(return_value=None))
        return orch, disc

    @pytest.mark.asyncio
    async def test_fetch_called_before_loop_when_cache_present(self):
        """The start host's robots.txt is fetched before any page is processed."""
        cache = RobotsCache("agent")
        order: list[str] = []

        async def spy_fetch(*args, **kwargs):
            order.append("robots")

        async def spy_process(*args, **kwargs):
            order.append("process")

        # The spy is on the instance the constructor is given, not on
        # LinkDiscovery's copy of it.
        cache.fetch_host = spy_fetch
        orch, _ = self._orchestrator(cache)
        orch._process_crawl_url_async = spy_process
        await orch.crawl_site("http://example.com/start", "en")
        assert order == ["robots", "process"]

    @pytest.mark.asyncio
    async def test_fetch_not_called_when_cache_absent(self):
        """With no cache injected the fetch boundary is reached without a robots carrier."""
        orch, _ = self._orchestrator(None, stub_process=False)
        orch._content_extractor.extract_content.return_value = ("title", "", [])
        orch._http_fetcher.fetch_html = AsyncMock(
            return_value=Fetched("", None, None, "http://example.com/start")
        )
        await orch.crawl_site("http://example.com/start", "en")
        assert orch._http_fetcher.fetch_html.await_args.args[4] is None

    def test_construction_without_the_cache_raises(self):
        """The cache is a required collaborator: omitting it fails at construction (AC-5)."""
        with pytest.raises(TypeError):
            CrawlOrchestrator(
                http_fetcher=MagicMock(),
                content_extractor=MagicMock(),
                link_discovery=MagicMock(),
                language_resolver=MagicMock(),
                persister=MagicMock(),
                fetch_timeout=5,
                crawl_delay=0,
                crawl_concurrency=1,
                max_pages=500,
                rag_db_path="",
                sqlite_timeout=30,
                sqlite_busy_timeout_ms=30000,
            )

    @pytest.mark.asyncio
    async def test_injected_cache_is_used_when_link_discovery_has_none(self):
        """An injected cache still fetches the start host when LinkDiscovery has none."""
        cache = RobotsCache("agent")
        fetched: list[str] = []

        async def spy_fetch(origin: str, client: object) -> None:
            fetched.append(origin)

        cache.fetch_host = spy_fetch
        disc = LinkDiscovery(
            skip_nofollow=False,
            skip_external=False,
            max_depth=0,
            robots_cache=None,
        )
        orch = CrawlOrchestrator(
            http_fetcher=MagicMock(),
            content_extractor=MagicMock(),
            link_discovery=disc,
            robots_cache=cache,
            language_resolver=MagicMock(),
            persister=MagicMock(),
            fetch_timeout=5,
            crawl_delay=0,
            crawl_concurrency=1,
            max_pages=500,
            rag_db_path="",
            sqlite_timeout=30,
            sqlite_busy_timeout_ms=30000,
        )
        orch._process_crawl_url_async = AsyncMock(return_value=None)
        await orch.crawl_site("http://example.com/start", "en")
        assert fetched == ["http://example.com"]


class TestOrchestratorRobotsGuard:
    """Fetch-time robots guard in ``_process_crawl_url_async`` (ragrev014).

    These cases exercise the real ``_process_crawl_url_async`` body, so they
    cannot reuse ``TestOrchestratorEagerFetch._orchestrator`` (which stubs the
    method with an ``AsyncMock``). Only fetch/persist dependencies are mocked;
    the cache's ``ensure_host`` is stubbed so the real ``httpx.AsyncClient``
    built by ``crawl_site`` never issues network requests.
    """

    HTML_WITH_EXT_LINK = (
        '<html><body><a href="http://other.example/page">x</a></body></html>'
    )

    @staticmethod
    def _orchestrator(robots_cache: RobotsCache | None, max_depth: int = 2):
        disc = LinkDiscovery(
            skip_nofollow=False,
            skip_external=False,
            max_depth=max_depth,
            robots_cache=robots_cache,
        )
        extractor = MagicMock()
        extractor.extract_content.return_value = ("title", "text", [])
        lang_resolver = MagicMock()
        lang_resolver.resolve_lang.return_value = "en"
        orch = CrawlOrchestrator(
            http_fetcher=MagicMock(),
            content_extractor=extractor,
            link_discovery=disc,
            robots_cache=robots_cache,
            language_resolver=lang_resolver,
            persister=MagicMock(),
            fetch_timeout=5,
            crawl_delay=0,
            crawl_concurrency=1,
            max_pages=50,
            rag_db_path="",
            sqlite_timeout=30,
            sqlite_busy_timeout_ms=30000,
        )
        setattr(
            orch._http_fetcher, "get_conditional_headers", MagicMock(return_value=None)
        )
        return orch

    @pytest.mark.asyncio
    async def test_start_url_disallowed_is_never_requested(self, caplog):
        """A disallowed start URL is refused before any page fetch (AC-3)."""
        cache = RobotsCache("agent")
        cache.ensure_host = AsyncMock()
        cache.is_allowed = MagicMock(return_value=False)
        orch = self._orchestrator(cache)
        orch._http_fetcher.fetch_html = AsyncMock()
        with caplog.at_level(logging.INFO):
            await orch.crawl_site("http://example.com/private/page", "en")
        assert orch._http_fetcher.fetch_html.await_count == 0
        assert (
            "robots disallowed: url=http://example.com/private/page "
            "host=http://example.com" in caplog.text
        )

    @pytest.mark.asyncio
    async def test_external_host_robots_ensured_once_before_url(self):
        """A link to a second host triggers exactly one robots fetch for it
        before that URL is requested (AC-2)."""
        cache = RobotsCache("agent")
        ensured: list[str] = []

        async def spy_ensure(origin: str, client: object) -> None:
            ensured.append(origin)

        cache.ensure_host = spy_ensure
        orch = self._orchestrator(cache)
        orch._http_fetcher.fetch_html = AsyncMock(
            side_effect=[
                Fetched(
                    self.HTML_WITH_EXT_LINK, None, None, "http://example.com/start"
                ),
                Fetched("", None, None, "http://other.example/page"),
            ]
        )
        await orch.crawl_site("http://example.com/start", "en")
        # preload (start host), guard (start URL), guard (external host): one
        # ensure per URL, idempotent per host inside ensure_host.
        assert ensured == [
            "http://example.com",
            "http://example.com",
            "http://other.example",
        ]
        assert orch._http_fetcher.fetch_html.await_count == 2

    @pytest.mark.asyncio
    async def test_policy_off_takes_no_robots_action(self):
        """With robots_cache=None behavior is identical to today (AC-5)."""
        orch = self._orchestrator(None)
        orch._http_fetcher.fetch_html = AsyncMock(
            return_value=Fetched("", None, None, "http://example.com/start")
        )
        await orch.crawl_site("http://example.com/start", "en")
        assert orch._http_fetcher.fetch_html.await_count == 1
        assert orch._http_fetcher.fetch_html.await_args.args[4] is None


class TestCrawlerWiring:
    @staticmethod
    def _config(respect_robots: bool | None) -> dict:
        cfg = {
            "rag_src_dir": "/tmp/crawl-test-output",
            "crawl_delay": 0,
            "max_depth": 0,
            "min_chunk": 0,
            "fetch_retry": 1,
            "fetch_timeout": 15,
            "crawl_concurrency": 1,
            "max_pages": 500,
            "target_urls": [],
            "skip_nofollow": False,
            "skip_external": True,
            "rag_db_path": ":memory:",
            "sqlite_timeout": 30,
            "sqlite_busy_timeout_ms": 30000,
            "allowed_private_hosts": [],
            "max_body_bytes": 2097152,
        }
        if respect_robots is not None:
            cfg["respect_robots"] = respect_robots
        return cfg

    def _supplied_caches(self, respect_robots: bool | None) -> tuple[object, object]:
        """Construct WebCrawler and capture the robots_cache each collaborator is given."""
        link_discovery = MagicMock()
        orchestrator = MagicMock()
        with (
            patch("rag.ingestion.crawler.LinkDiscovery", link_discovery),
            patch("rag.ingestion.crawler.CrawlOrchestrator", orchestrator),
        ):
            WebCrawler(config=self._config(respect_robots))
        return (
            link_discovery.call_args.kwargs["robots_cache"],
            orchestrator.call_args.kwargs["robots_cache"],
        )

    def test_respect_robots_false_injects_none(self):
        """Flag off leaves the cache None at both collaborators (unchanged behavior)."""
        link_cache, orchestrator_cache = self._supplied_caches(False)
        assert link_cache is None
        assert orchestrator_cache is None

    def test_respect_robots_true_injects_cache(self):
        """Flag on injects one RobotsCache bound to the crawler user agent, given to both."""
        link_cache, orchestrator_cache = self._supplied_caches(True)
        assert isinstance(link_cache, RobotsCache)
        assert link_cache is orchestrator_cache
        assert link_cache._user_agent == CRAWLER_USER_AGENT

    def test_respect_robots_unset_defaults_none(self):
        """Absent flag defaults to off (the cache is None at both collaborators)."""
        link_cache, orchestrator_cache = self._supplied_caches(None)
        assert link_cache is None
        assert orchestrator_cache is None
