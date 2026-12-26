"""Redirect trust-boundary tests for the WebCrawler (ragrev012).

Two layers:

* ``TestRedirectAllowedPolicy`` / ``TestHostIsPublicPolicy`` unit-test the pure
  policy helpers in :mod:`rag.ingestion.crawler_utils`. They select under
  ``-k policy`` and never touch the network.
* ``TestCrawlRedirects`` drives ``WebCrawler.crawl_site`` through a respx mock
  transport so every redirect stays inside the process. The refused cases assert
  that nothing is persisted; because the pre-implementation client follows
  redirects automatically, those assertions fail on HEAD and pass once the hop
  policy lands (AC-6).
"""

import asyncio
import asyncio.base_events
import ipaddress
import logging
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest
import respx
from httpx import Response
from rag.ingestion.crawler import WebCrawler
from rag.ingestion.crawler_utils import redirect_allowed
from rag.ingestion.http_fetcher import HttpFetcher

START = "http://example.com/start"
UPGRADE_TARGET = "https://example.com/landing"
DOWNGRADE_TARGET = "http://example.com/landing"

# Public test address for the stub resolver; the fetch path pins the connection
# to the judged address, so the pins observe this address, not the host name
# (ragrem008).
PUBLIC_IP = str(ipaddress.ip_address("93.184.216.34"))


def _page(text: str, links: tuple[str, ...] = ()) -> str:
    """Return a minimal HTML page whose body text is long enough to persist."""
    anchors = "".join(f'<a href="{href}">{href.strip("/")}</a>' for href in links)
    return (
        f"<html><body><h1>{text}</h1>"
        f"<p>{text} body content long enough to be persisted by the crawler.</p>"
        f"{anchors}</body></html>"
    )


def _saved_urls(rag_src_dir: str) -> list[str]:
    """Return the url field of every crawl JSON written under rag_src_dir."""
    import json

    return [
        json.loads(path.read_bytes())["url"]
        for path in Path(rag_src_dir).glob("*.json")
    ]


@pytest.fixture
def crawl_config():
    """Return a minimal config dict for WebCrawler initialization."""
    return {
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
        "rag_db_path": "",
        "sqlite_timeout": 30,
        "sqlite_busy_timeout_ms": 30000,
        "allowed_private_hosts": [],
        "max_body_bytes": 2097152,
    }


# ── Policy unit tests (select under -k policy) ────────────────────────────────


class TestRedirectAllowedPolicy:
    """Unit tests for redirect_allowed (REQ-002)."""

    def test_same_host_same_scheme_allowed(self):
        """A same-host, same-scheme hop is allowed."""
        assert redirect_allowed("http://example.com/a", "http://example.com/b") is True

    def test_http_to_https_upgrade_allowed(self):
        """An http->https upgrade on the same host is allowed."""
        assert redirect_allowed(START, UPGRADE_TARGET) is True

    def test_downgrade_refused(self):
        """An https->http downgrade on the same host is refused."""
        assert redirect_allowed("https://example.com/a", DOWNGRADE_TARGET) is False

    def test_default_port_normalized(self):
        """Default ports are normalized away, so the upgrade still matches."""
        assert (
            redirect_allowed("http://example.com", "https://example.com:443/x") is True
        )

    def test_cross_host_refused_by_origin(self):
        """A different host is refused here and falls through to the address check."""
        assert redirect_allowed(START, "http://10.0.0.5/secret") is False


class TestHostIsPublicPolicy:
    """Unit tests for the hop without a host (the address policy decides it)."""

    @pytest.mark.asyncio
    async def test_hop_without_host_refused_without_dns(self, monkeypatch):
        """A hop whose target URL has no host is refused as non-public without DNS."""

        async def failing_getaddrinfo(self, *args, **kwargs):
            raise AssertionError("getaddrinfo must not be called for a host-less hop")

        monkeypatch.setattr(
            asyncio.base_events.BaseEventLoop, "getaddrinfo", failing_getaddrinfo
        )
        fetcher = HttpFetcher(
            fetch_retry=3,
            fetch_timeout=15,
            rag_db_path="",
            allowed_private_hosts=(),
            max_body_bytes=2097152,
            skip_external=True,
        )
        allowed, reason = await fetcher._hop_policy(START, "http:///x")
        assert (allowed, reason) == (False, "non-public destination")


