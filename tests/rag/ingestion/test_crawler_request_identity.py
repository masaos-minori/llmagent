"""Request-identity pins for the crawler (crawlrev013).

Five pins around the single definition of the crawler request identity: the identity both
request types send, the header set the page client carries, the identity as the docs state
it, and the object the composition root holds. They were written and run green against the
code before the single definition existed, so deleting the copies cannot move the wire.

The robots pin is a characterization pin documenting the gap: before the wire change the
robots request sends the client default rather than the agent the cache answers for, so its
assertion records the gap and is flipped by the commit that adds the header.
"""

import ipaddress
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest
import respx
from httpx import Response
from rag.ingestion.crawler import WebCrawler
from rag.ingestion.http_fetcher import HttpFetcher
from rag.ingestion.orchestrator import CrawlOrchestrator
from rag.ingestion.robots import RobotsCache

# The recorded identity and header set, written as literals while the three copies still
# exist. The pins compare the wire against these literals; after the single definition
# lands in crawler_utils they read that definition instead, which is what makes the
# deletion of the copies observable.
RECORDED_USER_AGENT = "Mozilla/5.0 (compatible; RAG-bot/1.0; +local)"
RECORDED_HEADERS = {
    "User-Agent": RECORDED_USER_AGENT,
    "Accept-Language": "ja,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
}

START = "http://example.com/start"

# Public test address for the stub resolver; the fetch path pins the connection to the
# judged address, so the pins observe this address rather than the host name.
PUBLIC_IP = str(ipaddress.ip_address("93.184.216.34"))

DOCS_FILE = Path(__file__).resolve().parents[3] / (
    "docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md"
)


def _page() -> str:
    """Return a minimal HTML page whose body text is long enough to persist."""
    return (
        "<html><body><h1>Identity</h1>"
        "<p>Identity body content long enough to be persisted by the crawler.</p>"
        "</body></html>"
    )


def _documented_identity() -> str:
    """Return the identity the crawler documentation states, inside backticks."""
    text = DOCS_FILE.read_text(encoding="utf-8")
    match = re.search(r"`([^`]*RAG-bot[^`]*)`", text)
    if match is None:
        raise AssertionError(f"no quoted identity containing RAG-bot in {DOCS_FILE}")
    return match.group(1)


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


class TestPageRequestIdentity:
    """The identity and header set the page request sends (REQ-006)."""

    async def test_page_request_sends_the_recorded_identity(
        self, crawl_config, tmp_path, stub_dns
    ):
        """The sent user-agent is the recorded identity, observed on the wire."""
        sent = await self._sent_headers(crawl_config, tmp_path, stub_dns)
        assert sent["user-agent"] == RECORDED_USER_AGENT
        assert sent["accept-language"] == RECORDED_HEADERS["Accept-Language"]

    async def test_page_request_carries_every_entry_of_the_recorded_set(
        self, crawl_config, tmp_path, stub_dns
    ):
        """Every entry of the recorded header set is present in the sent headers."""
        sent = await self._sent_headers(crawl_config, tmp_path, stub_dns)
        for name, value in RECORDED_HEADERS.items():
            assert sent[name] == value

    @staticmethod
    async def _sent_headers(crawl_config, tmp_path, stub_dns):
        """Crawl one URL and return the headers the page request actually sent."""
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        config = dict(crawl_config)
        config["rag_src_dir"] = str(tmp_path)

        with respx.mock:
            route = respx.get(path=urlparse(START).path).mock(
                return_value=Response(
                    200, headers={"content-type": "text/html"}, text=_page()
                )
            )
            await WebCrawler(config=config).crawl_site(START, "en")

        return route.calls[0].request.headers


class TestRobotsRequestIdentity:
    """The identity the robots request sends (REQ-003, REQ-006)."""

    async def test_robots_request_does_not_send_the_agent_the_cache_answers_for(
        self, stub_dns
    ):
        """The gap this plan closes: the robots request sends the client default.

        A header-less client sends its own default identity, recorded as
        python-httpx/0.28.1, so the request does not carry the agent the cache answers
        for. This pin documents the gap and is flipped to equality in the commit that
        adds the header to the robots request.
        """
        stub_dns.dns["example.com"] = [PUBLIC_IP]
        cache = RobotsCache("test-agent")

        async with httpx.AsyncClient() as client:
            with respx.mock:
                route = respx.get(path="/robots.txt").mock(
                    return_value=Response(200, text="Allow: /")
                )
                await cache.ensure_host("http://example.com", client)

        sent = route.calls[0].request.headers
        assert sent["user-agent"] != cache._user_agent


class TestIdentityOwnership:
    """The documented identity and the object the composition root holds (REQ-006)."""

    def test_documented_identity_matches_the_definition(self):
        """The value the crawler documentation quotes is the recorded identity."""
        assert _documented_identity() == RECORDED_USER_AGENT

    def test_the_three_copies_are_three_distinct_objects(self):
        """The duplication this plan removes: no module reads the identity from another.

        This pin records the state before the single definition exists and is replaced by
        the same-object assertion once the copies are deleted.
        """
        assert WebCrawler._USER_AGENT is not CrawlOrchestrator._USER_AGENT
        assert WebCrawler._USER_AGENT is not HttpFetcher._USER_AGENT