# ── Integration tests (mock transport through crawl_site) ─────────────────────


class TestCrawlRedirects:
    """End-to-end redirect handling through WebCrawler.crawl_site (REQ-001/002/004)."""

    @staticmethod
    def _config(crawl_config, tmp_path):
        config = dict(crawl_config)
        config["rag_src_dir"] = str(tmp_path)
        return config

    @staticmethod
    def _path(url: str) -> str:
        """Route by path: the connection is pinned to the judged address, so a host-bound route would not match (ragrem008)."""
        return urlparse(url).path

    @staticmethod
    def _redirect(target: str):
        """Return a respx handler that answers any request with a 307 to target."""

        def handler(request):
            return Response(307, headers={"Location": target})

        return handler

    @pytest.mark.parametrize(
        "start,target",
        [
            pytest.param(START, "http://127.0.0.1:8042/secret", id="loopback"),
            pytest.param(START, "http://169.254.169.254/latest", id="metadata"),
            pytest.param(START, "http://10.0.0.5/secret", id="private-range"),
            pytest.param(START, "http://localhost:8042/secret", id="named-loopback"),
            pytest.param(
                "https://example.com/start",
                DOWNGRADE_TARGET,
                id="downgrade",
            ),
            pytest.param(
                "https://example.com/start",
                "https://other.example/page",
                id="cross-host",
            ),
        ],
    )
    async def test_refused_hop_persists_nothing(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
        start,
        target,
    ):
        """AC-2: a cross-origin or internal hop is refused and nothing is persisted.

        On HEAD the client follows the redirect and persists the reached body, so
        this assertion fails before the hop policy lands.
        """
        if "localhost" in target:
            stub_dns.dns["localhost"] = ["127.0.0.1"]
        # The start host resolves publicly so the refusal is pinned at the hop,
        # not at the initial URL.
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        # A named hop host must also resolve publicly (crawlrev001, REQ-005) so the
        # cross-host refusal comes from the origin rule, not the address policy.
        # Literal hop hosts already pass through the stub, so only named hosts are added.
        hop_host = urlparse(target).hostname
        if hop_host is not None:
            try:
                ipaddress.ip_address(hop_host)
            except ValueError:
                stub_dns.dns.setdefault(hop_host, [PUBLIC_IP])
        config = self._config(crawl_config, tmp_path)

        with respx.mock:
            respx.route(method="GET", path=self._path(start)).mock(
                side_effect=self._redirect(target)
            )
            reached = respx.route(method="GET", path=self._path(target)).mock(
                return_value=Response(
                    200, headers={"content-type": "text/html"}, text=_page("Reached")
                )
            )
            await WebCrawler(config=config).crawl_site(start, "en")

        assert _saved_urls(config["rag_src_dir"]) == []
        # The refused hop is refused before any request, so its route stays uncalled.
        assert not reached.called

    async def test_same_host_upgrade_followed_and_persisted_under_final_url(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
    ) -> None:
        """AC-4: an http->https upgrade on the same host is followed and persisted under the final URL.

        The same-host hop now runs the address check (ragrem008): the pin supplies
        a stubbed public resolution, and the accepted-page pins observe the pinned
        connection: the request targets the judged address while the ``Host``
        header keeps the original host.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = self._config(crawl_config, tmp_path)

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                side_effect=self._redirect(UPGRADE_TARGET)
            )
            respx.route(method="GET", path="/landing").mock(
                return_value=Response(
                    200, headers={"content-type": "text/html"}, text=_page("Landing")
                )
            )
            await WebCrawler(config=config).crawl_site(START, "en")

            # Pins observe the pinned connection, not the host name (ragrem008).
            urls = [str(call.request.url) for call in respx.calls]
            assert urls == [
                f"http://{PUBLIC_IP}/start",
                f"https://{PUBLIC_IP}/landing",
            ]
            for call in respx.calls:
                assert call.request.headers["Host"] == "example.com"

        assert _saved_urls(config["rag_src_dir"]) == [UPGRADE_TARGET]

    async def test_hop_final_add_normalized_dedups_revisited_landing(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
    ) -> None:
        """ragrev001 characterization: the persist-point add is canonical, so links that re-discover the hop target under a normalize_url variant (trailing slash, fragment) are deduped at the drain check (REQ-002, AC-3).

        The hop's Location carries a trailing slash (/landing/); the resolver
        and hop strip normalize it, and the persisted final page links back to
        the slashless and fragment variants of the same path. All three forms
        normalize to one visited entry, so the landing path is fetched exactly
        once across the crawl.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = self._config(crawl_config, tmp_path)
        config["max_depth"] = 2

        with respx.mock:
            respx.route(method="GET", path="/start").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html"},
                    text=_page("Start", ("/go",)),
                )
            )
            respx.route(method="GET", path="/go").mock(
                side_effect=self._redirect("http://example.com/landing/")
            )
            landing = respx.route(method="GET", path="/landing").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html"},
                    text=_page("Landing", ("/landing/", "/landing#frag")),
                )
            )
            await WebCrawler(config=config).crawl_site(START, "en")

            # The landing path is fetched exactly once: through the hop, never
            # as a re-discovered variant link.
            assert landing.call_count == 1
            assert respx.calls.call_count == 3

        assert sorted(_saved_urls(config["rag_src_dir"])) == [
            "http://example.com/landing",
            "http://example.com/start",
        ]

    async def test_same_host_private_resolution_refused(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """ragrem008: a same-host hop is refused when the host resolves to a private address.

        The same-host bypass closed by this Plan is pinned here: the scheme rule
        alone no longer allows the hop; the address check runs for same-host hops
        too, and no request is made to a privately resolved host.
        """
        # Private address generated from the classification range convention.
        stub_dns.dns["example.com"] = [str(ipaddress.ip_address("192.168.1.10"))]
        config = self._config(crawl_config, tmp_path)

        with respx.mock:
            landing = respx.route(method="GET", path="/landing").mock(
                return_value=Response(
                    200, headers={"content-type": "text/html"}, text=_page("Landing")
                )
            )
            with caplog.at_level(logging.ERROR, logger="rag.ingestion.http_fetcher"):
                await WebCrawler(config=config).crawl_site(START, "en")

        assert _saved_urls(config["rag_src_dir"]) == []
        assert not landing.called
        assert any("refused destination" in r.getMessage() for r in caplog.records)

    async def test_redirect_loop_refused_with_distinct_log(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
        caplog,
    ) -> None:
        """AC-1: a redirect loop ends as failed with a distinct log and persists nothing."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = self._config(crawl_config, tmp_path)
        a = "http://example.com/a"
        b = "http://example.com/b"

        with respx.mock:
            respx.route(method="GET", path=self._path(a)).mock(
                side_effect=self._redirect(b)
            )
            respx.route(method="GET", path=self._path(b)).mock(
                side_effect=self._redirect(a)
            )
            with caplog.at_level(logging.WARNING, logger="rag.ingestion.http_fetcher"):
                await WebCrawler(config=config).crawl_site(a, "en")

        assert _saved_urls(config["rag_src_dir"]) == []
        assert any("redirect" in r.getMessage().lower() for r in caplog.records)

    async def test_self_redirect_trailing_slash_refused(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
        caplog,
    ) -> None:
        """AC-2: a hop that resolves back to the current URL is refused as a self-redirect.

        The queued slashless form is answered with a trailing-slash ``Location``,
        which the hop resolver normalizes back to the same URL. Routing on the
        slashless path keeps the single request observable, so the guard is reached
        before the hop policy and the hop budget is not burned.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = self._config(crawl_config, tmp_path)
        url = "http://example.com/page"

        with respx.mock:
            route = respx.route(method="GET", path=self._path(url)).mock(
                side_effect=self._redirect(url + "/")
            )
            with caplog.at_level(logging.WARNING, logger="rag.ingestion.http_fetcher"):
                await WebCrawler(config=config).crawl_site(url, "en")

            # Pins observe the recorded request inside the mock: the guard fires on the
            # first hop, so no second request leaves the client.
            assert route.called
            assert len(respx.calls) == 1

        assert _saved_urls(config["rag_src_dir"]) == []
        assert any("self-redirect refused" in r.getMessage() for r in caplog.records)

    async def test_over_long_chain_refused(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
    ) -> None:
        """AC-1: a redirect chain longer than the hop limit is refused and persists nothing.

        On HEAD the client follows the whole chain and persists the final page, so
        this assertion fails before the hop policy lands.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = self._config(crawl_config, tmp_path)
        hops = 12
        chain = [f"http://example.com/p{i}" for i in range(hops)]

        with respx.mock:
            for i, url in enumerate(chain):
                next_url = chain[i + 1] if i + 1 < hops else url
                respx.route(method="GET", path=self._path(url)).mock(
                    side_effect=self._redirect(next_url)
                )
            await WebCrawler(config=config).crawl_site(chain[0], "en")

        assert _saved_urls(config["rag_src_dir"]) == []

    async def test_robots_denied_hop_persists_nothing(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
    ) -> None:
        """AC-3: a robots-disallowed hop is refused and nothing is persisted.

        With ``respect_robots`` on, the start host's robots.txt disallows the
        redirected path; the hop policy refuses the hop before requesting it.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = self._config(crawl_config, tmp_path)
        config["respect_robots"] = True
        start = "http://example.com/start"
        denied = "http://example.com/private/x"

        with respx.mock:
            respx.route(method="GET", path="/robots.txt").mock(
                return_value=Response(200, text="User-agent: *\nDisallow: /private/")
            )
            respx.route(method="GET", path=self._path(start)).mock(
                side_effect=self._redirect(denied)
            )
            denied_route = respx.route(method="GET", path=self._path(denied)).mock(
                return_value=Response(
                    200, headers={"content-type": "text/html"}, text=_page("Reached")
                )
            )
            await WebCrawler(config=config).crawl_site(start, "en")

        assert _saved_urls(config["rag_src_dir"]) == []
        assert not denied_route.called

        assert _saved_urls(config["rag_src_dir"]) == []

    async def test_hop_host_parser_loaded_before_robots_check(
        self,
        crawl_config,
        tmp_path,
        stub_dns,
    ) -> None:
        """REQ-004/AC-2: the hop host's parser is loaded before robots is consulted.

        With ``skip_external = false`` the flag-off path can reach another host,
        and the hop host's parser must be loaded through ``ensure_host`` before
        ``is_allowed`` answers for the hop URL. Before the hop policy lands
        (crawlrev001 row 3), ``is_allowed`` answers from the empty cache without a
        load, so this order assertion fails; it is the red-first case the Plan's
        release unit records.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        stub_dns.dns["other.example"] = [PUBLIC_IP]
        config = self._config(crawl_config, tmp_path)
        config["respect_robots"] = True
        config["skip_external"] = False
        start = "https://example.com/start"
        hop = "https://other.example/page"

        crawler = WebCrawler(config=config)
        cache = crawler.link_discovery._robots_cache
        assert cache is not None
        hop_netloc = urlparse(hop).netloc
        order: list[str] = []
        real_ensure_host = cache.ensure_host
        real_is_allowed = cache.is_allowed

        async def spy_ensure_host(origin: str, client: httpx.AsyncClient) -> None:
            if urlparse(origin).netloc == hop_netloc:
                order.append("ensure_host")
            await real_ensure_host(origin, client)

        def spy_is_allowed(url: str) -> bool:
            if urlparse(url).netloc == hop_netloc:
                order.append("is_allowed")
            return real_is_allowed(url)

        setattr(cache, "ensure_host", spy_ensure_host)
        setattr(cache, "is_allowed", spy_is_allowed)

        with respx.mock:
            respx.route(method="GET", path="/robots.txt").mock(
                return_value=Response(200, text="User-agent: *\nDisallow:")
            )
            respx.route(method="GET", path=self._path(start)).mock(
                side_effect=self._redirect(hop)
            )
            respx.route(method="GET", path=self._path(hop)).mock(
                return_value=Response(
                    200, headers={"content-type": "text/html"}, text=_page("Reached")
                )
            )
            await crawler.crawl_site(start, "en")

        assert order == ["ensure_host", "is_allowed"]
